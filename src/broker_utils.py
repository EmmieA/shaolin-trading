"""
Utility functions for multi-broker operations.

Helps determine which broker (Schwab vs eTrade) each account belongs to.
"""
import os
from typing import Optional, Literal
from loguru import logger

BrokerType = Literal["SCHWAB", "ETRADE"]


def get_account_broker(account_name: str) -> Optional[BrokerType]:
    """
    Determine which broker an account belongs to based on environment variables.
    
    Args:
        account_name: Account name from Excel (e.g., "IRA", "JOINT", "ETRADE")
    
    Returns:
        "SCHWAB" if account has ACCOUNT_HASH_* env var
        "ETRADE" if account has ETRADE_ACCOUNT_HASH_* env var
        None if account not found in either broker
    
    Examples:
        >>> # If .env has: ACCOUNT_HASH_IRA=abc123
        >>> get_account_broker("IRA")
        "SCHWAB"
        
        >>> # If .env has: ETRADE_ACCOUNT_HASH_JOINT=xyz789
        >>> get_account_broker("JOINT")
        "ETRADE"
    """
    if not account_name:
        return None
    
    account_upper = account_name.strip().upper()
    
    # Check for Schwab account hash
    schwab_key = f"ACCOUNT_HASH_{account_upper}"
    if os.getenv(schwab_key):
        logger.debug(f"Account '{account_name}' found in Schwab (env var: {schwab_key})")
        return "SCHWAB"
    
    # Check for eTrade account hash
    etrade_key = f"ETRADE_ACCOUNT_HASH_{account_upper}"
    if os.getenv(etrade_key):
        logger.debug(f"Account '{account_name}' found in eTrade (env var: {etrade_key})")
        return "ETRADE"
    
    logger.warning(f"Account '{account_name}' not found in either Schwab or eTrade environment variables")
    logger.warning(f"Expected one of: {schwab_key} or {etrade_key}")
    return None


def validate_account_broker_mapping(account_name: str) -> bool:
    """
    Validate that an account is mapped to exactly one broker.
    
    Args:
        account_name: Account name to validate
    
    Returns:
        True if account is mapped to exactly one broker, False otherwise
    """
    if not account_name:
        return False
    
    account_upper = account_name.strip().upper()
    
    has_schwab = bool(os.getenv(f"ACCOUNT_HASH_{account_upper}"))
    has_etrade = bool(os.getenv(f"ETRADE_ACCOUNT_HASH_{account_upper}"))
    
    if has_schwab and has_etrade:
        logger.error(
            f"Account '{account_name}' is mapped to BOTH Schwab and eTrade! "
            f"Please remove one mapping from .env file."
        )
        return False
    
    if not has_schwab and not has_etrade:
        logger.error(
            f"Account '{account_name}' is not mapped to any broker. "
            f"Add ACCOUNT_HASH_{account_upper}=... or ETRADE_ACCOUNT_HASH_{account_upper}=... to .env"
        )
        return False
    
    return True


def get_broker_icon(broker: Optional[BrokerType]) -> str:
    """
    Get an icon/emoji for a broker.
    
    Args:
        broker: Broker type
    
    Returns:
        Icon string
    """
    if broker == "SCHWAB":
        return "🔷"  # Blue diamond for Schwab
    elif broker == "ETRADE":
        return "🟢"  # Green circle for eTrade
    else:
        return "❓"  # Question mark for unknown


def get_broker_display_name(broker: Optional[BrokerType]) -> str:
    """
    Get display name for a broker.
    
    Args:
        broker: Broker type
    
    Returns:
        Display name
    """
    if broker == "SCHWAB":
        return "Schwab"
    elif broker == "ETRADE":
        return "eTrade"
    else:
        return "Unknown"

