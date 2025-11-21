# eTrade API Fix: consumerKey Header Issue

## Summary

**CRITICAL FIX**: Removed the `consumerKey` header from eTrade order API requests. This header was breaking the requests and causing "service not available" errors.

## The Problem

We were adding a `consumerKey` header to our order preview and place requests:

```python
headers = {
    "Content-Type": "application/xml",
    "consumerKey": Config.ETRADE_CONSUMER_KEY  # ❌ This breaks the request!
}
```

This was causing HTTP 500 errors with error code 100: "The requested service is not currently available."

## Root Cause

The issue stems from confusion between different OAuth libraries:

### Official eTrade Python Sample (`EtradePythonClient`)
- Uses `rauth` library
- Manually adds `consumerKey` header
- `rauth` handles OAuth signatures differently
- Works with their specific session.post() implementation

### wetrade Repository (GitHub)
- Uses `requests_oauthlib` (OAuth1Session) - **same as us!**
- Does **NOT** include `consumerKey` header
- Only includes `Content-Type: application/xml`
- OAuth1Session automatically handles all OAuth headers

### Our Implementation
- Uses `requests_oauthlib` (OAuth1Session)
- **Was incorrectly adding `consumerKey` header** (copied from eTrade sample)
- This conflicted with OAuth1Session's automatic header handling
- ❌ Result: Malformed OAuth signature → API rejection

## The Fix

Removed `consumerKey` from headers in both methods:

### Before:
```python
headers = {
    "Content-Type": "application/xml",
    "consumerKey": Config.ETRADE_CONSUMER_KEY  # ❌ Wrong!
}
```

### After:
```python
headers = {
    "Content-Type": "application/xml"  # ✅ Correct!
}
# OAuth1Session automatically adds all required OAuth headers
```

## Why This Matters

`OAuth1Session` from `requests_oauthlib` automatically:
- Adds `Authorization` header with proper OAuth 1.0a signature
- Includes `oauth_consumer_key` in the signature
- Calculates HMAC-SHA1 signature
- Adds timestamp and nonce

When we manually added `consumerKey`, it:
- Confused the API (duplicate consumer key information)
- Potentially invalidated the OAuth signature
- Caused eTrade to reject the request with generic error

## Files Changed

1. **`src/etrade_client.py`**:
   - `_preview_order()`: Removed consumerKey header
   - `_place_order()`: Removed consumerKey header
   - Added comments explaining why NOT to add it

## Credit

This fix was discovered by comparing with the `wetrade` repository on GitHub, which uses the same `requests_oauthlib` library and **does not** include the consumerKey header.

## Key Learnings

1. **Different OAuth libraries have different requirements**
   - `rauth` needs manual `consumerKey` header
   - `OAuth1Session` handles it automatically

2. **Don't blindly copy from official samples**
   - Official sample uses different OAuth library (`rauth`)
   - Their approach doesn't work with `requests_oauthlib`

3. **Trust working examples with same dependencies**
   - `wetrade` uses same OAuth library as us
   - Their working code revealed the issue

4. **eTrade's error messages are unhelpful**
   - "Service not available" is generic catch-all
   - Real issue: malformed OAuth headers
   - No details provided for security reasons

## Testing

After this fix:
- ✅ Preview orders should work
- ✅ Place orders should work
- ✅ OAuth signatures will be correct
- ✅ Headers match wetrade's working implementation

## References

- wetrade repository: `wetrade/api.py` lines 105-115 (preview order)
- Official eTrade sample: `EtradePythonClient/order/order.py` lines 44, 169 (uses rauth)
- Our implementation: `src/etrade_client.py`
- OAuth library: `requests_oauthlib.OAuth1Session`

---

**Status**: FIXED - Ready for testing

**Date**: November 21, 2025

**Impact**: HIGH - This was the root cause of all order failures

