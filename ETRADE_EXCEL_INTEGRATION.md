# eTrade Excel Integration - Implementation Guide

## Overview

This document explains how the eTrade account column has been integrated into the Excel matrix system and how orders are routed to the correct broker.

## What's Been Implemented

### 1. Broker Detection System (`src/broker_utils.py`)

**Purpose**: Automatically determines which broker (Schwab or eTrade) each account belongs to based on environment variables.

**Key Functions**:
- `get_account_broker(account_name)` - Returns "SCHWAB" or "ETRADE" based on env vars
- `validate_account_broker_mapping(account_name)` - Validates account is mapped to exactly one broker
- `get_broker_icon(broker)` - Returns emoji icon for display (🔷 for Schwab, 🟢 for eTrade)
- `get_broker_display_name(broker)` - Returns "Schwab" or "eTrade"

**How it works**:
```python
# Check .env for ACCOUNT_HASH_MIRA → Schwab
# Check .env for ETRADE_ACCOUNT_HASH_MIRA → eTrade
broker = get_account_broker("MIRA")  # Returns "ETRADE" if ETRADE_ACCOUNT_HASH_MIRA exists
```

### 2. Order Model Enhancement (`src/utils/validator.py`)

**Added Field**:
```python
broker: Optional[Literal["SCHWAB", "ETRADE"]] = Field(None, description="Broker for this account")
```

This field is automatically populated when orders are loaded from Excel.

### 3. Excel Reader Enhancement (`src/excel_reader_matrix.py`)

**Changes**:
- Imports `get_account_broker` from `broker_utils`
- In `_matrix_to_orders()` method:
  - Detects broker for each account
  - Adds `brokers` list to return dictionary
  - Warns if account not found in any broker mapping

**Output**:
```python
{
    'accounts': ['IRA', 'MIRA', 'ETRADE'],
    'symbols': ['AAPL', 'GOOGL', 'MSFT'],
    'brokers': ['SCHWAB', 'SCHWAB', 'ETRADE'],  # NEW!
    ...
}
```

### 4. Orders Tab Enhancement (`src/gui_pyqt/orders_tab.py`)

**Changes**:
- Accepts both `schwab_client` and `etrade_client` in constructor
- Imports broker utility functions
- **TODO**: Display broker icons in column headers
- **TODO**: Route orders to correct broker in `submit_orders()`

## Environment Variable Setup

### Excel Column Headers

Let's say your Excel file has these column headers in row 1:

| A (Symbols) | B (IRA) | C (JOINT) | D (MIRA) | E (ETRADE) |
|-------------|---------|-----------|----------|------------|
| AAPL        | 10      | 5         | 0        | 15         |
| GOOGL       | 0       | 10        | 5        | 20         |

### Config Settings (`.env`)

```bash
# Define which columns to read
CELL_ACCOUNTS=B1:E1        # Read columns B through E (all 4 accounts)
CELL_QUANTITIES=B2:E50     # Read quantities B2 through E50

# Map accounts to Schwab (columns B, C, D)
ACCOUNT_HASH_IRA=your_schwab_ira_hash_here
ACCOUNT_HASH_JOINT=your_schwab_joint_hash_here
ACCOUNT_HASH_MIRA=your_schwab_mira_hash_here

# Map account to eTrade (column E)
ETRADE_ACCOUNT_HASH_ETRADE=your_etrade_account_key_here
```

### About eTrade Account Keys

**Important**: The `ETRADE_ACCOUNT_HASH_*` value should be:
- The **account ID key** from eTrade (not manually hashed!)
- For sandbox: Found in your eTrade Developer portal
- For production: Your actual eTrade account identifier
- Similar to Schwab's encrypted account hash - it's provided by the broker

### How Account Mapping Works

1. **Excel column header** = "ETRADE"
2. **System looks for** = `ETRADE_ACCOUNT_HASH_ETRADE` in `.env`
3. **If found** = Routes orders to eTrade client
4. **If not found** = Warning logged, order may fail

