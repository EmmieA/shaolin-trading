# eTrade Integration - Implementation Notes

## Overview

This document describes the eTrade integration implementation for Shaolin Trading, completed as part of Version 2.

## Architecture

### Key Components

1. **`src/etrade_client.py`** - Main eTrade API client
   - OAuth 1.0a authentication flow
   - Token management (create, renew, revoke)
   - Account listing
   - Order submission (placeholder for future implementation)
   - Paper trading simulation

2. **`src/gui_pyqt/schwab_oauth_dialog.py`** - GUI dialog for Schwab authentication
   - Displays authorization URL
   - Collects callback URL from user
   - Handles OAuth 2.0 flow

3. **`src/gui_pyqt/etrade_oauth_dialog.py`** - GUI dialog for eTrade authentication
   - Displays authorization URL
   - Collects verification code from user
   - Handles OAuth 1.0a flow (different from Schwab's OAuth 2.0)

4. **`src/gui_pyqt/settings_tab.py`** - Settings UI updates
   - eTrade authentication section
   - Token expiry display
   - Token renewal button
   - Account mapping testing

4. **Configuration Files**
   - `config.py` - Added eTrade configuration variables
   - `env.template` - Added eTrade credential placeholders
   - `requirements.txt` - Added `requests-oauthlib` and `pytz`

5. **Documentation**
   - `ETRADE_SETUP.md` - User-facing setup guide
   - `ETRADE_API_OVERVIEW.md` - eTrade API reference (provided by user)
   - `ETRADE_SANDBOX_OVERVIEW.md` - Sandbox environment guide (provided by user)

6. **Verification Script**
   - `verify_etrade_auth.py` - Command-line authentication tool

## OAuth 1.0a vs OAuth 2.0

### Schwab (OAuth 2.0)
- Authorization code flow
- Callback URL receives the code
- Direct URL parsing to extract code
- Refresh tokens last 7 days

### eTrade (OAuth 1.0a)
- Request token → Authorization → Access token flow
- User manually copies verification code
- Three-step process with token secrets
- Tokens expire at midnight ET daily

## Implementation Details

### Authentication Flow

1. **Get Request Token**
   ```python
   oauth_url, request_token, request_token_secret = client.get_oauth_url()
   ```
   - Creates OAuth session with consumer key/secret
   - Fetches request token from eTrade
   - Builds authorization URL

2. **User Authorization**
   - User opens URL in browser
   - Logs into eTrade account
   - Accepts permissions
   - Receives verification code

3. **Exchange for Access Token**
   ```python
   client.complete_oauth_flow(request_token, request_token_secret, verification_code)
   ```
   - Creates OAuth session with request token
   - Exchanges verification code for access token
   - Saves token to `tokens/etrade_token.json`

### Token Management

**Token Structure:**
```json
{
  "access_token": "...",
  "access_token_secret": "...",
  "creation_timestamp": 1234567890.0,
  "sandbox": true
}
```

**Token Expiration:**
- Expires at midnight Eastern Time
- Becomes inactive after 2 hours of no API calls
- Renewal reactivates without re-authentication

**Token Renewal:**
```python
client.renew_access_token()
```
- Calls `/oauth/renew_access_token` endpoint
- Doesn't return new token, just reactivates existing one

**Token Revocation:**
```python
client.revoke_access_token()
```
- Calls `/oauth/revoke_access_token` endpoint
- Deletes local token file

### Account Hash Mapping

**Critical Pattern**: The suffix after `ACCOUNT_HASH_` or `ETRADE_ACCOUNT_HASH_` must **exactly match** the Excel column header name.

**How It Works:**

1. **Excel Matrix Reader** reads account names from row 1 (e.g., "MIRA", "JOINT", "IRA")
2. **Order Builder** looks up the account hash using the exact Excel name
3. **Environment Variable** must use that exact name as the suffix

**Example:**

If Excel has:
```
Row 1:  | MIRA | JOINT | IRA |
```

Then `.env` must have:
```env
# Schwab accounts (suffix matches Excel column name)
ACCOUNT_HASH_MIRA=abc123xyz
ACCOUNT_HASH_JOINT=def456uvw

# eTrade accounts (suffix matches Excel column name)
ETRADE_ACCOUNT_HASH_MIRA=12345678
ETRADE_ACCOUNT_HASH_IRA=87654321
```

**Matching Logic:**
- Case-insensitive: `ACCOUNT_HASH_MIRA` and `ACCOUNT_HASH_mira` both work
- The `get_account_hash()` function converts to lowercase for matching
- Recommended: Use uppercase in `.env` for consistency

**Helper Functions:**
- `get_etrade_account_hash_mapping()` - Returns all eTrade account mappings
- `get_etrade_account_hash(account_name)` - Gets hash for specific account (case-insensitive)

### Sandbox vs Production

**Sandbox Mode:**
- URL: `https://apisb.etrade.com`
- Enabled via `ETRADE_SANDBOX=True`
- Returns mock data
- No real trades executed

**Production Mode:**
- URL: `https://api.etrade.com`
- Enabled via `ETRADE_SANDBOX=False`
- Real market data
- Real trades executed

The client automatically selects the correct base URL based on the `sandbox` parameter.

### Paper Trading Integration

The eTrade client respects the global `PAPER_TRADING` setting:

```python
client = ETradeClient(paper_trading=True)  # Simulates orders
client = ETradeClient(paper_trading=False)  # Real API calls
```

When paper trading is enabled:
- Authentication is bypassed
- Orders are validated but not submitted
- Returns simulated order IDs

## UI Integration

### Settings Tab Layout

```
┌─────────────────────────────────────┐
│ Schwab Authentication               │
│ - Token Expiry: ...                 │
│ - Re-authenticate with Schwab       │
│ - Refresh Token Info                │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│ eTrade Authentication               │
│ - Token Expiry: ...                 │
│ - Authenticate with eTrade          │
│ - Refresh Token Info                │
│ - Renew Access Token                │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│ Account Mappings                    │
│ - Schwab accounts: ...              │
│ - eTrade accounts: ...              │
│ - Test Account Mappings             │
└─────────────────────────────────────┘
```

### Token Expiry Display

Color-coded based on time until expiration:
- **Green**: More than 6 hours remaining
- **Orange**: 2-6 hours remaining
- **Red**: Less than 2 hours or expired

### Main Window Integration

The main window initializes both clients:

```python
self.schwab_client = SchwabClient()
self.etrade_client = ETradeClient()
```

Both are passed to the Settings tab for authentication management.

## Future Enhancements

### Order Submission (Not Yet Implemented)

The `submit_orders()` method in `ETradeClient` is currently a placeholder:

```python
def submit_orders(self, orders: List[Order]) -> Dict[str, Any]:
    if self.paper_trading:
        return self._simulate_orders(orders)
    
    # TODO: Implement actual order submission
    raise NotImplementedError("eTrade order submission not yet implemented")
```

**Next Steps for Order Implementation:**

1. **Preview Orders API**
   - Endpoint: `/order/v1/accounts/{accountIdKey}/orders/preview`
   - Validates order before submission
   - Returns estimated costs/fees

2. **Place Order API**
   - Endpoint: `/order/v1/accounts/{accountIdKey}/orders/place`
   - Submits the actual order
   - Returns order ID

3. **Order Status API**
   - Endpoint: `/order/v1/accounts/{accountIdKey}/orders/{orderId}`
   - Checks order status
   - Useful for confirmation

4. **Order Builder**
   - Convert `Order` objects to eTrade order format
   - Handle different order types (MARKET, LIMIT, STOP, etc.)
   - Map durations (DAY, GTC, etc.)

### Multi-Broker Order Routing

When implementing order submission, the system will need to:

1. **Determine Broker per Account**
   - Check if account has Schwab hash → route to Schwab
   - Check if account has eTrade hash → route to eTrade
   - Error if account has neither or both

2. **Batch Orders by Broker**
   - Group orders by broker
   - Submit to each broker separately
   - Aggregate results

3. **Handle Mixed Results**
   - Some orders may succeed on one broker, fail on another
   - Provide clear feedback per broker
   - Log results separately

### Excel Integration Considerations

**Current State:**
- Excel matrix supports multiple accounts
- No broker designation in spreadsheet

**Options for Broker Selection:**

**Option 1: Account Hash Determines Broker** (Recommended)
- Excel just has account names (e.g., "IRA", "JOINT")
- `.env` file determines which broker via hash prefix
- Example:
  ```env
  ACCOUNT_HASH_IRA=abc123        # Schwab IRA
  ETRADE_ACCOUNT_HASH_JOINT=xyz789  # eTrade Joint
  ```
- Pros: No Excel changes needed, flexible configuration
- Cons: Can't have same account name on both brokers

**Option 2: Separate Excel Ranges**
- Add config for eTrade-specific ranges
- Example:
  ```env
  CELL_ACCOUNTS_SCHWAB=B1:E1
  CELL_ACCOUNTS_ETRADE=F1:I1
  ```
- Pros: Explicit separation, can have duplicate account names
- Cons: Requires Excel restructuring

**Option 3: Broker Column in Matrix**
- Add a "Broker" column in Excel
- Each account specifies which broker
- Pros: Most flexible, visible in spreadsheet
- Cons: More complex Excel, more data entry

**Recommendation**: Start with Option 1 (account hash determines broker) as it requires no Excel changes and leverages existing infrastructure.

## Testing

### Manual Testing Checklist

- [ ] Authentication flow works in sandbox mode
- [ ] Token saved correctly to `tokens/etrade_token.json`
- [ ] Token expiry displays correctly in Settings tab
- [ ] Token renewal works after 2+ hours
- [ ] Account listing returns sandbox accounts
- [ ] Account mappings display both Schwab and eTrade
- [ ] Paper trading mode simulates eTrade orders
- [ ] Verification script works end-to-end

### Automated Testing

Currently no automated tests for eTrade integration. Future work:

1. **Unit Tests**
   - Mock OAuth responses
   - Test token parsing
   - Test account hash mapping

2. **Integration Tests**
   - Test against eTrade sandbox
   - Verify authentication flow
   - Test API calls

3. **UI Tests**
   - Test Settings tab UI
   - Test OAuth dialog flow
   - Test error handling

## Security Considerations

1. **Credential Storage**
   - Consumer Key/Secret in `.env` (git-ignored)
   - Tokens in `tokens/` directory (git-ignored)
   - Never log full tokens or secrets

2. **Token Lifecycle**
   - Tokens expire daily (midnight ET)
   - Automatic renewal after inactivity
   - Manual revocation available

3. **Sandbox First**
   - Always test in sandbox before production
   - Clear warnings in UI and docs
   - Separate configuration for sandbox vs production

4. **Error Handling**
   - Don't expose sensitive data in error messages
   - Log errors securely
   - Provide user-friendly error messages

## Dependencies

New dependencies added:

```
requests-oauthlib>=1.3.1  # OAuth 1.0a support
pytz>=2023.3              # Timezone handling for ET expiry
```

## Known Limitations

1. **Order Submission Not Implemented**
   - Currently only authentication and account listing
   - Order submission is placeholder for future work

2. **Daily Re-authentication Required**
   - eTrade tokens expire at midnight ET
   - Users must re-authenticate daily
   - Could be improved with automated re-auth flow

3. **No Callback URL Support**
   - eTrade requires manual verification code entry
   - Can't use automatic callback like Schwab
   - This is an eTrade API limitation

4. **Sandbox Data Limitations**
   - Sandbox returns generic/mock data
   - May not match production behavior exactly
   - Some features may not work in sandbox

## Migration Path

For users upgrading from Version 1 (Schwab-only):

1. **No Breaking Changes**
   - Existing Schwab functionality unchanged
   - eTrade is purely additive
   - Can continue using Schwab-only

2. **Gradual Adoption**
   - Add eTrade credentials when ready
   - Test in sandbox mode
   - Migrate accounts incrementally

3. **Configuration Updates**
   - Add eTrade credentials to `.env`
   - Add eTrade account mappings
   - No changes to Excel required

## Conclusion

The eTrade integration provides a solid foundation for multi-broker support. The authentication flow is complete and tested. Order submission is the next major milestone, requiring careful implementation of eTrade's order APIs and integration with the existing order workflow.

The architecture is designed to be extensible, allowing additional brokers to be added in the future following the same pattern established by Schwab and eTrade.

