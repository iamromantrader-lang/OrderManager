"""Агрегированные отчёты по заказам."""

import logging
from typing import Any

from database.postgres_driver import PostgresDriver

LOG = logging.getLogger("order_manager.analytics")


class AnalyticsService:
    """Формирует отчёты на стороне PostgreSQL."""

    def __init__(self, driver: PostgresDriver) -> None:
        """Принять драйвер базы данных."""
        self.driver = driver

    def totals(self) -> list[tuple[Any, ...]]:
        """Вернуть сумму заказов каждого пользователя, включая нулевые суммы."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("""SELECT u.id, u.name, COALESCE(SUM(o.amount), 0)::numeric(14,2)
                                   FROM public.users AS u
                                   LEFT JOIN public.orders AS o ON o.user_id = u.id
                                   GROUP BY u.id, u.name ORDER BY u.id""")
                    result = cur.fetchall()
        LOG.info("Итоги по пользователям получены: %d", len(result))
        return result

    def overall(self) -> tuple[Any, ...]:
        """Вернуть число пользователей, заказов и общую сумму."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("""SELECT (SELECT COUNT(*) FROM public.users),
                                          COUNT(*), COALESCE(SUM(amount), 0)
                                   FROM public.orders""")
                    return cur.fetchone()
