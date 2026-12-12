"""Операции с пользователями."""

import logging
from typing import Any

from database.postgres_driver import PostgresDriver

LOG = logging.getLogger("order_manager.users")


class UsersRepository:
    """Выполняет CRUD пользователей параметризованными запросами."""

    def __init__(self, driver: PostgresDriver) -> None:
        """Принять драйвер базы данных."""
        self.driver = driver

    def list(self) -> list[tuple[Any, ...]]:
        """Вернуть всех пользователей по идентификатору."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT id, name, age FROM public.users ORDER BY id")
                    result = cur.fetchall()
        LOG.info("Список пользователей получен: %d", len(result))
        return result

    def get(self, user_id: int) -> tuple[Any, ...] | None:
        """Найти пользователя по идентификатору."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT id, name, age FROM public.users WHERE id = %s", (user_id,))
                    return cur.fetchone()

    def create(self, name: str, age: int) -> int:
        """Добавить пользователя и вернуть идентификатор."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("INSERT INTO public.users (name, age) VALUES (%s, %s) RETURNING id",
                                (name, age))
                    user_id = cur.fetchone()[0]
        LOG.info("Пользователь создан: id=%d", user_id)
        return user_id

    def update(self, user_id: int, name: str, age: int) -> bool:
        """Обновить пользователя, если он существует."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("UPDATE public.users SET name=%s, age=%s WHERE id=%s",
                                (name, age, user_id))
                    changed = cur.rowcount > 0
        LOG.info("Обновление пользователя: id=%d, найден=%s", user_id, changed)
        return changed

    def delete(self, user_id: int) -> bool:
        """Удалить пользователя; его заказы удалит внешний ключ."""
        with self.driver.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM public.users WHERE id=%s", (user_id,))
                    changed = cur.rowcount > 0
        LOG.info("Удаление пользователя: id=%d, найден=%s", user_id, changed)
        return changed
