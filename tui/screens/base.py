"""Общая логика разделов TUI."""

import asyncio
import logging
from collections.abc import Callable
from typing import Any

import psycopg2
from textual.screen import Screen

LOG = logging.getLogger("order_manager.tui.screen")


class SectionScreen(Screen):
    """Выполняет запросы вне потока интерфейса и показывает ошибки."""

    async def query_db(self, operation: Callable[..., Any], *args: Any) -> Any:
        """Выполнить блокирующую операцию в отдельном потоке."""
        try:
            result = await asyncio.to_thread(operation, *args)
            LOG.debug("Операция экрана завершена")
            return result
        except (psycopg2.Error, ValueError) as exc:
            LOG.error("Ошибка операции экрана: %s", getattr(exc, "pgcode", None) or type(exc).__name__)
            self.notify("Ошибка базы данных или неверные данные", severity="error")
            return None

    async def refresh_data(self) -> None:
        """Обновить содержимое раздела в дочернем классе."""
        LOG.debug("Запрошено обновление раздела")

    def add_record(self) -> None:
        """Открыть добавление в дочернем классе."""
        LOG.debug("Добавление недоступно в разделе")

    def delete_record(self) -> None:
        """Открыть удаление в дочернем классе."""
        LOG.debug("Удаление недоступно в разделе")

    def focus_search(self) -> None:
        """Перевести фокус в поиск в дочернем классе."""
        LOG.debug("Поиск недоступен в разделе")
