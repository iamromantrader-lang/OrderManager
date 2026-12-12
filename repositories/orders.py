"""Операции с заказами."""

import logging
from decimal import Decimal
from typing import Any

from database.postgres_driver import PostgresDriver

LOG = logging.getLogger("order_manager.orders")


class OrdersRepository:
    """Выполняет CRUD заказов параметризованными запросами."""

    def __init__(self, driver: PostgresDriver) -> None:
        """Принять драйвер базы данных."""
        self.driver = driver

    def list(self, user_id: int | None = None) -> list[tuple[Any, ...]]:
        """Вернуть все заказы или заказы одного пользователя."""
        sql = "SELECT id, user_id, amount, created_at FROM public.orders"
        params: tuple[int, ...] = ()
        if user_id is not None:
            sql += " WHERE user_id = %s"
            params = (user_id,)
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute(sql + " ORDER BY id", params)
                    result = cur.fetchall()
        LOG.info("Список заказов получен: %d", len(result))
        return result

    def get(self, order_id: int) -> tuple[Any, ...] | None:
        """Найти заказ по идентификатору."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT id, user_id, amount, created_at FROM public.orders WHERE id=%s",
                                (order_id,))
                    return cur.fetchone()

    def create(self, user_id: int, amount: Decimal) -> int:
        """Добавить заказ и вернуть идентификатор."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("INSERT INTO public.orders (user_id, amount) VALUES (%s, %s) RETURNING id",
                                (user_id, amount))
                    order_id = cur.fetchone()[0]
        LOG.info("Заказ создан: id=%d", order_id)
        return order_id

    def update(self, order_id: int, user_id: int, amount: Decimal) -> bool:
        """Обновить заказ, если он существует."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("UPDATE public.orders SET user_id=%s, amount=%s WHERE id=%s",
                                (user_id, amount, order_id))
                    changed = cur.rowcount > 0
        LOG.info("Обновление заказа: id=%d, найден=%s", order_id, changed)
        return changed

    def delete(self, order_id: int) -> bool:
        """Удалить заказ по идентификатору."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM public.orders WHERE id=%s", (order_id,))
                    changed = cur.rowcount > 0
        LOG.info("Удаление заказа: id=%d, найден=%s", order_id, changed)
        return changed
