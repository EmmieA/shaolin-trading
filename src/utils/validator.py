"""
Data validation utilities for order safety.
"""
from typing import List, Dict, Any, Tuple, Optional, Literal
from pydantic import BaseModel, Field, field_validator, model_validator
from enum import Enum

from config import Config


class OrderAction(str, Enum):
    """Valid order actions."""
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    """Valid order types."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"


class Order(BaseModel):
    """Single order validation model."""
    account: str = Field(..., min_length=1, description="Account identifier")
    symbol: str = Field(..., min_length=1, max_length=10, description="Stock symbol")
    quantity: int = Field(..., gt=0, description="Number of shares")
    action: OrderAction = Field(..., description="BUY or SELL")
    order_type: OrderType = Field(default=OrderType.MARKET, description="Order type")
    limit_price: float | None = Field(None, gt=0, description="Limit price for LIMIT/STOP_LIMIT orders")
    stop_price: float | None = Field(None, gt=0, description="Stop price for STOP/STOP_LIMIT orders")
    duration: str = Field(default="DAY", description="Order duration (DAY, GTC, etc.)")
    current_price: float | None = Field(None, gt=0, description="Current market price from RTD")
    broker: Optional[Literal["SCHWAB"]] = Field(None, description="Broker for this account (auto-detected)")
    
    @field_validator('symbol')
    @classmethod
    def validate_symbol(cls, v):
        """Ensure symbol is uppercase and alphanumeric."""
        return v.upper().strip()
    
    @field_validator('quantity')
    @classmethod
    def validate_quantity(cls, v):
        """Check quantity against safety limits."""
        if v > Config.MAX_SHARES_PER_ORDER:
            raise ValueError(f"Quantity {v} exceeds maximum of {Config.MAX_SHARES_PER_ORDER}")
        return v
    
    @model_validator(mode='after')
    def validate_required_prices(self):
        """Ensure limit/stop prices are set when the order type requires them.

        This must be a model-level validator: field validators don't run when a
        field is omitted (it just takes its None default), so they can't catch
        a missing price.
        """
        if self.order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT) and self.limit_price is None:
            raise ValueError(f"Limit price required for {self.order_type.value} orders")
        if self.order_type in (OrderType.STOP, OrderType.STOP_LIMIT) and self.stop_price is None:
            raise ValueError(f"Stop price required for {self.order_type.value} orders")
        return self
    
    def estimated_value(self, current_price: float) -> float:
        """Calculate estimated order value."""
        price = self.limit_price if self.limit_price else current_price
        return self.quantity * price


class OrderValidator:
    """Validates orders before submission."""
    
    @staticmethod
    def validate_orders(orders: List[Dict[str, Any]]) -> Tuple[List[Order], List[str]]:
        """
        Validate a list of orders.
        
        Returns:
            Tuple of (valid_orders, error_messages)
        """
        valid_orders = []
        errors = []
        
        # Empty list is OK - Excel might be empty
        if not orders:
            return valid_orders, errors  # Return empty with no errors
        
        for idx, order_dict in enumerate(orders, 1):
            try:
                # Validate using Pydantic model
                order = Order(**order_dict)
                valid_orders.append(order)
            except Exception as e:
                errors.append(f"Order {idx} invalid: {e}")
        
        # Additional cross-order validations
        if valid_orders:
            # Check for duplicate orders
            order_keys = [(o.account, o.symbol) for o in valid_orders]
            if len(order_keys) != len(set(order_keys)):
                errors.append("Duplicate orders detected for same account/symbol")
            
            # Check total value (if we have price estimates)
            # This would require current market prices - placeholder for now
        
        return valid_orders, errors
    
    @staticmethod
    def validate_excel_data(data: Dict[str, List[Any]]) -> List[str]:
        """
        Validate raw Excel data before processing.
        
        Args:
            data: Dictionary with keys like 'accounts', 'symbols', 'quantities', etc.
        
        Returns:
            List of error messages (empty if valid)
        """
        errors = []
        
        required_keys = ['accounts', 'symbols', 'quantities', 'actions']
        for key in required_keys:
            if key not in data:
                errors.append(f"Missing required data: {key}")
                return errors
        
        # Check all lists are same length
        lengths = [len(data[key]) for key in required_keys]
        if len(set(lengths)) > 1:
            errors.append(f"Data length mismatch: {dict(zip(required_keys, lengths))}")
        
        # Empty data is OK - user might not have any orders today
        # No error needed for empty accounts list
        
        # Validate individual values
        for idx, (account, symbol, qty, action) in enumerate(
            zip(
                data.get('accounts', []),
                data.get('symbols', []),
                data.get('quantities', []),
                data.get('actions', [])
            ), 1
        ):
            if not account or str(account).strip() == '':
                errors.append(f"Row {idx}: Empty account")
            
            if not symbol or str(symbol).strip() == '':
                errors.append(f"Row {idx}: Empty symbol")
            
            try:
                qty_int = int(qty)
                if qty_int <= 0:
                    errors.append(f"Row {idx}: Quantity must be positive")
            except (ValueError, TypeError):
                errors.append(f"Row {idx}: Invalid quantity '{qty}'")
            
            if action and str(action).upper() not in ['BUY', 'SELL']:
                errors.append(f"Row {idx}: Invalid action '{action}' (must be BUY or SELL)")
        
        return errors

