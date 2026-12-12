"""Общие виджеты и функции отображения TUI."""

import logging
from typing import Any

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.events import Resize
from textual.widgets import Button, DataTable, Digits, Label, Static

LOG = logging.getLogger("order_manager.tui.components")


class AppHeader(Static):
    """Верхняя строка с названием приложения и статусом PostgreSQL."""

    def compose(self) -> ComposeResult:
        """Собрать шапку приложения."""
        with Horizontal():
            yield Label("OrderManager", id="app-title")
            yield Label("v1.1", id="app-version")
            yield Label("PostgreSQL: проверка...", id="db-status")
        LOG.debug("Шапка создана")


class MetricCard(Vertical):
    """Карточка показателя с крупными цифрами и компактным запасным видом."""

    def __init__(self, title: str, *, id: str, classes: str = "") -> None:
        """Сохранить подпись и стили карточки."""
        super().__init__(id=id, classes=f"metric {classes}")
        self.title = title
        self.value = "0"

    def compose(self) -> ComposeResult:
        """Разместить подпись, крупное и компактное значение."""
        yield Label(self.title, classes="metric-label")
        yield Digits("0", classes="metric-digits")
        yield Static("0", classes="metric-compact-value")
        LOG.debug("Карточка показателя создана")

    def set_value(self, value: str) -> None:
        """Обновить число в обоих вариантах отображения."""
        self.value = value
        self.query_one(Digits).update(value)
        self.query_one(".metric-compact-value", Static).update(value)
        self._sync_variant()
        LOG.debug("Числовой показатель обновлён")

    def on_resize(self, event: Resize) -> None:
        """Показать компактное число, если крупное не помещается."""
        self._sync_variant()

    def _sync_variant(self) -> None:
        """Выбрать вариант значения по ширине карточки."""
        self.set_class(len(self.value) * 3 > self.content_region.width, "metric-tight")


class SectionHeader(Static):
    """Заголовок экрана с доступными действиями."""

    def __init__(self, title: str, *, id: str | None = None) -> None:
        """Сохранить название экрана."""
        super().__init__(id=id)
        self.title = title

    def compose(self) -> ComposeResult:
        """Показать заголовок и подсказку."""
        yield Label(self.title, classes="section-title")
        yield Label("F1 справка   F2 добавить   F3 поиск   F5 обновить   Del удалить   Esc назад",
                    classes="section-hint")
        LOG.debug("Заголовок раздела создан")


def fill_table(table: DataTable, rows: list[tuple[Any, ...]]) -> None:
    """Обновить строки таблицы, сохранив её столбцы."""
    table.clear()
    for row in rows:
        table.add_row(*(str(value) for value in row), key=str(row[0]))
    LOG.debug("Таблица обновлена: %d строк", len(rows))


class ActionBar(Vertical):
    """Кнопки основных действий раздела."""

    def compose(self) -> ComposeResult:
        """Собрать панель действий."""
        with Horizontal():
            yield Button("Добавить", id="add", variant="primary")
            yield Button("Изменить", id="edit")
            yield Button("Удалить", id="delete", variant="warning")
            yield Button("Обновить", id="refresh")
        LOG.debug("Панель действий создана")
