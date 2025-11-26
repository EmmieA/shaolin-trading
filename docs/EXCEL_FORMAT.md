# Excel Format Guide

This application reads order data from Excel files. This guide explains the supported formats and configuration.

---

## 📊 Matrix Format (Recommended)

The **matrix format** uses a grid where accounts are columns and symbols are rows. This is ideal for managing multiple accounts with the same set of symbols.

### Layout Example

```
           B          C          D          E          F                        G - N          O
           IRA        Joint      Roth       Trading    <- Row 1: Account Names  Empty          SELL 
A        
2   AAPL   10         15         20         5
3   MSFT   25         30         0          12                                                 X
4   TSLA   0          8          0          3
5   GOOGL  5          10         15         20
```

### How It Works

**Account Names (Row 1)**
- Header row contains account identifiers
- Starts at column B (column A has symbols)
- Use descriptive names: "IRA", "Joint", "Trading", etc.

**Stock Symbols (Column A)**
- Column A lists all stock ticker symbols
- Starts at row 2 (row 1 has headers)
- Standard format: AAPL, MSFT, TSLA, etc.

**Quantities Matrix**
- Grid shows quantity for each account/symbol combination
- Empty or zero cells = no order for that combination
- Supports formulas - values extracted at read time

**SELL Marker Column (Column O)**
- Optional column to mark symbols for selling
- Place "X" or "x" in the cell to mark a symbol for sale
- Used by SELL tab to filter which symbols to display
- BUY tab ignores this column
- Leave empty or blank for symbols not being sold

### Configuration (.env)

```env
# Excel file path
EXCEL_FILE_PATH=C:/Trading/Portfolio.xlsx

# Cell ranges
CELL_ACCOUNTS=B1:Z1          # Account headers
CELL_SYMBOLS=A2:A50          # Symbol list
CELL_QUANTITIES=B2:Z50       # Quantity matrix
CELL_CURRENT_PRICE=AA2:AA50  # Optional: RTD prices
CELL_SELL_MARKER=O2:O50      # Optional: SELL marker column ("X" = sell)

# Sheet name (single sheet for both BUY and SELL)
EXCEL_SHEET_NAME=TradingInterface
EXCEL_SHEET_NAME_BUY=TradingInterface
EXCEL_SHEET_NAME_SELL=TradingInterface
```

### What Gets Created

**BUY tab** - All symbols with non-zero quantities:

```
Account: IRA,     Symbol: AAPL,  Quantity: 10,  Action: BUY
Account: Joint,   Symbol: AAPL,  Quantity: 15,  Action: BUY
Account: Roth,    Symbol: AAPL,  Quantity: 20,  Action: BUY
Account: Trading, Symbol: AAPL,  Quantity: 5,   Action: BUY
Account: IRA,     Symbol: MSFT,  Quantity: 25,  Action: BUY
Account: Joint,   Symbol: MSFT,  Quantity: 30,  Action: BUY
Account: Trading, Symbol: MSFT,  Quantity: 12,  Action: BUY
Account: IRA,     Symbol: GOOGL, Quantity: 5,   Action: BUY
Account: Joint,   Symbol: GOOGL, Quantity: 10,  Action: BUY
... etc
```

**SELL tab** - Only symbols marked with "X" in column O:

```
Account: IRA,     Symbol: MSFT,  Quantity: 25,  Action: SELL
Account: Joint,   Symbol: MSFT,  Quantity: 30,  Action: SELL
Account: Trading, Symbol: MSFT,  Quantity: 12,  Action: SELL
Account: IRA,     Symbol: GOOGL, Quantity: 5,   Action: SELL
Account: Joint,   Symbol: GOOGL, Quantity: 10,  Action: SELL
... etc (only MSFT and GOOGL because they have "X" in column O)
```

### Automatic Filtering

The application automatically skips:
- ✅ Zero or negative quantities
- ✅ Empty cells
- ✅ `#DIV/0!` errors
- ✅ `#N/A` errors
- ✅ `#REF!` errors

This is perfect if your formulas show errors when no trade should occur.

---

## 📋 List Format (Alternative)

The **list format** uses one row per order with all details in columns.

### Layout Example

```
| Account  | Symbol | Quantity | Action | OrderType | LimitPrice | Duration |
|----------|--------|----------|--------|-----------|------------|----------|
| IRA      | AAPL   | 10       | BUY    | MARKET    |            | DAY      |
| Joint    | AAPL   | 15       | BUY    | LIMIT     | 149.50     | GTC      |
| IRA      | MSFT   | 20       | SELL   | MARKET    |            | DAY      |
```

### Configuration (.env)

```env
EXCEL_FILE_PATH=C:/Trading/Orders.xlsx
EXCEL_SHEET_NAME=Orders

# Column ranges
CELL_ACCOUNTS=A2:A100
CELL_SYMBOLS=B2:B100
CELL_QUANTITIES=C2:C100
CELL_ACTION=D2:D100
CELL_ORDER_TYPE=E2:E100
CELL_LIMIT_PRICE=F2:F100
CELL_DURATION=G2:G100
```

---

## 🔧 Configuration Reference

### Required Settings

```env
# File location (use forward slashes)
EXCEL_FILE_PATH=C:/path/to/file.xlsx

# Sheet names
EXCEL_SHEET_NAME_BUY=BuyOrders
EXCEL_SHEET_NAME_SELL=SellOrders
```

### Matrix Format Settings

```env
CELL_ACCOUNTS=B1:Z1        # Account names in header row
CELL_SYMBOLS=A2:A100       # Symbols in column A
CELL_QUANTITIES=B2:Z100    # Quantity grid
CELL_CURRENT_PRICE=AA2:AA100  # Optional: current prices
```

