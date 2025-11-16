# Excel Matrix Format Guide

## Your Current Excel Layout

Based on your description, you have a **matrix format** where:

```
           B          C          D          E          F
           IRA        Joint      Roth       Trading    <- Row 1: Account Names
A        
2   AAPL   10         15         20         5
3   MSFT   25         30         #DIV/0!    12
4   TSLA   #DIV/0!    8          #DIV/0!    3
5   GOOGL  5          10         15         20
```

## How the Application Reads This

### 1. Account Names (Row 1)
**Configuration:** `CELL_ACCOUNTS=B1:Z1`

- Reads all account names from the header row
- Starts at column B (column A has symbols)
- Adjust the range based on how many accounts you have

### 2. Stock Symbols (Column A)
**Configuration:** `CELL_SYMBOLS=A2:A50`

- Reads all symbols down column A
- Starts at row 2 (row 1 has account headers)
- Empty cells are automatically skipped

### 3. Quantities Matrix
**Configuration:** `CELL_QUANTITIES=B2:Z50`

- Reads the entire grid of quantities
- Must match the rows/columns of accounts and symbols
- **Automatically filters out:**
  - `#DIV/0!` errors
  - `#N/A` errors
  - Empty cells
  - Zero or negative quantities

## What Gets Submitted

For the example above, the application would create these orders:

```
Account: IRA,     Symbol: AAPL,  Quantity: 10,  Action: BUY
Account: Joint,   Symbol: AAPL,  Quantity: 15,  Action: BUY
Account: Roth,    Symbol: AAPL,  Quantity: 20,  Action: BUY
Account: Trading, Symbol: AAPL,  Quantity: 5,   Action: BUY
Account: IRA,     Symbol: MSFT,  Quantity: 25,  Action: BUY
Account: Joint,   Symbol: MSFT,  Quantity: 30,  Action: BUY
Account: Trading, Symbol: MSFT,  Quantity: 12,  Action: BUY
Account: Joint,   Symbol: TSLA,  Quantity: 8,   Action: BUY
Account: Trading, Symbol: TSLA,  Quantity: 3,   Action: BUY
... etc
```

**Note:** The `#DIV/0!` cells are automatically skipped.

## Configuration in .env

```env
# Your Excel file
EXCEL_FILE_PATH=C:/path/to/your/portfolio.xlsx

# Matrix format
EXCEL_FORMAT=matrix

# Cell ranges (adjust to match your actual ranges)
CELL_ACCOUNTS=B1:Z1      # Account headers in row 1
CELL_SYMBOLS=A2:A100     # Symbols in column A
CELL_QUANTITIES=B2:Z100  # Quantities matrix

# Sheet names
EXCEL_SHEET_NAME_BUY=BuyOrders   # Your BUY orders sheet
EXCEL_SHEET_NAME_SELL=SellOrders # Your SELL orders sheet (if separate)

# Default order type (since it's not in the matrix)
DEFAULT_ORDER_TYPE=MARKET
```

## BUY vs SELL Sheets

Since you mentioned having separate sheets for BUY and SELL:

### Option 1: Separate Sheets
```
BuyOrders sheet  → All orders treated as BUY
SellOrders sheet → All orders treated as SELL
```

Configure which sheet to use:
```env
EXCEL_SHEET_NAME_BUY=BuyOrders
EXCEL_SHEET_NAME_SELL=SellOrders
```

When running the app, specify which action:
```bash
python main.py --action BUY   # reads BuyOrders sheet
python main.py --action SELL  # reads SellOrders sheet
```

### Option 2: Single Sheet with Indicator
If you want to use a single sheet, you could add a column to indicate BUY/SELL. But since you mentioned separate sheets, Option 1 is simpler.

## Dynamic Values and #DIV/0! Errors

You mentioned:
> "If no action is taken, the cell for an amount will show a divide by 0 error"

**This is perfect!** The application automatically:
- ✅ Skips `#DIV/0!` cells
- ✅ Skips `#N/A` errors
- ✅ Skips empty cells
- ✅ Only processes cells with valid positive numbers

So if your formulas show `#DIV/0!` when there's no trade, those orders simply won't be created.

## Example Workflow

1. **Your other sheet** (calculations) determines which trades to make
2. **Your matrix sheet** shows:
   - Valid quantities where trades should happen
   - `#DIV/0!` where no trades
3. **You review** the matrix visually
4. **You run** `python main.py --action BUY`
5. **Application reads** only the valid quantities
6. **Confirmation dialog** shows the orders
7. **You approve** and orders go to Schwab

## Testing Your Setup

Want to test if it's reading correctly? Run in paper trading mode:

```bash
# Make sure .env has:
# PAPER_TRADING=True

python main.py --action BUY
```

It will:
1. Read your Excel matrix
2. Show you all the orders it found
3. NOT submit them (paper trading)
4. Log everything so you can verify

## Adjusting the Ranges

If your actual layout is different, adjust the ranges:

### More accounts?
```env
CELL_ACCOUNTS=B1:AZ1  # Up to column AZ
```

### More symbols?
```env
CELL_SYMBOLS=A2:A200  # Up to row 200
CELL_QUANTITIES=B2:AZ200  # Match the range
```

### Different starting positions?
```env
# If accounts start in C1 instead of B1:
CELL_ACCOUNTS=C1:Z1
CELL_QUANTITIES=C2:Z100

# If symbols start in row 3 instead of 2:
CELL_SYMBOLS=A3:A100
CELL_QUANTITIES=B3:Z100
```

## Order Type

Since order type isn't in your matrix, we use a default:

```env
DEFAULT_ORDER_TYPE=MARKET  # All orders will be MARKET orders
```

If you need different order types:
- Add another column or row to your matrix for order types
- Or have separate sheets for each type (BuyMarket, BuyLimit, etc.)
- We can adjust the code to handle this

## RTD Real-Time Prices

If you have RTD prices in your sheet, you can optionally configure a range to read them for display in the confirmation dialog:

```env
# If you have current prices somewhere in the sheet
CELL_CURRENT_PRICE=AA2:AA100  # For example
```

But this is optional - just for showing "~$150.25" in the confirmation dialog.

## Questions?

Common scenarios:

**Q: Can I have both BUY and SELL orders in one run?**
A: Not currently - run once for BUY sheet, once for SELL sheet. We could add this if needed.

**Q: What if I want to SELL different quantities than BUY?**
A: Perfect - that's why you have separate sheets. BuyOrders has BUY quantities, SellOrders has SELL quantities.

**Q: Can fractional shares work?**
A: Currently only integers. If you need fractional shares, we can update the code.

**Q: What if account names have spaces?**
A: That's fine! "IRA Account 1" works perfectly.

**Q: What if symbols have spaces?**
A: Symbols should be standard tickers (AAPL, MSFT, etc.) without spaces.

## Ready to Configure?

Once Schwab authentication is approved:

1. Update your `.env` with the actual cell ranges
2. Set `EXCEL_FORMAT=matrix`
3. Test in paper trading mode
4. Review the confirmation dialog
5. You're ready to go!

