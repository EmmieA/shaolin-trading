# Cancel & Replace ORO Logic Fix

## Problem

When using **Cancel & Replace** for SELL orders that were loaded in **SELL ALL mode** (ORO Excel == ORO Schwab), the replacement orders used **Excel quantities** instead of **Schwab positions**, causing quantity mismatches.

## The Scenario

### Initial SELL Order Load (SELL ALL Mode)

**Excel Sheet:**
```
Symbol | ORO | IRA | Joint
IREN   | 100 | 50  | 75
```

**Schwab Actual Positions:**
```
Symbol | ORO | IRA | Joint
IREN   | 100 | 80  | 120
```

**ORO Logic Applied:**
- ORO Excel (100) == ORO Schwab (100) ✓
- **SELL ALL mode activated**
- Quantities retrieved from Schwab for ALL accounts

**Orders Created:**
- ORO: 100 shares
- IRA: **80 shares** (from Schwab, not Excel's 50!)
- Joint: **120 shares** (from Schwab, not Excel's 75!)

### Cancel & Replace Flow (BEFORE FIX)

User clicks "Cancel & Replace" to update the price:

1. ❌ **BUG**: Re-read quantities from Excel
2. ❌ Got: ORO=100, IRA=**50**, Joint=**75**
3. ❌ Replacement orders had **different quantities** than original orders!

**Result:**
- Original: ORO=100, IRA=80, Joint=120
- Replacement: ORO=100, IRA=50, Joint=75 ❌ **WRONG!**

### Cancel & Replace Flow (AFTER FIX)

User clicks "Cancel & Replace":

1. ✅ Re-read from Excel
2. ✅ **Apply ORO logic** (check ORO Excel vs ORO Schwab)
3. ✅ ORO Excel (100) == ORO Schwab (100) → SELL ALL mode
4. ✅ Re-query Schwab for current positions
5. ✅ Use Schwab quantities: ORO=100, IRA=80, Joint=120

**Result:**
- Original: ORO=100, IRA=80, Joint=120
- Replacement: ORO=100, IRA=80, Joint=120 ✅ **CORRECT!**

## The Fix

### Code Changes

**File:** `src/gui_pyqt/active_orders_tab.py`

#### 1. Enhanced `cancel_and_replace_group()` Method

Added ORO logic application for SELL orders **before** building replacement orders:

```python
# For SELL orders, apply ORO position logic (same as sell_tab does)
if action == "SELL":
    # Filter to only symbols marked for SELL
    sell_markers = excel_data.get('sell_markers', {})
    symbols_to_sell = [sym for sym, has_marker in sell_markers.items() if has_marker]
    
    if symbol not in symbols_to_sell:
        # Show error and return
        return
    
    # Apply ORO logic to get correct quantities (may fetch from Schwab)
    logger.info(f"Applying ORO position logic for {symbol}...")
    excel_data = self._apply_oro_logic_for_symbol(excel_data, symbol)
    
    # Filter excel_data to only include this symbol
    # ... (filtering code) ...
```

#### 2. New Method: `_apply_oro_logic_for_symbol()`

Implements the same ORO logic as `SellTab._apply_oro_logic()` but for a single symbol:

```python
def _apply_oro_logic_for_symbol(self, excel_data: dict, symbol: str) -> dict:
    """
    Apply ORO-based position logic for a single SELL symbol.
    
    ORO Logic:
    - ORO Excel == ORO Schwab: SELL ALL (use Schwab positions for all accounts)
    - ORO Excel < ORO Schwab: SELL PARTIAL (use Excel quantities)
    - ORO Excel > ORO Schwab: ERROR (cannot sell more than owned)
    """
    # 1. Get ORO quantity from Excel
    # 2. Get ORO position from Schwab
    # 3. Compare and apply appropriate logic
    # 4. Update excel_data with correct quantities
    return excel_data
```

## How It Works Now

### Scenario 1: SELL ALL Mode (ORO Excel == ORO Schwab)

```
Initial Load:
├─ ORO Excel (100) == ORO Schwab (100)
├─ SELL ALL mode → Use Schwab positions
└─ Orders: ORO=100, IRA=80, Joint=120

Cancel & Replace:
├─ Re-read Excel
├─ Apply ORO logic again
├─ ORO Excel (100) == ORO Schwab (100) → SELL ALL
├─ Re-query Schwab positions
└─ Replacement Orders: ORO=100, IRA=80, Joint=120 ✅ CONSISTENT
```

### Scenario 2: SELL PARTIAL Mode (ORO Excel < ORO Schwab)

```
Initial Load:
├─ Excel: ORO=50, IRA=25, Joint=30
├─ Schwab: ORO=100, IRA=80, Joint=120
├─ ORO Excel (50) < ORO Schwab (100)
├─ SELL PARTIAL mode → Use Excel quantities
└─ Orders: ORO=50, IRA=25, Joint=30

Cancel & Replace:
├─ Re-read Excel: ORO=50, IRA=25, Joint=30
├─ Apply ORO logic
├─ ORO Excel (50) < ORO Schwab (100) → SELL PARTIAL
├─ Use Excel quantities
└─ Replacement Orders: ORO=50, IRA=25, Joint=30 ✅ CONSISTENT
```

### Scenario 3: ERROR (ORO Excel > ORO Schwab)

```
Cancel & Replace:
├─ Re-read Excel: ORO=150
├─ Apply ORO logic
├─ ORO Excel (150) > ORO Schwab (100) → ERROR
├─ Show error dialog: "Cannot sell more than you own"
└─ Cancel & Replace aborted ✅ SAFE
```

## Edge Cases Handled

1. **Symbol not marked for SELL** → Shows warning, aborts Cancel & Replace
2. **ORO account missing** → Logs warning, skips ORO logic
3. **Schwab position retrieval fails** → Shows error, aborts
4. **Account in Schwab but not Excel** → In SELL ALL mode, adds new order for that account
5. **Zero Schwab position** → Skips that account (no order created)

## Benefits

✅ **Consistency**: Replacement orders always use the same logic as original orders  
✅ **Correctness**: SELL ALL mode always uses current Schwab positions  
✅ **Safety**: Validates ORO quantities before creating replacement orders  
✅ **Real-time**: Re-queries Schwab for current positions (important if positions changed)  
✅ **User-friendly**: Clear error messages if something is wrong  

## Testing

### Test Case 1: SELL ALL Mode Cancel & Replace

1. Set up Excel: ORO=100 (matches Schwab), IRA=50 (doesn't match Schwab's 80)
2. Mark symbol with "X" in SELL column
3. Load SELL orders → Should show IRA=80 (from Schwab)
4. Submit orders
5. Wait for orders to fill or partially fill
6. Click "Cancel & Replace"
7. **Expected**: Replacement orders show IRA=80 (from Schwab, not Excel's 50)

### Test Case 2: SELL PARTIAL Mode Cancel & Replace

1. Set up Excel: ORO=50 (less than Schwab's 100), IRA=25
2. Mark symbol with "X"
3. Load SELL orders → Should show IRA=25 (from Excel)
4. Submit orders
5. Click "Cancel & Replace"
6. **Expected**: Replacement orders show IRA=25 (from Excel, matches original)

### Test Case 3: ERROR Case

1. Set up Excel: ORO=150 (more than Schwab's 100)
2. Mark symbol with "X"
3. Try to Cancel & Replace existing order
4. **Expected**: Error dialog "Cannot sell more than you own"

## Related Documentation

- `SELL_FEATURE.md` - Complete SELL feature documentation
- `docs/ARCHITECTURE.md` - Application architecture

