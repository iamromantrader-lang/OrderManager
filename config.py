"""Загрузка настроек подключения из переменных окружения."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Параметры подключения к PostgreSQL."""

    host: str
    port: int
    dbname: str
    user: str
    password: str


def load_settings(*, test: bool = False) -> Settings:
    """Считать настройки; для тестов разрешать только отдельную базу."""
    load_dotenv()
    dbname = os.getenv("TEST_DB_NAME") if test else os.getenv("DB_NAME", "order_manager")
    if not dbname:
        raise ValueError("Укажите TEST_DB_NAME для интеграционных тестов")
    if test and dbname == os.getenv("DB_NAME", "order_manager"):
        raise ValueError("Тестовая и основная базы должны различаться")
    user = os.getenv("DB_USER", "")
    password = os.getenv("DB_PASSWORD", "")
    if not user or not password:
        raise ValueError("Заполните DB_USER и DB_PASSWORD в .env")
    return Settings(os.getenv("DB_HOST", "127.0.0.1"),
                    int(os.getenv("DB_PORT", "5433")), dbname, user, password)
