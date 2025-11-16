# 🚀 Start Here - PyQt6 Application

## You're Ready to Launch!

The full PyQt6 trading application is built with:
- ✅ Order submission from Excel
- ✅ Cancel orders
- ✅ Cancel & Replace orders
- ✅ Order history tracking
- ✅ Professional multi-tab interface

## Quick Start:

### 1. Install PyQt6

```bash
pip install PyQt6
```

Or install all dependencies:

```bash
pip install -r requirements-pyqt.txt
```

### 2. Launch the Application

```bash
python main.py
```

## What You'll See:

```
┌──────────────────────────────────────────────┐
│  Shaolin Trading - Portfolio Manager         │
├──────────────────────────────────────────────┤
│ 📋 Submit Orders │ 🔄 Active Orders │ 📊 History │ ⚙️ Settings │
└──────────────────────────────────────────────┘
```

## Your Workflow:

### Submit Orders:
1. Click **"📋 Submit Orders"** tab
2. Click **"📥 Load BUY Orders"** or **"📥 Load SELL Orders"**
3. Review orders in table
4. Click **"✅ Submit Orders"**
5. Done! Orders saved to database

### Cancel an Order:
1. Click **"🔄 Active Orders"** tab
2. Select order to cancel
3. Click **"❌ Cancel Selected"**
4. Confirm

### Cancel & Replace (The Big Feature!):
1. **Update your Excel** with new quantities
2. Go to **"🔄 Active Orders"** tab
3. Select order to replace
4. Click **"🔄 Cancel & Replace from Excel"**
5. Choose BUY or SELL
6. Confirm
7. Old order cancelled, new orders submitted! ⚡

### View History:
1. Click **"📊 History"** tab
2. See all orders with color-coded status
3. Track which orders replaced others

## Key Features Explained:

### Order Tracking
Every order you submit is saved in a database with:
- Timestamp
- Account, symbol, quantity
- Status (PENDING → SUBMITTED → FILLED/CANCELLED)
- Relationships (which order replaced which)

### Cancel & Replace Power
This is the killer feature for fast adjustments:
- Your Excel calculations update
- One click to cancel old + submit new
- No manual typing = no missed opportunities!

### Safe by Default
- ✅ Always shows confirmation before actions
- ✅ Paper trading mode for testing
- ✅ Complete audit trail in database
- ✅ Can't accidentally submit twice

## Configuration Check:

Before first run, make sure your `.env` has:

```env
# Excel
EXCEL_FILE_PATH=C:/path/to/your/portfolio.xlsx
EXCEL_FORMAT=matrix
CELL_ACCOUNTS=B1:Z1
CELL_SYMBOLS=A2:A100
CELL_QUANTITIES=B2:Z100
EXCEL_SHEET_NAME_BUY=BuyOrders

# Schwab (from authentication)
SCHWAB_API_KEY=your_key
SCHWAB_API_SECRET=your_secret

# Account mappings
ACCOUNT_HASH_IRA=abc123...
ACCOUNT_HASH_JOINT=def456...

# Safety
PAPER_TRADING=True
```

## First Time Using:

1. **Test in Paper Trading:**
   - Make sure `PAPER_TRADING=True`
   - Submit some orders
   - Try cancelling
   - Try cancel/replace

2. **Check the Database:**
   - Look in `data/orders.db`
   - Or use the History tab
   - Verify orders are tracked correctly

3. **When Ready for Live:**
   - Set `PAPER_TRADING=False`
   - Start with small orders
   - Build confidence gradually

## Troubleshooting:

**Window won't open:**
```bash
# Check if PyQt6 installed
python -c "import PyQt6; print('PyQt6 OK')"

# If not:
pip install PyQt6
```

**"No module named src.gui_pyqt":**
```bash
# Make sure you're in the project root
cd c:/Users/marnon/projects/shaolin-trading
python main.py
```

**Can't load from Excel:**
- Check Settings tab for Excel path
- Verify sheet names match
- Run `python verify_excel_config.py` to debug

**Orders not showing in Active Orders:**
- They might have been cancelled/filled
- Check History tab instead

## What's Next?

**Phase 1 is complete!** You have:
- ✅ Full order submission
- ✅ Cancel functionality
- ✅ Cancel & Replace
- ✅ Order tracking

**Phase 2 ideas** (based on what you learn):
- Real-time status updates from Schwab
- Position tracking
- P&L calculations
- Order templates
- Bulk operations
- Analytics dashboard

## Get Started Now:

```bash
python main.py
```

Have your husband try it out and let me know what needs improvement! 🎉

