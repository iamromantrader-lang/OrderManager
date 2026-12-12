"""Формы редактирования клиентов и заказов."""

import logging
from decimal import Decimal

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Select

from ui.validators import valid_age, valid_amount, valid_name

LOG = logging.getLogger("order_manager.tui.forms")


class ClientForm(ModalScreen[tuple[str, int] | None]):
    """Редактирует имя и возраст клиента."""

    BINDINGS = [Binding("escape", "cancel", "Отмена", show=False)]

    def action_cancel(self) -> None:
        """Отменить редактирование."""
        self.dismiss(None)

    def __init__(self, initial: tuple | None = None) -> None:
        """Сохранить исходные значения для режима редактирования."""
        super().__init__()
        self.initial = initial

    def compose(self) -> ComposeResult:
        """Создать поля формы клиента."""
        with Vertical(classes="dialog-box"):
            yield Label("КЛИЕНТ")
            yield Input(value=self.initial[1] if self.initial else "", placeholder="Имя", id="name")
            yield Input(value=str(self.initial[2]) if self.initial else "", placeholder="Возраст", id="age")
            yield Label("", id="form-error")
            yield Button("Сохранить", id="save", variant="success")
            yield Button("Отмена", id="cancel")
        LOG.debug("Форма клиента открыта")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Проверить поля и вернуть результат."""
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        try:
            name = valid_name(self.query_one("#name", Input).value)
            age = valid_age(self.query_one("#age", Input).value)
        except ValueError as exc:
            self.query_one("#form-error", Label).update(str(exc))
            LOG.info("Форма клиента: ошибка проверки")
            return
        self.dismiss((name, age))
        LOG.info("Форма клиента сохранена")


class OrderForm(ModalScreen[tuple[int, Decimal] | None]):
    """Редактирует клиента и сумму заказа."""

    BINDINGS = [Binding("escape", "cancel", "Отмена", show=False)]

    def action_cancel(self) -> None:
        """Отменить редактирование."""
        self.dismiss(None)

    def __init__(self, clients: list[tuple], initial: tuple | None = None) -> None:
        """Сохранить доступных клиентов и исходный заказ."""
        super().__init__()
        self.clients = clients
        self.initial = initial

    def compose(self) -> ComposeResult:
        """Создать выбор клиента и поле суммы."""
        options = [(f"{name} (#{user_id})", user_id) for user_id, name, _ in self.clients]
        with Vertical(classes="dialog-box"):
            yield Label("ЗАКАЗ")
            yield Label("Клиент")
            if self.initial:
                yield Select(options, value=self.initial[1], id="client")
            else:
                yield Select(options, id="client")
            yield Input(value=str(self.initial[2]) if self.initial else "",
                        placeholder="Сумма, например 1250.50", id="amount")
            yield Label("", id="form-error")
            yield Button("Сохранить", id="save", variant="success")
            yield Button("Отмена", id="cancel")
        LOG.debug("Форма заказа открыта")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Проверить выбор клиента и сумму заказа."""
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        selected = self.query_one("#client", Select).selection
        if selected is None:
            self.query_one("#form-error", Label).update("Выберите клиента")
            return
        try:
            amount = valid_amount(self.query_one("#amount", Input).value)
        except ValueError as exc:
            self.query_one("#form-error", Label).update(str(exc))
            LOG.info("Форма заказа: ошибка проверки")
            return
        self.dismiss((int(selected), amount))
        LOG.info("Форма заказа сохранена")
