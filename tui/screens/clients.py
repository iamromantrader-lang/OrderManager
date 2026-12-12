"""Экран управления клиентами."""

import logging

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.widgets import Button, DataTable, Input, Label

from repositories.users import UsersRepository
from tui.components import ActionBar, SectionHeader, fill_table
from tui.dialogs import ConfirmDialog
from tui.forms import ClientForm
from tui.screens.base import SectionScreen

LOG = logging.getLogger("order_manager.tui.clients")


class ClientsScreen(SectionScreen):
    """Показывает клиентов и выполняет CRUD через формы."""

    def __init__(self) -> None:
        """Подготовить локальный список строк."""
        super().__init__()
        self.rows: list[tuple] = []

    def compose(self) -> ComposeResult:
        """Собрать таблицу и действия."""
        with Container(classes="section-content"):
            yield SectionHeader("КЛИЕНТЫ")
            with Horizontal(classes="search-row"):
                yield Input(placeholder="Поиск по имени или ID", id="search")
                yield Button("Заказы клиента", id="view-orders")
            yield DataTable(id="clients-table")
            yield Label("Клиентов пока нет. Нажмите F2, чтобы добавить первого клиента.",
                        id="clients-empty", classes="empty-state table-empty")
            yield ActionBar()
        LOG.debug("Экран клиентов создан")

    async def on_mount(self) -> None:
        """Создать столбцы и загрузить клиентов."""
        table = self.query_one(DataTable)
        table.add_columns("ID", "Имя", "Возраст")
        await self.refresh_data()
        table.focus()

    async def refresh_data(self) -> None:
        """Обновить список клиентов из базы."""
        rows = await self.query_db(UsersRepository(self.app.driver).list)
        if rows is not None:
            self.rows = rows
            self._filter()
            LOG.info("Клиенты обновлены: %d", len(rows))

    def _filter(self) -> None:
        """Отфильтровать строки по имени или точному ID."""
        term = self.query_one("#search", Input).value.strip().casefold()
        rows = [row for row in self.rows if term in row[1].casefold() or term == str(row[0])]
        fill_table(self.query_one(DataTable), rows)
        empty = self.query_one("#clients-empty", Label)
        empty.update("Клиентов пока нет. Нажмите F2, чтобы добавить первого клиента."
                     if not self.rows else "Совпадений не найдено. Измените запрос поиска.")
        empty.display = not rows
        LOG.debug("Фильтр клиентов применён: %d", len(rows))

    def on_input_changed(self, event: Input.Changed) -> None:
        """Обновить таблицу при вводе поиска."""
        if event.input.id == "search":
            self._filter()

    def focus_search(self) -> None:
        """Перевести фокус в поле поиска."""
        self.query_one("#search", Input).focus()

    def _selected(self) -> tuple | None:
        """Вернуть выбранного клиента из текущей таблицы."""
        table = self.query_one(DataTable)
        if table.row_count == 0:
            self.notify("Клиент не выбран", severity="warning")
            return None
        user_id = int(table.get_row_at(table.cursor_row)[0])
        return next((row for row in self.rows if row[0] == user_id), None)

    def add_record(self) -> None:
        """Открыть форму нового клиента."""
        self.app.push_screen(ClientForm(), self._created)

    def _created(self, result: tuple | None) -> None:
        """Сохранить нового клиента после закрытия формы."""
        if result is not None:
            self.run_worker(self._save_new(result))

    async def _save_new(self, result: tuple) -> None:
        """Выполнить добавление и обновить таблицу."""
        if await self.query_db(UsersRepository(self.app.driver).create, *result) is not None:
            await self.refresh_data()
            self.notify("Клиент добавлен")

    def edit_record(self) -> None:
        """Открыть форму выбранного клиента."""
        row = self._selected()
        if row:
            self.app.push_screen(ClientForm(row), lambda result: self._edited(row[0], result))

    def _edited(self, user_id: int, result: tuple | None) -> None:
        """Сохранить изменения после формы."""
        if result is not None:
            self.run_worker(self._save_edit(user_id, result))

    async def _save_edit(self, user_id: int, result: tuple) -> None:
        """Выполнить обновление клиента."""
        changed = await self.query_db(UsersRepository(self.app.driver).update, user_id, *result)
        if changed is not None:
            await self.refresh_data()
            self.notify("Клиент обновлён" if changed else "Клиент не найден")

    def delete_record(self) -> None:
        """Запросить подтверждение удаления клиента."""
        row = self._selected()
        if row:
            self.app.push_screen(ConfirmDialog("Удалить клиента и все его заказы?"),
                                 lambda confirmed: self._delete_confirmed(row[0], confirmed))

    def _delete_confirmed(self, user_id: int, confirmed: bool) -> None:
        """Запустить удаление после подтверждения."""
        if confirmed:
            self.run_worker(self._delete(user_id))

    async def _delete(self, user_id: int) -> None:
        """Удалить клиента и обновить список."""
        changed = await self.query_db(UsersRepository(self.app.driver).delete, user_id)
        if changed is not None:
            await self.refresh_data()
            self.notify("Клиент удалён" if changed else "Клиент не найден")

    def view_orders(self) -> None:
        """Открыть заказы выбранного клиента."""
        from tui.screens.orders import OrdersScreen
        row = self._selected()
        if row:
            self.app.push_screen(OrdersScreen(user_id=row[0]))

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Открыть заказы клиента клавишей Enter."""
        self.view_orders()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Выполнить действие кнопки."""
        actions = {"add": self.add_record, "edit": self.edit_record,
                   "delete": self.delete_record, "view-orders": self.view_orders,
                   "refresh": lambda: self.run_worker(self.refresh_data())}
        if event.button.id in actions:
            actions[event.button.id]()
