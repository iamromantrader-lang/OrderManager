"""Главный экран с показателями и последними заказами."""

import asyncio
import logging
from datetime import datetime
from decimal import Decimal

from textual.app import ComposeResult
from textual.css.query import NoMatches
from textual.events import Resize
from textual.containers import Container, Grid, Horizontal
from textual.widgets import Button, DataTable, Label, Static

from services.analytics import AnalyticsService
from tui.components import AppHeader, MetricCard
from tui.data import DashboardData
from tui.screens.base import SectionScreen

LOG = logging.getLogger("order_manager.tui.home")


class HomeScreen(SectionScreen):
    """Показывает живую сводку и навигационные карточки."""

    def __init__(self) -> None:
        """Подготовить строки последних заказов."""
        super().__init__()
        self.recent_rows: list[tuple] = []
        self._recent_width = 0

    def compose(self) -> ComposeResult:
        """Собрать адаптивную главную панель."""
        yield AppHeader()
        with Container(id="home-content"):
            with Horizontal(id="metric-row"):
                yield MetricCard("КЛИЕНТЫ", id="metric-clients", classes="accent-blue")
                yield MetricCard("ЗАКАЗЫ", id="metric-orders", classes="accent-violet")
                yield MetricCard("ОБОРОТ, ₽", id="metric-total", classes="accent-green")
            with Grid(id="nav-grid"):
                yield Button("КЛИЕНТЫ\nУправление и поиск", id="clients", classes="nav-card accent-blue")
                yield Button("ЗАКАЗЫ\nСоздание и фильтры", id="orders", classes="nav-card accent-violet")
                yield Button("АНАЛИТИКА\nПоказатели и рейтинг", id="analytics", classes="nav-card accent-green")
                yield Button("СИСТЕМА\nПодключение и диагностика", id="system", classes="nav-card accent-amber")
            yield Label("ПОСЛЕДНИЕ ЗАКАЗЫ", classes="section-title")
            yield DataTable(id="recent")
            yield Label("Заказов пока нет. Создайте первый заказ в разделе «Заказы».",
                        id="recent-empty", classes="empty-state")
        yield Static("PostgreSQL: проверка...    F1 справка  F5 обновить  Q выход", id="status-line")
        LOG.debug("Главный экран создан")

    async def on_mount(self) -> None:
        """Создать таблицу и загрузить реальные данные."""
        self._render_recent(force=True)
        self.query_one("#clients", Button).focus()
        await self.refresh_data()

    def on_resize(self, event: Resize) -> None:
        """Перераспределить ширину столбцов при изменении терминала."""
        try:
            self._render_recent()
        except NoMatches:
            return

    def _render_recent(self, *, force: bool = False) -> None:
        """Построить таблицу последних заказов по доступной ширине."""
        table = self.query_one("#recent", DataTable)
        width = table.size.width or max(40, self.size.width - 4)
        if not force and width == self._recent_width:
            return
        self._recent_width = width
        usable = max(40, width - 8)
        id_width = max(4, usable // 12)
        amount_width = max(12, usable // 6)
        date_width = 16
        client_width = max(12, usable - id_width - amount_width - date_width)
        table.clear(columns=True)
        for title, column_width in zip(("ID", "Клиент", "Сумма, ₽", "Создан"),
                                       (id_width, client_width, amount_width, date_width)):
            table.add_column(title, width=column_width)
        for order_id, name, amount, created_at in self.recent_rows:
            date = created_at.strftime("%d.%m.%Y %H:%M") if isinstance(created_at, datetime) else str(created_at)
            table.add_row(str(order_id), str(name), f"{amount:.2f}", date, key=str(order_id))
        self.query_one("#recent-empty", Label).display = not self.recent_rows
        LOG.debug("Последние заказы: %d строк, ширина %d", len(self.recent_rows), width)

    async def refresh_data(self) -> None:
        """Обновить показатели, список заказов и статус подключения."""
        data = DashboardData(self.app.driver)
        try:
            summary, recent = await asyncio.to_thread(
                lambda: (AnalyticsService(self.app.driver).overall(), data.recent_orders()))
        except Exception as exc:
            LOG.error("Главный экран: соединение недоступно: %s", type(exc).__name__)
            self.query_one("#db-status", Label).update("PostgreSQL: нет связи")
            self.query_one("#status-line", Static).update("PostgreSQL: нет связи    F5 повторить")
            self.notify("Не удалось получить данные PostgreSQL", severity="error")
            return
        clients, orders, total = summary
        self.query_one("#metric-clients", MetricCard).set_value(str(clients))
        self.query_one("#metric-orders", MetricCard).set_value(str(orders))
        self.query_one("#metric-total", MetricCard).set_value(f"{Decimal(total):,.2f}".replace(",", " "))
        self.recent_rows = recent
        self._render_recent(force=True)
        self.query_one("#db-status", Label).update("PostgreSQL: подключено")
        self.query_one("#status-line", Static).update("PostgreSQL: подключено    F1 справка  F5 обновить  Q выход")
        LOG.info("Главная панель обновлена")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Открыть выбранный раздел."""
        from tui.screens.analytics import AnalyticsScreen
        from tui.screens.clients import ClientsScreen
        from tui.screens.orders import OrdersScreen
        from tui.screens.system import SystemScreen

        screens = {"clients": ClientsScreen, "orders": OrdersScreen,
                   "analytics": AnalyticsScreen, "system": SystemScreen}
        if event.button.id in screens:
            self.app.push_screen(screens[event.button.id]())
            LOG.info("Открыт раздел: %s", event.button.id)
