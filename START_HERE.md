# 🚀 START HERE - You Have Your Credentials!

## You're Ready to Test!

Since you have your Schwab API Key and Secret, here's what to do right now:

## 1. Edit Your .env File

Open the `.env` file you created and make sure it has:

```env
SCHWAB_API_KEY=paste_your_actual_key_here
SCHWAB_API_SECRET=paste_your_actual_secret_here
SCHWAB_CALLBACK_URL=https://localhost:8182
```

**Important**: Remove any quotes around the values, just paste the keys directly.

## 2. Install Dependencies (if you haven't)

```bash
pip install -r requirements.txt
```

This will install:
- `schwab-py` (for Schwab API)
- `xlwings` (for Excel integration)
- Other utilities

## 3. Run the Authentication Test

```bash
python verify_schwab_auth.py
```

### What Happens:

1. **Browser opens** → You log in to Schwab
2. **Authorize the app** → Click "Allow"
3. **Browser shows error page** → This is NORMAL!
4. **Copy the URL** from browser address bar (entire thing!)
5. **Paste it** back in the terminal
6. **Done!** → You'll see your accounts listed

## 4. Expected Output

```
✓ Successfully connected to Schwab API!

Found 3 account(s):

  1. Account: ****1234
     Hash: ABC123...

  2. Account: ****5678
     Hash: DEF456...
```

Copy those hashes - you'll need them!

## 5. Add Account Mappings to .env

Add these lines to your `.env` file:

```env
ACCOUNT_HASH_IRA=the_hash_from_step_4
ACCOUNT_HASH_JOINT=another_hash_from_step_4
```

Use names that match what you'll use in Excel.

## 6. What You Get

After this test:
- ✅ Schwab API is working
- ✅ Authentication token saved (`tokens/schwab_token.json`)
- ✅ You know your account hashes
- ✅ Ready to configure Excel integration

## Next Step: Excel Configuration

Once authentication works, you need to:
1. Tell the app where your Excel file is
2. Tell it which cells contain the order data

Edit `.env`:
```env
EXCEL_FILE_PATH=C:/path/to/your/portfolio.xlsx
EXCEL_SHEET_NAME=YourSheetName
CELL_ACCOUNTS=A2:A50
CELL_SYMBOLS=B2:B50
CELL_QUANTITIES=C2:C50
CELL_ACTION=D2:D50
```

See [EXCEL_TEMPLATE.md](EXCEL_TEMPLATE.md) for details on mapping to your existing Excel setup.

## Ready to Test End-to-End?

Once Excel is configured:

```bash
python main.py
```

This will:
1. Read orders from Excel
2. Show confirmation dialog
3. Submit to Schwab (simulated if `PAPER_TRADING=True`)
4. Log everything

## Need Help?

**Authentication issues?** → See [CREDENTIAL_SETUP.md](CREDENTIAL_SETUP.md)

**Excel setup questions?** → See [EXCEL_TEMPLATE.md](EXCEL_TEMPLATE.md)

**General setup?** → See [SETUP_GUIDE.md](SETUP_GUIDE.md)

**First time?** → See [FIRST_RUN.md](FIRST_RUN.md)

## Ready to Deploy? 📦

Once everything is working on your machine and you want to install on another computer:

**See:** [QUICK_BUILD_GUIDE.md](QUICK_BUILD_GUIDE.md) for fastest path

**Or:** [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for complete details

These guides show you how to:
- Create a standalone `.exe` file (no Python needed on target)
- Package everything for easy transfer
- Install and configure on the target machine

## Let's Go! 🎯

Run this now:
```bash
python verify_schwab_auth.py
```

