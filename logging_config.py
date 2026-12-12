"""Настройка ротации журналов без записи секретов и личных данных."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def configure_logging() -> None:
    """Настроить файловый журнал приложения."""
    path = Path(__file__).parent / "logs"
    path.mkdir(exist_ok=True)
    handler = RotatingFileHandler(path / "order_manager.log", maxBytes=1_000_000,
                                  backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root = logging.getLogger("order_manager")
    root.setLevel(logging.INFO)
    if not root.handlers:
        root.addHandler(handler)
