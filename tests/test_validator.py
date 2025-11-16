"""
Tests for order validation.
"""
import pytest
from src.utils.validator import Order, OrderValidator, OrderAction, OrderType


def test_valid_order():
    """Test creating a valid order."""
    order = Order(
        account="Account1",
        symbol="AAPL",
        quantity=10,
        action=OrderAction.BUY,
        order_type=OrderType.MARKET
    )
    
    assert order.account == "Account1"
    assert order.symbol == "AAPL"
    assert order.quantity == 10
    assert order.action == OrderAction.BUY


def test_symbol_uppercase():
    """Test that symbol is converted to uppercase."""
    order = Order(
        account="Account1",
        symbol="aapl",
        quantity=10,
        action=OrderAction.BUY
    )
    
    assert order.symbol == "AAPL"


def test_invalid_quantity():
    """Test that zero/negative quantity fails."""
    with pytest.raises(Exception):
        Order(
            account="Account1",
            symbol="AAPL",
            quantity=0,
            action=OrderAction.BUY
        )
    
    with pytest.raises(Exception):
        Order(
            account="Account1",
            symbol="AAPL",
            quantity=-10,
            action=OrderAction.BUY
        )


def test_limit_order_requires_price():
    """Test that limit orders require a limit price."""
    with pytest.raises(Exception):
        Order(
            account="Account1",
            symbol="AAPL",
            quantity=10,
            action=OrderAction.BUY,
            order_type=OrderType.LIMIT
            # Missing limit_price
        )


def test_validate_orders():
    """Test validating multiple orders."""
    orders_raw = [
        {
            'account': 'Account1',
            'symbol': 'AAPL',
            'quantity': 10,
            'action': 'BUY',
            'order_type': 'MARKET'
        },
        {
            'account': 'Account2',
            'symbol': 'MSFT',
            'quantity': 20,
            'action': 'SELL',
            'order_type': 'MARKET'
        }
    ]
    
    valid_orders, errors = OrderValidator.validate_orders(orders_raw)
    
    assert len(valid_orders) == 2
    assert len(errors) == 0


def test_validate_excel_data():
    """Test validating raw Excel data."""
    data = {
        'accounts': ['Account1', 'Account2'],
        'symbols': ['AAPL', 'MSFT'],
        'quantities': [10, 20],
        'actions': ['BUY', 'SELL']
    }
    
    errors = OrderValidator.validate_excel_data(data)
    assert len(errors) == 0


def test_validate_excel_data_mismatched_lengths():
    """Test that mismatched data lengths are caught."""
    data = {
        'accounts': ['Account1', 'Account2'],
        'symbols': ['AAPL'],  # Only 1 item
        'quantities': [10, 20],
        'actions': ['BUY', 'SELL']
    }
    
    errors = OrderValidator.validate_excel_data(data)
    assert len(errors) > 0
    assert any('length mismatch' in e.lower() for e in errors)


def test_validate_excel_data_invalid_action():
    """Test that invalid actions are caught."""
    data = {
        'accounts': ['Account1'],
        'symbols': ['AAPL'],
        'quantities': [10],
        'actions': ['INVALID']
    }
    
    errors = OrderValidator.validate_excel_data(data)
    assert len(errors) > 0
    assert any('invalid action' in e.lower() for e in errors)

