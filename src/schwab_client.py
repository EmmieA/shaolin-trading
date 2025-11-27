"""
Schwab API client wrapper.
"""
import os
from typing import List, Dict, Any, Optional
from pathlib import Path
from loguru import logger
import schwab
from schwab import auth

from src.utils.validator import Order
from config import Config


class Schwab401Error(Exception):
    """Exception raised when Schwab API returns 401 Unauthorized."""
    pass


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
        self.token_path = Path("tokens") / "schwab_token.json"
        self.token_path.parent.mkdir(exist_ok=True)
        
        logger.info(f"Initializing Schwab client (paper_trading={self.paper_trading})")
    
    def authenticate(self):
        """
        Authenticate with Schwab API using OAuth2 flow.
        
        If token file exists, loads from file.
        Otherwise, returns False (user should authenticate via Settings tab).
        
        IMPORTANT: This method will NOT trigger interactive OAuth flows.
        If the token is expired or invalid, it returns False and the user
        must re-authenticate via the Settings tab.
        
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
                logger.info(f"Loading Schwab token from {self.token_path}")
                
                # Prevent schwab-py from triggering interactive OAuth flows
                # by catching any exceptions that occur during token loading
                try:
                    # Load client with automatic token refresh enabled
                    # The asyncio=False parameter ensures token refresh happens automatically
                    self.client = auth.client_from_token_file(
                        token_path=str(self.token_path),
                        api_key=Config.SCHWAB_API_KEY,
                        app_secret=Config.SCHWAB_API_SECRET,
                        asyncio=False  # Enables automatic token refresh
                    )
                    logger.info("Schwab API authentication successful (from token file)")
                    logger.info("Access token auto-refresh enabled (30-minute access tokens will refresh automatically)")
                    
                    # CRITICAL: Make a test API call to ensure token is valid
                    # If the access token is expired, this will fail and trigger manual refresh
                    logger.info("Validating token with test API call...")
                    try:
                        # Get user preferences as a lightweight test call
                        test_response = self.client.get_user_preference()
                        if test_response.status_code != 200:
                            raise Exception(f"Token validation failed: HTTP {test_response.status_code}")
                        logger.info("✓ Token validated successfully")
                    except Exception as validation_error:
                        # Token is expired - need to refresh
                        logger.warning(f"Token validation failed: {validation_error}")
                        raise  # This will trigger the manual refresh in the except block below
                    
                    return True
                except Exception as token_error:
                    # Token load failed - this often means the access token is expired
                    # Try to refresh the token manually before giving up
                    logger.warning(f"Token file load failed: {token_error}")
                    logger.warning(f"Token error type: {type(token_error).__name__}")
                    logger.info("Attempting to refresh token manually...")
                    
                    try:
                        # Manually refresh the token
                        self._manual_token_refresh()
                        logger.info("Token file updated - attempting to load client...")
                        
                        # Now try loading the client again with the refreshed token
                        self.client = auth.client_from_token_file(
                            token_path=str(self.token_path),
                            api_key=Config.SCHWAB_API_KEY,
                            app_secret=Config.SCHWAB_API_SECRET,
                            asyncio=False
                        )
                        logger.info("✓ Token refreshed successfully - authentication complete")
                        logger.info(f"Client initialized: {self.client is not None}")
                        return True
                    except Exception as refresh_error:
                        # Refresh failed - token is truly expired (7 days)
                        logger.error(f"Token refresh failed: {refresh_error}")
                        logger.error(f"Refresh error type: {type(refresh_error).__name__}")
                        logger.warning("Refresh token expired - please re-authenticate via Settings tab")
                        logger.warning(f"self.client state: {self.client is not None if hasattr(self, 'client') else 'Not set'}")
                        self.client = None
                        return False
            else:
                # No token file - user needs to authenticate via Settings tab
                logger.warning("No token file found - authentication required")
                logger.warning("Please go to Settings tab and click 'Re-authenticate with Schwab'")
                self.client = None
                return False
            
        except Exception as e:
            logger.error(f"Schwab authentication failed: {e}")
            logger.error("Make sure SCHWAB_API_KEY and SCHWAB_API_SECRET are set correctly")
            self.client = None
            return False
    
    def diagnose_auth_state(self) -> Dict[str, Any]:
        """
        Diagnose current authentication state for debugging.
        
        Returns:
            Dictionary with diagnostic information
        """
        diag = {
            'client_exists': self.client is not None,
            'token_file_exists': self.token_path.exists(),
            'paper_trading': self.paper_trading
        }
        
        if self.token_path.exists():
            try:
                import json
                import time
                with open(self.token_path, 'r') as f:
                    token_data = json.load(f)
                
                creation_time = token_data.get('creation_timestamp', 0)
                token_age_minutes = (time.time() - creation_time) / 60
                
                diag['token_age_minutes'] = token_age_minutes
                diag['has_access_token'] = 'access_token' in token_data.get('token', {})
                diag['has_refresh_token'] = 'refresh_token' in token_data.get('token', {})
                diag['expires_in'] = token_data.get('token', {}).get('expires_in', 'unknown')
                
            except Exception as e:
                diag['token_read_error'] = str(e)
        
        logger.info(f"Auth diagnostic: {diag}")
        return diag
    
    def get_token_expiry(self) -> Optional[str]:
        """
        Get the refresh token expiration date.
        
        Returns:
            ISO format date string or None if not available
        
        Note: Returns token info even in paper trading mode
        """
        # Return token info even in paper trading mode (authentication is real)
        
        try:
            if not self.token_path.exists():
                return None
            
            import json
            with open(self.token_path, 'r') as f:
                token_data = json.load(f)
            
            # Schwab tokens expire in 7 days
            # Look for creation_timestamp or use file modification time
            creation_time = token_data.get('creation_timestamp')
            if creation_time:
                from datetime import datetime, timedelta
                expiry = datetime.fromtimestamp(creation_time) + timedelta(days=7)
                return expiry.isoformat()
            
            # Fallback to file modification time
            import os
            from datetime import datetime, timedelta
            mtime = os.path.getmtime(self.token_path)
            expiry = datetime.fromtimestamp(mtime) + timedelta(days=7)
            return expiry.isoformat()
            
        except Exception as e:
            logger.error(f"Failed to get token expiry: {e}")
            return None
    
    def get_oauth_url(self) -> str:
        """
        Generate OAuth authorization URL for manual authentication.
        
        Returns:
            OAuth URL to display to user
        """
        import urllib.parse
        import secrets
        
        # Generate state parameter for security
        state = secrets.token_urlsafe(16)
        
        # Build OAuth URL
        params = {
            'response_type': 'code',
            'client_id': Config.SCHWAB_API_KEY,
            'redirect_uri': Config.SCHWAB_CALLBACK_URL,
            'state': state
        }
        
        oauth_url = f"https://api.schwabapi.com/v1/oauth/authorize?{urllib.parse.urlencode(params)}"
        
        logger.debug(f"Generated OAuth URL with state: {state}")
        return oauth_url
    
    def complete_oauth_flow(self, callback_url: str) -> bool:
        """
        Complete OAuth flow using the callback URL from the browser.
        
        Args:
            callback_url: The full redirect URL from browser (contains auth code)
        
        Returns:
            True if successful, False otherwise
        
        Note: Works in paper trading mode (authentication is real, only orders are simulated)
        """
        if self.paper_trading:
            logger.info("Paper trading mode - authentication is real, orders will be simulated")
            # Continue with authentication - don't return early
        
        try:
            import urllib.parse
            
            # Delete existing token file (ensure fresh start)
            if self.token_path.exists():
                logger.info(f"Deleting existing token file: {self.token_path}")
                try:
                    self.token_path.unlink()
                    logger.info("Token file deleted successfully")
                except Exception as del_err:
                    logger.warning(f"Could not delete token file: {del_err}")
            
            # Parse callback URL to extract auth code
            parsed = urllib.parse.urlparse(callback_url)
            params = urllib.parse.parse_qs(parsed.query)
            
            if 'code' not in params:
                raise ValueError("No authorization code found in callback URL")
            
            auth_code = params['code'][0]
            logger.info(f"Extracted authorization code from callback URL")
            
            # Exchange auth code for token
            # Note: schwab-py doesn't have a direct method for this, so we use the
            # token exchange functionality embedded in client_from_manual_flow
            # but we'll manually exchange the token using requests
            logger.info("Exchanging authorization code for access token...")
            
            import requests
            import json
            
            # Exchange authorization code for access/refresh tokens
            token_url = "https://api.schwabapi.com/v1/oauth/token"
            
            token_data = {
                'grant_type': 'authorization_code',
                'code': auth_code,
                'redirect_uri': Config.SCHWAB_CALLBACK_URL
            }
            
            # Use basic auth with API key and secret
            import base64
            credentials = f"{Config.SCHWAB_API_KEY}:{Config.SCHWAB_API_SECRET}"
            encoded_credentials = base64.b64encode(credentials.encode()).decode()
            
            headers = {
                'Authorization': f'Basic {encoded_credentials}',
                'Content-Type': 'application/x-www-form-urlencoded'
            }
            
            response = requests.post(token_url, data=token_data, headers=headers)
            
            if response.status_code != 200:
                raise Exception(f"Token exchange failed: {response.status_code} - {response.text}")
            
            token_response = response.json()
            logger.debug(f"Token response keys: {list(token_response.keys())}")
            
            # schwab-py expects the token file to have a 'token' key containing the OAuth response
            # and a 'creation_timestamp' for tracking when it was created
            import time
            token_dict = {
                'token': token_response,  # The entire OAuth token response goes here
                'creation_timestamp': time.time()
            }
            
            with open(self.token_path, 'w') as f:
                json.dump(token_dict, f, indent=2)
            
            logger.info(f"Token saved to {self.token_path}")
            
            # Now load the client from the token file
            logger.info("Loading Schwab client from saved token...")
            try:
                self.client = auth.client_from_token_file(
                    token_path=str(self.token_path),
                    api_key=Config.SCHWAB_API_KEY,
                    app_secret=Config.SCHWAB_API_SECRET
                )
                logger.info(f"Authentication successful (token saved to {self.token_path})")
                return True
            except KeyError as ke:
                logger.error(f"Token file missing required field: {ke}")
                logger.error(f"Token file content may be invalid. Check {self.token_path}")
                raise Exception(f"Invalid token format: missing field {ke}")
            
        except Exception as e:
            logger.error(f"OAuth flow completion failed: {e}")
            logger.exception("Full traceback:")
            raise
    
    def force_reauthenticate(self):
        """
        Force re-authentication by deleting token and running OAuth flow.
        This is useful when the refresh token expires.
        
        NOTE: This method is for command-line use only. GUI apps should use
        get_oauth_url() and complete_oauth_flow() instead.
        
        Note: Works in paper trading mode (authentication is real, only orders are simulated)
        """
        if self.paper_trading:
            logger.info("Paper trading mode - authentication is real, orders will be simulated")
            # Continue with authentication - don't return early
        
        try:
            # Delete existing token
            if self.token_path.exists():
                logger.info(f"Deleting existing token file: {self.token_path}")
                self.token_path.unlink()
            
            # Run authentication flow (command-line only)
            logger.info("Initiating OAuth flow for re-authentication...")
            logger.warning("A browser window will open for Schwab authentication...")
            
            self.client = auth.client_from_manual_flow(
                api_key=Config.SCHWAB_API_KEY,
                app_secret=Config.SCHWAB_API_SECRET,
                callback_url=Config.SCHWAB_CALLBACK_URL,
                token_path=str(self.token_path)
            )
            logger.info(f"Re-authentication successful (token saved to {self.token_path})")
            return True
            
        except Exception as e:
            logger.error(f"Re-authentication failed: {e}")
            raise
    
    def _manual_token_refresh(self):
        """
        Manually refresh the token without requiring an existing client.
        Used during authentication startup when client load fails.
        
        Raises:
            Exception: If refresh fails
        """
        if not self.token_path.exists():
            raise Exception("No token file found")
        
        try:
            import json
            import time
            import base64
            import requests
            
            with open(self.token_path, 'r') as f:
                token_data = json.load(f)
            
            # Get refresh token
            refresh_token = token_data.get('token', {}).get('refresh_token')
            if not refresh_token:
                raise Exception("No refresh token available in token file")
            
            logger.info("Refreshing access token using refresh token...")
            
            # Call Schwab OAuth API to refresh
            credentials = f"{Config.SCHWAB_API_KEY}:{Config.SCHWAB_API_SECRET}"
            encoded_creds = base64.b64encode(credentials.encode()).decode()
            
            response = requests.post(
                "https://api.schwabapi.com/v1/oauth/token",
                headers={
                    'Authorization': f'Basic {encoded_creds}',
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                data={
                    'grant_type': 'refresh_token',
                    'refresh_token': refresh_token
                },
                timeout=10
            )
            
            logger.info(f"Schwab token refresh response: HTTP {response.status_code}")
            
            if response.status_code != 200:
                logger.error(f"Manual token refresh FAILED with status: {response.status_code}")
                logger.error(f"Schwab response body: {response.text}")
                try:
                    error_details = response.json()
                    logger.error(f"Schwab error JSON: {error_details}")
                except:
                    pass
                raise Exception(f"Token refresh failed: {response.status_code} - {response.text}")
            
            new_token = response.json()
            
            # CRITICAL: Preserve old refresh_token if not returned
            if 'refresh_token' not in new_token:
                new_token['refresh_token'] = refresh_token
                logger.debug("Preserved refresh_token (not returned by Schwab)")
            
            # Update token file
            token_data['token'] = new_token
            token_data['creation_timestamp'] = time.time()
            
            with open(self.token_path, 'w') as f:
                json.dump(token_data, f, indent=2)
            
            logger.info("✓ Access token refreshed successfully")
            
        except Exception as e:
            logger.error(f"Manual token refresh failed: {e}")
            raise
    
    def _refresh_token_if_needed(self):
        """
        Check token age and refresh if expired.
        CRITICAL: Preserves refresh_token when Schwab doesn't return a new one.
        """
        if not self.client:
            logger.warning("Cannot refresh token - client is None")
            return
        
        if not self.token_path.exists():
            logger.warning(f"Cannot refresh token - token file not found: {self.token_path}")
            return
        
        try:
            import json
            import time
            import base64
            import requests
            
            with open(self.token_path, 'r') as f:
                token_data = json.load(f)
            
            # Check token age (access tokens last 30 minutes = 1800 seconds)
            creation_time = token_data.get('creation_timestamp', 0)
            token_age = time.time() - creation_time
            expires_in = token_data.get('token', {}).get('expires_in', 1800)
            
            # Log current token state
            logger.debug(f"Token age check: {token_age/60:.1f} min old, expires_in={expires_in}s, threshold={(expires_in-300)/60:.1f}min")
            
            # Refresh if token is within 5 minutes of expiry
            if token_age < (expires_in - 300):
                logger.debug(f"Token is fresh ({token_age/60:.1f} min old, expires in {(expires_in - token_age)/60:.1f} min)")
                return
            
            logger.info(f"Token needs refresh: {token_age/60:.1f} min old (threshold: {(expires_in-300)/60:.1f} min)")
            
            # Get refresh token
            refresh_token = token_data.get('token', {}).get('refresh_token')
            if not refresh_token:
                raise Schwab401Error("No refresh token available")
            
            # Call Schwab OAuth API to refresh
            credentials = f"{Config.SCHWAB_API_KEY}:{Config.SCHWAB_API_SECRET}"
            encoded_creds = base64.b64encode(credentials.encode()).decode()
            
            response = requests.post(
                "https://api.schwabapi.com/v1/oauth/token",
                headers={
                    'Authorization': f'Basic {encoded_creds}',
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                data={
                    'grant_type': 'refresh_token',
                    'refresh_token': refresh_token
                }
            )
            
            if response.status_code != 200:
                logger.error(f"Token refresh failed with status: {response.status_code}")
                logger.error(f"Schwab response: {response.text}")
                try:
                    error_json = response.json()
                    logger.error(f"Schwab error details: {error_json}")
                except:
                    pass
                raise Schwab401Error(f"Failed to refresh token (HTTP {response.status_code}) - please re-authenticate")
            
            new_token = response.json()
            
            # CRITICAL FIX: Preserve old refresh_token if not returned
            # (discovered from Schwab-API-OAuth-Manager reference implementation)
            if 'refresh_token' not in new_token:
                new_token['refresh_token'] = refresh_token
                logger.info("Preserved refresh_token (not returned by Schwab)")
            
            # Update token file
            token_data['token'] = new_token
            token_data['creation_timestamp'] = time.time()
            
            with open(self.token_path, 'w') as f:
                json.dump(token_data, f, indent=2)
            
            # Reload client with refreshed token
            self.client = auth.client_from_token_file(
                token_path=str(self.token_path),
                api_key=Config.SCHWAB_API_KEY,
                app_secret=Config.SCHWAB_API_SECRET,
                asyncio=False
            )
            
            logger.info("✓ Token refreshed successfully")
            
        except Schwab401Error:
            raise
        except Exception as e:
            logger.error(f"Token refresh error: {e}")
            raise Schwab401Error(f"Token refresh failed: {e}")
    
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
        
        # NOTE: Token refresh is handled automatically by schwab-py (asyncio=False)
        # No manual refresh needed - the library refreshes on 401 errors automatically
        
        try:
            results = []
            
            for order in orders:
                # Get account hash for this account
                account_hash = get_account_hash(order.account)
                if not account_hash:
                    error_msg = f"No account hash found for account: {order.account}"
                    logger.error(error_msg)
                    raise ValueError(error_msg)
                
                # Build Schwab order spec
                order_spec = self._build_order_spec(order)
                
                logger.info(
                    f"Submitting order: {order.action} {order.quantity} {order.symbol} "
                    f"in {order.account} ({order.order_type} @ {order.duration})"
                )
                
                # Submit order to Schwab
                response = self.client.place_order(
                    account_hash=account_hash,
                    order_spec=order_spec
                )
                
                # Extract order ID from response headers
                order_id = None
                if response.status_code == 201:  # Created
                    location = response.headers.get('Location', '')
                    if location:
                        # Extract order ID from location header
                        order_id = location.split('/')[-1]
                    
                    logger.info(f"Order submitted successfully - Order ID: {order_id}")
                    results.append({
                        'order': order,
                        'order_id': order_id,
                        'status': 'SUBMITTED',
                        'response_code': response.status_code
                    })
                else:
                    # Check for 401 authentication error
                    if response.status_code == 401:
                        logger.error("Order submission failed - 401 Unauthorized (token expired)")
                        raise Schwab401Error("Authentication token expired. Please re-authenticate.")
                    
                    logger.error(f"Order submission failed - Status: {response.status_code}")
                    results.append({
                        'order': order,
                        'order_id': None,
                        'status': 'FAILED',
                        'response_code': response.status_code,
                        'error': response.text
                    })
            
            success_count = sum(1 for r in results if r['status'] == 'SUBMITTED')
            logger.info(f"Successfully submitted {success_count}/{len(orders)} orders to Schwab")
            
            return {
                'status': 'success' if success_count == len(orders) else 'partial',
                'orders_submitted': success_count,
                'results': results
            }
            
        except Exception as e:
            logger.exception(f"Order submission failed: {e}")
            raise
    
    def _simulate_orders(self, orders: List[Order]) -> Dict[str, Any]:
        """
        Simulate order submission for paper trading.
        
        This validates everything (account hashes, order specs, etc.) 
        without actually sending to Schwab - perfect for testing!
        
        Args:
            orders: List of orders to simulate
        
        Returns:
            Simulated response
        """
        logger.warning("SIMULATING ORDER SUBMISSION (Paper Trading Mode)")
        logger.info("NOTE: All validation will run, but no actual API calls will be made")
        
        results = []
        
        for idx, order in enumerate(orders, 1):
            try:
                # Validate account hash exists
                account_hash = get_account_hash(order.account)
                if not account_hash:
                    error_msg = f"No account hash found for account: {order.account}"
                    logger.error(error_msg)
                    results.append({
                        'order': order,
                        'order_id': None,
                        'status': 'FAILED',
                        'error': error_msg
                    })
                    continue
                
                # Build and validate order spec (this catches missing prices, etc.)
                order_spec = self._build_order_spec(order)
                
                logger.info(
                    f"  ✓ [{idx}] {order.action} {order.quantity} {order.symbol} "
                    f"in {order.account} ({order.order_type} @ {order.duration})"
                )
                logger.debug(f"     Account hash: {account_hash[:8]}...")
                logger.debug(f"     Order spec validated: {order_spec}")
                
                # Simulate successful submission
                results.append({
                    'order': order,
                    'order_id': f'SIM-{idx:04d}',
                    'status': 'SIMULATED',
                    'order_spec': order_spec  # Include the validated spec
                })
                
            except Exception as e:
                # This will catch validation errors (missing prices, etc.)
                logger.error(f"  ✗ [{idx}] Order validation failed: {e}")
                results.append({
                    'order': order,
                    'order_id': None,
                    'status': 'FAILED',
                    'error': str(e)
                })
        
        success_count = sum(1 for r in results if r['status'] == 'SIMULATED')
        
        if success_count == len(orders):
            logger.info(f"✓ All {len(orders)} orders validated successfully (paper trading)")
        else:
            logger.warning(f"⚠ Only {success_count}/{len(orders)} orders validated successfully")
        
        return {
            'status': 'simulated' if success_count == len(orders) else 'partial_simulated',
            'orders_submitted': success_count,
            'message': 'Paper trading mode - validation passed, no actual orders placed',
            'results': results
        }
    
    def _build_order_spec(self, order: Order) -> Dict[str, Any]:
        """
        Build order specification for Schwab API.
        
        Args:
            order: Order object
        
        Returns:
            Schwab API-compatible order specification
        """
        from schwab.orders.equities import equity_buy_market, equity_buy_limit, equity_sell_market, equity_sell_limit
        from schwab.orders.common import Duration, Session, OrderType
        
        # Map duration string to schwab-py Duration enum
        duration_map = {
            'DAY': Duration.DAY,
            'GTC': Duration.GOOD_TILL_CANCEL,
            'GTC_EXT': Duration.GOOD_TILL_CANCEL,  # Extended hours
            'EXT': Duration.DAY,  # Extended session
            'EXTO': Duration.DAY,  # Extended session only
            'GTC_EXTO': Duration.GOOD_TILL_CANCEL,  # GTC extended only
            'AM': Duration.DAY,  # AM session
            'PM': Duration.DAY,  # PM session
        }
        
        duration = duration_map.get(order.duration, Duration.DAY)
        
        # Build order based on type and action
        order_spec = None
        
        if order.order_type == 'MARKET':
            if order.action == 'BUY':
                order_spec = equity_buy_market(order.symbol, order.quantity)
            else:  # SELL
                order_spec = equity_sell_market(order.symbol, order.quantity)
            
            # Set duration and session for MARKET orders
            order_spec.set_duration(duration)
            if order.duration in ['GTC_EXT', 'EXT', 'EXTO', 'GTC_EXTO']:
                order_spec.set_session(Session.SEAMLESS)  # Extended hours
            elif order.duration == 'AM':
                order_spec.set_session(Session.AM)
            elif order.duration == 'PM':
                order_spec.set_session(Session.PM)
            else:
                order_spec.set_session(Session.NORMAL)
                
        elif order.order_type == 'LIMIT':
            if not order.limit_price:
                raise ValueError(f"LIMIT order requires limit_price for {order.symbol}")
            
            # Convert limit_price to string (schwab-py requirement)
            limit_price_str = f"{order.limit_price:.2f}"
            
            if order.action == 'BUY':
                order_spec = equity_buy_limit(order.symbol, order.quantity, limit_price_str)
            else:  # SELL
                order_spec = equity_sell_limit(order.symbol, order.quantity, limit_price_str)
            
            # Set duration and session for LIMIT orders
            order_spec.set_duration(duration)
            if order.duration in ['GTC_EXT', 'EXT', 'EXTO', 'GTC_EXTO']:
                order_spec.set_session(Session.SEAMLESS)  # Extended hours
            elif order.duration == 'AM':
                order_spec.set_session(Session.AM)
            elif order.duration == 'PM':
                order_spec.set_session(Session.PM)
            else:
                order_spec.set_session(Session.NORMAL)
        
        elif order.order_type == 'STOP':
            if not order.stop_price:
                raise ValueError(f"STOP order requires stop_price for {order.symbol}")
            
            # Determine session based on duration
            if order.duration in ['GTC_EXT', 'EXT', 'EXTO', 'GTC_EXTO']:
                session = 'SEAMLESS'  # Extended hours
            elif order.duration == 'AM':
                session = 'AM'
            elif order.duration == 'PM':
                session = 'PM'
            else:
                session = 'NORMAL'
            
            # Build stop order manually (prices as strings per schwab-py requirement)
            order_spec = {
                'orderType': 'STOP',
                'session': session,
                'duration': duration.value,
                'orderStrategyType': 'SINGLE',
                'stopPrice': f"{order.stop_price:.2f}",
                'orderLegCollection': [
                    {
                        'instruction': 'BUY' if order.action == 'BUY' else 'SELL',
                        'quantity': order.quantity,
                        'instrument': {
                            'symbol': order.symbol,
                            'assetType': 'EQUITY'
                        }
                    }
                ]
            }
            
        elif order.order_type == 'STOP_LIMIT':
            if not order.stop_price or not order.limit_price:
                raise ValueError(f"STOP_LIMIT order requires both stop_price and limit_price for {order.symbol}")
            
            # Determine session based on duration
            if order.duration in ['GTC_EXT', 'EXT', 'EXTO', 'GTC_EXTO']:
                session = 'SEAMLESS'  # Extended hours
            elif order.duration == 'AM':
                session = 'AM'
            elif order.duration == 'PM':
                session = 'PM'
            else:
                session = 'NORMAL'
            
            # Build stop-limit order manually (prices as strings per schwab-py requirement)
            order_spec = {
                'orderType': 'STOP_LIMIT',
                'session': session,
                'duration': duration.value,
                'orderStrategyType': 'SINGLE',
                'stopPrice': f"{order.stop_price:.2f}",
                'price': f"{order.limit_price:.2f}",
                'orderLegCollection': [
                    {
                        'instruction': 'BUY' if order.action == 'BUY' else 'SELL',
                        'quantity': order.quantity,
                        'instrument': {
                            'symbol': order.symbol,
                            'assetType': 'EQUITY'
                        }
                    }
                ]
            }
        else:
            raise ValueError(f"Unsupported order type: {order.order_type}")
        
        logger.info(f"Built order spec for {order.symbol}: type={order.order_type}, duration={order.duration} → {duration.value if hasattr(duration, 'value') else duration}")
        logger.debug(f"Full order spec: {order_spec}")
        return order_spec
    
    def get_account_info(self, account_hash: str) -> Dict[str, Any]:
        """
        Get account information from Schwab.
        
        Args:
            account_hash: Schwab account hash
        
        Returns:
            Account information
        """
        if self.paper_trading:
            return {'account_hash': account_hash, 'status': 'SIMULATED'}
        
        # NOTE: Token refresh is handled automatically by schwab-py (asyncio=False)
        
        try:
            response = self.client.get_account(
                account_hash=account_hash,
                fields=self.client.Account.Fields.POSITIONS
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get account info: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            return {}
    
    def get_quote(self, symbol: str) -> Dict[str, Any]:
        """
        Get current quote for a symbol from Schwab.
        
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
        
        # NOTE: Token refresh is handled automatically by schwab-py (asyncio=False)
        
        try:
            response = self.client.get_quote(symbol)
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get quote for {symbol}: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting quote for {symbol}: {e}")
            return {}
    
    def get_positions_for_symbol(self, symbol: str, account_names: List[str]) -> Dict[str, int]:
        """
        Get current positions for a specific symbol across multiple accounts.
        
        Args:
            symbol: Stock symbol to query
            account_names: List of account names to check
        
        Returns:
            Dictionary mapping account_name -> quantity
            Accounts with no position will have quantity=0
        """
        positions = {}
        
        if self.paper_trading:
            logger.info(f"PAPER TRADING - Simulating positions for {symbol}")
            # Return zero positions in paper trading mode
            for account_name in account_names:
                positions[account_name] = 0
            return positions
        
        # Check if client is initialized
        if not self.client:
            logger.error("Schwab client not initialized - cannot get positions")
            raise Exception("Schwab client not initialized. Please restart the application.")
        
        # NOTE: Token refresh is handled automatically by schwab-py (asyncio=False)
        
        for account_name in account_names:
            account_hash = get_account_hash(account_name)
            
            if not account_hash:
                logger.warning(f"No account hash for {account_name}, skipping")
                positions[account_name] = 0
                continue
            
            try:
                # Get account info with positions
                # NOTE: schwab-py (asyncio=False) automatically handles 401s and token refresh
                response = self.client.get_account(
                    account_hash=account_hash,
                    fields=self.client.Account.Fields.POSITIONS
                )
                
                # If we got here, schwab-py successfully handled any token refresh needed
                # Just check for success and parse the response
                if response.status_code == 200:
                    account_data = response.json()
                    
                    # Navigate the Schwab API response structure
                    # Typical structure: {"securitiesAccount": {"positions": [...]}}
                    securities_account = account_data.get('securitiesAccount', {})
                    positions_list = securities_account.get('positions', [])
                    
                    # Find the position for this symbol
                    quantity = 0
                    for position in positions_list:
                        instrument = position.get('instrument', {})
                        pos_symbol = instrument.get('symbol', '')
                        
                        if pos_symbol.upper() == symbol.upper():
                            # Get the quantity (longQuantity for long positions)
                            quantity = int(position.get('longQuantity', 0))
                            break
                    
                    positions[account_name] = quantity
                    logger.debug(f"{account_name}: {symbol} = {quantity} shares")
                else:
                    # Log non-200 responses (401s should be auto-handled by schwab-py)
                    logger.warning(f"Unexpected status {response.status_code} for {account_name}")
                    logger.warning(f"Response: {response.text if hasattr(response, 'text') else 'No response text'}")
                    positions[account_name] = 0
                    
            except Exception as e:
                logger.error(f"Error getting positions for {account_name}/{symbol}: {e}")
                logger.error(f"Exception type: {type(e).__name__}")
                positions[account_name] = 0
        
        return positions
    
    def validate_accounts(self, account_names: List[str]) -> bool:
        """
        Validate that accounts exist and are accessible via Schwab API.
        
        Args:
            account_names: List of account names to validate
        
        Returns:
            True if all accounts valid, False otherwise
        """
        if self.paper_trading:
            logger.info(f"Skipping account validation (paper trading): {account_names}")
            return True
        
        # NOTE: Token refresh is handled automatically by schwab-py (asyncio=False)
        
        try:
            # Get all account hashes
            for account_name in account_names:
                account_hash = get_account_hash(account_name)
                
                if not account_hash:
                    logger.error(f"No account hash configured for account: {account_name}")
                    logger.error(f"Add ACCOUNT_HASH_{account_name.upper()}=<hash> to .env file")
                    return False
                
                # Try to fetch account info to validate
                logger.info(f"Validating account: {account_name} (hash: {account_hash[:8]}...)")
                response = self.client.get_account(account_hash)
                
                if response.status_code != 200:
                    logger.error(f"Failed to validate account {account_name}: Status {response.status_code}")
                    return False
                
                logger.info(f"Account {account_name} validated successfully")
            
            return True
            
        except Exception as e:
            logger.error(f"Account validation failed: {e}")
            return False
    
    def cancel_order(self, account_name: str, order_id: str) -> bool:
        """
        Cancel a specific order via Schwab API.
        
        Args:
            account_name: Account name (e.g., "ORO", "M IRA")
            order_id: Schwab order ID to cancel
        
        Returns:
            True if successful, False otherwise
        """
        if self.paper_trading:
            logger.warning(f"PAPER TRADING: Would cancel order {order_id} in account {account_name}")
            return True
        
        # NOTE: Token refresh is handled automatically by schwab-py (asyncio=False)
        
        try:
            account_hash = get_account_hash(account_name)
            if not account_hash:
                logger.error(f"No account hash found for account: {account_name}")
                return False
            
            logger.info(f"Cancelling order {order_id} in account {account_name} (hash: {account_hash[:8]}...)")
            
            # Call Schwab API to cancel the order
            # schwab-py expects: cancel_order(order_id, account_hash) - order_id FIRST!
            response = self.client.cancel_order(order_id, account_hash)
            
            if response.status_code == 200:
                logger.info(f"✓ Order {order_id} cancelled successfully")
                return True
            elif response.status_code == 401:
                logger.error("Cancel order failed - 401 Unauthorized (token expired)")
                raise Schwab401Error("Authentication token expired. Please re-authenticate.")
            else:
                logger.error(f"Failed to cancel order {order_id} - Status: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return False
        
        except Schwab401Error:
            # Re-raise 401 errors so they can be handled by the caller
            raise
        except Exception as e:
            logger.error(f"Exception while cancelling order {order_id}: {e}")
            return False
    
    def get_order_status(self, account_name: str, order_id: str) -> Optional[Dict[str, Any]]:
        """
        Get current status and details of an order from Schwab API.
        
        Args:
            account_name: Account name (e.g., "ORO", "M IRA")
            order_id: Schwab order ID to retrieve
        
        Returns:
            Dictionary with order details including status, or None if failed
            
        Example return value:
            {
                'orderId': 1004757740290,
                'status': 'PENDING_ACTIVATION',  # or WORKING, FILLED, CANCELED, REJECTED, etc.
                'symbol': 'GOOG',
                'quantity': 1.0,
                'filledQuantity': 0.0,
                'remainingQuantity': 1.0,
                'orderType': 'LIMIT',
                'duration': 'GOOD_TILL_CANCEL',
                'price': 270.0,
                'cancelable': True,
                'editable': True,
                'enteredTime': '2025-11-22T00:47:15+0000',
                'closeTime': None
            }
        """
        if self.paper_trading:
            logger.debug(f"PAPER TRADING: Would fetch order {order_id} status (simulating as SUBMITTED)")
            return {
                'orderId': order_id,
                'status': 'QUEUED',  # Simulated status for paper trading
                'symbol': 'SIMULATED',
                'quantity': 0,
                'filledQuantity': 0,
                'remainingQuantity': 0
            }
        
        # NOTE: Token refresh is handled automatically by schwab-py (asyncio=False)
        
        try:
            account_hash = get_account_hash(account_name)
            if not account_hash:
                logger.error(f"No account hash found for account: {account_name}")
                return None
            
            logger.debug(f"Fetching order {order_id} status from Schwab (account: {account_name})")
            
            # Call Schwab API to get the order
            response = self.client.get_order(order_id, account_hash)
            
            if response.status_code == 200:
                order_data = response.json()
                
                # Extract key fields for easier access
                result = {
                    'orderId': order_data.get('orderId'),
                    'status': order_data.get('status'),
                    'quantity': order_data.get('quantity'),
                    'filledQuantity': order_data.get('filledQuantity', 0),
                    'remainingQuantity': order_data.get('remainingQuantity'),
                    'orderType': order_data.get('orderType'),
                    'duration': order_data.get('duration'),
                    'price': order_data.get('price'),
                    'stopPrice': order_data.get('stopPrice'),
                    'cancelable': order_data.get('cancelable', False),
                    'editable': order_data.get('editable', False),
                    'enteredTime': order_data.get('enteredTime'),
                    'closeTime': order_data.get('closeTime'),
                    'raw': order_data  # Keep full response for debugging
                }
                
                # Extract symbol from orderLegCollection
                leg_collection = order_data.get('orderLegCollection', [])
                if leg_collection:
                    instrument = leg_collection[0].get('instrument', {})
                    result['symbol'] = instrument.get('symbol')
                
                logger.debug(f"✓ Order {order_id} status: {result['status']}")
                return result
                
            elif response.status_code == 404:
                logger.warning(f"Order {order_id} not found on Schwab (404) - may have been deleted")
                return None
                
            elif response.status_code == 401:
                logger.error("Get order failed - 401 Unauthorized (token expired)")
                raise Schwab401Error("Authentication token expired. Please re-authenticate.")
                
            else:
                logger.error(f"Failed to get order {order_id} - Status: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return None
        
        except Schwab401Error:
            # Re-raise 401 errors so they can be handled by the caller
            raise
        except Exception as e:
            logger.error(f"Exception while getting order {order_id} status: {e}")
            return None