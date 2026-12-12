"""Проверки пользовательского ввода без доступа к базе."""

from decimal import Decimal

import pytest

from ui.validators import positive_id, valid_age, valid_amount, valid_name


def test_valid_values() -> None:
    """Проверить преобразование допустимых значений."""
    assert positive_id("7") == 7
    assert valid_name(" Анна ") == "Анна"
    assert valid_age("0") == 0
    assert valid_amount("10,25") == Decimal("10.25")


@pytest.mark.parametrize("value", ["0", "-1", "abc"])
def test_invalid_id(value: str) -> None:
    """Отклонить неверные идентификаторы."""
    with pytest.raises(ValueError):
        positive_id(value)


@pytest.mark.parametrize("value", ["0", "NaN", "Infinity", "1.001", "10000000000"])
def test_invalid_amount(value: str) -> None:
    """Отклонить некорректные денежные значения."""
    with pytest.raises(ValueError):
        valid_amount(value)


def test_invalid_name_and_age() -> None:
    """Отклонить пустое имя и недопустимый возраст."""
    with pytest.raises(ValueError):
        valid_name(" ")
    with pytest.raises(ValueError):
        valid_age("121")
