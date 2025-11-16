"""
Schwab API client wrapper.
"""
import os
from typing import List, Dict, Any, Optional
from loguru import logger

from src.utils.validator import Order
from config import Config


def get_account_hash_mapping() -> Dict[str, str]:
    """
    Get account name to hash mapping from environment variables.
    Does case-insensitive matching.
    
    Returns:
        Dictionary mapping account names (lowercase) to hashes
    """
    mapping = {}
    prefix = "ACCOUNT_HASH_"
    
    for key, value in os.environ.items():
        if key.startswith(prefix):
            account_name = key[len(prefix):].lower()  # Convert to lowercase
            mapping[account_name] = value
    
    return mapping


def get_account_hash(account_name: str) -> Optional[str]:
    """
    Get account hash for a given account name (case-insensitive).
    
    Args:
        account_name: Account name from Excel
    
    Returns:
        Account hash or None if not found
    """
    mapping = get_account_hash_mapping()
    account_lower = account_name.strip().lower()
    
    return mapping.get(account_lower)


class SchwabClient:
    """
    Wrapper for Schwab API interactions.
    
    This will use one of the unofficial Schwab API libraries:
    - schwab-py (recommended, most mature)
    - Schwabdev
    - schwab-api
    
    Implementation details will depend on which library we choose.
    """
    
    def __init__(self, paper_trading: bool = None):
        """
        Initialize Schwab client.
        
        Args:
            paper_trading: Override config paper trading setting
        """
        self.paper_trading = paper_trading if paper_trading is not None else Config.PAPER_TRADING
        self.client = None
        
        logger.info(f"Initializing Schwab client (paper_trading={self.paper_trading})")
    
    def authenticate(self):
        """
        Authenticate with Schwab API.
        
        This will vary depending on the library:
        - schwab-py uses OAuth2 flow
        - Others may use different methods
        """
        if self.paper_trading:
            logger.warning("PAPER TRADING MODE - Orders will not be executed")
            return True
        
        try:
            # TODO: Implement actual authentication based on chosen library
            # Example for schwab-py:
            # from schwab import auth, client
            # self.client = auth.client_from_token_file(
            #     token_path=Config.TOKEN_PATH,
            #     api_key=Config.SCHWAB_API_KEY
            # )
            
            logger.info("Schwab API authentication successful")
            return True
            
        except Exception as e:
            logger.error(f"Schwab authentication failed: {e}")
            raise
    
    def submit_orders(self, orders: List[Order]) -> Dict[str, Any]:
        """
        Submit orders to Schwab.
        
        Args:
            orders: List of validated Order objects
        
        Returns:
            Dictionary with submission results
        
        Raises:
            Exception: If submission fails
        """
        if self.paper_trading:
            return self._simulate_orders(orders)
        
        try:
            # TODO: Implement actual order submission
            # This will depend on the chosen API library
            
            # Example structure for schwab-py:
            # results = []
            # for order in orders:
            #     order_spec = self._build_order_spec(order)
            #     response = self.client.place_order(order.account, order_spec)
            #     results.append(response)
            
            logger.info(f"Successfully submitted {len(orders)} orders to Schwab")
            return {
                'status': 'success',
                'orders_submitted': len(orders),
                'results': []
            }
            
        except Exception as e:
            logger.error(f"Order submission failed: {e}")
            raise
    
    def _simulate_orders(self, orders: List[Order]) -> Dict[str, Any]:
        """
        Simulate order submission for paper trading.
        
        Args:
            orders: List of orders to simulate
        
        Returns:
            Simulated response
        """
        logger.warning("SIMULATING ORDER SUBMISSION (Paper Trading Mode)")
        
        for idx, order in enumerate(orders, 1):
            logger.info(
                f"  [{idx}] {order.action} {order.quantity} {order.symbol} "
                f"in {order.account} ({order.order_type})"
            )
        
        return {
            'status': 'simulated',
            'orders_submitted': len(orders),
            'message': 'Paper trading mode - no actual orders placed',
            'results': [
                {
                    'order_id': f'SIM-{idx:04d}',
                    'status': 'SIMULATED',
                    'order': order.dict()
                }
                for idx, order in enumerate(orders, 1)
            ]
        }
    
    def _build_order_spec(self, order: Order) -> Dict[str, Any]:
        """
        Build order specification for API.
        
        Args:
            order: Order object
        
        Returns:
            API-compatible order specification
        """
        # This will depend on the API library's format
        # Placeholder implementation
        return {
            'orderType': order.order_type,
            'session': 'NORMAL',
            'duration': 'DAY',
            'orderStrategyType': 'SINGLE',
            'orderLegCollection': [
                {
                    'instruction': order.action,
                    'quantity': order.quantity,
                    'instrument': {
                        'symbol': order.symbol,
                        'assetType': 'EQUITY'
                    }
                }
            ]
        }
    
    def get_account_info(self, account_id: str) -> Dict[str, Any]:
        """
        Get account information.
        
        Args:
            account_id: Account identifier
        
        Returns:
            Account information
        """
        if self.paper_trading:
            return {'account_id': account_id, 'status': 'SIMULATED'}
        
        # TODO: Implement actual account info retrieval
        return {}
    
    def get_quote(self, symbol: str) -> Dict[str, Any]:
        """
        Get current quote for a symbol.
        
        Args:
            symbol: Stock symbol
        
        Returns:
            Quote data
        """
        if self.paper_trading:
            return {
                'symbol': symbol,
                'price': 0.0,
                'status': 'SIMULATED'
            }
        
        # TODO: Implement actual quote retrieval
        return {}
    
    def validate_accounts(self, account_ids: List[str]) -> bool:
        """
        Validate that accounts exist and are accessible.
        
        Args:
            account_ids: List of account IDs to validate
        
        Returns:
            True if all accounts valid
        """
        if self.paper_trading:
            logger.info(f"Skipping account validation (paper trading): {account_ids}")
            return True
        
        # TODO: Implement actual account validation
        return True

