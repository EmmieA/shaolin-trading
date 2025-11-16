# Setup Guide - Shaolin Trading

## Prerequisites

1. **Python 3.9 or higher** installed
2. **Excel** (for xlwings) OR the Excel file must be accessible
3. **Schwab account** with trading permissions

## Step-by-Step Setup

### 1. Install Dependencies

Open a terminal in the project directory and run:

```bash
pip install -r requirements.txt
```

**Note on tkinter**: `tkinter` is usually included with Python on Windows. If you get an error, you may need to reinstall Python with the "tcl/tk and IDLE" option checked.

### 2. Configure Environment Variables

Create a `.env` file in the project root by copying the example:

```bash
# On Windows Git Bash:
cp .env.example .env

# Then edit .env with your settings
```

**Required settings in `.env`:**

```env
# Your Excel file path (use forward slashes or double backslashes)
EXCEL_FILE_PATH=C:/Users/YourName/Documents/portfolio.xlsx

# The sheet name where orders are calculated
EXCEL_SHEET_NAME=Orders

# Cell ranges (adjust to match your Excel layout)
CELL_ACCOUNTS=A2:A10
CELL_SYMBOLS=B2:B10
CELL_QUANTITIES=C2:C10
CELL_ACTION=D2:D10
CELL_ORDER_TYPE=E2:E10

# Start in paper trading mode (STRONGLY RECOMMENDED)
PAPER_TRADING=True
```

### 3. Prepare Your Excel File

Your Excel file needs specific columns with order data. Here's the expected structure:

| Account | Symbol | Quantity | Action | OrderType |
|---------|--------|----------|--------|-----------|
| Account1| AAPL   | 10       | BUY    | MARKET    |
| Account2| AAPL   | 15       | BUY    | MARKET    |
| Account1| MSFT   | 20       | SELL   | MARKET    |

**Important:**
- The cell ranges in `.env` should point to the data rows (not headers)
- Values must be in the correct format:
  - **Account**: Text (your account identifiers)
  - **Symbol**: Text (stock ticker)
  - **Quantity**: Number (positive integer)
  - **Action**: Text ("BUY" or "SELL")
  - **OrderType**: Text ("MARKET", "LIMIT", etc.)

### 4. Schwab API Setup

This is the most complex part. You have three options for the unofficial API:

#### Option A: schwab-py (Recommended)

1. Visit: https://github.com/alexgolec/schwab-py
2. Follow their authentication setup guide
3. You'll need to:
   - Register for a Schwab developer account
   - Get API credentials
   - Complete OAuth authentication
   - Save the token file

#### Option B: Schwabdev

1. Visit: https://github.com/tylerebowers/Schwabdev
2. Follow their setup instructions

#### Option C: schwab-api

1. Visit: https://github.com/itsjafer/schwab-api
2. Follow their setup instructions

**Current Status**: The `schwab_client.py` file has placeholder code. Once you choose an API library, we'll need to implement the actual integration.

### 5. Test in Paper Trading Mode

Before going live, **always test in paper trading mode**:

```bash
python main.py
```

This will:
1. Read your Excel file
2. Validate the orders
3. Show you a confirmation dialog
4. SIMULATE the order submission (no real trades)
5. Log everything to the `logs/` directory

**Check the logs:**
- `logs/trading_YYYYMMDD.log` - Full application log
- `logs/transactions_YYYYMMDD.json` - JSON record of all transactions

### 6. Go Live (When Ready)

⚠️ **ONLY after thorough testing:**

1. Edit `.env` and change:
   ```env
   PAPER_TRADING=False
   ```

2. Ensure your Schwab API credentials are properly configured

3. Run the application:
   ```bash
   python main.py
   ```

## Excel Integration Options

### Option 1: Run Manually

Just run `python main.py` whenever you want to place orders based on current Excel data.

### Option 2: Excel Button (Future Enhancement)

We can add an xlwings button to your Excel file that triggers the Python script:

```python
import xlwings as xw
import subprocess

@xw.sub
def place_orders():
    subprocess.run(['python', 'path/to/main.py'])
```

## Troubleshooting

### "Configuration incomplete" error
- Make sure `.env` file exists and has all required values
- Check that Excel file path is correct (use forward slashes)

### "Excel file not found" error
- Verify the path in `EXCEL_FILE_PATH`
- Make sure the file exists and isn't open exclusively

### xlwings errors
- Ensure Excel is installed (xlwings requires it)
- Try the `read_order_data_static()` method instead (edit `main.py`)

### Schwab API errors
- This depends on which library you're using
- Check the library's documentation and issues page
- Verify your credentials are correct

## Safety Features

The application includes multiple safety layers:

1. ✅ **Data Validation** - All orders are validated before submission
2. ✅ **Confirmation Dialog** - Review orders before they're sent
3. ✅ **Paper Trading Mode** - Test without risk
4. ✅ **Comprehensive Logging** - Track everything that happens
5. ✅ **Safety Limits** - Configurable maximum order sizes
6. ✅ **Error Handling** - Graceful failure with informative messages

## Next Steps

1. Test with sample data in Excel
2. Verify paper trading works correctly
3. Choose and implement a Schwab API library
4. Test with real account in paper trading mode
5. Gradually transition to live trading with small amounts
6. Scale up once confident

## Getting Help

Check the logs first:
- `logs/trading_YYYYMMDD.log` has detailed information
- `logs/transactions_YYYYMMDD.json` has order history

Common issues are usually:
- Configuration errors (check `.env`)
- Excel format mismatches (check cell ranges)
- API authentication issues (check Schwab API setup)

