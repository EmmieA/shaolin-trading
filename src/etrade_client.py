"""
eTrade API client wrapper.

eTrade uses OAuth 1.0a for authentication, which is different from Schwab's OAuth 2.0.
The flow involves:
1. Get Request Token
2. User authorizes application (browser)
3. Get verification code
4. Exchange for Access Token
"""
import os
import json
import time
from typing import List, Dict, Any, Optional
from pathlib import Path
from loguru import logger
from requests_oauthlib import OAuth1Session

from src.utils.validator import Order
from config import Config


def get_etrade_account_hash_mapping() -> Dict[str, str]:
    """
    Get eTrade account name to hash mapping from environment variables.
    Does case-insensitive matching.
    
    Returns:
        Dictionary mapping account names (lowercase) to hashes
    """
    mapping = {}
    prefix = "ETRADE_ACCOUNT_HASH_"
    
    for key, value in os.environ.items():
        if key.startswith(prefix):
            account_name = key[len(prefix):].lower()  # Convert to lowercase
            mapping[account_name] = value
    
    return mapping


def get_etrade_account_hash(account_name: str) -> Optional[str]:
    """
    Get eTrade account hash for a given account name (case-insensitive).
    
    Args:
        account_name: Account name from Excel
    
    Returns:
        Account hash or None if not found
    """
    mapping = get_etrade_account_hash_mapping()
    account_lower = account_name.strip().lower()
    
    return mapping.get(account_lower)


