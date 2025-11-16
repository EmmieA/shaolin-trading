# Excel Template for Shaolin Trading

## Overview

Your Excel file needs to have order data in a specific format for the Python application to read. This document explains the expected layout.

## Recommended Sheet Layout

Create a sheet (e.g., named "Orders") with the following columns:

| Column | Header | Type | Required | Description | Example |
|--------|--------|------|----------|-------------|---------|
| A | Account | Text | Yes | Account identifier | "IRA" or "JointAccount" |
| B | Symbol | Text | Yes | Stock ticker symbol | "AAPL" |
| C | Quantity | Number | Yes | Number of shares | 10 |
| D | Action | Text | Yes | BUY or SELL | "BUY" |
| E | OrderType | Text | No | MARKET, LIMIT, STOP, STOP_LIMIT | "MARKET" |
| F | LimitPrice | Number | Conditional | Required for LIMIT orders | 149.50 |
| G | StopPrice | Number | Conditional | Required for STOP orders | 148.00 |
| H | Duration | Text | No | DAY, GTC, etc. | "DAY" |
| I | CurrentPrice | Number | No | Real-time price from RTD | 150.25 |

## Minimal Example (Market Orders Only)

If you only use market orders, you can have a simpler layout:

```
| Account  | Symbol | Quantity | Action |
|----------|--------|----------|--------|
| Account1 | AAPL   | 10       | BUY    |
| Account2 | AAPL   | 15       | BUY    |
| Account1 | MSFT   | 20       | SELL   |
```

In `.env` you would set:
```
CELL_ACCOUNTS=A2:A10
CELL_SYMBOLS=B2:B10
CELL_QUANTITIES=C2:C10
CELL_ACTION=D2:D10
```

## Full Example (All Order Types)

```
| Account  | Symbol | Qty | Action | OrderType   | LimitPrice | StopPrice | Duration | CurrentPrice |
|----------|--------|-----|--------|-------------|------------|-----------|----------|--------------|
| IRA      | AAPL   | 10  | BUY    | MARKET      |            |           | DAY      | 150.25       |
| Joint    | AAPL   | 15  | BUY    | LIMIT       | 149.50     |           | GTC      | 150.25       |
| IRA      | MSFT   | 20  | SELL   | STOP_LIMIT  | 320.00     | 325.00    | DAY      | 328.50       |
| Joint    | TSLA   | 5   | BUY    | STOP        |            | 210.00    | DAY      | 208.75       |
```

## Integration with Your Existing Calculations

### Option 1: Dedicated Order Sheet

1. Keep your existing calculation sheets as-is
2. Create a new "Orders" sheet
3. Use formulas to pull calculated quantities from your other sheets
4. Add the Action and OrderType columns

Example:
```excel
=IF(Calculations!A5>0, "BUY", "SELL")  // Action column
=ABS(Calculations!A5)                   // Quantity column
```

### Option 2: Add Columns to Existing Sheet

If you have a sheet that already calculates quantities per account:
1. Add columns for Symbol, Action, OrderType, etc.
2. Point the `.env` configuration to that sheet

## Using RTD Real-Time Data

If you're using ThinkOrSwim RTD functions for real-time prices, you can include that in your sheet:

```excel
=RTD("TOS.RTD", , "LAST", "AAPL")
```

This price will be:
1. Read by the application
2. Displayed in the confirmation dialog
3. Logged for your records

It's **optional** but helpful for reviewing orders before submission.

## Dynamic Ranges

The application reads **all non-empty cells** in the configured ranges. So:

- Empty rows are automatically skipped
- You can have more or fewer orders each time
- The ranges in `.env` should cover your maximum expected number of orders

Example:
```
CELL_ACCOUNTS=A2:A50
```

If you only have 5 orders today, it will read rows 2-6 (skipping empty rows).

## Validation Rules

The application validates:
- ✅ Account names are not empty
- ✅ Symbols are valid ticker format
- ✅ Quantities are positive integers
- ✅ Actions are "BUY" or "SELL"
- ✅ Limit prices are set when OrderType is LIMIT or STOP_LIMIT
- ✅ Stop prices are set when OrderType is STOP or STOP_LIMIT

If validation fails, you'll see a detailed error message.

## Tips for Setup

1. **Start Simple**: Begin with just market orders (columns A-D)
2. **Test Empty**: Run with empty order rows to verify configuration
3. **Test One Order**: Add a single order and verify it reads correctly
4. **Expand Gradually**: Add more columns as needed (limit prices, etc.)
5. **Keep Backup**: Always keep a backup of your Excel file

## Account Names

Use **descriptive account names** in Excel that make sense to you:
- "IRA"
- "Joint"
- "Individual"
- "TradingAccount"

You'll map these to Schwab's account hashes in the configuration (we'll help with this after you authenticate).

## Example Excel Setup

Here's a step-by-step example:

### Step 1: Create the Sheet

1. Open your Excel file
2. Create a new sheet named "Orders" (or use existing)
3. Add headers in row 1

### Step 2: Add Sample Data

Add a test order in row 2:
```
A2: TestAccount
B2: AAPL
C2: 1
D2: BUY
E2: MARKET
```

### Step 3: Configure .env

```
EXCEL_FILE_PATH=C:/path/to/your/file.xlsx
EXCEL_SHEET_NAME=Orders
CELL_ACCOUNTS=A2:A100
CELL_SYMBOLS=B2:B100
CELL_QUANTITIES=C2:C100
CELL_ACTION=D2:D100
CELL_ORDER_TYPE=E2:E100
```

### Step 4: Test

Run in paper trading mode:
```bash
python main.py
```

You should see the confirmation dialog with your test order.

## Troubleshooting

**"No orders found"**
- Check that sheet name matches `EXCEL_SHEET_NAME`
- Verify cell ranges point to correct columns
- Ensure row 1 is headers, data starts row 2

**"Excel file not found"**
- Check `EXCEL_FILE_PATH` is correct
- Use forward slashes: `C:/Users/...` not `C:\Users\...`

**"Data length mismatch"**
- Ensure all columns have same number of rows
- Fill in empty cells with blank values, not missing cells

**"Invalid quantity"**
- Ensure quantities are numbers, not formulas showing errors
- Check for #N/A or #REF! errors in your cells

