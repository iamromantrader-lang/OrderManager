"""Проверки навигации и форм Textual через Pilot без базы данных."""

from decimal import Decimal
from types import SimpleNamespace

import pytest
from textual.widgets import Button, DataTable, Digits, Input, Label, Static

from tui.app import OrderManagerApp
from tui.components import MetricCard
from tui.data import DashboardData
from tui.dialogs import ConfirmDialog, HelpDialog
from tui.forms import ClientForm, OrderForm
from tui.screens.clients import ClientsScreen
from tui.screens.home import HomeScreen
from tui.screens.orders import OrdersScreen
from tui.screens.analytics import AnalyticsScreen
from tui.screens.system import SystemScreen


@pytest.fixture
def fake_data(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """Подменить операции базы предсказуемыми значениями."""
    from repositories.orders import OrdersRepository
    from repositories.users import UsersRepository
    from services.analytics import AnalyticsService

    driver = SimpleNamespace(settings=SimpleNamespace(host="127.0.0.1", port=5433))
    monkeypatch.setattr(AnalyticsService, "overall", lambda self: (2, 1, Decimal("12.50")))
    monkeypatch.setattr(DashboardData, "recent_orders", lambda self: [(7, "Тест", Decimal("12.50"), "сегодня")])
    monkeypatch.setattr(UsersRepository, "list", lambda self: [(1, "Тест", 30), (2, "Другой", 22)])
    monkeypatch.setattr(OrdersRepository, "list", lambda self, user_id=None: [(7, 1, Decimal("12.50"), "сегодня")])
    monkeypatch.setattr(DashboardData, "analytics", lambda self: (
        (2, 1, Decimal("12.50"), Decimal("12.50"), 1),
        [(1, "Тест", Decimal("12.50")), (2, "Другой", Decimal("0"))]))
    monkeypatch.setattr(DashboardData, "system", lambda self: ("order_manager_test", "PostgreSQL 19", "127.0.0.1:5433"))
    return driver


@pytest.mark.asyncio
async def test_navigation_and_hotkeys(fake_data: SimpleNamespace) -> None:
    """Проверить Dashboard, переходы, справку, поиск и возврат."""
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=(110, 35)) as pilot:
        assert isinstance(app.screen, HomeScreen)
        await pilot.press("f1")
        assert isinstance(app.screen, HelpDialog)
        await pilot.press("escape")
        assert isinstance(app.screen, HomeScreen)
        await pilot.click("#clients")
        assert isinstance(app.screen, ClientsScreen)
        await pilot.press("f3")
        assert app.focused.id == "search"
        await pilot.press("escape")
        assert isinstance(app.screen, HomeScreen)
        await pilot.click("#orders")
        assert isinstance(app.screen, OrdersScreen)
        await pilot.press("f5")
        await pilot.pause()
        assert app.screen.query_one(DataTable).row_count == 1


@pytest.mark.asyncio
async def test_client_form_search_and_delete_confirmation(fake_data: SimpleNamespace) -> None:
    """Проверить ввод поиска, форму и подтверждение удаления."""
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=(110, 35)) as pilot:
        await pilot.click("#clients")
        await pilot.press("f3")
        app.screen.query_one("#search", Input).value = "Тест"
        await pilot.pause()
        assert app.screen.query_one(DataTable).row_count == 1
        app.screen.query_one("#search", Input).value = ""
        await pilot.press("tab")
        await pilot.press("f2")
        assert isinstance(app.screen, ClientForm)
        app.screen.query_one("#name", Input).value = "Новый"
        app.screen.query_one("#age", Input).value = "bad"
        await pilot.click("#save")
        assert isinstance(app.screen, ClientForm)
        await pilot.press("escape")
        assert isinstance(app.screen, ClientsScreen)
        app.screen.query_one(DataTable).focus()
        await pilot.press("delete")
        assert isinstance(app.screen, ConfirmDialog)
        await pilot.press("escape")
        assert isinstance(app.screen, ClientsScreen)


