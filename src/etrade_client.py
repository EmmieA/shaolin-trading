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
        
        # Token validation cache (to avoid rate limiting)
        self._token_validated = False
        self._token_validation_time = 0
        
        # Rate limiting protection - track last API call time
        self._last_api_call_time = 0
        self._min_api_call_interval = 2.0  # Minimum 2 seconds between API calls
        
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
                logger.debug(f"Creating OAuth session with consumer key: {Config.ETRADE_CONSUMER_KEY[:20]}...")
                logger.debug(f"Using resource owner key (token): {self.access_token[:20]}...")
                
                self.oauth_session = OAuth1Session(
                    Config.ETRADE_CONSUMER_KEY,
                    client_secret=Config.ETRADE_CONSUMER_SECRET,
                    resource_owner_key=self.access_token,
                    resource_owner_secret=self.access_token_secret,
                    signature_method='HMAC-SHA1'
                )
                
                # Check if token was recently validated (avoid rate limiting)
                import time
                current_time = time.time()
                if self._token_validated and (current_time - self._token_validation_time) < 60:
                    logger.debug("Token recently validated, skipping test (rate limit protection)")
                    return True
                
                # Test the token by making a simple API call
                if self._test_token():
                    self._token_validated = True
                    self._token_validation_time = current_time
                    logger.info("eTrade API authentication successful (from token file)")
                    logger.debug(f"Authenticated with consumer key: {Config.ETRADE_CONSUMER_KEY[:20]}...")
                    return True
                else:
                    self._token_validated = False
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
    
    def _enforce_rate_limit(self):
        """
        Enforce rate limiting by ensuring minimum time between API calls.
        eTrade has strict rate limits, so we wait if needed.
        """
        import time
        current_time = time.time()
        time_since_last_call = current_time - self._last_api_call_time
        
        if time_since_last_call < self._min_api_call_interval:
            sleep_time = self._min_api_call_interval - time_since_last_call
            logger.debug(f"Rate limit protection: sleeping {sleep_time:.2f}s before API call")
            time.sleep(sleep_time)
        
        self._last_api_call_time = time.time()
    
    def _test_token(self) -> bool:
        """
        Test if the current access token is valid by making a simple API call.
        
        Returns:
            True if token is valid, False otherwise
        """
        try:
            self._enforce_rate_limit()
            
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
                callback_uri='oob',  # Out-of-band (manual verification code entry)
                signature_method='HMAC-SHA1'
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
            logger.debug(f"Creating OAuth session for token exchange with consumer key: {Config.ETRADE_CONSUMER_KEY[:20]}...")
            
            oauth = OAuth1Session(
                Config.ETRADE_CONSUMER_KEY,
                client_secret=Config.ETRADE_CONSUMER_SECRET,
                resource_owner_key=request_token,
                resource_owner_secret=request_token_secret,
                verifier=verification_code,
                signature_method='HMAC-SHA1'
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
                resource_owner_secret=self.access_token_secret,
                signature_method='HMAC-SHA1'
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
            
            self._enforce_rate_limit()
            
            url = f"{self.base_url}/v1/accounts/list"
            response = self.oauth_session.get(url)
            
            if response.status_code == 200:
                # eTrade returns XML, not JSON
                import xml.etree.ElementTree as ET
                
                # Parse XML response
                root = ET.fromstring(response.text)
                
                # Navigate to accounts: AccountListResponse -> Accounts -> Account
                accounts = []
                accounts_elem = root.find('Accounts')
                
                if accounts_elem is not None:
                    for account_elem in accounts_elem.findall('Account'):
                        account = {}
                        # Extract all child elements
                        for child in account_elem:
                            account[child.tag] = child.text
                        accounts.append(account)
                
                logger.info(f"Retrieved {len(accounts)} eTrade accounts")
                logger.debug(f"Account details: {accounts}")
                return accounts
            else:
                logger.error(f"Failed to list accounts: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"Error listing accounts: {e}")
            logger.exception("Full traceback:")
            return []
    
    def submit_orders(self, orders: List[Order]) -> Dict[str, Any]:
        """
        Submit orders to eTrade using preview + place workflow.
        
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
            if not self.oauth_session:
                raise ValueError("Not authenticated - call authenticate() first")
            
            results = []
            
            for order in orders:
                # Get account hash for this account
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
                    f"Submitting eTrade order: {order.action} {order.quantity} {order.symbol} "
                    f"in {order.account} ({order.order_type} @ {order.duration})"
                )
                
                try:
                    # Step 1: Preview the order
                    preview_response = self._preview_order(account_hash, order)
                    
                    if not preview_response or 'previewIds' not in preview_response:
                        raise ValueError("Failed to get preview IDs from eTrade")
                    
                    preview_ids = preview_response['previewIds']
                    logger.debug(f"Got preview IDs: {preview_ids}")
                    
                    # Step 2: Place the order using preview IDs
                    place_response = self._place_order(account_hash, order, preview_ids)
                    
                    if not place_response or 'orderIds' not in place_response:
                        raise ValueError("Failed to place order - no order IDs returned")
                    
                    # Extract order ID(s)
                    order_ids = place_response['orderIds']
                    order_id = order_ids[0]['orderId'] if order_ids else None
                    
                    logger.info(f"✓ eTrade order placed successfully - Order ID: {order_id}")
                    results.append({
                        'order': order,
                        'order_id': str(order_id) if order_id else None,
                        'status': 'SUBMITTED'
                    })
                    
                except Exception as e:
                    logger.error(f"✗ Failed to submit eTrade order for {order.symbol}: {e}")
                    results.append({
                        'order': order,
                        'order_id': None,
                        'status': 'FAILED',
                        'error': str(e)
                    })
            
            # Check results
            success_count = sum(1 for r in results if r['status'] == 'SUBMITTED')
            
            if success_count == 0:
                return {
                    'status': 'failed',
                    'orders_submitted': 0,
                    'message': 'All eTrade orders failed',
                    'results': results
                }
            elif success_count < len(orders):
                return {
                    'status': 'partial',
                    'orders_submitted': success_count,
                    'message': f'{success_count}/{len(orders)} eTrade orders submitted successfully',
                    'results': results
                }
            else:
                return {
                    'status': 'success',
                    'orders_submitted': success_count,
                    'message': f'All {len(orders)} eTrade orders submitted successfully',
                    'results': results
                }
                
        except Exception as e:
            logger.error(f"eTrade order submission failed: {e}")
            raise
    
    def _xml_to_dict(self, element) -> Dict[str, Any]:
        """
        Convert XML element to dictionary.
        
        Args:
            element: XML element (from ElementTree)
        
        Returns:
            Dictionary representation of XML
        """
        result = {}
        
        # If element has children, process them
        if len(element) > 0:
            for child in element:
                child_data = self._xml_to_dict(child)
                if child.tag in result:
                    # If tag already exists, make it a list
                    if not isinstance(result[child.tag], list):
                        result[child.tag] = [result[child.tag]]
                    result[child.tag].append(child_data)
                else:
                    result[child.tag] = child_data
        else:
            # Leaf node, just get the text
            result = element.text
        
        return result
    
    def _build_order_detail(self, order: Order) -> Dict[str, Any]:
        """
        Build eTrade OrderDetail structure from Order object.
        
        Args:
            order: Order object to convert
        
        Returns:
            eTrade OrderDetail dictionary matching API spec
        """
        from src.broker_order_mapper import (
            map_duration_to_etrade, 
            map_order_type_to_etrade
        )
        
        # Map order type and duration to eTrade values
        price_type = map_order_type_to_etrade(order.order_type)
        duration = map_duration_to_etrade(order.duration)
        
        # Build instrument with orderAction
        # Convert action to string (in case it's an Enum)
        action_str = order.action.value if hasattr(order.action, 'value') else str(order.action)
        
        instrument = {
            "Product": {
                "securityType": "EQ",  # Equity
                "symbol": str(order.symbol)
            },
            "orderAction": str(action_str),  # Ensure it's a string, not Enum
            "quantityType": "QUANTITY",
            "quantity": int(order.quantity)
        }
        
        # Build order detail according to eTrade API spec
        order_detail = {
            "orderTerm": duration,
            "priceType": price_type,
            "Instrument": [instrument],
            "allOrNone": False,
            "marketSession": "REGULAR"
        }
        
        # Add prices based on order type
        if price_type in ["LIMIT", "STOP_LIMIT", "LIMIT_ON_CLOSE"]:
            if order.limit_price:
                order_detail["limitPrice"] = float(order.limit_price)
        
        if price_type in ["STOP", "STOP_LIMIT"]:
            if order.stop_price:
                order_detail["stopPrice"] = float(order.stop_price)
        
        # NOTE: GOOD_TILL_DATE does not work with eTrade API despite being documented
        # Causes "service not available" errors. Keeping this code commented for reference.
        # if duration == "GOOD_TILL_DATE":
        #     order_detail["stopTime"] = get_etrade_gtc_expiration_date()
        #     logger.debug(f"Added stopTime for GOOD_TILL_DATE order: {order_detail['stopTime']}")
        
        return order_detail
    
    def _preview_order(self, account_id_key: str, order: Order) -> Dict[str, Any]:
        """
        Preview an order with eTrade before placing it.
        
        Args:
            account_id_key: eTrade account ID key
            order: Order to preview
        
        Returns:
            Preview response with previewIds
        """
        # IMPORTANT: Must use .json extension in URL per eTrade API spec
        url = f"{self.base_url}/v1/accounts/{account_id_key}/orders/preview.json"
        
        # Build order detail
        order_detail = self._build_order_detail(order)
        
        # Generate client order ID
        client_order_id = f"SHAOLIN_{order.symbol}_{int(time.time())}"
        
        # Build XML payload (eTrade requires XML format with application/xml content-type)
        # Important: wetrade ALWAYS sets all three price fields to the same value
        # This appears to be required by eTrade API even for simple LIMIT orders
        limit_price = order_detail.get("limitPrice", "")
        stop_price = order_detail.get("stopPrice", "")
        
        # Use the non-empty price value for ALL price fields (matching wetrade behavior)
        price_value = limit_price if limit_price else stop_price
        
        # Get instrument details
        instrument = order_detail["Instrument"][0]
        
        # Build XML payload with proper XML declaration (required by eTrade API)
        stop_limit_price = price_value
        
        payload = f"""<?xml version="1.0" encoding="UTF-8"?>
<PreviewOrderRequest>
    <orderType>EQ</orderType>
    <clientOrderId>{client_order_id}</clientOrderId>
    <Order>
        <allOrNone>{str(order_detail.get("allOrNone", False)).lower()}</allOrNone>
        <priceType>{order_detail["priceType"]}</priceType>
        <orderTerm>{order_detail["orderTerm"]}</orderTerm>
        <marketSession>{order_detail.get("marketSession", "REGULAR")}</marketSession>
        <stopPrice>{price_value}</stopPrice>
        <limitPrice>{price_value}</limitPrice>
        <stopLimitPrice>{price_value}</stopLimitPrice>
        <Instrument>
            <Product>
                <securityType>{instrument["Product"]["securityType"]}</securityType>
                <symbol>{instrument["Product"]["symbol"]}</symbol>
            </Product>
            <orderAction>{instrument["orderAction"]}</orderAction>
            <quantityType>{instrument["quantityType"]}</quantityType>
            <quantity>{instrument["quantity"]}</quantity>
        </Instrument>
    </Order>
</PreviewOrderRequest>"""
        
        logger.debug(f"eTrade preview request (XML): {payload}")
        
        # Enforce rate limiting to avoid eTrade API throttling
        self._enforce_rate_limit()
        
        # Make preview request with XML content type
        # Note: OAuth1Session automatically handles authentication headers
        # Do NOT manually add consumerKey - it breaks the request!
        
        # Clear any accumulated cookies (eTrade sends JSESSIONID cookies that can cause issues)
        self.oauth_session.cookies.clear()
        
        headers = {
            "Content-Type": "application/xml"
        }
        
        logger.debug("=" * 80)
        logger.debug("ETRADE PREVIEW REQUEST DEBUG INFO")
        logger.debug("=" * 80)
        logger.debug(f"URL: {url}")
        logger.debug(f"Initial Headers: {headers}")
        logger.debug(f"Cookies cleared before request")
        
        response = self.oauth_session.post(
            url,
            headers=headers,
            data=payload
        )
        
        # Log the actual headers sent (including OAuth signature)
        logger.debug(f"Actual Request Headers Sent: {dict(response.request.headers)}")
        logger.debug(f"Response Status: {response.status_code}")
        logger.debug("=" * 80)
        
        if response.status_code != 200:
            logger.error(f"eTrade preview failed: {response.status_code} - {response.text}")
            logger.error(f"Request URL: {url}")
            logger.error(f"Request Headers: {dict(response.request.headers)}")
            logger.error(f"Request Body (first 500 chars): {payload[:500]}")
            raise ValueError(f"Preview failed: {response.status_code} - {response.text}")
        
        logger.debug(f"eTrade preview response: {response.text}")
        
        # eTrade returns JSON when .json extension is used in URL
        try:
            result = response.json()
            logger.debug(f"eTrade preview response (JSON): {result}")
            
            # Extract preview response
            if 'PreviewOrderResponse' in result:
                return result['PreviewOrderResponse']
            else:
                return result
                
        except ValueError as e:
            # Fallback to XML parsing if JSON fails
            import xml.etree.ElementTree as ET
            
            logger.debug("Response is not JSON, trying XML...")
            root = ET.fromstring(response.text)
            
            # Convert XML to dictionary
            result = self._xml_to_dict(root)
            
            # Extract previewIds
            preview_ids = []
            preview_ids_elem = root.find('.//PreviewIds')
            if preview_ids_elem is not None:
                for preview_id_elem in preview_ids_elem.findall('previewId'):
                    preview_ids.append({'previewId': preview_id_elem.text})
            
            result['previewIds'] = preview_ids
            logger.debug(f"Extracted preview IDs from XML: {preview_ids}")
            
            return result
    
    def _place_order(self, account_id_key: str, order: Order, preview_ids: List[Dict]) -> Dict[str, Any]:
        """
        Place an order with eTrade using preview IDs.
        
        Args:
            account_id_key: eTrade account ID key
            order: Order to place
            preview_ids: Preview IDs from preview response
        
        Returns:
            Place response with orderIds
        """
        # IMPORTANT: Must use .json extension in URL per eTrade API spec
        url = f"{self.base_url}/v1/accounts/{account_id_key}/orders/place.json"
        
        # Build order detail (must match preview exactly)
        order_detail = self._build_order_detail(order)
        
        # Generate client order ID (should match preview for consistency)
        client_order_id = f"SHAOLIN_{order.symbol}_{int(time.time())}"
        
        # Build XML payload with proper XML declaration (required by eTrade API)
        # Important: wetrade ALWAYS sets all three price fields to the same value
        # This appears to be required by eTrade API even for simple LIMIT orders
        limit_price = order_detail.get("limitPrice", "")
        stop_price = order_detail.get("stopPrice", "")
        
        # Use the non-empty price value for ALL price fields (matching wetrade behavior)
        price_value = limit_price if limit_price else stop_price
        
        # Get instrument details
        instrument = order_detail["Instrument"][0]
        
        # Build PreviewIds XML
        preview_ids_xml = "\n".join([f"        <previewId>{pid['previewId']}</previewId>" for pid in preview_ids])
        
        payload = f"""<?xml version="1.0" encoding="UTF-8"?>
<PlaceOrderRequest>
    <orderType>EQ</orderType>
    <clientOrderId>{client_order_id}</clientOrderId>
    <PreviewIds>
{preview_ids_xml}
    </PreviewIds>
    <Order>
        <allOrNone>{str(order_detail.get("allOrNone", False)).lower()}</allOrNone>
        <priceType>{order_detail["priceType"]}</priceType>
        <orderTerm>{order_detail["orderTerm"]}</orderTerm>
        <marketSession>{order_detail.get("marketSession", "REGULAR")}</marketSession>
        <stopPrice>{price_value}</stopPrice>
        <limitPrice>{price_value}</limitPrice>
        <stopLimitPrice>{price_value}</stopLimitPrice>
        <Instrument>
            <Product>
                <securityType>{instrument["Product"]["securityType"]}</securityType>
                <symbol>{instrument["Product"]["symbol"]}</symbol>
            </Product>
            <orderAction>{instrument["orderAction"]}</orderAction>
            <quantityType>{instrument["quantityType"]}</quantityType>
            <quantity>{instrument["quantity"]}</quantity>
        </Instrument>
    </Order>
</PlaceOrderRequest>"""
        
        logger.debug(f"eTrade place request (XML): {payload}")
        
        # Enforce rate limiting to avoid eTrade API throttling
        self._enforce_rate_limit()
        
        # Make place request with XML content type
        # Note: OAuth1Session automatically handles authentication headers
        # Do NOT manually add consumerKey - it breaks the request!
        
        # Clear any accumulated cookies (eTrade sends JSESSIONID cookies that can cause issues)
        self.oauth_session.cookies.clear()
        
        headers = {
            "Content-Type": "application/xml"
        }
        
        logger.debug("=" * 80)
        logger.debug("ETRADE PLACE REQUEST DEBUG INFO")
        logger.debug("=" * 80)
        logger.debug(f"URL: {url}")
        logger.debug(f"Initial Headers: {headers}")
        logger.debug(f"Cookies cleared before request")
        
        response = self.oauth_session.post(
            url,
            headers=headers,
            data=payload
        )
        
        # Log the actual headers sent (including OAuth signature)
        logger.debug(f"Actual Request Headers Sent: {dict(response.request.headers)}")
        logger.debug(f"Response Status: {response.status_code}")
        logger.debug("=" * 80)
        
        if response.status_code != 200:
            logger.error(f"eTrade place order failed: {response.status_code} - {response.text}")
            logger.error(f"Request URL: {url}")
            logger.error(f"Request Headers: {dict(response.request.headers)}")
            logger.error(f"Request Body (first 500 chars): {payload[:500]}")
            raise ValueError(f"Place order failed: {response.status_code} - {response.text}")
        
        logger.debug(f"eTrade place response: {response.text}")
        
        # eTrade returns JSON when .json extension is used in URL
        try:
            result = response.json()
            logger.debug(f"eTrade place response (JSON): {result}")
            
            # Extract place response
            if 'PlaceOrderResponse' in result:
                return result['PlaceOrderResponse']
            else:
                return result
                
        except ValueError as e:
            # Fallback to XML parsing if JSON fails
            import xml.etree.ElementTree as ET
            
            logger.debug("Response is not JSON, trying XML...")
            root = ET.fromstring(response.text)
            
            # Convert XML to dictionary
            result = self._xml_to_dict(root)
            
            # Extract orderIds
            order_ids = []
            order_ids_elem = root.find('.//OrderIds')
            if order_ids_elem is not None:
                for order_id_elem in order_ids_elem.findall('orderId'):
                    order_ids.append({'orderId': order_id_elem.text})
            
            result['orderIds'] = order_ids
            logger.debug(f"Extracted order IDs from XML: {order_ids}")
            
            return result
    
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

