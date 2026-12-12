"""Явное идемпотентное заполнение базы демонстрационными данными."""

import argparse
import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import psycopg2

from config import load_settings
from database.postgres_driver import PostgresDriver
from logging_config import configure_logging

LOG = logging.getLogger("order_manager.seed")

SEED_CLIENTS = (
    ("Алиса Ларина", 29),
    ("Борис Кедров", 41),
    ("Виктория Орлова", 34),
    ("Глеб Миронов", 26),
    ("Дарья Соколова", 38),
    ("Егор Ветров", 32),
    ("Жанна Белова", 45),
    ("Захар Руднев", 27),
    ("Ирина Лескова", 36),
    ("Кирилл Озеров", 31),
)
SEED_ORDERS = tuple(
    (index % 8,
     Decimal("650.00") + Decimal(index) * Decimal("137.45"),
     datetime(2025, 1, 5, tzinfo=timezone.utc) + timedelta(days=index * 7))
    for index in range(25)
)


def _rename_legacy(cur: psycopg2.extensions.cursor) -> int:
    """Переименовать известные демоимена, сохранив идентификаторы."""
    changed = 0
    for name, _ in SEED_CLIENTS:
        cur.execute("SELECT id, name FROM public.users WHERE name LIKE %s",
                    (f"Демо % | {name}",))
        for user_id, old_name in cur.fetchall():
            if not old_name.startswith("Демо ") or not old_name.endswith(f" | {name}"):
                continue
            cur.execute("UPDATE public.users SET name=%s WHERE id=%s AND name=%s",
                        (name, user_id, old_name))
            changed += cur.rowcount
    LOG.info("Переименовано демонстрационных клиентов: %d", changed)
    return changed


def migrate_demo_names(driver: PostgresDriver) -> int:
    """Применить только переименование в отдельной транзакции."""
    with driver.connect() as conn:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(%s)", (4100062026,))
                return _rename_legacy(cur)


def seed_demo(driver: PostgresDriver) -> tuple[int, int]:
    """Добавить только отсутствующие демозаписи в одной транзакции."""
    created_clients = 0
    created_orders = 0
    with driver.connect() as conn:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(%s)", (4100062026,))
                _rename_legacy(cur)
                user_ids = []
                for name, age in SEED_CLIENTS:
                    cur.execute("SELECT id FROM public.users WHERE name=%s ORDER BY id LIMIT 1", (name,))
                    existing = cur.fetchone()
                    if existing:
                        user_ids.append(existing[0])
                        continue
                    cur.execute("INSERT INTO public.users (name, age) VALUES (%s, %s) RETURNING id",
                                (name, age))
                    user_ids.append(cur.fetchone()[0])
                    created_clients += 1
                for client_index, amount, created_at in SEED_ORDERS:
                    user_id = user_ids[client_index]
                    cur.execute("""SELECT 1 FROM public.orders
                                   WHERE user_id=%s AND amount=%s AND created_at=%s LIMIT 1""",
                                (user_id, amount, created_at))
                    if cur.fetchone():
                        continue
                    cur.execute("""INSERT INTO public.orders (user_id, amount, created_at)
                                   VALUES (%s, %s, %s)""", (user_id, amount, created_at))
                    created_orders += 1
    LOG.info("Демоданные обработаны: новых клиентов %d, заказов %d",
             created_clients, created_orders)
    return created_clients, created_orders


def main() -> int:
    """Обработать явную команду заполнения выбранной базы."""
    parser = argparse.ArgumentParser(description="Добавить демонстрационные записи OrderManager")
    parser.add_argument("--target", required=True, choices=("main", "test"),
                        help="main: order_manager; test: order_manager_test")
    parser.add_argument("--migrate-only", action="store_true",
                        help="Только убрать старый префикс из демоимён")
    args = parser.parse_args()
    configure_logging()
    try:
        settings = load_settings(test=args.target == "test")
        expected = "order_manager_test" if args.target == "test" else "order_manager"
        if settings.dbname != expected:
            raise ValueError(f"Ожидалась база {expected}, указана другая база")
        driver = PostgresDriver(settings)
        if args.migrate_only:
            changed = migrate_demo_names(driver)
            print(f"Переименовано клиентов: {changed}")
            return 0
        clients, orders = seed_demo(driver)
    except (ValueError, psycopg2.Error) as exc:
        LOG.error("Заполнение не выполнено: %s", type(exc).__name__)
        print(f"Заполнение не выполнено: {type(exc).__name__}")
        return 1
    print(f"Добавлено клиентов: {clients}; заказов: {orders}. Повторный запуск не создаст копии.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