@pytest.mark.asyncio
async def test_order_form_client_selection(fake_data: SimpleNamespace) -> None:
    """Проверить, что форма заказа предлагает существующих клиентов."""
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=(110, 35)) as pilot:
        await pilot.click("#orders")
        await pilot.press("f2")
        assert isinstance(app.screen, OrderForm)
        assert len(app.screen.clients) == 2
        app.screen.query_one("#amount", Input).value = "12.50"
        await pilot.click("#save")
        assert isinstance(app.screen, OrderForm)
        await pilot.press("escape")
        assert isinstance(app.screen, OrdersScreen)


@pytest.mark.asyncio
async def test_analytics_and_system(fake_data: SimpleNamespace) -> None:
    """Проверить реальные для экрана поля аналитики и диагностики."""
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=(110, 35)) as pilot:
        await pilot.click("#analytics")
        assert isinstance(app.screen, AnalyticsScreen)
        assert app.screen.query_one("#ranking", DataTable).row_count == 2
        await pilot.press("escape")
        await pilot.click("#system")
        assert isinstance(app.screen, SystemScreen)
        assert "order_manager_test" in str(app.screen.query_one("#diagnostics").render())
        await pilot.press("escape")
        assert isinstance(app.screen, HomeScreen)


@pytest.mark.asyncio
@pytest.mark.parametrize("size", [(60, 20), (80, 24), (110, 35), (160, 45)])
async def test_dashboard_sizes_and_highlight(fake_data: SimpleNamespace, size: tuple[int, int]) -> None:
    """Проверить видимость чисел, ширины таблицы и выделение карточек."""
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=size) as pilot:
        home = app.screen
        assert home.query_one("#metric-clients", MetricCard).query_one(Digits).value == "2"
        assert home.query_one("#metric-orders", MetricCard).query_one(Digits).value == "1"
        assert home.query_one("#metric-total", MetricCard).query_one(Digits).value == "12.50"
        table = home.query_one("#recent", DataTable)
        widths = [column.width for column in table.ordered_columns]
        assert len(widths) == 4
        assert widths[1] > widths[0]
        assert sum(widths) <= max(40, table.size.width)
        clients = home.query_one("#clients", Button)
        orders = home.query_one("#orders", Button)
        assert clients.has_focus
        focused_background = clients.styles.background
        await pilot.press("tab")
        assert orders.has_focus
        assert clients.styles.background != focused_background
        await pilot.hover("#clients")
        assert clients.styles.background == focused_background
        if size[1] < 25:
            assert home.query_one("#metric-clients .metric-compact-value", Static).display
        else:
            assert home.query_one("#metric-clients", MetricCard).query_one(Digits).display


@pytest.mark.asyncio
async def test_empty_dashboard(fake_data: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> None:
    """Проверить нулевые значения и пояснение пустой таблицы."""
    from services.analytics import AnalyticsService

    monkeypatch.setattr(AnalyticsService, "overall", lambda self: (0, 0, Decimal("0")))
    monkeypatch.setattr(DashboardData, "recent_orders", lambda self: [])
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=(80, 24)):
        home = app.screen
        assert home.query_one("#metric-clients", MetricCard).query_one(Digits).value == "0"
        assert home.query_one("#metric-total", MetricCard).query_one(Digits).value == "0.00"
        assert home.query_one("#recent", DataTable).row_count == 0
        assert home.query_one("#recent-empty", Label).display


@pytest.mark.asyncio
async def test_large_turnover_uses_compact_value(fake_data: SimpleNamespace,
                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    """Проверить видимость большой суммы в узкой карточке."""
    from services.analytics import AnalyticsService

    monkeypatch.setattr(AnalyticsService, "overall", lambda self: (10, 25, Decimal("57485.00")))
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=(80, 35)):
        card = app.screen.query_one("#metric-total", MetricCard)
        assert card.has_class("metric-tight")
        assert card.query_one(".metric-compact-value", Static).display
        assert "57 485.00" in str(card.query_one(".metric-compact-value", Static).render())


@pytest.mark.asyncio
@pytest.mark.parametrize("size", [(60, 20), (80, 24), (110, 35), (160, 45)])
@pytest.mark.parametrize("summary", [(0, 0, Decimal("0")),
                                      (10, 25, Decimal("57485.00")),
                                      (1234, 5678, Decimal("123456789.45"))])
