# eTrade Authentication Troubleshooting Guide

## Common Issues and Solutions

### Issue 1: 500 Internal Server Error on Authorization Page

**Symptoms:**
```
URL: https://api.etrade.com/oauth/authorize?key=...&token=...
Error: Unable to instantiate Action, com.etrade.myetrade.LoginAction
ClassNotFoundException: com.etrade.myetrade.LoginAction
```

**Cause:** eTrade's production API server is experiencing issues (server-side problem, not your code).

**Solutions:**

1. **Use Sandbox Instead** (Recommended for testing):
   ```env
   ETRADE_SANDBOX=True
   ```
   Restart the app and try again. Sandbox is more stable for testing.

2. **Wait and Retry**: eTrade's production API might be undergoing maintenance. Try again in 15-30 minutes.

3. **Check eTrade Status**: Visit eTrade's developer forum or contact their support to check if there are known issues.

---

### Issue 2: 401 Unauthorized - Token Rejected

**Symptoms:**
```
oauth_problem=token_rejected
Token request failed with code 401
```

**Causes and Solutions:**

#### A. Verification Code Expired

OAuth 1.0a verification codes expire quickly (usually within 5-10 minutes).

**Solution:**
- Start the auth flow again
- Complete it faster (don't wait between steps)
- Copy/paste the verification code immediately after receiving it

#### B. Wrong API Environment

You might be using production credentials with sandbox URL (or vice versa).

**Check:**
```env
# Make sure these match
ETRADE_SANDBOX=True  # or False
ETRADE_CONSUMER_KEY=...  # Should be for sandbox or production
ETRADE_CONSUMER_SECRET=...  # Should match the key
```

**Solution:**
- If testing, use `ETRADE_SANDBOX=True` with **sandbox credentials**
- If production, use `ETRADE_SANDBOX=False` with **production credentials**

#### C. Incorrect Verification Code

You might have copied the wrong code or included extra characters.

**Solution:**
- Make sure you copy ONLY the verification code (no spaces, no extra characters)
- The code is usually alphanumeric (e.g., `ABC123XYZ`)
- Don't include any surrounding text

#### D. Request Token Expired

The request token (obtained in step 1) expires if you wait too long before authorizing.

**Solution:**
- Complete the entire flow within 5-10 minutes
- Don't leave the authorization page open for too long
- If you waited too long, restart from the beginning

---

### Issue 3: Sandbox vs Production Confusion

**Understanding the Difference:**

| Environment | URL | Purpose | Credentials |
|-------------|-----|---------|-------------|
| **Sandbox** | `https://apisb.etrade.com` | Testing | Sandbox consumer key/secret |
| **Production** | `https://api.etrade.com` | Live trading | Production consumer key/secret |

**Important Notes:**
- Sandbox and production use **different** consumer keys
- You need to create separate apps in eTrade's developer portal for each
- Sandbox returns mock data (not your real accounts)
- Production uses real accounts and real money

**Recommendation:** Always test in sandbox first!

---

### Issue 4: Consumer Key/Secret Mismatch

**Symptoms:**
- 401 errors during authentication
- "Invalid consumer" errors

**Solution:**

1. **Verify your credentials** in `.env`:
   ```env
   ETRADE_CONSUMER_KEY=your_key_here
   ETRADE_CONSUMER_SECRET=your_secret_here
   ```

2. **Check which environment** your credentials are for:
   - Log into eTrade Developer Portal
   - Check if your app is for Sandbox or Production
   - Make sure `ETRADE_SANDBOX` matches

3. **Regenerate credentials** if needed:
   - Go to eTrade Developer Portal
   - Delete and recreate your app
   - Copy the new credentials

---

### Issue 5: "No eTrade client available"

**Cause:** eTrade credentials not configured or app not restarted after adding them.

**Solution:**

1. Add credentials to `.env`:
   ```env
   ETRADE_CONSUMER_KEY=your_key_here
   ETRADE_CONSUMER_SECRET=your_secret_here
   ETRADE_SANDBOX=True
   ```

2. **Restart the application** completely (credentials are loaded at startup)

3. Check logs for initialization errors:
   ```
   Initializing eTrade client (SANDBOX mode)
   ```

---

## Debugging Steps

### Step 1: Enable Debug Logging

Change log level in `.env`:
```env
LOG_LEVEL=DEBUG
```

Restart the app. This will show detailed OAuth flow information.

### Step 2: Verify Configuration

Run this in Python to check your config:
```python
from config import Config
print(f"Consumer Key: {Config.ETRADE_CONSUMER_KEY[:20]}...")
print(f"Sandbox Mode: {Config.ETRADE_SANDBOX}")
```

### Step 3: Test with Sandbox First

Always start with sandbox:
```env
ETRADE_SANDBOX=True
```

Once sandbox works, then try production.

### Step 4: Check eTrade API Status

- Visit: https://developer.etrade.com/
- Check for maintenance announcements
- Look for known issues in the forum

### Step 5: Verify OAuth Flow Timing

The entire flow should complete within 5-10 minutes:
1. Click "Authenticate with eTrade" → Get request token
2. Open browser → Authorize app (< 2 minutes)
3. Copy verification code → Submit immediately (< 1 minute)
4. Exchange for access token (automatic)

If any step takes longer, restart the flow.

---

## OAuth 1.0a Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│ Step 1: Get Request Token                                   │
│ App → eTrade: "Give me a request token"                     │
│ eTrade → App: request_token + request_token_secret          │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 2: User Authorization                                   │
│ App → Browser: Open authorization URL                       │
│ User → eTrade: Log in and click "Accept"                    │
│ eTrade → User: Display verification code                    │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 3: Exchange for Access Token                           │
│ User → App: Enter verification code                         │
│ App → eTrade: Exchange code for access token                │
│ eTrade → App: access_token + access_token_secret            │
└─────────────────────────────────────────────────────────────┘
```

**Common Failure Points:**
- ⚠️ Request token expires (Step 1 → Step 2 delay)
- ⚠️ Verification code expires (Step 2 → Step 3 delay)
- ⚠️ Wrong credentials (any step)
- ⚠️ Server issues (eTrade side)

---

## Quick Checklist

Before authenticating, verify:

- [ ] `.env` has `ETRADE_CONSUMER_KEY` and `ETRADE_CONSUMER_SECRET`
- [ ] `ETRADE_SANDBOX=True` for testing
- [ ] App has been restarted after adding credentials
- [ ] Using sandbox credentials with `ETRADE_SANDBOX=True`
- [ ] eTrade API is not showing maintenance messages
- [ ] Ready to complete the flow quickly (< 5 minutes)

---

## Still Having Issues?

### Check the Logs

Look in `logs/shaolin_trading_YYYY-MM-DD.log` for:
```
Initializing eTrade client (SANDBOX mode)
Request token obtained successfully
Exchanging verification code for access token...
```

### Common Log Messages

**Good:**
```
Access token obtained successfully
Token saved to tokens/etrade_token.json
eTrade authentication successful
```

**Bad:**
```
Token request failed with code 401
oauth_problem=token_rejected
Failed to get request token from eTrade
```

### Get Help

1. Check logs in `logs/` directory
2. Look for ERROR messages
3. Note which step failed (request token, authorization, or access token)
4. Check eTrade Developer Portal for account status
5. Verify credentials match the environment (sandbox vs production)

---

## Production API Issues (Current)

As of November 2024, eTrade's production API has shown intermittent 500 errors:
```
ClassNotFoundException: com.etrade.myetrade.LoginAction
```

This is an eTrade server-side issue. If you encounter this:
1. Use sandbox instead (`ETRADE_SANDBOX=True`)
2. Wait 30 minutes and try production again
3. Contact eTrade support if the issue persists

The sandbox environment is generally more stable for testing.

