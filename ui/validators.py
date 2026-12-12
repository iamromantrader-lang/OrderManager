"""Проверка данных, введённых в консоли."""

from decimal import Decimal, InvalidOperation


def positive_id(value: str) -> int:
    """Преобразовать положительный идентификатор."""
    try:
        result = int(value)
    except ValueError as exc:
        raise ValueError("Введите целый положительный ID") from exc
    if result <= 0:
        raise ValueError("Введите целый положительный ID")
    return result


def valid_name(value: str) -> str:
    """Проверить непустое имя длиной до 100 символов."""
    result = value.strip()
    if not 1 <= len(result) <= 100:
        raise ValueError("Имя должно содержать от 1 до 100 символов")
    return result


def valid_age(value: str) -> int:
    """Преобразовать возраст в допустимом диапазоне."""
    try:
        result = int(value)
    except ValueError as exc:
        raise ValueError("Возраст должен быть целым числом от 0 до 120") from exc
    if not 0 <= result <= 120:
        raise ValueError("Возраст должен быть целым числом от 0 до 120")
    return result


def valid_amount(value: str) -> Decimal:
    """Преобразовать сумму в Decimal с точностью до копейки."""
    try:
        result = Decimal(value.replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError("Введите положительную сумму") from exc
    if not result.is_finite() or result <= 0 or result.as_tuple().exponent < -2:
        raise ValueError("Сумма должна быть положительной, не более двух знаков после запятой")
    if result > Decimal("9999999999.99"):
        raise ValueError("Сумма превышает предел NUMERIC(12,2)")
    return result