async def test_metric_geometry(fake_data: SimpleNamespace, monkeypatch: pytest.MonkeyPatch,
                               size: tuple[int, int], summary: tuple) -> None:
    """Проверить реальные границы подписи и цифр в каждой карточке."""
    from services.analytics import AnalyticsService

    monkeypatch.setattr(AnalyticsService, "overall", lambda self: summary)
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=size):
        for card in app.screen.query(MetricCard):
            label = card.query_one(".metric-label", Label)
            digits = card.query_one(Digits)
            compact = card.query_one(".metric-compact-value", Static)
            value = compact if compact.display else digits
            content = card.content_region
            assert value.region.height >= (1 if compact.display else 3)
            assert label.region.y >= content.y
            assert label.region.y + label.region.height <= value.region.y
            assert value.region.y + value.region.height <= content.y + content.height
            assert value.region.x >= content.x
            assert value.region.x + value.region.width <= content.x + content.width
            assert card.styles.padding.top == card.styles.padding.bottom == 0
            if size[1] >= 25 and len(card.value) * 3 <= content.width:
                assert digits.display


@pytest.mark.asyncio
async def test_valid_forms_and_typing_hotkeys(fake_data: SimpleNamespace,
                                              monkeypatch: pytest.MonkeyPatch) -> None:
    """Проверить сохранение форм и отсутствие конфликта F2 с вводом."""
    from repositories.orders import OrdersRepository
    from repositories.users import UsersRepository

    created: list[tuple] = []
    monkeypatch.setattr(UsersRepository, "create",
                        lambda self, name, age: created.append((name, age)) or 10)
    monkeypatch.setattr(OrdersRepository, "create",
                        lambda self, user_id, amount: created.append((user_id, amount)) or 20)
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=(110, 35)) as pilot:
        await pilot.click("#clients")
        await pilot.press("f2")
        assert isinstance(app.screen, ClientForm)
        app.screen.query_one("#name", Input).value = "Новый клиент"
        app.screen.query_one("#name", Input).focus()
        await pilot.press("f2")
        assert isinstance(app.screen, ClientForm)
        app.screen.query_one("#age", Input).value = "28"
        await pilot.click("#save")
        await pilot.pause()
        assert created[0] == ("Новый клиент", 28)
        await pilot.press("escape")
        await pilot.click("#orders")
        await pilot.press("f2")
        assert isinstance(app.screen, OrderForm)
        app.screen.query_one("#client").value = 1
        app.screen.query_one("#amount", Input).value = "1599.90"
        await pilot.click("#save")
        await pilot.pause()
        assert created[1] == (1, Decimal("1599.90"))


@pytest.mark.asyncio
async def test_empty_sections(fake_data: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> None:
    """Проверить пояснения при пустых клиентах, заказах и рейтинге."""
    from repositories.orders import OrdersRepository
    from repositories.users import UsersRepository

    monkeypatch.setattr(UsersRepository, "list", lambda self: [])
    monkeypatch.setattr(OrdersRepository, "list", lambda self, user_id=None: [])
    monkeypatch.setattr(DashboardData, "analytics", lambda self: (
        (0, 0, Decimal("0"), Decimal("0"), 0), []))
    app = OrderManagerApp(fake_data)
    async with app.run_test(size=(110, 35)) as pilot:
        await pilot.click("#clients")
        for _ in range(100):
            await pilot.pause(0.05)
            if app.screen.query_one("#clients-empty", Label).display:
                break
        assert app.screen.query_one("#clients-empty", Label).display
        await pilot.press("escape")
        await pilot.click("#orders")
        for _ in range(100):
            await pilot.pause(0.05)
            if app.screen.query_one("#orders-empty", Label).display:
                break
        assert app.screen.query_one("#orders-empty", Label).display
        await pilot.press("escape")
        await pilot.click("#analytics")
        for _ in range(100):
            await pilot.pause(0.05)
            if app.screen.query_one("#ranking-empty", Label).display:
                break
        assert app.screen.query_one("#ranking-empty", Label).display
