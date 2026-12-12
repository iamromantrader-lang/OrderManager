"""Безопасная демонстрация каскадного удаления на временных записях."""

import logging
from decimal import Decimal

from database.postgres_driver import PostgresDriver

LOG = logging.getLogger("order_manager.demo")


def demonstrate_cascade(driver: PostgresDriver) -> tuple[int, int, int]:
    """Создать тестовые записи, удалить пользователя и подсчитать заказы."""
    with driver.connect() as conn:
        with conn:
            with conn.cursor() as cur:
                cur.execute("INSERT INTO public.users (name, age) VALUES (%s, %s) RETURNING id",
                            ("Демонстрация каскада", 30))
                user_id = cur.fetchone()[0]
                cur.execute("INSERT INTO public.orders (user_id, amount) VALUES (%s, %s), (%s, %s)",
                            (user_id, Decimal("10.00"), user_id, Decimal("20.00")))
                cur.execute("SELECT COUNT(*) FROM public.orders WHERE user_id=%s", (user_id,))
                before = cur.fetchone()[0]
                cur.execute("DELETE FROM public.users WHERE id=%s", (user_id,))
                cur.execute("SELECT COUNT(*) FROM public.orders WHERE user_id=%s", (user_id,))
                after = cur.fetchone()[0]
    LOG.info("Каскад проверен: до=%d, после=%d", before, after)
    return user_id, before, after
