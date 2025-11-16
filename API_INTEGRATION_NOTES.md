# Schwab API Integration Notes

## Current Status

The `schwab_client.py` file has **placeholder implementation**. The actual Schwab API integration needs to be completed based on which unofficial library you choose.

## Recommended: schwab-py

**GitHub**: https://github.com/alexgolec/schwab-py

### Why schwab-py?
- Most mature and actively maintained
- Good documentation
- Active community support
- Closest to the old TD Ameritrade API structure

### Installation

Already in `requirements.txt`, but to install separately:

```bash
pip install schwab-py
```

### Authentication Setup

schwab-py uses OAuth2. Here's the general process:

1. **Get Schwab API Credentials:**
   - Go to https://developer.schwab.com
   - Register as a developer
   - Create an app
   - Get your API Key and Secret

2. **First-time Authentication:**

```python
from schwab import auth, client

# This will open a browser for you to log in
client = auth.client_from_login_flow(
    api_key='YOUR_API_KEY',
    app_secret='YOUR_APP_SECRET',
    callback_url='https://localhost:8182',
    token_path='tokens/schwab_token.json'
)
```

3. **Subsequent Uses:**

```python
from schwab import auth, client

# Reuse saved token
client = auth.client_from_token_file(
    token_path='tokens/schwab_token.json',
    api_key='YOUR_API_KEY',
    app_secret='YOUR_APP_SECRET'
)
```

### Implementation Guide

Here's how to update `schwab_client.py`:

#### 1. Update the imports

```python
from schwab import auth, client
from schwab.orders import Order, Duration, Session, OrderType as SchwabOrderType, OrderStrategyType
from schwab.orders.equities import equity_buy_market, equity_sell_market
```

#### 2. Update `authenticate()` method

```python
def authenticate(self):
    """Authenticate with Schwab API."""
    if self.paper_trading:
        logger.warning("PAPER TRADING MODE - Orders will not be executed")
        return True
    
    try:
        token_path = Path('tokens/schwab_token.json')
        token_path.parent.mkdir(exist_ok=True)
        
        if token_path.exists():
            # Use existing token
            self.client = auth.client_from_token_file(
                token_path=str(token_path),
                api_key=Config.SCHWAB_API_KEY,
                app_secret=Config.SCHWAB_API_SECRET
            )
        else:
            # First-time login
            self.client = auth.client_from_login_flow(
                api_key=Config.SCHWAB_API_KEY,
                app_secret=Config.SCHWAB_API_SECRET,
                callback_url=Config.SCHWAB_CALLBACK_URL,
                token_path=str(token_path)
            )
        
        logger.info("Schwab API authentication successful")
        return True
        
    except Exception as e:
        logger.error(f"Schwab authentication failed: {e}")
        raise
```

#### 3. Update `submit_orders()` method

```python
def submit_orders(self, orders: List[Order]) -> Dict[str, Any]:
    """Submit orders to Schwab."""
    if self.paper_trading:
        return self._simulate_orders(orders)
    
    try:
        results = []
        
        for order in orders:
            # Build order spec
            if order.action == 'BUY':
                order_spec = equity_buy_market(order.symbol, order.quantity)
            else:  # SELL
                order_spec = equity_sell_market(order.symbol, order.quantity)
            
            # Set duration and session
            order_spec.set_duration(Duration.DAY)
            order_spec.set_session(Session.NORMAL)
            
            # Submit order
            response = self.client.place_order(
                account_hash=self._get_account_hash(order.account),
                order_spec=order_spec.build()
            )
            
            results.append({
                'account': order.account,
                'symbol': order.symbol,
                'response': response
            })
            
            logger.info(f"Order submitted: {order.action} {order.quantity} {order.symbol} in {order.account}")
        
        return {
            'status': 'success',
            'orders_submitted': len(orders),
            'results': results
        }
        
    except Exception as e:
        logger.error(f"Order submission failed: {e}")
        raise
```

#### 4. Add account hash lookup

```python
def _get_account_hash(self, account_id: str) -> str:
    """
    Get account hash from account ID.
    
    Schwab API uses hashed account IDs.
    You'll need to map your readable account names to their hashes.
    """
    # Option 1: Hard-code mapping
    account_mapping = {
        'Account1': 'HASH_FROM_SCHWAB_API_1',
        'Account2': 'HASH_FROM_SCHWAB_API_2',
        # Add your accounts here
    }
    
    if account_id in account_mapping:
        return account_mapping[account_id]
    
    # Option 2: Query dynamically
    # Get all accounts and find the one that matches
    response = self.client.get_account_numbers()
    # Parse response and find matching account
    # This depends on how you identify accounts
    
    raise ValueError(f"Unknown account: {account_id}")
```

#### 5. Add account retrieval helper

```python
def list_accounts(self):
    """List all available accounts (for setup)."""
    if self.paper_trading:
        return []
    
    try:
        response = self.client.get_account_numbers()
        # Parse and display accounts
        # This helps you set up the account mapping
        return response.json()
    except Exception as e:
        logger.error(f"Failed to list accounts: {e}")
        return []
```

### Testing Approach

1. **Get credentials** from Schwab developer portal
2. **Test authentication** first
3. **List accounts** to get account hashes
4. **Test single order** in paper trading
5. **Test allocation group** (multiple orders same symbol)
6. **Test with real account, small amounts**
7. **Scale up** gradually

### Order Types

schwab-py supports multiple order types:

```python
from schwab.orders.equities import (
    equity_buy_market,
    equity_sell_market,
    equity_buy_limit,
    equity_sell_limit,
    equity_buy_stop_loss,
    equity_sell_stop_loss,
)
```

You'll need to expand the `_build_order_spec()` method to handle different order types.

### Important Notes

1. **Account Hashes**: Schwab uses hashed account identifiers. You need to map your readable names to these hashes.

2. **Rate Limits**: Be aware of API rate limits. The unofficial API may have different limits than documented.

3. **Paper Trading**: Schwab may not have a true "paper trading" API endpoint. Our paper trading mode is application-level simulation.

4. **Error Handling**: Add robust error handling for:
   - Authentication failures
   - Invalid accounts
   - Insufficient funds
   - Market hours restrictions
   - Invalid symbols

5. **Order Validation**: Consider adding pre-submission validation:
   - Account has sufficient buying power
   - Symbol is valid and tradeable
   - Market is open (if using day orders)

### Next Steps

1. Register for Schwab developer access
2. Update `.env` with API credentials
3. Implement the authentication code above
4. Test authentication and account listing
5. Implement order submission
6. Test thoroughly in paper trading mode
7. Test with real account using small amounts

## Alternative: Schwabdev

If schwab-py doesn't work out, Schwabdev is a lighter alternative:

**GitHub**: https://github.com/tylerebowers/Schwabdev

Simpler API but less documentation. The integration would be similar but with different method names.

## Alternative: schwab-api (itsjafer)

**GitHub**: https://github.com/itsjafer/schwab-api

Uses headless browser automation. More fragile but doesn't require API credentials. Good for personal use if you can't get developer access.

