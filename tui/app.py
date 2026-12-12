"""Запуск Textual Dashboard и глобальные горячие клавиши."""

import logging

from textual.app import App
from textual.binding import Binding
from textual.events import Key
from textual.widgets import Input

from database.postgres_driver import PostgresDriver
from tui.dialogs import HelpDialog
from tui.screens.home import HomeScreen

LOG = logging.getLogger("order_manager.tui.app")


class OrderManagerApp(App):
    """Управляет экраном Dashboard и сочетаниями клавиш."""

    CSS_PATH = "styles.tcss"
    TITLE = "OrderManager"
    HORIZONTAL_BREAKPOINTS = [(0, "-compact"), (90, "-wide")]
    VERTICAL_BREAKPOINTS = [(0, "-short"), (25, "-tall")]
    BINDINGS = [
        Binding("f1", "help", "Справка"),
        Binding("f2", "add", "Добавить"),
        Binding("f3", "search", "Поиск"),
        Binding("f5", "refresh", "Обновить"),
        Binding("delete", "delete_record", "Удалить"),
        Binding("escape", "back", "Назад"),
    ]

    def __init__(self, driver: PostgresDriver) -> None:
        """Сохранить драйвер, общий для всех экранов."""
        super().__init__()
        self.driver = driver

    def on_mount(self) -> None:
        """Открыть главную панель."""
        self.push_screen(HomeScreen())
        LOG.info("TUI запущен")

    def _is_typing(self) -> bool:
        """Определить фокус на текстовом поле."""
        return isinstance(self.focused, Input)

    def action_help(self) -> None:
        """Показать справку."""
        self.push_screen(HelpDialog())

    def action_add(self) -> None:
        """Открыть добавление в текущем разделе."""
        if not self._is_typing() and hasattr(self.screen, "add_record"):
            self.screen.add_record()

    def action_search(self) -> None:
        """Перевести фокус в поиск."""
        if hasattr(self.screen, "focus_search"):
            self.screen.focus_search()

    def action_refresh(self) -> None:
        """Обновить текущий экран."""
        if hasattr(self.screen, "refresh_data"):
            self.screen.run_worker(self.screen.refresh_data())

    def action_delete_record(self) -> None:
        """Запросить удаление выбранной записи."""
        if not self._is_typing() and hasattr(self.screen, "delete_record"):
            self.screen.delete_record()

    def action_back(self) -> None:
        """Вернуться на предыдущий экран."""
        if not isinstance(self.screen, HomeScreen) and len(self.screen_stack) > 1:
            self.pop_screen()
            LOG.info("Возврат к предыдущему экрану")

    def on_key(self, event: Key) -> None:
        """Разрешить выход клавишей Q только с главной панели."""
        if event.key == "q" and isinstance(self.screen, HomeScreen) and not self._is_typing():
            self.exit()
            LOG.info("TUI закрыт с главного экрана")
