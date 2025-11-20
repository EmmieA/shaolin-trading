# eTrade Integration Setup Guide

This guide walks you through setting up eTrade API integration with Shaolin Trading.

## Overview

eTrade uses **OAuth 1.0a** for authentication, which is different from Schwab's OAuth 2.0. The key differences:

- **Schwab**: Uses callback URLs with authorization codes
- **eTrade**: Uses verification codes that users manually copy/paste

## Prerequisites

1. **eTrade Developer Account**
   - Sign up at: https://developer.etrade.com/
   - Create an application to get your Consumer Key and Consumer Secret

2. **Sandbox vs Production**
   - **Sandbox**: For testing (uses fake data, no real trades)
   - **Production**: For live trading (requires approval from eTrade)

## Step 1: Get API Credentials

1. Log into your eTrade account
2. Go to the eTrade Developer Platform
3. Create a new application
4. Note your **Consumer Key** and **Consumer Secret**

## Step 2: Configure Environment Variables

Add these lines to your `.env` file:

```env
# eTrade API Configuration
ETRADE_CONSUMER_KEY=your_consumer_key_here
ETRADE_CONSUMER_SECRET=your_consumer_secret_here
ETRADE_SANDBOX=True  # Set to False for production
```

**Important Notes:**
- Keep your Consumer Secret secure (never commit to git)
- Start with `ETRADE_SANDBOX=True` for testing
- Only set `ETRADE_SANDBOX=False` after testing in sandbox

## Step 3: Authenticate

### Option A: Using the GUI (Recommended)

1. Launch the application: `python main.py`
2. Go to the **Settings** tab
3. Scroll to the **eTrade Authentication** section
4. Click **"Authenticate with eTrade"**
5. A dialog will open with an authorization URL
6. Click **"Open in Browser"**
7. Log into your eTrade account
8. Click **"Accept"** to authorize the application
9. Copy the **verification code** displayed
10. Paste it into the dialog and click **"Submit"**

### Option B: Using the Command Line

Run the verification script:

```bash
python verify_etrade_auth.py
```

Follow the prompts to complete authentication.

## Step 4: Configure Account Mappings

Map your Excel account names to eTrade account IDs in your `.env` file.

**CRITICAL**: The suffix after `ETRADE_ACCOUNT_HASH_` must **exactly match** the account name in your Excel column header.

### Example

If your Excel has these column headers:
```
Row 1:  | MIRA | JOINT | IRA |
```

Then your `.env` should have:
```env
# eTrade Account Mappings (suffix MUST match Excel column name)
ETRADE_ACCOUNT_HASH_MIRA=12345678
ETRADE_ACCOUNT_HASH_JOINT=87654321
ETRADE_ACCOUNT_HASH_IRA=11223344
```

**Finding Your Account IDs:**

1. After authentication, run:
   ```bash
   python verify_etrade_auth.py
   ```
2. The script will list your accounts with their IDs
3. Add the appropriate mappings to `.env`

**Naming Convention:**
- Use `ETRADE_ACCOUNT_HASH_` prefix
- Follow with your **exact** Excel column header name (case-insensitive, but use uppercase for clarity)
- Example: If Excel has "MIRA", use `ETRADE_ACCOUNT_HASH_MIRA`
- The matching is case-insensitive: `ETRADE_ACCOUNT_HASH_mira` would also work, but uppercase is recommended for consistency

## Step 5: Test Account Mappings

1. Go to **Settings** tab in the application
2. Click **"Test Account Mappings"**
3. Verify both Schwab and eTrade accounts are listed

## Token Management

### Token Expiration

eTrade tokens expire at **midnight Eastern Time** each day. You'll need to re-authenticate daily.

### Token Renewal

If your token becomes inactive (no API calls for 2+ hours):

1. Go to **Settings** tab
2. Click **"Renew Access Token"** in the eTrade section
3. This reactivates the token without re-authenticating

### Token Revocation

To manually revoke your token:

```python
from src.etrade_client import ETradeClient

client = ETradeClient()
client.authenticate()
client.revoke_access_token()
```

## Sandbox vs Production

### Sandbox Environment

- **URL**: `https://apisb.etrade.com`
- **Purpose**: Testing without real trades
- **Data**: Returns sample/mock data
- **Trades**: Not executed in real markets
- **Configuration**: `ETRADE_SANDBOX=True`

### Production Environment

- **URL**: `https://api.etrade.com`
- **Purpose**: Live trading
- **Data**: Real market data
- **Trades**: Executed in real markets
- **Configuration**: `ETRADE_SANDBOX=False`

**⚠️ Warning**: Only use production after thorough testing in sandbox!

## Troubleshooting

### "No eTrade client available"

**Solution**: Make sure you've added eTrade credentials to `.env` and restarted the app.

### "Token validation failed"

**Causes**:
- Token expired (past midnight ET)
- Token inactive for 2+ hours
- Invalid credentials

**Solution**: Re-authenticate using Settings tab.

### "No account hash found for account: XYZ"

**Solution**: Add the account mapping to `.env`:
```env
ETRADE_ACCOUNT_HASH_XYZ=your_account_id
```

### "Failed to get request token"

**Causes**:
- Invalid Consumer Key/Secret
- Network connectivity issues
- eTrade API is down

**Solution**: 
1. Verify credentials in `.env`
2. Check eTrade API status
3. Try again in a few minutes

## API Rate Limits

eTrade has rate limits on API calls:
- Be mindful of excessive API requests
- The client automatically handles token refresh
- Avoid rapid repeated authentication attempts

## Security Best Practices

1. **Never commit credentials**: Keep `.env` in `.gitignore`
2. **Use sandbox first**: Test thoroughly before production
3. **Rotate credentials**: Periodically regenerate Consumer Keys
4. **Monitor activity**: Check eTrade account for unexpected activity
5. **Revoke unused tokens**: Use the revoke feature when done

## Next Steps

After successful authentication:

1. Configure your Excel spreadsheet with eTrade accounts
2. Test order submission in paper trading mode
3. Verify orders appear correctly in eTrade
4. Gradually transition to production

## Support

For eTrade API issues:
- Documentation: https://developer.etrade.com/
- Support: Contact eTrade Developer Support

For Shaolin Trading issues:
- Check logs in `logs/` directory
- Review error messages in the application
- Consult the main README.md