**Case Insensitive**:
- Excel: "etrade" or "ETRADE" or "eTrade" → all work
- Env var must be: `ETRADE_ACCOUNT_HASH_ETRADE` (uppercase)

## Order Flow

### 1. Load from Excel
```
Excel → Reader → Detects Broker → Creates Orders with broker field
```

### 2. Display
```
Orders Tab → Shows broker icon in column header (🔷 Schwab, 🟢 eTrade)
```

### 3. Submit (TODO - In Progress)
```python
# Pseudocode for what needs to be implemented:
schwab_orders = [o for o in orders if o.broker == "SCHWAB"]
etrade_orders = [o for o in orders if o.broker == "ETRADE"]

# Submit to each broker
if schwab_orders:
    schwab_client.submit_orders(schwab_orders)

if etrade_orders:
    etrade_client.submit_orders(etrade_orders)
```

## Testing Your Setup

### 1. Verify Environment Variables

Run in Settings tab → "Test Account Mappings" button:
```
Account Mappings Found:

Schwab Accounts:
  ira: abc123...
  joint: def456...
  mira: ghi789...

eTrade Accounts:
  etrade: xyz123...
```

### 2. Load Orders

Click "Load Buy Orders" → Check logs:
```
DEBUG: Account 'IRA' found in Schwab (env var: ACCOUNT_HASH_IRA)
DEBUG: Account 'JOINT' found in Schwab (env var: ACCOUNT_HASH_JOINT)
DEBUG: Account 'ETRADE' found in eTrade (env var: ETRADE_ACCOUNT_HASH_ETRADE)
INFO: Loaded 15 BUY orders from Excel
```

### 3. Check Table Display

Table headers should show:
- Include | Symbol | Buy At | Limit Price | 🔷 IRA | 🔷 JOINT | 🟢 ETRADE | Action | Total

## What Still Needs to be Done

1. **Display Enhancement** (Orders Tab)
   - Add broker icons to account column headers
   - Show broker name in tooltip

2. **Order Routing** (Orders Tab `submit_orders()`)
   - Separate orders by broker
   - Submit Schwab orders to `schwab_client`
   - Submit eTrade orders to `etrade_client`
   - Aggregate results from both brokers
   - Handle mixed success/failure scenarios

3. **Main Window** (Already done!)
   - Pass `etrade_client` to OrdersTab constructor ✓

4. **eTrade Client** (Future)
   - Implement actual order submission (currently simulates)
   - Convert Order objects to eTrade API format
   - Handle eTrade-specific order types

## Common Issues & Solutions

### Issue: "Account 'ETRADE' not found in Schwab or eTrade mappings"

**Solution**: Add to `.env`:
```bash
ETRADE_ACCOUNT_HASH_ETRADE=your_account_key_here
```

### Issue: Orders not showing in table

**Solution**: 
1. Check `CELL_ACCOUNTS` includes the new column (e.g., `B1:E1` not `B1:D1`)
2. Check `CELL_QUANTITIES` includes the new column (e.g., `B2:E50` not `B2:D50`)

### Issue: "Account mapped to BOTH Schwab and eTrade"

**Solution**: Remove one of the duplicate mappings:
```bash
# BAD - Same account in both brokers
ACCOUNT_HASH_IRA=abc123
ETRADE_ACCOUNT_HASH_IRA=xyz789

# GOOD - Pick one per account
ACCOUNT_HASH_IRA=abc123
ETRADE_ACCOUNT_HASH_ETRADE=xyz789
```

## Architecture Benefits

✅ **No Excel changes needed** - Just add columns
✅ **Automatic broker detection** - Based on env vars
✅ **Flexible configuration** - Easy to move accounts between brokers
✅ **Clear separation** - Schwab and eTrade logic isolated
✅ **Error handling** - Warns if account not mapped

## Next Steps for Full Implementation

See the TODO items in the code:
1. `orders_tab.py` - Add broker icons to display
2. `orders_tab.py` - Implement multi-broker routing in `submit_orders()`
3. `etrade_client.py` - Implement real order submission (Phase 2)

