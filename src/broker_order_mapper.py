"""
Broker-specific order mapping utilities.

Maps universal order types and durations to broker-specific API values.
"""
from typing import Dict, Optional
from datetime import datetime, timedelta
from loguru import logger


def map_duration_to_schwab(duration: str) -> str:
    """
    Map universal duration to Schwab API value.
    
    Args:
        duration: Universal duration (DAY, GTC, etc.)
    
    Returns:
        Schwab-specific duration string
    """
    # Schwab uses the universal values directly (no mapping needed)
    # But we keep this function for consistency and future expansion
    mapping: Dict[str, str] = {
        "DAY": "DAY",
        "GTC": "GTC",
        "FOK": "FILL_OR_KILL",
        "IOC": "IMMEDIATE_OR_CANCEL",
    }
    
    result = mapping.get(duration.upper(), duration)
    
    if result != duration:
        logger.debug(f"Mapped Schwab duration: {duration} -> {result}")
    
    return result


def map_duration_to_etrade(duration: str) -> str:
    """
    Map universal duration to eTrade API value.
    
    Args:
        duration: Universal duration (DAY, GTC, etc.)
    
    Returns:
        eTrade-specific duration string
    
    Examples:
        >>> map_duration_to_etrade("DAY")
        "GOOD_FOR_DAY"
        
        >>> map_duration_to_etrade("GTC")
        "GOOD_FOR_DAY"
    
    Note:
        eTrade API LIMITATION - Despite documentation listing GOOD_UNTIL_CANCEL and 
        GOOD_TILL_DATE as valid orderTerm values, they cause "service not available" 
        errors in practice.
        
        The official eTrade Python sample and all examples ONLY demonstrate:
        - GOOD_FOR_DAY (works)
        - IMMEDIATE_OR_CANCEL (works)
        - FILL_OR_KILL (works)
        
        GTC orders are automatically mapped to GOOD_FOR_DAY, meaning orders will 
        expire at end of trading day instead of remaining open.
    """
    mapping: Dict[str, str] = {
        "DAY": "GOOD_FOR_DAY",
        "GTC": "GOOD_FOR_DAY",  # eTrade API limitation - see note below
        "FOK": "FILL_OR_KILL",
        "IOC": "IMMEDIATE_OR_CANCEL",
    }
    
    result = mapping.get(duration.upper(), duration)
    
    if result != duration:
        logger.debug(f"Mapped eTrade duration: {duration} -> {result}")
    
    return result


def get_etrade_gtc_expiration_date() -> str:
    """
    Calculate the expiration date for eTrade GTC orders (60 days from now).
    
    Returns:
        ISO 8601 formatted date string (YYYY-MM-DD) for 60 days from now
    
    Note:
        eTrade's "Good for 60 days" is their equivalent of GTC orders.
        Orders with GOOD_TILL_DATE must include a stopTime field.
    
    Examples:
        >>> get_etrade_gtc_expiration_date()  # If today is 2025-11-21
        "2026-01-20"
    """
    expiration_date = datetime.now() + timedelta(days=60)
    formatted_date = expiration_date.strftime("%Y-%m-%d")
    logger.debug(f"Calculated eTrade GTC expiration date: {formatted_date} (60 days from now)")
    return formatted_date


def map_order_type_to_etrade(order_type: str) -> str:
    """
    Map universal order type to eTrade API priceType value.
    
    Args:
        order_type: Universal order type (MARKET, LIMIT, etc.)
    
    Returns:
        eTrade-specific priceType string
    
    Note:
        Most order types are the same, but this function exists
        for consistency and future expansion.
    """
    # eTrade uses the same values for most order types
    # But we keep this for future broker-specific differences
    mapping: Dict[str, str] = {
        "MARKET": "MARKET",
        "LIMIT": "LIMIT",
        "STOP": "STOP",
        "STOP_LIMIT": "STOP_LIMIT",
        "TRAILING_STOP": "TRAILING_STOP_PRCT",  # eTrade requires PRCT or CNST variant
    }
    
    result = mapping.get(order_type.upper(), order_type)
    
    if result != order_type:
        logger.debug(f"Mapped eTrade order type: {order_type} -> {result}")
    
    return result


def validate_order_type_for_broker(order_type: str, broker: str) -> bool:
    """
    Validate that an order type is supported by the given broker.
    
    Args:
        order_type: Order type to validate
        broker: Broker name ("SCHWAB" or "ETRADE")
    
    Returns:
        True if supported, False otherwise
    """
    # Common order types supported by both
    common_types = {"MARKET", "LIMIT", "STOP", "STOP_LIMIT"}
    
    # Broker-specific types
    schwab_only = {"LOC", "MOC", "TRAILSTOPLIMIT"}
    etrade_only = {"TRAILING_STOP_CNST", "TRAILING_STOP_PRCT", "MARKET_ON_CLOSE", "LIMIT_ON_CLOSE"}
    
    order_type_upper = order_type.upper()
    
    if order_type_upper in common_types:
        return True
    
    if broker == "SCHWAB" and order_type_upper in schwab_only:
        return True
    
    if broker == "ETRADE" and order_type_upper in etrade_only:
        return True
    
    logger.warning(f"Order type '{order_type}' may not be supported by {broker}")
    return False

