# SELL Feature - Single Sheet Approach

## Overview

The application uses a **single Excel sheet** (`TradingInterface`) as the interface for both BUY and SELL orders. This provides a single source of truth for portfolio data.

## Excel Layout

```
           B          C          D          E          F          ...        O
           IRA        Joint      Roth       Trading               (cols G-N)  SELL
A        
2   AAPL   10         15         20         5                                
3   MSFT   25         30         0          12                                X
4   TSLA   0          8          0          3                                 
5   GOOGL  5          10         15         20                                X
```

### Columns Explained

- **Column A**: Stock symbols (AAPL, MSFT, etc.)
- **Columns B-F** (or more): Account quantities
- **Columns G-N**: Empty/unused (for future expansion)
- **Column O**: SELL marker - put "X" or "x" to mark symbol for selling
- **Column AA**: Current prices from RTD (optional)

## How It Works

### BUY Tab
- Reads from `TradingInterface` sheet
- Shows **all symbols** with non-zero quantities
- **Ignores** the SELL marker column (column O)
- Use this tab to submit buy orders

### SELL Tab
- Reads from the **same** `TradingInterface` sheet
- Shows **only symbols** marked with "X" in the SELL marker column
- Quantities from the sheet will be used in sell business logic
- Use this tab to submit sell orders

## Configuration (.env)

```env
# Single sheet name for both BUY and SELL
EXCEL_SHEET_NAME=TradingInterface
EXCEL_SHEET_NAME_BUY=TradingInterface
EXCEL_SHEET_NAME_SELL=TradingInterface

# Cell ranges
CELL_ACCOUNTS=B1:F1          # Your account names
CELL_SYMBOLS=A2:A50          # Stock symbols
CELL_QUANTITIES=B2:F50       # Quantity matrix
CELL_CURRENT_PRICE=AA2:AA50  # RTD prices (optional)
CELL_SELL_MARKER=O2:O50      # SELL marker column
```

## Benefits of Single Sheet

✅ **Single source of truth**: All portfolio data in one place
✅ **No sync issues**: Buy quantities and sell quantities always match
✅ **Easier to manage**: One sheet to maintain instead of two
✅ **Shared business logic**: Same quantities used for buy/sell calculations
✅ **Simple switching**: Just add/remove "X" to change sell status

## Usage Workflow

### To Buy a Symbol
1. Put non-zero quantities in the account columns (B-F)
2. Leave SELL marker (column O) empty
3. Go to **BUY tab** in the app
4. Click "Load Buy Orders"
5. Submit orders

### To Sell a Symbol
1. Put "X" in the SELL marker column (column O) for that symbol
2. Quantities in columns B-F will be used in sell logic
3. Go to **SELL tab** in the app
4. Click "Load Sell Orders"
5. Only symbols with "X" will appear
6. Submit orders

### To Switch from Selling to Buying
- Remove the "X" from column O
- Symbol will now appear in BUY tab instead of SELL tab

## Future Enhancements

The SELL tab will be enhanced with:
1. **Position validation**: API calls to Schwab to verify current holdings
2. **Quantity logic**: Smart calculation based on:
   - Current positions from Schwab API
   - Quantities in the Excel sheet
   - Business rules for partial vs. full liquidation
3. **Safety checks**: Prevent selling more than you own

## Example Scenario

**Excel Data:**
```
Symbol | IRA | Joint | Roth | SELL
AAPL   | 10  | 15    | 20   |     
MSFT   | 25  | 30    | 0    | X   
GOOGL  | 5   | 10    | 15   | X   
```

**BUY Tab shows:**
- AAPL (quantities: IRA=10, Joint=15, Roth=20)
- MSFT (quantities: IRA=25, Joint=30, Roth=0)
- GOOGL (quantities: IRA=5, Joint=10, Roth=15)

**SELL Tab shows:**
- MSFT (quantities: IRA=25, Joint=30, Roth=0) - only this has "X"
- GOOGL (quantities: IRA=5, Joint=10, Roth=15) - only this has "X"

## Migration Notes

If you're currently using `GlobalBuy` as the sheet name:
1. Rename the sheet in Excel to `TradingInterface`
2. Update `.env`: `EXCEL_SHEET_NAME=TradingInterface`
3. Add the SELL marker column (column O)
4. Put "X" in column O for any symbols you want to sell

Alternatively, keep using `GlobalBuy` by setting:
```env
EXCEL_SHEET_NAME=GlobalBuy
```

