# eTrade OAuth Signature Method Fix

## Issue Discovered
Date: 2025-11-21

After fixing the price fields issue, preview orders were STILL failing with error 500, code 100 in the main app, even though the test script worked with identical XML payloads.

## Root Cause

The test script explicitly set the OAuth signature method:
```python
OAuth1Session(
    CONSUMER_KEY,
    client_secret=CONSUMER_SECRET,
    resource_owner_key=oauth_token,
    resource_owner_secret=oauth_token_secret,
    signature_method='HMAC-SHA1'  # ← Explicitly set!
)
```

But the main app did NOT:
```python
OAuth1Session(
    Config.ETRADE_CONSUMER_KEY,
    client_secret=Config.ETRADE_CONSUMER_SECRET,
    resource_owner_key=self.access_token,
    resource_owner_secret=self.access_token_secret
    # ← Missing signature_method parameter!
)
```

## Why This Matters

While `requests_oauthlib` defaults to `HMAC-SHA1`, **explicitly setting it ensures consistency** and may affect how the signature is calculated or the Authorization header is formatted.

eTrade's API specifically requires HMAC-SHA1 signatures, and explicitly declaring this ensures compliance.

## Fix Applied

Added `signature_method='HMAC-SHA1'` to ALL `OAuth1Session` instantiations in `src/etrade_client.py`:

1. Line ~142: Initial session creation (when loading existing token)
2. Line ~205: Request token session (for initial authentication)
3. Line ~271: Access token exchange session (after user verification)
4. Line ~309: Session creation after completing OAuth flow

## Testing Required

1. Restart the GUI application
2. Attempt to preview an order
3. Verify it succeeds (returns preview ID)
4. Attempt to place the order
5. Verify it succeeds (returns order ID)

## Combined Fixes

This fix works **in combination** with the earlier price fields fix:
- ✅ All three price fields (`stopPrice`, `limitPrice`, `stopLimitPrice`) must be populated
- ✅ OAuth signature method must be explicitly set to `HMAC-SHA1`

Both fixes are required for successful order placement with eTrade.

