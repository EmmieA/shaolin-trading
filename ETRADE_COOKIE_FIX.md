# eTrade Cookie Persistence Fix

## Issue Discovered
Date: 2025-11-21 (Late Evening)

After applying all previous fixes (price fields, OAuth signature method), **the test script worked but the main app still failed with identical requests**.

## Root Cause Analysis

### Test Script Behavior (WORKS ✅)
- Creates **fresh `OAuth1Session`** for each run
- No cookies accumulated between requests
- Response: **200 OK**, Preview ID returned

### Main App Behavior (FAILS ❌)
- Creates **ONE `OAuth1Session`** and reuses it
- `requests_oauthlib` automatically saves cookies (including eTrade's `JSESSIONID`)
- Subsequent requests include old/stale cookies
- Response: **500 Error**, Code 100

## Evidence

**Main App Request Headers (Failed):**
```
'Cookie': b'JSESSIONID=342A7AB4FB2CDFABD225C3FE82FC4E2F.tomcat1'
'Authorization': b'OAuth ...'
```

**Test Script Request Headers (Worked):**
```
(No Cookie header!)
'Authorization': b'OAuth ...'
```

## Why Cookies Cause Problems

eTrade's API servers send `Set-Cookie: JSESSIONID=...` headers in responses. When using a persistent `OAuth1Session`:

1. First request → eTrade sends `JSESSIONID` cookie
2. `OAuth1Session` automatically stores it
3. Second request → Cookie gets sent back
4. **eTrade rejects request** (possibly because the cookie is from a different OAuth signature/timestamp)

## The Fix

Clear cookies before **each API call**:

```python
# Before making any request
self.oauth_session.cookies.clear()

# Then make the request
response = self.oauth_session.post(url, headers=headers, data=payload)
```

Applied to:
- `_preview_order()` method (line ~749)
- `_place_order()` method (line ~885)

## Why This Works

By clearing cookies before each request:
- ✅ Each request is "fresh" like the test script
- ✅ No stale `JSESSIONID` cookies interfere
- ✅ OAuth signature is calculated correctly without cookie conflicts
- ✅ eTrade processes the request as a new, clean API call

## Testing Required

1. Restart the GUI application
2. Attempt to preview an order
3. Verify success (should return preview ID)
4. Attempt to place the order
5. Verify success (should return order ID)

## All Fixes Combined

For successful eTrade order placement, ALL of these fixes are required:

1. ✅ **Price fields**: All three (`stopPrice`, `limitPrice`, `stopLimitPrice`) must be populated with the same value
2. ✅ **OAuth signature method**: Must explicitly set `signature_method='HMAC-SHA1'`
3. ✅ **Cookie clearing**: Must clear cookies before each API request to avoid JSESSIONID conflicts

## Key Insight

**OAuth + Cookies Don't Mix Well with eTrade's API**

The eTrade API uses OAuth 1.0a for authentication, but also sends session cookies. These two mechanisms can conflict when using a persistent HTTP session. The solution is to clear cookies before each OAuth-signed request to ensure clean, stateless API calls.

