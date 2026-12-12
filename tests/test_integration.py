"""Интеграционные проверки в отдельной тестовой базе PostgreSQL."""

from decimal import Decimal

import psycopg2
import pytest

from config import load_settings
from database.postgres_driver import PostgresDriver
from repositories.orders import OrdersRepository
from repositories.users import UsersRepository
from services.analytics import AnalyticsService
from services.demo import demonstrate_cascade
from services.seed import SEED_CLIENTS, SEED_ORDERS, seed_demo

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def driver() -> PostgresDriver:
    """Подключить только базу, явно заданную как тестовая."""
    settings = load_settings(test=True)
    result = PostgresDriver(settings)
    assert result.check()
    result.initialize()
    return result


def test_crud_analytics_and_cascade(driver: PostgresDriver) -> None:
    """Проверить CRUD, нулевые суммы, Decimal и каскад."""
    users = UsersRepository(driver)
    orders = OrdersRepository(driver)
    analytics = AnalyticsService(driver)
    first = users.create("Тест один", 25)
    second = users.create("Тест два", 30)
    try:
        assert users.get(first)[1] == "Тест один"
        assert users.update(first, "Тест один новый", 26)
        order_id = orders.create(first, Decimal("12.34"))
        assert orders.get(order_id)[2] == Decimal("12.34")
        assert orders.update(order_id, first, Decimal("20.01"))
        assert orders.list(first)[0][2] == Decimal("20.01")
        totals = dict((row[0], row[2]) for row in analytics.totals())
        assert totals[first] == Decimal("20.01")
        assert totals[second] == Decimal("0")
        assert orders.delete(order_id)
        cascade_order = orders.create(first, Decimal("1.00"))
        assert users.delete(first)
        assert orders.get(cascade_order) is None
        first = None
        assert demonstrate_cascade(driver)[1:] == (2, 0)
    finally:
        if first is not None:
            users.delete(first)
        users.delete(second)


def test_injection_and_rollback(driver: PostgresDriver) -> None:
    """Проверить буквальное хранение SQL текста и откат ошибочной транзакции."""
    users = UsersRepository(driver)
    name = "'; DROP TABLE public.users; --"
    user_id = users.create(name, 20)
    try:
        assert users.get(user_id)[1] == name
        with pytest.raises(psycopg2.Error):
            with driver.connect() as conn:
                with conn:
                    with conn.cursor() as cur:
                        cur.execute("INSERT INTO public.orders (user_id, amount) VALUES (%s, %s)",
                                    (user_id, Decimal("1.00")))
                        cur.execute("INSERT INTO public.orders (user_id, amount) VALUES (%s, %s)",
                                    (user_id, Decimal("-1.00")))
        assert OrdersRepository(driver).list(user_id) == []
    finally:
        users.delete(user_id)


def test_seed_is_idempotent(driver: PostgresDriver) -> None:
    """Проверить повторный запуск и убрать только созданные тестом записи."""
    with driver.connect() as conn:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM public.users")
                before_users = {row[0] for row in cur.fetchall()}
                cur.execute("SELECT id FROM public.orders")
                before_orders = {row[0] for row in cur.fetchall()}
    renamed_id = None
    try:
        first = seed_demo(driver)
        assert first[0] <= 10 and first[1] <= 25
        assert seed_demo(driver) == (0, 0)
        with driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT id FROM public.users WHERE name=%s ORDER BY id LIMIT 1",
                                (SEED_CLIENTS[0][0],))
                    renamed_id = cur.fetchone()[0]
                    cur.execute("UPDATE public.users SET name=%s WHERE id=%s",
                                (f"Демо TESTTAG | {SEED_CLIENTS[0][0]}", renamed_id))
        assert seed_demo(driver) == (0, 0)
        with driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT name FROM public.users WHERE id=%s", (renamed_id,))
                    assert cur.fetchone()[0] == SEED_CLIENTS[0][0]
                    cur.execute("SELECT COUNT(*) FROM public.users WHERE name = ANY(%s)",
                                ([name for name, _ in SEED_CLIENTS],))
                    assert cur.fetchone()[0] >= 10
                    cur.execute("""SELECT COUNT(*) FROM public.users u
                                   WHERE u.name = ANY(%s) AND NOT EXISTS
                                   (SELECT 1 FROM public.orders o WHERE o.user_id=u.id)""",
                                ([name for name, _ in SEED_CLIENTS],))
                    assert cur.fetchone()[0] >= 2
    finally:
        with driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    if renamed_id is not None:
                        cur.execute("UPDATE public.users SET name=%s WHERE id=%s AND name=%s",
                                    (SEED_CLIENTS[0][0], renamed_id,
                                     f"Демо TESTTAG | {SEED_CLIENTS[0][0]}"))
                    cur.execute("SELECT id FROM public.orders")
                    new_orders = [row[0] for row in cur.fetchall() if row[0] not in before_orders]
                    cur.execute("SELECT id FROM public.users")
                    new_users = [row[0] for row in cur.fetchall() if row[0] not in before_users]
                    if new_orders:
                        cur.execute("DELETE FROM public.orders WHERE id = ANY(%s)", (new_orders,))
                    if new_users:
                        cur.execute("DELETE FROM public.users WHERE id = ANY(%s)", (new_users,))


def test_seed_specification() -> None:
    """Проверить состав и денежную точность демонстрационного набора."""
    assert len(SEED_CLIENTS) == 10
    assert len(SEED_ORDERS) == 25
    assert len({row[1] for row in SEED_ORDERS}) == 25
    assert len({row[2] for row in SEED_ORDERS}) == 25
    assert {row[0] for row in SEED_ORDERS} == set(range(8))
    assert all(row[1].as_tuple().exponent == -2 for row in SEED_ORDERS)
