# Schwab API Credential Setup Guide

## Overview

This guide walks you through obtaining Schwab developer credentials and configuring the application.

## Step 1: Register as a Schwab Developer

### 1.1 Visit the Developer Portal

Go to: **https://developer.schwab.com**

### 1.2 Create an Account

- Click "Register" or "Sign Up"
- Use your existing Schwab login OR create a new developer account
- Complete the registration process

### 1.3 Accept Terms

- Read and accept the Schwab API Terms of Service
- Review the API usage guidelines

## Step 2: Create an Application

### 2.1 Navigate to Apps Section

- Log in to the developer portal
- Go to "My Apps" or "Applications"

### 2.2 Create New App

Click "Create New App" and fill in:

**App Name**: `Shaolin Trading` (or whatever you prefer)

**App Description**: 
```
Personal trading automation tool for portfolio management.
Reads calculated order data from Excel and submits orders via Schwab API.
```

**Redirect URI / Callback URL**: 
```
https://localhost:8182
```
*(This is important - must match exactly)*

**App Type**: Individual / Personal Use

### 2.3 Get Your Credentials

After creating the app, you'll receive:

1. **API Key** (also called Client ID or App Key)
   - Long string of characters
   - Example format: `ABC123XYZ789...` (actual will be longer)

2. **API Secret** (also called App Secret)
   - Another long string
   - Example format: `DEF456UVW012...`

**⚠️ IMPORTANT**: 
- Save these immediately
- The secret may only be shown once
- Store them securely (password manager recommended)

## Step 3: Configure the Application

### 3.1 Create .env File

Copy the template:
```bash
cp env.template .env
```

### 3.2 Add Your Credentials

Edit `.env` and replace placeholders:

```env
SCHWAB_API_KEY=your_actual_api_key_here
SCHWAB_API_SECRET=your_actual_api_secret_here
SCHWAB_CALLBACK_URL=https://localhost:8182
```

**Example** (with fake credentials):
```env
SCHWAB_API_KEY=Abc123Xyz789LongStringOfCharactersHere
SCHWAB_API_SECRET=Def456Uvw012AnotherLongStringHere
SCHWAB_CALLBACK_URL=https://localhost:8182
```

### 3.3 Create Tokens Directory

```bash
mkdir tokens
```

This is where your OAuth token will be saved after first login.

## Step 4: First-Time Authentication

### 4.1 Run Authentication Script

We'll create a helper script for this:

```bash
python setup_schwab_auth.py
```

### 4.2 OAuth Flow

The script will:
1. Open your web browser
2. Redirect to Schwab login page
3. Ask you to authorize the app
4. Redirect back to localhost (will show "connection refused" - this is OK!)
5. Copy the full URL from your browser
6. Paste it into the terminal

### 4.3 Token Saved

Once complete, you'll see:
```
✓ Authentication successful!
✓ Token saved to: tokens/schwab_token.json
```

This token will be reused for future sessions (automatically refreshed).

## Step 5: Get Account Information

### 5.1 List Your Accounts

Run the account discovery script:

```bash
python list_schwab_accounts.py
```

This will show all your Schwab accounts with their:
- Account numbers
- Account hashes (needed for API)
- Account types (IRA, Individual, etc.)

### 5.2 Map Accounts in .env

Add account mappings to `.env`:

```env
# Map your Excel account names to Schwab account hashes
ACCOUNT_HASH_IRA=1234567890ABCDEF
ACCOUNT_HASH_JOINT=FEDCBA0987654321
ACCOUNT_HASH_INDIVIDUAL=ABCD1234EFGH5678
```

The left side (after ACCOUNT_HASH_) should match what you use in Excel.
The right side is the hash from Schwab API.

## Step 6: Verify Setup

### 6.1 Test Configuration

```bash
python verify_setup.py
```

This will check:
- ✅ .env file exists and is valid
- ✅ Schwab credentials are set
- ✅ Token file exists
- ✅ Can authenticate with Schwab
- ✅ Can retrieve account information
- ✅ Account mappings are correct

### 6.2 Test Paper Trading

With `PAPER_TRADING=True` in `.env`:

```bash
python main.py
```

Should simulate orders successfully.

## Credential File Locations

After setup, your credentials will be in:

```
shaolin-trading/
├── .env                          # Your credentials (git-ignored)
│   ├── SCHWAB_API_KEY
│   ├── SCHWAB_API_SECRET
│   └── Account mappings
│
└── tokens/
    └── schwab_token.json        # OAuth token (git-ignored)
```

**⚠️ SECURITY**: 
- These files are automatically excluded from git (see `.gitignore`)
- Never commit these files
- Never share them
- Keep backups in a secure location

## Troubleshooting

### "Invalid API Key"

- Double-check you copied the entire key
- Ensure no extra spaces
- Verify the key is from the correct app in developer portal

### "Invalid Redirect URI"

- Must be exactly: `https://localhost:8182`
- Check it matches in both:
  - Developer portal app settings
  - `.env` SCHWAB_CALLBACK_URL

### "Authentication Failed"

- Ensure you copied the ENTIRE URL from the browser after authorization
- Include everything from `https://` to the end
- Try the OAuth flow again

### "Cannot Find Accounts"

- Make sure you're logged into the correct Schwab account
- The developer account must have access to trading accounts
- Check that accounts are enabled for API access

### "Token Expired"

- This is normal after some time
- The app should auto-refresh
- If it doesn't, delete `tokens/schwab_token.json` and re-authenticate

## Security Best Practices

1. **Never share credentials**
   - Don't post in forums
   - Don't share screenshots with credentials visible

2. **Use strong Schwab password**
   - Enable 2FA on Schwab account if available

3. **Secure your computer**
   - Use disk encryption
   - Lock screen when away
   - Keep OS and antivirus updated

4. **Monitor account activity**
   - Check Schwab account regularly
   - Review all orders placed
   - Set up alerts in Schwab

5. **Backup .env securely**
   - Use encrypted backup
   - Store in password manager
   - Don't email to yourself

## Rate Limits

Schwab API has rate limits:
- Usually: X requests per second
- Y requests per day
- Check developer portal for current limits

The application is designed to stay well within these limits for normal usage.

## Production Checklist

Before going live with real trading:

- [ ] API credentials obtained and tested
- [ ] OAuth authentication working
- [ ] All accounts mapped correctly
- [ ] Tested thoroughly in paper trading mode
- [ ] Excel file configured and validated
- [ ] Safety limits set appropriately
- [ ] Logging working and reviewed
- [ ] Understand all order types you'll use
- [ ] Have tested with small amounts first

## Getting Help

**Schwab Developer Support**:
- Developer portal has documentation
- May have support forum or contact
- Check for API status page

**Application Issues**:
- Check `logs/` directory for errors
- See README.md for troubleshooting
- Review error messages carefully

## Next Steps

After credentials are set up:
1. Configure your Excel file (see EXCEL_TEMPLATE.md)
2. Test in paper trading mode
3. Start with small real orders
4. Gradually scale up usage

