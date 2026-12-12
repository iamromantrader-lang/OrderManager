"""Запросы для информационных экранов TUI."""

import logging
from typing import Any

from database.postgres_driver import PostgresDriver

LOG = logging.getLogger("order_manager.tui.data")


class DashboardData:
    """Получает сводку и диагностику из PostgreSQL."""

    def __init__(self, driver: PostgresDriver) -> None:
        """Сохранить драйвер подключения."""
        self.driver = driver

    def recent_orders(self) -> list[tuple[Any, ...]]:
        """Получить пять последних заказов."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("""SELECT o.id, u.name, o.amount, o.created_at
                                   FROM public.orders o JOIN public.users u ON u.id=o.user_id
                                   ORDER BY o.created_at DESC, o.id DESC LIMIT 5""")
                    rows = cur.fetchall()
        LOG.info("Последние заказы получены: %d", len(rows))
        return rows

    def analytics(self) -> tuple[tuple[Any, ...], list[tuple[Any, ...]]]:
        """Получить общие показатели и рейтинг клиентов."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("""SELECT (SELECT COUNT(*) FROM public.users), COUNT(*),
                                          COALESCE(SUM(amount), 0), COALESCE(AVG(amount), 0),
                                          (SELECT COUNT(*) FROM public.users u
                                           WHERE NOT EXISTS (SELECT 1 FROM public.orders o WHERE o.user_id=u.id))
                                   FROM public.orders""")
                    summary = cur.fetchone()
                    cur.execute("""SELECT u.id, u.name, COALESCE(SUM(o.amount), 0) AS total
                                   FROM public.users u LEFT JOIN public.orders o ON o.user_id=u.id
                                   GROUP BY u.id, u.name ORDER BY total DESC, u.id""")
                    ranking = cur.fetchall()
        LOG.info("Аналитические показатели получены")
        return summary, ranking

    def system(self) -> tuple[str, str, str]:
        """Получить безопасные сведения о подключении."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT current_database(), version()")
                    database, version = cur.fetchone()
        LOG.info("Диагностика подключения получена")
        return database, version, f"{self.driver.settings.host}:{self.driver.settings.port}"
