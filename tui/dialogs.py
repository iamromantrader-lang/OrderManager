"""Модальные окна подтверждения и справки."""

import logging

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label

LOG = logging.getLogger("order_manager.tui.dialogs")


class ConfirmDialog(ModalScreen[bool]):
    """Запрашивает подтверждение опасного действия."""

    BINDINGS = [Binding("escape", "cancel", "Отмена", show=False)]

    def action_cancel(self) -> None:
        """Закрыть окно без подтверждения."""
        self.dismiss(False)

    def __init__(self, message: str) -> None:
        """Сохранить текст вопроса."""
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        """Показать вопрос и две кнопки."""
        with Vertical(classes="dialog-box"):
            yield Label(self.message)
            yield Button("Отмена", id="cancel")
            yield Button("Подтвердить", id="confirm", variant="error")
        LOG.debug("Диалог подтверждения открыт")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Вернуть ответ вызывающему экрану."""
        self.dismiss(event.button.id == "confirm")
        LOG.info("Диалог подтверждения закрыт")


class HelpDialog(ModalScreen[None]):
    """Краткая справка по управлению TUI."""

    BINDINGS = [Binding("escape", "close", "Закрыть", show=False)]

    def action_close(self) -> None:
        """Закрыть окно клавишей Esc."""
        self.dismiss(None)

    def compose(self) -> ComposeResult:
        """Показать сочетания клавиш."""
        with Vertical(classes="dialog-box"):
            yield Label("СПРАВКА")
            yield Label("Стрелки: выбор в таблицах и карточках\n"
                        "Enter: открыть или выбрать\n"
                        "Tab / Shift+Tab: переход между элементами\n"
                        "Esc: назад или закрыть окно\n"
                        "F2: добавить  F3: поиск  F5: обновить\n"
                        "Delete: удалить выбранное  Q: выход с главного экрана")
            yield Button("Закрыть", id="close", variant="primary")
        LOG.debug("Справка открыта")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Закрыть справку."""
        self.dismiss(None)
        LOG.debug("Справка закрыта")
