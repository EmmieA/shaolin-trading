# Schwab API Testing Guide

## ✅ What's Implemented

The Schwab API integration is now **fully functional** with:

- ✅ OAuth2 authentication (browser-based first-time, token-based after)
- ✅ Order submission (MARKET, LIMIT, STOP, STOP_LIMIT)
- ✅ All duration types (DAY, GTC, GTC_EXT, EXT, EXTO, GTC_EXTO, AM, PM)
- ✅ Account validation
- ✅ Quote retrieval
- ✅ Account info retrieval
- ✅ Error handling and logging

---

## 🔧 Configuration Checklist

### 1. Verify `.env` File Has:

```env
# Schwab API Credentials (from https://developer.schwab.com/)
SCHWAB_API_KEY=your_api_key_here
SCHWAB_API_SECRET=your_secret_here
SCHWAB_CALLBACK_URL=https://localhost:8182

# Account Hashes (one per account)
ACCOUNT_HASH_ORO=your_oro_account_hash
ACCOUNT_HASH_MAIN=your_main_account_hash
ACCOUNT_HASH_M_IRA=your_m_ira_account_hash

# Paper Trading Mode
PAPER_TRADING=False  # SET TO FALSE FOR REAL ORDERS!
```

### 2. Get Account Hashes

Account hashes are **encrypted identifiers** Schwab uses instead of account numbers.

**To get them:**

1. Authenticate once (first run will prompt for login)
2. Call the API to list accounts
3. Schwab will return account hashes
4. Add them to `.env` as shown above

**Helper script to get account hashes:**

```python
# Run this ONCE after first authentication
from src.schwab_client import SchwabClient

client = SchwabClient(paper_trading=False)
client.authenticate()

# Get all accounts
response = client.client.get_accounts()
if response.status_code == 200:
    accounts = response.json()
    for account in accounts:
        print(f"Account: {account['securitiesAccount']['accountNumber']}")
        print(f"Hash: {account['securitiesAccount']['hashValue']}")
        print()
```

---

## 🧪 Testing Workflow

### Step 1: Start with Paper Trading ✅

**Keep `PAPER_TRADING=True` initially!**

This mode:
- Simulates order submission
- Saves to local database
- Logs everything
- **Does NOT send orders to Schwab**

Test the entire UI flow:
1. Load orders from Excel
2. Submit orders
3. View in Active Orders tab
4. Test Cancel & Replace
5. Check History tab

### Step 2: First Authentication with Real API

When ready for real testing:

1. Set `PAPER_TRADING=False` in `.env`
2. Restart the app
3. Click "Submit Orders"
4. **A browser window will open** asking you to log in to Schwab
5. After successful login, it redirects to `https://localhost:8182`
6. The app captures the auth code and saves a token to `tokens/schwab_token.json`
7. Future runs will use the saved token (no browser needed!)

**Token is valid for 7 days** - after that, you'll need to re-authenticate.

### Step 3: Validate Accounts

Before submitting real orders, test account access:

```python
from src.schwab_client import SchwabClient

client = SchwabClient(paper_trading=False)
client.authenticate()

# Validate your accounts
account_names = ['ORO', 'MAIN', 'M IRA']
if client.validate_accounts(account_names):
    print("✅ All accounts validated!")
else:
    print("❌ Account validation failed - check logs")
```

### Step 4: Test with Small Orders

**Start SMALL!**

1. Create a test order in Excel:
   - Pick a low-priced stock
   - Use 1 share quantity
   - Use LIMIT order (set price away from market so it won't fill immediately)

2. Submit through the app

3. **Verify in Schwab**:
   - Log in to ThinkOrSwim
   - Check Working Orders
   - You should see your order!

4. **Cancel it** from the app (test Cancel All)

5. Verify cancellation in ThinkOrSwim

### Step 5: Test Cancel & Replace

1. Submit test orders
2. Verify they appear in ThinkOrSwim
3. Change quantities in Excel
4. Use "Cancel & Replace" in Active Orders tab
5. Verify:
   - Old orders cancelled in ThinkOrSwim
   - New orders appear in ThinkOrSwim

---

## 🚨 Safety Features

The app has multiple safety checks:

1. **Confirmation dialogs** before submitting
2. **Paper trading mode** for testing
3. **Account validation** before orders
4. **Order validation** (prices, quantities, etc.)
5. **Detailed logging** of every action
6. **Database tracking** of all orders

---

## 📊 What Gets Logged

Check `logs/shaolin_trading_YYYY-MM-DD.log` for:

- Authentication status
- Account validation results
- Order submission details
- API responses
- Error messages

---

## ⚠️ Important Notes

### OAuth Token Expiration

- Tokens expire after **7 days**
- When expired, the app will prompt for re-authentication
- Keep your `tokens/` folder backed up
- Add `tokens/` to `.gitignore` (already done)

### Account Hashes

- **Never share account hashes** - they're like passwords
- They don't expire
- If compromised, revoke API access at Schwab Developer Portal

### Rate Limits

Schwab API has rate limits:
- **120 requests per minute**
- Your husband's typical usage won't hit this
- But if you get 429 errors, that's why

### Order Types Supported

- ✅ MARKET
- ✅ LIMIT
- ✅ STOP
- ✅ STOP_LIMIT
- ❌ TRAILING_STOP (not implemented yet - let me know if needed!)

### Duration Types

All supported:
- DAY
- GTC (Good Till Cancelled)
- GTC_EXT (GTC + extended hours)
- EXT (extended hours today)
- EXTO (extended hours only)
- GTC_EXTO (GTC extended hours only)
- AM (pre-market)
- PM (after-hours)

---

## 🐛 Troubleshooting

### "Authentication failed"

- Check `SCHWAB_API_KEY` and `SCHWAB_API_SECRET` in `.env`
- Make sure they match your Schwab Developer Portal app
- Verify callback URL matches: `https://localhost:8182`

### "No account hash found"

- You need to add `ACCOUNT_HASH_[NAME]=<hash>` to `.env`
- Use the helper script above to get your account hashes
- Account names must match Excel exactly (case-insensitive)

### "Order submission failed - Status 401"

- Token expired - re-authenticate
- Delete `tokens/schwab_token.json` and restart app

### "Order submission failed - Status 400"

- Invalid order specification
- Check logs for details
- Common issues:
  - LIMIT order missing limit_price
  - STOP order missing stop_price
  - Invalid quantity

### Orders not appearing in ThinkOrSwim

- Check order status in History tab
- Look for error messages in logs
- Verify `PAPER_TRADING=False`
- Check that Schwab API returned order ID

---

## ✅ Ready for Production

Once you've tested:

1. ✅ Authentication works
2. ✅ Accounts validate
3. ✅ Test orders submit successfully
4. ✅ Orders appear in ThinkOrSwim
5. ✅ Cancel & Replace works
6. ✅ Your husband is comfortable with the flow

**Then you're ready for daily use!** 🎉

---

## 📞 Support

If you encounter issues:

1. Check the logs first (`logs/` folder)
2. Verify `.env` configuration
3. Test in paper trading mode
4. Check Schwab Developer Portal for API status

---

**Remember:** Start with paper trading, move to small test orders, then gradually increase to real usage!

