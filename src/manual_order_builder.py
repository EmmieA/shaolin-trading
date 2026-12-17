"""
Pure logic for the Manual Orders tab (no Qt, so it can be unit tested).
"""
from typing import Any, Dict, List, Optional, Tuple

from pydantic import ValidationError

from src.utils.validator import Order

LIMIT_TYPES = ("LIMIT", "STOP_LIMIT")
STOP_TYPES = ("STOP", "STOP_LIMIT")


def build_manual_orders(
    symbol: str,
    action: str,
    order_type: str,
    duration: str,
    stop_price: Optional[float],
    limit_price: Optional[float],
    quantities: Dict[str, int],
) -> Tuple[List[Order], List[str]]:
    """
    Build validated Orders from the manual form.

    Args:
        quantities: account name -> share quantity (only checked accounts).
            Accounts with quantity <= 0 are skipped.

    Returns:
        (orders, errors). If errors is non-empty, nothing should be submitted.
    """
    symbol = (symbol or "").strip().upper()
    if not symbol:
        return [], ["Enter a symbol."]

    errors: List[str] = []
    if order_type in LIMIT_TYPES and not limit_price:
        errors.append(f"{order_type} orders need a limit price.")
    if order_type in STOP_TYPES and not stop_price:
        errors.append(f"{order_type} orders need an execution (stop) price.")

    accounts = {a: q for a, q in quantities.items() if q and q > 0}
    if not accounts:
        errors.append("Check at least one account and enter a quantity.")
    if errors:
        return [], errors

    orders: List[Order] = []
    for account, qty in accounts.items():
        try:
            orders.append(Order(
                account=account,
                symbol=symbol,
                quantity=qty,
                action=action,
                order_type=order_type,
                limit_price=limit_price if order_type in LIMIT_TYPES else None,
                stop_price=stop_price if order_type in STOP_TYPES else None,
                duration=duration,
            ))
        except ValidationError as e:
            errors.append(f"{account}: " + "; ".join(err["msg"] for err in e.errors()))
    if errors:
        return [], errors
    return orders, []


def extract_quote_price(quote: Dict[str, Any], symbol: str) -> Optional[float]:
    """Pull a last price out of a Schwab quote response (or None)."""
    if not quote:
        return None
    data = quote.get(symbol) or quote.get(symbol.upper()) or quote
    inner = data.get("quote", data) if isinstance(data, dict) else {}
    for key in ("lastPrice", "mark", "price"):
        value = inner.get(key)
        if isinstance(value, (int, float)) and value > 0:
            return float(value)
    return None
