# Quick Start - Shaolin Trading

## What You Need to Know

This system automates the process of taking calculated order data from Excel and submitting it to Schwab. Here's what happens:

```
Excel → Python reads data → Shows confirmation dialog → Submits to Schwab → Logs everything
```

## Before First Use

1. **Create and activate virtual environment:**
   ```bash
   # Create virtual environment (one time only)
   python -m venv venv
   
   # Activate virtual environment
   # For Git Bash (Windows):
   source venv/Scripts/activate
   
   # For CMD (Windows):
   venv\Scripts\activate.bat
   
   # For PowerShell (Windows):
   venv\Scripts\Activate.ps1
   
   # For Linux/Mac:
   source venv/bin/activate
   ```
   
   💡 You'll see `(venv)` appear in your terminal when activated.

2. **Install Python packages:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create `.env` configuration file:**
   - Copy `.env.example` to `.env`
   - Edit with your settings (Excel path, cell ranges, etc.)

4. **Set up Schwab API:**
   - Choose an unofficial API library (schwab-py recommended)
   - Get credentials and authenticate
   - Update `src/schwab_client.py` with actual implementation

## Excel File Format

Your Excel file should have columns like this:

| Column | Content | Example |
|--------|---------|---------|
| A | Account ID | "Account1" |
| B | Stock Symbol | "AAPL" |
| C | Quantity | 10 |
| D | Action | "BUY" or "SELL" |
| E | Order Type | "MARKET" |

Update the cell ranges in `.env` to match your layout.

## How to Use

### Paper Trading (Testing) - DO THIS FIRST

1. Ensure `.env` has `PAPER_TRADING=True`
2. Run: `python main.py`
3. Review the confirmation dialog
4. Click "CONFIRM & SUBMIT"
5. Check logs in `logs/` directory

This will **simulate** orders without actually placing them.

### Live Trading (Real Money)

⚠️ **Only after extensive testing!**

1. Set `PAPER_TRADING=False` in `.env`
2. Run: `python main.py`
3. Double-check the confirmation dialog
4. Confirm to submit real orders

## Safety Features

- ✅ Always shows confirmation before submission
- ✅ Paper trading mode for testing
- ✅ Validates all data before proceeding
- ✅ Logs every action
- ✅ Configurable safety limits

## Typical Workflow

1. Excel calculates order quantities in real-time
2. When ready to trade, run `python main.py`
3. Review orders in the dialog
4. Confirm to submit
5. Orders go to Schwab
6. Check logs for confirmation

## Future Enhancements

Possible additions:
- Excel button to trigger directly from spreadsheet
- Real-time monitoring mode
- Email/SMS notifications
- Order status tracking
- Performance analytics

## Troubleshooting

**"Configuration incomplete"**
→ Check your `.env` file

**"Excel file not found"**
→ Verify path in `EXCEL_FILE_PATH`

**No orders found**
→ Check cell ranges in `.env`

**API errors**
→ Verify Schwab API setup

See `SETUP_GUIDE.md` for detailed troubleshooting.

## Important Notes

1. **Always test in paper trading mode first**
2. **Start with small orders when going live**
3. **Review the confirmation dialog carefully**
4. **Check logs after each run**
5. **Keep backups of your Excel file**

## Excel Integration (Future)

To add a button in Excel that runs this script:

1. Enable xlwings add-in
2. Add a button
3. Link it to a macro that runs `main.py`

We can help implement this once the core functionality is working.

## Quick Reference - Common Commands

```bash
# Activate virtual environment (do this every time you open a new terminal)
source venv/Scripts/activate

# Run the application
python main.py

# Deactivate virtual environment when done
deactivate

# View database orders (if you create view_orders.py)
python view_orders.py

# Clear all test orders (use the "Clear All Orders" button in the app)
```

**💡 Pro Tip**: You need to activate the virtual environment **every time** you open a new terminal window!

