"""Соединения и транзакции PostgreSQL."""

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import psycopg2
from psycopg2.extensions import connection

from config import Settings

LOG = logging.getLogger("order_manager.database")


class PostgresDriver:
    """Создаёт и гарантированно закрывает соединения с базой."""

    def __init__(self, settings: Settings) -> None:
        """Сохранить параметры подключения."""
        self.settings = settings

    @contextmanager
    def connect(self) -> Iterator[connection]:
        """Открыть соединение и закрыть его после использования."""
        conn = None
        try:
            conn = psycopg2.connect(host=self.settings.host, port=self.settings.port,
                                    dbname=self.settings.dbname, user=self.settings.user,
                                    password=self.settings.password, connect_timeout=5)
            LOG.info("Подключение к базе выполнено")
            yield conn
        except psycopg2.Error as exc:
            LOG.error("Ошибка PostgreSQL: %s", exc.pgcode or type(exc).__name__)
            raise
        finally:
            if conn is not None:
                conn.close()
                LOG.info("Соединение закрыто")

    def check(self) -> bool:
        """Проверить доступность PostgreSQL."""
        with self.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                    return cur.fetchone()[0] == 1

    def initialize(self) -> None:
        """Создать таблицы и индекс из файла схемы."""
        sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
        with self.connect() as conn:
            with conn:
                with conn.cursor() as cur:
                    cur.execute(sql)
        LOG.info("Схема базы проверена")
