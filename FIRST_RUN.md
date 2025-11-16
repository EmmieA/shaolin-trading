# First Run - Quick Start Guide

## You're Here Because...

You have your Schwab developer credentials (API Key and Secret) and want to test if they work!

## Prerequisites

1. ✅ Python 3.9+ installed
2. ✅ Dependencies installed: `pip install -r requirements.txt`
3. ✅ Created `.env` file from `env.template`
4. ✅ Added your SCHWAB_API_KEY and SCHWAB_API_SECRET to `.env`

## Step 1: Test Authentication

Run this simple test script:

```bash
python verify_schwab_auth.py
```

### What Will Happen:

1. **Script checks your credentials**
   - Verifies API key and secret are in `.env`
   
2. **Browser opens automatically**
   - You'll be redirected to Schwab login page
   - Log in with your Schwab username/password
   
3. **Authorize the app**
   - Schwab will ask you to authorize the application
   - Click "Allow" or "Authorize"
   
4. **Redirect happens**
   - Browser will try to go to `https://localhost:8182/?code=...`
   - **This page won't load** - that's NORMAL!
   - You'll see "This site can't be reached" or similar
   
5. **Copy the URL**
   - Look at the browser address bar
   - Copy the ENTIRE URL (should be very long)
   - Example: `https://localhost:8182/?code=ABC123XYZ789...&session_id=...`
   - Paste it back into the terminal when prompted
   
6. **Success!**
   - Token is saved to `tokens/schwab_token.json`
   - Your accounts are listed
   - You're ready to go!

## Step 2: What You'll See

If successful, you'll see something like:

```
✓ Successfully connected to Schwab API!

Found 3 account(s):

  1. Account: ****1234
     Hash: ABC123XYZ789DEF456

  2. Account: ****5678
     Hash: GHI789JKL012MNO345

  3. Account: ****9012
     Hash: PQR456STU789VWX012
```

## Step 3: Add Account Mappings

Copy the account hashes and add them to your `.env` file:

```env
# Replace with your actual account hashes from the test output
ACCOUNT_HASH_IRA=ABC123XYZ789DEF456
ACCOUNT_HASH_JOINT=GHI789JKL012MNO345
ACCOUNT_HASH_INDIVIDUAL=PQR456STU789VWX012
```

Use names that match what you use in Excel!

## Troubleshooting

### "API Key not set in .env"

Edit your `.env` file and make sure it has:
```env
SCHWAB_API_KEY=your_actual_key_here
SCHWAB_API_SECRET=your_actual_secret_here
```

### "schwab-py not installed"

Run:
```bash
pip install schwab-py
```

### "Authentication failed"

**Check these:**
- API Key is correct (copy it again from developer portal)
- API Secret is correct
- Callback URL in developer portal is: `https://localhost:8182`
- Callback URL in `.env` matches: `SCHWAB_CALLBACK_URL=https://localhost:8182`

### "Invalid redirect URI"

The callback URL must match EXACTLY between:
- Schwab developer portal (in your app settings)
- Your `.env` file

Both should be: `https://localhost:8182`

### Browser doesn't open

If the browser doesn't open automatically:
1. Look for a URL printed in the terminal
2. Copy it and paste into your browser manually
3. Continue with the login process

### "Didn't copy entire URL"

Make sure you copied from `https://` all the way to the end, including the `code=` parameter. The URL will be very long!

## What Gets Created

After successful authentication:

```
shaolin-trading/
├── .env                    # Your credentials
└── tokens/
    └── schwab_token.json   # OAuth token (auto-refreshes)
```

Both files are git-ignored for security.

## Token Lifespan

The token will:
- Last for a certain period (check Schwab docs)
- Auto-refresh when possible
- If it expires completely, just run `verify_schwab_auth.py` again

## Next Steps

Once authentication works:

1. ✅ Configure your Excel file path in `.env`
2. ✅ Set up cell ranges to point to your data
3. ✅ Run main app in paper trading mode: `python main.py`

## Still Stuck?

Check the logs:
```bash
cat logs/trading_*.log
```

Or review:
- `CREDENTIAL_SETUP.md` - Detailed credential guide
- `SETUP_GUIDE.md` - Full setup documentation
- `README.md` - Project overview

