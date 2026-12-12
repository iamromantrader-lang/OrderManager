"""Экран управления заказами."""

import logging

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.widgets import Button, DataTable, Input, Label

from repositories.orders import OrdersRepository
from repositories.users import UsersRepository
from tui.components import ActionBar, SectionHeader, fill_table
from tui.dialogs import ConfirmDialog
from tui.forms import OrderForm
from tui.screens.base import SectionScreen

LOG = logging.getLogger("order_manager.tui.orders")


class OrdersScreen(SectionScreen):
    """Показывает заказы, поиск и операции CRUD."""

    def __init__(self, user_id: int | None = None) -> None:
        """Сохранить необязательный фильтр по клиенту."""
        super().__init__()
        self.user_id = user_id
        self.rows: list[tuple] = []
        self.clients: list[tuple] = []

    def compose(self) -> ComposeResult:
        """Собрать таблицу заказов и действия."""
        with Container(classes="section-content"):
            yield SectionHeader("ЗАКАЗЫ")
            with Horizontal(classes="search-row"):
                yield Input(placeholder="Поиск по ID заказа, ID или имени клиента", id="search")
                yield Label("Все клиенты" if self.user_id is None else f"Клиент #{self.user_id}", id="filter-label")
            yield DataTable(id="orders-table")
            yield Label("Заказов пока нет. Нажмите F2, чтобы создать первый заказ.",
                        id="orders-empty", classes="empty-state table-empty")
            yield ActionBar()
        LOG.debug("Экран заказов создан")

    async def on_mount(self) -> None:
        """Создать столбцы и загрузить заказы."""
        table = self.query_one(DataTable)
        table.add_columns("ID", "Клиент", "Имя", "Сумма", "Создан")
        await self.refresh_data()
        table.focus()

    async def refresh_data(self) -> None:
        """Обновить заказы и список клиентов."""
        clients = await self.query_db(UsersRepository(self.app.driver).list)
        rows = await self.query_db(OrdersRepository(self.app.driver).list, self.user_id)
        if clients is not None and rows is not None:
            self.clients, self.rows = clients, rows
            self._filter()
            LOG.info("Заказы обновлены: %d", len(rows))

    def _filter(self) -> None:
        """Применить поисковый фильтр к загруженным заказам."""
        term = self.query_one("#search", Input).value.strip().casefold()
        names = {row[0]: row[1] for row in self.clients}
        display = [(row[0], row[1], names.get(row[1], ""), row[2], row[3])
                   for row in self.rows if not term or term in str(row[0])
                   or term in str(row[1]) or term in names.get(row[1], "").casefold()]
        fill_table(self.query_one(DataTable), display)
        empty = self.query_one("#orders-empty", Label)
        empty.update("Заказов пока нет. Нажмите F2, чтобы создать первый заказ."
                     if not self.rows else "Совпадений не найдено. Измените запрос поиска.")
        empty.display = not display
        LOG.debug("Фильтр заказов применён: %d", len(display))

    def on_input_changed(self, event: Input.Changed) -> None:
        """Обновить результаты поиска."""
        if event.input.id == "search":
            self._filter()

    def focus_search(self) -> None:
        """Установить фокус на поиск."""
        self.query_one("#search", Input).focus()

    def _selected(self) -> tuple | None:
        """Получить выбранный заказ."""
        table = self.query_one(DataTable)
        if table.row_count == 0:
            self.notify("Заказ не выбран", severity="warning")
            return None
        order_id = int(table.get_row_at(table.cursor_row)[0])
        return next((row for row in self.rows if row[0] == order_id), None)

    def add_record(self) -> None:
        """Открыть создание заказа с выбором клиента."""
        if not self.clients:
            self.notify("Сначала добавьте клиента", severity="warning")
            return
        self.app.push_screen(OrderForm(self.clients), self._created)

    def _created(self, result: tuple | None) -> None:
        """Принять данные новой записи."""
        if result is not None:
            self.run_worker(self._save_new(result))

    async def _save_new(self, result: tuple) -> None:
        """Создать заказ и обновить таблицу."""
        if await self.query_db(OrdersRepository(self.app.driver).create, *result) is not None:
            await self.refresh_data()
            self.notify("Заказ добавлен")

    def edit_record(self) -> None:
        """Открыть редактирование выбранного заказа."""
        row = self._selected()
        if row:
            self.app.push_screen(OrderForm(self.clients, row),
                                 lambda result: self._edited(row[0], result))

    def _edited(self, order_id: int, result: tuple | None) -> None:
        """Принять изменённые данные заказа."""
        if result is not None:
            self.run_worker(self._save_edit(order_id, result))

    async def _save_edit(self, order_id: int, result: tuple) -> None:
        """Сохранить изменённый заказ."""
        changed = await self.query_db(OrdersRepository(self.app.driver).update, order_id, *result)
        if changed is not None:
            await self.refresh_data()
            self.notify("Заказ обновлён" if changed else "Заказ не найден")

    def delete_record(self) -> None:
        """Запросить подтверждение удаления заказа."""
        row = self._selected()
        if row:
            self.app.push_screen(ConfirmDialog("Удалить выбранный заказ?"),
                                 lambda confirmed: self._delete_confirmed(row[0], confirmed))

    def _delete_confirmed(self, order_id: int, confirmed: bool) -> None:
        """Продолжить удаление после подтверждения."""
        if confirmed:
            self.run_worker(self._delete(order_id))

    async def _delete(self, order_id: int) -> None:
        """Удалить заказ и обновить таблицу."""
        changed = await self.query_db(OrdersRepository(self.app.driver).delete, order_id)
        if changed is not None:
            await self.refresh_data()
            self.notify("Заказ удалён" if changed else "Заказ не найден")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Выполнить действие кнопки."""
        actions = {"add": self.add_record, "edit": self.edit_record,
                   "delete": self.delete_record,
                   "refresh": lambda: self.run_worker(self.refresh_data())}
        if event.button.id in actions:
            actions[event.button.id]()
