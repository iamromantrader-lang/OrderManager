"""Системный экран с диагностикой и демонстрацией каскада."""

import logging

from textual.app import ComposeResult
from textual.containers import Container
from textual.widgets import Button, Static

from services.demo import demonstrate_cascade
from tui.components import SectionHeader
from tui.data import DashboardData
from tui.dialogs import ConfirmDialog
from tui.screens.base import SectionScreen

LOG = logging.getLogger("order_manager.tui.system")


class SystemScreen(SectionScreen):
    """Показывает безопасные сведения о подключении."""

    def compose(self) -> ComposeResult:
        """Собрать системную панель."""
        with Container(classes="section-content"):
            yield SectionHeader("СИСТЕМА")
            yield Static("Проверка соединения...", id="diagnostics")
            yield Button("Проверить подключение", id="check", variant="primary")
            yield Button("Демонстрация ON DELETE CASCADE", id="cascade", variant="warning")
            yield Button("Выйти из приложения", id="quit")
        LOG.debug("Системный экран создан")

    async def on_mount(self) -> None:
        """Загрузить диагностику подключения."""
        await self.refresh_data()

    async def refresh_data(self) -> None:
        """Получить версию PostgreSQL и имя текущей базы."""
        result = await self.query_db(DashboardData(self.app.driver).system)
        if result is None:
            self.query_one("#diagnostics", Static).update("Соединение: недоступно")
            return
        database, version, endpoint = result
        self.query_one("#diagnostics", Static).update(
            f"Соединение: активно\nСервер: {endpoint}\nБаза: {database}\nВерсия: {version}")
        LOG.info("Системная диагностика обновлена")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Запустить выбранное системное действие."""
        if event.button.id == "check":
            self.run_worker(self.refresh_data())
        elif event.button.id == "cascade":
            self.app.push_screen(ConfirmDialog("Создать и удалить временные тестовые записи?"),
                                 self._cascade_confirmed)
        elif event.button.id == "quit":
            self.app.exit()

    def _cascade_confirmed(self, confirmed: bool) -> None:
        """Запустить демонстрацию после подтверждения."""
        if confirmed:
            self.run_worker(self._cascade())

    async def _cascade(self) -> None:
        """Выполнить демонстрацию на специально созданных записях."""
        result = await self.query_db(demonstrate_cascade, self.app.driver)
        if result is not None:
            _, before, after = result
            self.notify(f"Заказов до удаления: {before}, после: {after}")
            LOG.info("Демонстрация каскада завершена")
