"""Точка входа консольного приложения OrderManager."""

import argparse
import logging

import psycopg2
from rich.console import Console

from config import load_settings
from database.postgres_driver import PostgresDriver
from logging_config import configure_logging
from ui.menu import Menu


def main() -> int:
    """Настроить приложение, проверить схему и запустить меню."""
    parser = argparse.ArgumentParser(description="Управление пользователями и заказами")
    parser.add_argument("--init-db", action="store_true", help="Создать таблицы перед запуском")
    parser.add_argument("--classic", action="store_true", help="Запустить прежнее консольное меню")
    args = parser.parse_args()
    configure_logging()
    try:
        driver = PostgresDriver(load_settings())
        if args.init_db:
            driver.initialize()
        if args.classic:
            Menu(driver).run()
        else:
            from tui.app import OrderManagerApp
            OrderManagerApp(driver).run()
        return 0
    except (ValueError, psycopg2.Error) as exc:
        logging.getLogger("order_manager").error("Не удалось запустить приложение: %s", type(exc).__name__)
        Console().print(f"[red]Не удалось запустить приложение: {type(exc).__name__}[/red]")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
