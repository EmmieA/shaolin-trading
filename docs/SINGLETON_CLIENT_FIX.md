# Schwab Client Singleton Pattern Fix

## Problem Identified

The application was using a **hybrid pattern** for the Schwab client that could cause token conflicts and authentication issues.

## Previous Implementation (Problematic)

### Mixed Pattern - Both Singleton AND Multiple Instances

**In MainWindow (Correct):**
```python
# Create ONE shared instance
self.schwab_client = SchwabClient()
self.schwab_client.authenticate()

# Pass to all tabs
self.buy_tab = BuyTab(self.db, self.schwab_client, self)
self.sell_tab = SellTab(self.db, self.schwab_client, self)
self.active_orders_tab = ActiveOrdersTab(self.db, self.schwab_client, self)
```

**In Tabs (Problematic):**
```python
# Fallback: Create NEW instance if shared one is None
if not self.schwab_client:
    self.schwab_client = SchwabClient()  # ❌ NEW CLIENT
    self.schwab_client.authenticate()
```

## Issues This Caused

### 1. **Multiple Token File Operations**
- Each client instance reads/writes `tokens/schwab_token.json`
- Potential race conditions when multiple clients refresh simultaneously
- One client's token update could overwrite another's

### 2. **Separate Authentication State**
- Client A might have refreshed token
- Client B might be using expired token
- No shared state between instances

### 3. **Unnecessary Re-authentication**
- Each new client authenticates independently
- User might see auth prompts even when singleton is authenticated
- Wastes API calls and user time

### 4. **Token Refresh Conflicts**
```
Timeline Example:
10:00 - Singleton refreshes token, saves to file
10:01 - Tab creates new client, loads old token from file
10:02 - New client tries to use expired access token
10:03 - User sees auth error even though singleton has valid token!
```

### 5. **Debugging Nightmare**
- Logs show "authenticated successfully" but user still gets errors
- Hard to trace which client instance is causing issues
- Token state is inconsistent across the application

## New Implementation (Correct Singleton)

### Strict Singleton Pattern

**One Client, Created Once:**
```python
# MainWindow creates THE ONLY instance
self.schwab_client = SchwabClient()
self.schwab_client.authenticate()

# All tabs receive and use this SAME instance
self.buy_tab = BuyTab(self.db, self.schwab_client, self)
```

**Tabs Never Create Their Own:**
```python
# If no client provided = initialization error
if not self.schwab_client:
    # Show error to user, don't create new client
    QMessageBox.critical(self, "Error", "Schwab client not available")
    return
```

## Benefits of Singleton Pattern

### ✅ **Single Source of Truth**
- One client = one token state
- All tabs see the same authentication status
- No conflicting states

### ✅ **Thread-Safe Token Operations**
- Only one client writes to token file
- No race conditions
- Consistent token refresh behavior

### ✅ **Better Error Handling**
- If singleton fails to authenticate, entire app knows
- User gets one clear message, not multiple confusing ones
- Easier to debug and log

### ✅ **Efficient Resource Usage**
- One HTTP connection pool
- One set of API rate limits
- One authentication flow

### ✅ **Predictable Behavior**
- Token refresh happens in one place
- All operations use same authenticated client
- State is consistent across all tabs

## Implementation Details

### Files Modified

1. **`src/gui_pyqt/buy_tab.py`**
   - Removed fallback client creation in `submit_orders()`
   - Now shows error if client is None instead of creating new one

2. **`src/gui_pyqt/sell_tab.py`**
   - Removed fallback client creation in `submit_orders()`
   - Now shows error if client is None instead of creating new one

3. **`src/gui_pyqt/active_orders_tab.py`**
   - Removed fallback client creation in `__init__()`
   - Logs error but doesn't create new instance

### Error Messages

**When client is None (should never happen in production):**
```
"Schwab client not available. Please restart the application or re-authenticate in Settings."
```

This indicates an initialization problem that should be fixed, not worked around.

## How This Fixes Auth Re-prompt Issues

The singleton pattern ensures:

1. **One token refresh flow**: Only the singleton manages token refresh
2. **Consistent state**: All tabs see the same authentication status
3. **No conflicts**: Can't have one client with fresh token, another with expired
4. **Predictable behavior**: Token refresh in `authenticate()` benefits entire app

Combined with the auth fix (manual token refresh on startup), this creates a robust authentication system:

```
App Start:
  ↓
Create Singleton SchwabClient
  ↓
Authenticate (with auto-refresh on startup)
  ↓
Pass singleton to all tabs
  ↓
All tabs use SAME client for ALL operations
  ↓
Token refresh happens ONCE in singleton
  ↓
All tabs benefit from refreshed token
```

## Testing

### Verify Singleton Pattern

1. **Check logs on startup:**
   - Should see ONE "Initializing shared Schwab client" message
   - Should NOT see "creating new instance" anywhere

2. **Submit orders after 30+ minutes:**
   - Should see ONE token refresh
   - All subsequent operations should use refreshed token

3. **Multiple tabs active:**
   - Submit order from Buy tab
   - Immediately submit from Sell tab
   - Should NOT see multiple authentication attempts

### Error Cases (Should Never Happen)

If you see "Schwab client not available" error:
- This indicates a bug in MainWindow initialization
- Should be fixed at initialization, not worked around
- Check MainWindow constructor for exceptions

## Architectural Benefits

### Clear Responsibility Chain

```
MainWindow
  └─ Creates and owns SchwabClient (singleton)
     ├─ Handles authentication
     └─ Passes client to tabs
        └─ Tabs USE client (never create)
```

### Single Point of Failure
- If auth fails, it fails once at startup
- User gets one clear message
- No confusing "works sometimes" behavior

### Easy Maintenance
- Token refresh logic in one place
- Error handling in one place
- Changes to auth flow only affect MainWindow

## Migration Notes

No user action required! This is an internal architectural fix.

The app should now:
- Authenticate once on startup
- Never create multiple client instances
- Handle token refresh consistently across all operations

## Related Fixes

This singleton fix works together with:
- **Auth Fix** (`AUTH_FIX_SUMMARY.md`): Handles startup token refresh
- **Token Refresh Logic** (`_refresh_token_if_needed`): Handles runtime token refresh

All three work together to create a robust, user-friendly authentication system.