class ETradeClient:
    """
    Wrapper for eTrade API interactions using OAuth 1.0a.
    
    OAuth 1.0a flow:
    1. Get request token from eTrade
    2. Direct user to authorization URL
    3. User logs in and authorizes app
    4. eTrade provides verification code
    5. Exchange verification code for access token
    6. Use access token for API calls
    """
    
    def __init__(self, paper_trading: bool = None, sandbox: bool = None):
        """
        Initialize eTrade client.
        
        Args:
            paper_trading: Override config paper trading setting
            sandbox: Use eTrade sandbox environment (default: Config.ETRADE_SANDBOX)
        """
        self.paper_trading = paper_trading if paper_trading is not None else Config.PAPER_TRADING
        self.sandbox = sandbox if sandbox is not None else Config.ETRADE_SANDBOX
        
        # Token storage
        self.token_path = Path("tokens") / "etrade_token.json"
        self.token_path.parent.mkdir(exist_ok=True)
        
        # OAuth session
        self.oauth_session = None
        self.access_token = None
        self.access_token_secret = None
        
        # Base URLs - sandbox vs production
        if self.sandbox:
            self.base_url = "https://apisb.etrade.com"
            logger.info("Initializing eTrade client (SANDBOX mode)")
        else:
            self.base_url = "https://api.etrade.com"
            logger.info("Initializing eTrade client (PRODUCTION mode)")
        
        logger.info(f"Paper trading: {self.paper_trading}")
    
    def authenticate(self) -> bool:
        """
        Authenticate with eTrade API using OAuth 1.0a.
        
        If token file exists and is valid, loads from file.
        Otherwise, returns False (user should authenticate via Settings tab).
        
        Note: Authentication works even in paper trading mode (to test the auth flow).
        Paper trading only affects order submission, not authentication.
        
        Returns:
            True if authenticated, False if no token exists or token is expired
        """
        if self.paper_trading:
            logger.info("PAPER TRADING MODE - Orders will be simulated, but authentication is real")
            # Continue with authentication - don't return early
        
        try:
            # Try to load existing token
            if self.token_path.exists():
                logger.info(f"Loading eTrade token from {self.token_path}")
                
                with open(self.token_path, 'r') as f:
                    token_data = json.load(f)
                
                self.access_token = token_data.get('access_token')
                self.access_token_secret = token_data.get('access_token_secret')
                
                if not self.access_token or not self.access_token_secret:
                    logger.warning("Token file exists but is missing required fields")
                    return False
                
                # Create OAuth session with saved tokens
                self.oauth_session = OAuth1Session(
                    Config.ETRADE_CONSUMER_KEY,
                    client_secret=Config.ETRADE_CONSUMER_SECRET,
                    resource_owner_key=self.access_token,
                    resource_owner_secret=self.access_token_secret
                )
                
                # Test the token by making a simple API call
                if self._test_token():
                    logger.info("eTrade API authentication successful (from token file)")
                    return True
                else:
                    logger.warning("Token file exists but token is expired or invalid")
                    return False
            else:
                # No token file - user needs to authenticate via Settings tab
                logger.warning("No eTrade token file found - authentication required")
                logger.warning("Please go to Settings tab and click 'Authenticate with eTrade'")
                return False
            
        except Exception as e:
            logger.error(f"eTrade authentication failed: {e}")
            logger.error("Make sure ETRADE_CONSUMER_KEY and ETRADE_CONSUMER_SECRET are set correctly")
            return False
    
    def _test_token(self) -> bool:
        """
        Test if the current access token is valid by making a simple API call.
        
        Returns:
            True if token is valid, False otherwise
        """
        try:
            # Try to list accounts - simple API call to test authentication
            url = f"{self.base_url}/v1/accounts/list"
            response = self.oauth_session.get(url)
            
            if response.status_code == 200:
                logger.debug("Token validation successful")
                return True
            elif response.status_code == 401:
                logger.debug("Token validation failed - 401 Unauthorized")
                return False
            else:
                logger.warning(f"Token validation returned unexpected status: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Token validation error: {e}")
            return False
    
    def get_oauth_url(self) -> tuple[str, str, str]:
        """
        Step 1 of OAuth 1.0a: Get request token and authorization URL.
        
        Returns:
            Tuple of (authorization_url, request_token, request_token_secret)
        
        Raises:
            Exception if request token retrieval fails
        """
        try:
            # Create OAuth session for getting request token
            oauth = OAuth1Session(
                Config.ETRADE_CONSUMER_KEY,
                client_secret=Config.ETRADE_CONSUMER_SECRET,
                callback_uri='oob'  # Out-of-band (manual verification code entry)
            )
            
            # Get request token
            request_token_url = f"{self.base_url}/oauth/request_token"
            logger.info(f"Requesting OAuth token from {request_token_url}")
            
            response = oauth.fetch_request_token(request_token_url)
            
            request_token = response.get('oauth_token')
            request_token_secret = response.get('oauth_token_secret')
            
            if not request_token or not request_token_secret:
                raise ValueError("Failed to get request token from eTrade")
            
            logger.info("Request token obtained successfully")
            logger.debug(f"Request token: {request_token[:20]}...")
            
            # Build authorization URL
            # Note: The authorization URL is ALWAYS us.etrade.com regardless of sandbox/production
            # This is where the user logs in - the sandbox vs production only affects API calls
            authorize_url = "https://us.etrade.com/e/t/etws/authorize"
            authorization_url = f"{authorize_url}?key={Config.ETRADE_CONSUMER_KEY}&token={request_token}"
            
            logger.info("Authorization URL generated")
            logger.debug(f"Authorization URL: {authorization_url}")
            
            return authorization_url, request_token, request_token_secret
            
        except Exception as e:
            logger.error(f"Failed to get OAuth URL: {e}")
            raise
    
    def complete_oauth_flow(self, request_token: str, request_token_secret: str, 
                           verification_code: str) -> bool:
        """
        Step 3 of OAuth 1.0a: Exchange verification code for access token.
        
        Args:
            request_token: Request token from get_oauth_url()
            request_token_secret: Request token secret from get_oauth_url()
            verification_code: Verification code provided by user after authorization
        
        Returns:
            True if successful, False otherwise
        
        Note: Works in paper trading mode (authentication is real, only orders are simulated)
        """
        if self.paper_trading:
            logger.info("Paper trading mode - authentication is real, orders will be simulated")
            # Continue with authentication - don't return early
        
        try:
            # Delete existing token file (ensure fresh start)
            if self.token_path.exists():
                logger.info(f"Deleting existing token file: {self.token_path}")
                self.token_path.unlink()
            
            # Create OAuth session with request token
            oauth = OAuth1Session(
                Config.ETRADE_CONSUMER_KEY,
                client_secret=Config.ETRADE_CONSUMER_SECRET,
                resource_owner_key=request_token,
                resource_owner_secret=request_token_secret,
                verifier=verification_code
            )
            
            # Exchange for access token
            access_token_url = f"{self.base_url}/oauth/access_token"
            logger.info(f"Exchanging verification code for access token...")
            logger.debug(f"Access token URL: {access_token_url}")
            logger.debug(f"Request token (first 20 chars): {request_token[:20]}...")
            logger.debug(f"Verification code: {verification_code}")
            
            response = oauth.fetch_access_token(access_token_url)
            
            self.access_token = response.get('oauth_token')
            self.access_token_secret = response.get('oauth_token_secret')
            
            if not self.access_token or not self.access_token_secret:
                raise ValueError("Failed to get access token from eTrade")
            
            logger.info("Access token obtained successfully")
            
            # Save token to file
            token_data = {
                'access_token': self.access_token,
                'access_token_secret': self.access_token_secret,
                'creation_timestamp': time.time(),
                'sandbox': self.sandbox
            }
            
            with open(self.token_path, 'w') as f:
                json.dump(token_data, f, indent=2)
            
            logger.info(f"Token saved to {self.token_path}")
            
            # Create OAuth session for API calls
            self.oauth_session = OAuth1Session(
                Config.ETRADE_CONSUMER_KEY,
                client_secret=Config.ETRADE_CONSUMER_SECRET,
                resource_owner_key=self.access_token,
                resource_owner_secret=self.access_token_secret
            )
            
            logger.info("eTrade authentication successful")
            return True
            
        except Exception as e:
            logger.error(f"OAuth flow completion failed: {e}")
            logger.exception("Full traceback:")
            raise
    
    def get_token_expiry(self) -> Optional[str]:
        """
        Get the access token expiration date.
        
        eTrade tokens expire at midnight Eastern Time.
        
        Returns:
            ISO format date string or None if not available
        
        Note: Returns expiry info even in paper trading mode, since authentication is real.
        """
        # Don't return early for paper_trading - authentication is real even in paper mode
        # Paper trading only affects order submission, not authentication
        
        try:
            if not self.token_path.exists():
                return None
            
            with open(self.token_path, 'r') as f:
                token_data = json.load(f)
            
            # eTrade tokens expire at midnight ET
            creation_time = token_data.get('creation_timestamp')
            if creation_time:
                from datetime import datetime, timedelta
                import pytz
                
                # Get Eastern timezone
                eastern = pytz.timezone('US/Eastern')
                
                # Get creation time in Eastern
                creation_dt = datetime.fromtimestamp(creation_time, tz=pytz.UTC)
                creation_et = creation_dt.astimezone(eastern)
                
                # Calculate next midnight Eastern
                next_midnight = creation_et.replace(
                    hour=0, minute=0, second=0, microsecond=0
                ) + timedelta(days=1)
                
                return next_midnight.isoformat()
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get token expiry: {e}")
            return None
    
    def renew_access_token(self) -> bool:
        """
        Renew the access token if it has been inactive for 2+ hours.
        
        Note: This doesn't return a new token, just reactivates the existing one.
        Works even in paper trading mode (authentication is real, only orders are simulated).
        
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.oauth_session:
                logger.error("No OAuth session available for token renewal")
                return False
            
            renew_url = f"{self.base_url}/oauth/renew_access_token"
            logger.info("Renewing eTrade access token...")
            
            response = self.oauth_session.get(renew_url)
            
            if response.status_code == 200:
                logger.info("Access token renewed successfully")
                return True
            else:
                logger.error(f"Token renewal failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Token renewal error: {e}")
            return False
    
    def revoke_access_token(self) -> bool:
        """
        Revoke the current access token.
        
        Works even in paper trading mode (authentication is real, only orders are simulated).
        
        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.oauth_session:
                logger.warning("No OAuth session to revoke")
                return True
            
            revoke_url = f"{self.base_url}/oauth/revoke_access_token"
            logger.info("Revoking eTrade access token...")
            
            response = self.oauth_session.get(revoke_url)
            
            if response.status_code == 200:
                logger.info("Access token revoked successfully")
                
                # Delete token file
                if self.token_path.exists():
                    self.token_path.unlink()
                    logger.info("Token file deleted")
                
                self.oauth_session = None
                self.access_token = None
                self.access_token_secret = None
                
                return True
            else:
                logger.error(f"Token revocation failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Token revocation error: {e}")
            return False
    
    def list_accounts(self) -> List[Dict[str, Any]]:
        """
        List all eTrade accounts.
        
        Returns:
            List of account information dictionaries
        """
        if self.paper_trading:
            logger.info("Paper trading mode - returning mock accounts")
            return [{'accountId': 'MOCK-123', 'accountDesc': 'Mock Account'}]
        
        try:
            if not self.oauth_session:
                logger.error("Not authenticated - call authenticate() first")
                return []
            
            url = f"{self.base_url}/v1/accounts/list"
            response = self.oauth_session.get(url)
            
            if response.status_code == 200:
                data = response.json()
                accounts = data.get('AccountListResponse', {}).get('Accounts', {}).get('Account', [])
                logger.info(f"Retrieved {len(accounts)} eTrade accounts")
                return accounts
            else:
                logger.error(f"Failed to list accounts: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Error listing accounts: {e}")
            return []
    
    def submit_orders(self, orders: List[Order]) -> Dict[str, Any]:
        """
        Submit orders to eTrade.
        
        Args:
            orders: List of validated Order objects
        
        Returns:
            Dictionary with submission results
        
        Raises:
            Exception: If submission fails
        """
        if self.paper_trading:
            return self._simulate_orders(orders)
        
        # TODO: Implement actual order submission
        # This will be implemented in a future phase
        raise NotImplementedError("eTrade order submission not yet implemented")
    
    def _simulate_orders(self, orders: List[Order]) -> Dict[str, Any]:
        """
        Simulate order submission for paper trading.
        
        Args:
            orders: List of orders to simulate
        
        Returns:
            Simulated response
        """
        logger.warning("SIMULATING ETRADE ORDER SUBMISSION (Paper Trading Mode)")
        logger.info("NOTE: All validation will run, but no actual API calls will be made")
        
        results = []
        
        for idx, order in enumerate(orders, 1):
            try:
                # Validate account hash exists
                account_hash = get_etrade_account_hash(order.account)
                if not account_hash:
                    error_msg = f"No eTrade account hash found for account: {order.account}"
                    logger.error(error_msg)
                    results.append({
                        'order': order,
                        'order_id': None,
                        'status': 'FAILED',
                        'error': error_msg
                    })
                    continue
                
                logger.info(
                    f"  ✓ [{idx}] {order.action} {order.quantity} {order.symbol} "
                    f"in {order.account} ({order.order_type} @ {order.duration})"
                )
                logger.debug(f"     eTrade account hash: {account_hash[:8]}...")
                
                # Simulate successful submission
                results.append({
                    'order': order,
                    'order_id': f'ETRADE-SIM-{idx:04d}',
                    'status': 'SIMULATED',
                })
                
            except Exception as e:
                logger.error(f"  ✗ [{idx}] Order validation failed: {e}")
                results.append({
                    'order': order,
                    'order_id': None,
                    'status': 'FAILED',
                    'error': str(e)
                })
        
        success_count = sum(1 for r in results if r['status'] == 'SIMULATED')
        
        if success_count == len(orders):
            logger.info(f"✓ All {len(orders)} eTrade orders validated successfully (paper trading)")
        else:
            logger.warning(f"⚠ Only {success_count}/{len(orders)} eTrade orders validated successfully")
        
        return {
            'status': 'simulated' if success_count == len(orders) else 'partial_simulated',
            'orders_submitted': success_count,
            'message': 'Paper trading mode - validation passed, no actual orders placed',
            'results': results
        }

