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
- Shows symbols with non-zero quantities, **excluding** any marked for SELL
- Silently filters out symbols with "X" in SELL column (column O)
- Prevents accidentally buying what you're planning to sell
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
✅ **Cross-protection**: BUY tab excludes symbols marked for SELL (prevents conflicts)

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

## ORO-Based Position Logic (IMPLEMENTED ✅)

The SELL tab uses the **ORO account as a control signal** to determine whether to sell ALL positions or only PARTIAL positions.

### The Logic

**ORO account** = Control/Signal Account (hardcoded, always "ORO")

#### Scenario 1: SELL ALL Positions
```
IF ORO Excel Quantity == ORO Schwab Position
THEN Replace ALL account quantities with Schwab positions
```

**Example:**
- Excel: ORO=100, IRA=50, Joint=75
- Schwab: ORO=100, IRA=80, Joint=120
- **ORO Excel (100) == ORO Schwab (100)** ✓
- **Action**: Get actual positions from Schwab for ALL accounts
- **Final SELL Orders**: ORO=100, IRA=80, Joint=120

#### Scenario 2: SELL PARTIAL Positions
```
IF ORO Excel Quantity < ORO Schwab Position
THEN Keep Excel quantities as-is (no changes)
```

**Example:**
- Excel: ORO=50, IRA=25, Joint=30
- Schwab: ORO=100, IRA=80, Joint=120
- **ORO Excel (50) < ORO Schwab (100)** ✓
- **Action**: Use Excel values exactly as written
- **Final SELL Orders**: ORO=50, IRA=25, Joint=30

#### Scenario 3: ERROR - Invalid SELL
```
IF ORO Excel Quantity > ORO Schwab Position
THEN STOP EVERYTHING (error - can't sell more than you own)
```

**Example:**
- Excel: ORO=150, IRA=50, Joint=75
- Schwab: ORO=100, IRA=80, Joint=120
- **ORO Excel (150) > ORO Schwab (100)** ❌
- **Action**: Show error dialog and stop the load process
- **Message**: "You cannot sell more shares than you own"

### Implementation Details

1. **SELL Marker Filtering**: Only symbols with "X" in column O are processed
2. **Position Retrieval**: Schwab API called for each marked symbol
3. **ORO Comparison**: Excel ORO vs Schwab ORO determines the mode
4. **Quantity Override**: In SELL ALL mode, Schwab positions replace Excel quantities
5. **Account Skipping**: If an account has 0 position in Schwab, it's skipped
6. **Error Handling**: Stops immediately if ORO Excel > ORO Schwab

### Edge Cases

- **No ORO in Excel**: Symbol is skipped with warning
- **Account in Excel but not Schwab**: Ignored (no error)
- **Account in Schwab but not Excel**: In SELL ALL mode, added to orders
- **Zero Schwab position**: Account is skipped (no order created)

## Complete Workflow Example

### Excel Setup
```
Symbol | ORO | IRA | Joint | Roth | ... | SELL (col O)
AAPL   | 50  | 10  | 15    | 20   |     |     
MSFT   | 100 | 25  | 30    | 0    |     | X   
GOOGL  | 75  | 5   | 10    | 15   |     | X   
```

### Schwab Actual Positions
```
Symbol | ORO | IRA | Joint | Roth
AAPL   | 50  | 10  | 15    | 20
MSFT   | 100 | 40  | 60    | 0
GOOGL  | 150 | 12  | 25    | 30
```

### SELL Tab Processing

**MSFT Analysis:**
- Excel ORO = 100
- Schwab ORO = 100
- **100 == 100** → SELL ALL mode
- **Action**: Replace all quantities with Schwab positions
- **Final Orders**: ORO=100, IRA=40, Joint=60, Roth=0 (skipped)

**GOOGL Analysis:**
- Excel ORO = 75
- Schwab ORO = 150
- **75 < 150** → SELL PARTIAL mode
- **Action**: Keep Excel quantities
- **Final Orders**: ORO=75, IRA=5, Joint=10, Roth=15

**AAPL:**
- No "X" in SELL column → Not processed in SELL tab

### Result in BUY Tab

Only AAPL appears (MSFT and GOOGL are excluded because they have "X"):
- **AAPL**: ORO=50, IRA=10, Joint=15, Roth=20

### Result in SELL Tab

Only MSFT and GOOGL appear (they have "X"):
- **MSFT**: ORO=100, IRA=40, Joint=60 (Schwab positions used)
- **GOOGL**: ORO=75, IRA=5, Joint=10, Roth=15 (Excel values used)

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

