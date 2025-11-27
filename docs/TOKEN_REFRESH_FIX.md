# Token Refresh 401 Error Fix

## Problem Summary

The application was experiencing **401 Unauthorized** errors when trying to use the Schwab API, even though:
- The refresh token was valid (6 days remaining)
- The client loaded successfully at startup
- Auto-refresh was supposedly enabled (`asyncio=False`)

## Root Causes Identified

### Issue #1: Conflicting Token Refresh Mechanisms

**Problem:**
- schwab-py's built-in auto-refresh (`asyncio=False`) ✅
- Manual `_refresh_token_if_needed()` calls throughout the code ❌

These two mechanisms were **fighting each other**:

```python
# schwab-py internally:
# - Manages token in memory
# - Auto-refreshes on API calls
# - Updates token file

# Our code (WRONG):
# - Reads token FILE (potentially stale)
# - Manually refreshes using refresh_token from FILE
# - Schwab rejects: "That refresh_token was already used!" → 400 error
```

**Solution:**
Removed all **7 manual calls** to `_refresh_token_if_needed()` and let schwab-py handle token refresh automatically.

```python
# REMOVED from all API methods:
self._refresh_token_if_needed()  # ❌

# REPLACED with comment:
# NOTE: Token refresh is handled automatically by schwab-py (asyncio=False)
```

---

### Issue #2: Startup Token Validation Gap

**Problem:**
`client_from_token_file()` successfully loads even if the **access token is already expired**. It doesn't validate the token - it just loads it.

```
Timeline:
├─ App starts
├─ Token file loaded successfully ✓
├─ Access token is 2 hours old (expired after 30 min)
├─ First API call → 401 Unauthorized ❌
```

**Solution:**
Added a **health check API call** immediately after loading the token to validate it:

```python
self.client = auth.client_from_token_file(...)
logger.info("Schwab API authentication successful (from token file)")

# CRITICAL: Validate token with test API call
logger.info("Validating token with test API call...")
try:
    test_response = self.client.get_user_preference()
    if test_response.status_code != 200:
        raise Exception(f"Token validation failed: HTTP {test_response.status_code}")
    logger.info("✓ Token validated successfully")
except Exception as validation_error:
    logger.warning(f"Token validation failed: {validation_error}")
    raise  # Triggers manual refresh in except block
```

This ensures:
1. If access token is expired, we detect it **at startup**
2. The exception triggers the **existing manual refresh flow**
3. App fully authenticates before showing the UI

---

### Issue #3: Manual 401 Interception

**Problem:**
In `get_positions_for_symbol()`, we were **manually checking for 401** and raising our own exception:

```python
if response.status_code == 401:
    logger.error("401 Unauthorized - token may be expired")
    raise Schwab401Error(...)  # ❌ Prevents schwab-py auto-refresh!
```

This **short-circuits** schwab-py's ability to auto-refresh and retry.

**Solution:**
Removed the manual 401 check and let schwab-py handle it:

```python
# Let schwab-py handle 401s and token refresh automatically
if response.status_code == 200:
    # Parse successful response
    ...
else:
    # Log unexpected status (401s handled by schwab-py)
    logger.warning(f"Unexpected status {response.status_code}")
    positions[account_name] = 0
```

---

## How Token Refresh Works Now

### At Startup

```
1. App starts → Load token from file
2. Make test API call to validate token
   ├─ If 200 OK → Token is valid, continue ✓
   └─ If error → Token expired
       ├─ Trigger manual refresh
       ├─ Update token file
       └─ Load client with fresh token ✓
```

### During Runtime

```
User action → API call needed
├─ schwab-py makes API call
├─ If 200 OK → Return response ✓
└─ If 401 Unauthorized
    ├─ schwab-py automatically refreshes token
    ├─ schwab-py retries API call
    └─ Return response ✓
```

---

## Files Modified

1. **`src/schwab_client.py`**
   - Added startup token validation test call
   - Removed all 7 calls to `_refresh_token_if_needed()`
   - Removed manual 401 interception in `get_positions_for_symbol()`
   - Kept `_manual_token_refresh()` for startup bootstrap

---

## Testing

### Before Fix
```
App starts → 401 error on first API call
User gets "Please re-authenticate" error
```

### After Fix
```
Scenario 1: Token is fresh
├─ App starts
├─ Validation test call succeeds
└─ All API calls work ✓

Scenario 2: Access token expired (< 30 min old)
├─ App starts
├─ Validation test call fails
├─ Manual refresh triggered
├─ Token refreshed successfully
└─ All API calls work ✓

Scenario 3: Refresh token expired (7+ days)
├─ App starts
├─ Validation test call fails
├─ Manual refresh fails
├─ User sees "Please re-authenticate"
└─ User must re-auth via Settings tab
```

---

## Key Takeaways

1. **Don't fight the library** - schwab-py with `asyncio=False` handles token refresh automatically. Don't try to do it manually.

2. **Validate at startup** - `client_from_token_file()` doesn't validate the token. Make a test API call to ensure it's valid.

3. **Don't intercept 401s** - Let schwab-py handle 401 errors and auto-refresh. Don't manually check `response.status_code == 401`.

4. **Manual refresh only for bootstrap** - Use `_manual_token_refresh()` only at startup when client doesn't exist yet. Never call it during runtime.

---

## Related Documentation

- `SINGLETON_CLIENT_FIX.md` - Schwab client singleton pattern
- Schwab OAuth docs (in `temp-doc.md`)

