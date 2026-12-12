"""Экран аналитики продаж."""

import logging
from decimal import Decimal

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.widgets import DataTable, Label, Static

from tui.components import SectionHeader, fill_table
from tui.data import DashboardData
from tui.screens.base import SectionScreen

LOG = logging.getLogger("order_manager.tui.analytics")


class AnalyticsScreen(SectionScreen):
    """Показывает показатели, рейтинг и текстовые диаграммы."""

    def compose(self) -> ComposeResult:
        """Собрать панель аналитики."""
        with Container(classes="section-content"):
            yield SectionHeader("АНАЛИТИКА")
            with Horizontal(classes="analytics-metrics"):
                yield Static("ОБОРОТ\n...", id="total", classes="metric accent-green")
                yield Static("СРЕДНИЙ ЧЕК\n...", id="average", classes="metric accent-violet")
                yield Static("КЛИЕНТЫ\n...", id="clients", classes="metric accent-blue")
                yield Static("ЗАКАЗЫ\n...", id="orders", classes="metric accent-amber")
            yield Label("Без заказов: ...", id="empty-clients")
            yield Label("РЕЙТИНГ КЛИЕНТОВ", classes="section-title")
            yield DataTable(id="ranking")
            yield Label("Пока нет клиентов. Рейтинг появится после добавления заказов.",
                        id="ranking-empty", classes="empty-state table-empty")
            yield Label("ОБОРОТ ПО КЛИЕНТАМ", classes="section-title")
            yield Static("", id="bars")
        LOG.debug("Экран аналитики создан")

    async def on_mount(self) -> None:
        """Создать таблицу и загрузить показатели."""
        self.query_one(DataTable).add_columns("ID", "Клиент", "Оборот")
        await self.refresh_data()

    async def refresh_data(self) -> None:
        """Получить аналитику из базы без блокировки интерфейса."""
        result = await self.query_db(DashboardData(self.app.driver).analytics)
        if result is None:
            return
        summary, ranking = result
        clients, orders, total, average, empty = summary
        for widget_id, label, value in (("total", "ОБОРОТ", total),
                                         ("average", "СРЕДНИЙ ЧЕК", f"{average:.2f}"),
                                         ("clients", "КЛИЕНТЫ", clients),
                                         ("orders", "ЗАКАЗЫ", orders)):
            self.query_one(f"#{widget_id}", Static).update(f"{label}\n{value}")
        self.query_one("#empty-clients", Label).update(f"Клиентов без заказов: {empty}")
        fill_table(self.query_one(DataTable), ranking)
        self.query_one("#ranking-empty", Label).display = not ranking
        maximum = max((row[2] for row in ranking), default=Decimal("0"))
        bars = [f"{name[:18]:18} {'█' * (round(row_total / maximum * 25) if maximum else 0)} {row_total}"
                for _, name, row_total in ranking[:10]]
        self.query_one("#bars", Static).update("\n".join(bars) if bars else "Нет клиентов")
        LOG.info("Аналитика обновлена")
