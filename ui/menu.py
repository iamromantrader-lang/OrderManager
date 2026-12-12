"""Интерактивное меню управления пользователями и заказами."""

import logging

import psycopg2
from rich.console import Console
from rich.table import Table

from database.postgres_driver import PostgresDriver
from repositories.orders import OrdersRepository
from repositories.users import UsersRepository
from services.analytics import AnalyticsService
from services.demo import demonstrate_cascade
from ui.validators import positive_id, valid_age, valid_amount, valid_name

LOG = logging.getLogger("order_manager.menu")
OPTIONS = {
    "01": "Список пользователей", "02": "Добавить пользователя",
    "03": "Редактировать пользователя", "04": "Удалить пользователя",
    "05": "Список заказов", "06": "Добавить заказ",
    "07": "Редактировать заказ", "08": "Удалить заказ",
    "09": "Заказы пользователя", "10": "Суммы заказов по пользователям",
    "11": "Общая статистика", "12": "Демонстрация каскадного удаления",
    "13": "Проверка подключения", "00": "Выход",
}


class Menu:
    """Показывает действия и обрабатывает ошибки ввода и PostgreSQL."""

    def __init__(self, driver: PostgresDriver) -> None:
        """Подготовить зависимости консольного интерфейса."""
        self.driver = driver
        self.users = UsersRepository(driver)
        self.orders = OrdersRepository(driver)
        self.analytics = AnalyticsService(driver)
        self.console = Console()

    def _table(self, headers: tuple[str, ...], rows: list[tuple]) -> None:
        """Вывести строки в таблице Rich."""
        table = Table(*headers)
        for row in rows:
            table.add_row(*(str(value) for value in row))
        self.console.print(table)
        if not rows:
            self.console.print("Записей нет")

    def _confirm(self) -> bool:
        """Получить явное подтверждение удаления."""
        return input("Подтвердите удаление (да): ").strip().lower() == "да"

    def run(self) -> None:
        """Показывать меню до выхода пользователя."""
        while True:
            self.console.print("\n[bold cyan]OrderManager[/bold cyan]")
            for key, title in OPTIONS.items():
                self.console.print(f"{key}. {title}")
            try:
                choice = input("Выберите действие: ").strip().zfill(2)
                if choice == "00":
                    return
                self._dispatch(choice)
            except (EOFError, KeyboardInterrupt):
                self.console.print("\nВыход")
                return
            except ValueError as exc:
                self.console.print(f"[yellow]{exc}[/yellow]")
            except psycopg2.Error as exc:
                LOG.error("Ошибка операции PostgreSQL: %s", exc.pgcode or type(exc).__name__)
                self.console.print("[red]Ошибка базы данных. Проверьте ввод и журнал.[/red]")

    def _dispatch(self, choice: str) -> None:
        """Выполнить выбранное действие."""
        if choice == "01":
            self._table(("ID", "Имя", "Возраст"), self.users.list())
        elif choice == "02":
            user_id = self.users.create(valid_name(input("Имя: ")), valid_age(input("Возраст: ")))
            self.console.print(f"Создан пользователь #{user_id}")
        elif choice == "03":
            user_id = positive_id(input("ID пользователя: "))
            name, age = valid_name(input("Новое имя: ")), valid_age(input("Новый возраст: "))
            self.console.print("Сохранено" if self.users.update(user_id, name, age) else "Пользователь не найден")
        elif choice == "04":
            user_id = positive_id(input("ID пользователя: "))
            if self._confirm():
                self.console.print("Удалено" if self.users.delete(user_id) else "Пользователь не найден")
        elif choice == "05":
            self._table(("ID", "Пользователь", "Сумма", "Создан"), self.orders.list())
        elif choice == "06":
            user_id = positive_id(input("ID пользователя: "))
            amount = valid_amount(input("Сумма: "))
            if not self.users.get(user_id):
                self.console.print("Пользователь не найден")
            else:
                self.console.print(f"Создан заказ #{self.orders.create(user_id, amount)}")
        elif choice == "07":
            order_id = positive_id(input("ID заказа: "))
            user_id = positive_id(input("Новый ID пользователя: "))
            amount = valid_amount(input("Новая сумма: "))
            if not self.users.get(user_id):
                self.console.print("Пользователь не найден")
            else:
                self.console.print("Сохранено" if self.orders.update(order_id, user_id, amount) else "Заказ не найден")
        elif choice == "08":
            order_id = positive_id(input("ID заказа: "))
            if self._confirm():
                self.console.print("Удалено" if self.orders.delete(order_id) else "Заказ не найден")
        elif choice == "09":
            user_id = positive_id(input("ID пользователя: "))
            if not self.users.get(user_id):
                self.console.print("Пользователь не найден")
            else:
                self._table(("ID", "Пользователь", "Сумма", "Создан"), self.orders.list(user_id))
        elif choice == "10":
            self._table(("ID", "Имя", "Общая сумма"), self.analytics.totals())
        elif choice == "11":
            users, orders, amount = self.analytics.overall()
            self.console.print(f"Пользователей: {users}; заказов: {orders}; сумма: {amount}")
        elif choice == "12":
            if self._confirm():
                _, before, after = demonstrate_cascade(self.driver)
                self.console.print(f"Заказов до удаления: {before}; после: {after}")
        elif choice == "13":
            self.console.print("Подключение работает" if self.driver.check() else "Подключение не работает")
        else:
            self.console.print("Неизвестный пункт меню")
