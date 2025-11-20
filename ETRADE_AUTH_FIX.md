# ETrade Authentication Fix

## Problem Identified

The ETrade authentication was failing with a 500 error when opening the browser for user authorization.

## Root Cause

The authorization URL was incorrectly using the API base URL:
- **Incorrect (Sandbox)**: `https://apisb.etrade.com/oauth/authorize`
- **Incorrect (Production)**: `https://api.etrade.com/oauth/authorize`

According to the ETrade API documentation, the authorization URL (where users log in and accept permissions) is **completely separate** from the API endpoints:
- **Correct**: `https://us.etrade.com/e/t/etws/authorize` (same for both sandbox and production)

## What Was Fixed

Updated `src/etrade_client.py` line 220 to use the correct authorization URL:

```python
# Build authorization URL
# Note: The authorization URL is ALWAYS us.etrade.com regardless of sandbox/production
# This is where the user logs in - the sandbox vs production only affects API calls
authorize_url = "https://us.etrade.com/e/t/etws/authorize"
authorization_url = f"{authorize_url}?key={Config.ETRADE_CONSUMER_KEY}&token={request_token}"
```

## ETrade OAuth 1.0a Flow

The correct flow is:

1. **Get Request Token** (API call)
   - Sandbox: `https://apisb.etrade.com/oauth/request_token`
   - Production: `https://api.etrade.com/oauth/request_token`
   
2. **Authorize Application** (User browser)
   - **Always**: `https://us.etrade.com/e/t/etws/authorize?key=...&token=...`
   - User logs in and approves
   - ETrade displays a verification code
   
3. **Get Access Token** (API call)
   - Sandbox: `https://apisb.etrade.com/oauth/access_token`
   - Production: `https://api.etrade.com/oauth/access_token`

## Required Environment Variables

Make sure your `.env` file has these variables set:

```bash
# ETrade API Credentials
ETRADE_CONSUMER_KEY=your_consumer_key_here
ETRADE_CONSUMER_SECRET=your_consumer_secret_here
ETRADE_SANDBOX=True  # Set to False for production

# ETrade Account Mappings (optional, for order submission)
ETRADE_ACCOUNT_HASH_IRA=your_account_hash_here
ETRADE_ACCOUNT_HASH_JOINT=your_account_hash_here
# Add more as needed...
```

## How to Test

1. **Start the application**
   ```bash
   python main.py
   ```

2. **Navigate to Settings Tab**

3. **Click "Authenticate with eTrade"**

4. **Browser should open** to `https://us.etrade.com/e/t/etws/authorize?key=...`

5. **Log in with your ETrade credentials**
   - For sandbox mode, use your sandbox credentials
   - For production mode, use your real credentials

6. **Accept the authorization request**

7. **Copy the verification code** displayed on the page

8. **Paste it into the dialog** and click Submit

9. **Should see success message** and token expiry date

## Troubleshooting

### Still Getting 500 Error?

1. **Check your consumer key and secret** - Make sure they're correct in your `.env` file
2. **Verify sandbox mode** - If using sandbox credentials, make sure `ETRADE_SANDBOX=True`
3. **Check ETrade status** - Visit https://developer.etrade.com/ to check if services are operational

### Authorization Page Not Loading?

1. **Check internet connection**
2. **Try copying the URL manually** from the dialog and pasting into your browser
3. **Check firewall settings** - Make sure browser can access us.etrade.com

### Invalid Verification Code?

1. **Copy the entire code** - Make sure you copied the full code, not just part of it
2. **Don't include spaces** - Trim any leading/trailing spaces
3. **Request token expires in 5 minutes** - If you took too long, click "Authenticate" again to get a new token

## Notes

- **Sandbox vs Production**: The sandbox environment (`ETRADE_SANDBOX=True`) is for testing only. It uses sandbox credentials and doesn't place real orders.
- **Token Expiry**: ETrade tokens expire at midnight US Eastern Time
- **Token Inactivity**: If you don't make API calls for 2+ hours, you'll need to renew the token (use the "Renew Access Token" button in Settings)
- **Paper Trading**: Even in paper trading mode, authentication is real - only order submission is simulated

## Changes Made

- **File**: `src/etrade_client.py`
- **Lines**: 217-224
- **Change**: Fixed authorization URL to use `https://us.etrade.com/e/t/etws/authorize` instead of `{base_url}/oauth/authorize`