### List Format Settings

```env
CELL_ACCOUNTS=A2:A100      # Account column
CELL_SYMBOLS=B2:B100       # Symbol column
CELL_QUANTITIES=C2:C100    # Quantity column
CELL_ACTION=D2:D100        # BUY/SELL column
```

### Default Order Settings

```env
# Order type (when not specified in Excel)
DEFAULT_ORDER_TYPE=MARKET

# Order duration (when not specified in Excel)
DEFAULT_ORDER_DURATION=DAY
```

---

## 📐 Adjusting Ranges

### More Accounts

```env
CELL_ACCOUNTS=B1:AZ1        # Extends to column AZ
CELL_QUANTITIES=B2:AZ100    # Match the range
```

### More Symbols

```env
CELL_SYMBOLS=A2:A200        # Up to 200 symbols
CELL_QUANTITIES=B2:Z200     # Match the range
```

### Different Starting Position

```env
# If data starts in row 3 instead of 2
CELL_SYMBOLS=A3:A100
CELL_QUANTITIES=B3:Z100

# If accounts start in column C
CELL_ACCOUNTS=C1:Z1
CELL_QUANTITIES=C2:Z100
```

---

## 📊 RTD Real-Time Prices (Optional)

If you use RTD functions for live market data:

```excel
=RTD("TOS.RTD", , "LAST", "AAPL")
```

Configure the price column:

```env
CELL_CURRENT_PRICE=AA2:AA100
```

Prices will display in the order confirmation dialog but don't affect order execution.

---

## 🎯 BUY vs SELL - Single Sheet Approach

### Single Trading Interface Sheet (Recommended)

Use a single sheet with a **SELL marker column** (column O) to indicate which symbols to sell:

```
TradingInterface sheet:
- Column O with "X" = symbol marked for selling
- No "X" or empty = symbol available for buying
```

```env
EXCEL_SHEET_NAME=TradingInterface
EXCEL_SHEET_NAME_BUY=TradingInterface
EXCEL_SHEET_NAME_SELL=TradingInterface
CELL_SELL_MARKER=O2:O50
```

**How it works:**
- **BUY tab**: Shows all symbols with non-zero quantities (ignores SELL marker)
- **SELL tab**: Shows only symbols with "X" in the SELL marker column
- Same quantities used for business logic in both buy and sell workflows

### Alternative: Separate Sheets (Legacy)

If you prefer separate sheets, you can configure them differently:

```env
EXCEL_SHEET_NAME_BUY=BuyOrders
EXCEL_SHEET_NAME_SELL=SellOrders
# Don't set CELL_SELL_MARKER if using separate sheets
```

**Note:** The single-sheet approach is recommended as it keeps buy and sell data synchronized.

---

## ⚠️ OneDrive Warning

**Do NOT keep the Excel file in OneDrive** if using RTD or frequent updates.

**Problem:** RTD updates trigger OneDrive sync, which locks the file, preventing the app from reading it.

**Solution:** Move Excel file to a local folder (e.g., `C:\Trading\`) and use the backup script to periodically copy to OneDrive.

---

## ✅ Validation

The application validates all orders before submission:

**Account:**
- Not empty
- Matches configured account hashes

**Symbol:**
- Valid ticker format
- Not empty

**Quantity:**
- Positive integer
- Not zero

**Order Type:**
- Valid type (MARKET, LIMIT, STOP, STOP_LIMIT)
- Has required prices (limit/stop)

**Duration:**
- Valid duration (DAY, GTC, GTC_EXT, etc.)

Errors are displayed with specific details about what's wrong.

---

## 🧪 Testing Your Setup

1. **Set paper trading mode:**
   ```env
   PAPER_TRADING=True
   ```

2. **Add test data:** Create one simple order in Excel

3. **Load orders:** Click "Load BUY Orders" in the app

4. **Review:** Check that order appears correctly

5. **Submit:** Test submission (won't execute real trades)

6. **Check logs:** Review `logs/` folder for any errors

---

## 🔍 Troubleshooting

**"No orders found"**
- Verify sheet name matches `EXCEL_SHEET_NAME_BUY`
- Check cell ranges point to correct columns/rows
- Ensure data starts at configured row (usually row 2)

**"Excel file not found"**
- Use forward slashes: `C:/Trading/file.xlsx`
- Or double backslashes: `C:\\Trading\\file.xlsx`
- Verify file exists at that exact location

**"Failed to open Excel file"**
- Close Excel if file is open
- Move file out of OneDrive
- Check file isn't locked by another program

**Orders missing**
- Check for zero quantities
- Look for `#DIV/0!` or `#N/A` errors
- Verify formulas calculate to numbers, not text

**"Data length mismatch"**
- Ensure all configured ranges have same number of rows
- Check for missing cells in the middle of data

---

## 📝 Best Practices

1. **Start simple** - Test with basic market orders first
2. **Use consistent names** - Account names shouldn't change
3. **Keep backup** - Save Excel file before making changes
4. **Test formulas** - Ensure they calculate correctly
5. **Review before submit** - Always check the order table
6. **Monitor logs** - Watch for warnings or errors

---

## 🎯 Quick Setup Steps

1. Create/open your Excel file
2. Set up matrix or list format
3. Configure `.env` with correct paths and ranges
4. Set `PAPER_TRADING=True`
5. Load orders in the app
6. Verify orders display correctly
7. Test submit in paper trading mode
8. Switch to live when ready

---

**Need help?** Check the logs in `logs/` folder for detailed error messages.

