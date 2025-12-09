"""
Database models for order tracking.
"""
from datetime import datetime
from typing import Optional
from enum import Enum


class OrderStatus(str, Enum):
    """
    Order status enumeration.
    
    Internal statuses (used before Schwab sync):
    - PENDING: Order being prepared
    - SUBMITTED: Order submitted to Schwab
    - SIMULATED: Paper trading mode
    
    Schwab API statuses (returned after sync):
    - PENDING_ACTIVATION: Order submitted, waiting to activate
    - QUEUED: Order queued
    - WORKING: Order is active and working
    - FILLED: Order completely filled
    - CANCELED: Order cancelled (Schwab spelling)
    - CANCELLED: Order cancelled (alternative spelling)
    - REJECTED: Order rejected by exchange
    - REPLACED: Order replaced with new order
    - EXPIRED: Order expired
    - And other Schwab statuses as needed
    """
    # Internal statuses
    PENDING = "PENDING"
    SUBMITTED = "SUBMITTED"
    SIMULATED = "SIMULATED"
    
    # Schwab statuses
    PENDING_ACTIVATION = "PENDING_ACTIVATION"
    AWAITING_PARENT_ORDER = "AWAITING_PARENT_ORDER"
    AWAITING_CONDITION = "AWAITING_CONDITION"
    AWAITING_STOP_CONDITION = "AWAITING_STOP_CONDITION"
    AWAITING_MANUAL_REVIEW = "AWAITING_MANUAL_REVIEW"
    AWAITING_UR_OUT = "AWAITING_UR_OUT"
    ACCEPTED = "ACCEPTED"
    QUEUED = "QUEUED"
    WORKING = "WORKING"
    FILLED = "FILLED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELED = "CANCELED"  # Schwab spelling
    CANCELLED = "CANCELLED"  # Alternative spelling
    PENDING_CANCEL = "PENDING_CANCEL"
    REPLACED = "REPLACED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class TrackedOrder:
    """Order tracking model."""
    
    def __init__(
        self,
        id: Optional[int] = None,
        schwab_order_id: Optional[str] = None,
        account: str = "",
        symbol: str = "",
        quantity: int = 0,
        action: str = "BUY",
        order_type: str = "MARKET",
        limit_price: Optional[float] = None,
        stop_price: Optional[float] = None,
        duration: str = "DAY",
        status: OrderStatus = OrderStatus.PENDING,
        submitted_at: Optional[datetime] = None,
        filled_at: Optional[datetime] = None,
        filled_quantity: int = 0,
        filled_price: Optional[float] = None,
        notes: str = "",
        replaced_by: Optional[int] = None,
        replaces: Optional[int] = None,
        batch_id: Optional[str] = None
    ):
        self.id = id
        self.schwab_order_id = schwab_order_id
        self.account = account
        self.symbol = symbol
        self.quantity = quantity
        self.action = action
        self.order_type = order_type
        self.limit_price = limit_price
        self.stop_price = stop_price
        self.duration = duration
        self.status = status
        self.submitted_at = submitted_at or datetime.now()
        self.filled_at = filled_at
        self.filled_quantity = filled_quantity
        self.filled_price = filled_price
        self.notes = notes
        self.replaced_by = replaced_by
        self.replaces = replaces
        self.batch_id = batch_id  # UUID identifying the submission batch
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            'id': self.id,
            'schwab_order_id': self.schwab_order_id,
            'account': self.account,
            'symbol': self.symbol,
            'quantity': self.quantity,
            'action': self.action,
            'order_type': self.order_type,
            'limit_price': self.limit_price,
            'stop_price': self.stop_price,
            'duration': self.duration,
            'status': self.status.value if isinstance(self.status, OrderStatus) else self.status,
            'submitted_at': self.submitted_at.isoformat() if self.submitted_at else None,
            'filled_at': self.filled_at.isoformat() if self.filled_at else None,
            'filled_quantity': self.filled_quantity,
            'filled_price': self.filled_price,
            'notes': self.notes,
            'replaced_by': self.replaced_by,
            'replaces': self.replaces,
            'batch_id': self.batch_id
        }
    
    @staticmethod
    def from_dict(data):
        """Create from dictionary."""
        return TrackedOrder(
            id=data.get('id'),
            schwab_order_id=data.get('schwab_order_id'),
            account=data.get('account', ''),
            symbol=data.get('symbol', ''),
            quantity=data.get('quantity', 0),
            action=data.get('action', 'BUY'),
            order_type=data.get('order_type', 'MARKET'),
            limit_price=data.get('limit_price'),
            stop_price=data.get('stop_price'),
            duration=data.get('duration', 'DAY'),
            status=OrderStatus(data.get('status', 'PENDING')),
            submitted_at=datetime.fromisoformat(data['submitted_at']) if data.get('submitted_at') else None,
            filled_at=datetime.fromisoformat(data['filled_at']) if data.get('filled_at') else None,
            filled_quantity=data.get('filled_quantity', 0),
            filled_price=data.get('filled_price'),
            notes=data.get('notes', ''),
            replaced_by=data.get('replaced_by'),
            replaces=data.get('replaces'),
            batch_id=data.get('batch_id')
        )

