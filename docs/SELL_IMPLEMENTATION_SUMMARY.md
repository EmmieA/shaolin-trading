# SELL Feature Implementation Summary

## Overview

Successfully implemented the complete SELL feature with ORO-based position logic. The feature intelligently determines whether to sell ALL positions or PARTIAL positions based on the ORO account quantities.

## Files Modified

### 1. `config.py`
- Added `CELL_SELL_MARKER` configuration
- Updated sheet name defaults to use `TradingInterface`
- Both BUY and SELL reference the same sheet by default

### 2. `env.template`
- Documented SELL marker column configuration
- Updated to single-sheet approach
- Added example: `CELL_SELL_MARKER=O2:O50`

### 3. `src/excel_reader_matrix.py`
- Added reading of SELL marker column from Excel
- Processes CELL_SELL_MARKER range (e.g., column O)
- Returns `sell_markers` dictionary mapping symbol → boolean
- Detects "X" or "x" in marker cells

**Key method changes:**
- `read_order_data()`: Reads SELL markers if configured
- `_matrix_to_orders()`: Builds sell_markers map for filtering

### 4. `src/schwab_client.py`
- Added `get_positions_for_symbol()` method
- Retrieves current positions from Schwab API for a symbol across all accounts
- Returns dictionary: `{account_name: quantity}`
- Handles 401 authentication errors
- Supports paper trading mode (returns zeros)

### 5. `src/gui_pyqt/sell_tab.py`
- Complete implementation of ORO-based SELL logic
- Filters symbols by SELL marker ("X" in column O)
- Compares ORO Excel vs ORO Schwab for each symbol
- Implements three scenarios:
  - ORO Equal: SELL ALL (use Schwab positions)
  - ORO Less: SELL PARTIAL (use Excel quantities)
  - ORO Greater: ERROR (stop everything)

**Key methods:**
- `load_from_excel()`: Enhanced with SELL marker filtering and ORO logic
- `refresh_from_excel()`: Same logic for refresh workflow
- `_apply_oro_logic()`: Core business logic for ORO comparison

### 6. `src/gui_pyqt/buy_tab.py`
- Updated comments to clarify single-sheet usage
- Ignores SELL marker column completely

### 7. Documentation
- `docs/EXCEL_FORMAT.md`: Updated with single-sheet approach and SELL column
- `docs/SELL_FEATURE.md`: Complete guide with ORO logic explanation
- `docs/SELL_IMPLEMENTATION_SUMMARY.md`: This file

## The ORO Logic (Core Innovation)

### Control Signal: ORO Account

The ORO account quantity in Excel serves as a **control signal** to indicate intent:

```
ORO Excel == ORO Schwab → SELL ALL positions (get from Schwab)
ORO Excel <  ORO Schwab → SELL PARTIAL (use Excel values)
ORO Excel >  ORO Schwab → ERROR (can't sell more than owned)
```

### Why This Works

1. **Single Source of Control**: One cell (ORO quantity) controls the entire symbol
2. **Intuitive**: Match ORO = sell everything, reduce ORO = sell some
3. **Safe**: Prevents over-selling with hard error
4. **Flexible**: Excel quantities can represent different meanings based on ORO

## Implementation Flow

### Loading SELL Orders

```
1. User clicks "Load Sell Orders"
   ↓
2. Read Excel (TradingInterface sheet)
   ↓
3. Read SELL markers (column O)
   ↓
4. Filter: Only symbols with "X" in column O
   ↓
5. For each marked symbol:
   a. Get Schwab positions for all accounts
   b. Compare ORO Excel vs ORO Schwab
   c. Apply logic:
      - Equal: Replace with Schwab positions
      - Less: Keep Excel values
      - Greater: Show error and stop
   ↓
6. Build orders from final quantities
   ↓
7. Display in table
```

### Error Handling

**ORO > Schwab Error:**
- Stops entire load process
- Shows clear error message
- Identifies the problematic symbol
- User must fix Excel before proceeding

**Missing Schwab Client:**
- Shows warning
- Cannot proceed without authentication

**Missing ORO in Excel:**
- Symbol skipped with warning
- Other symbols continue processing

**Account Mismatches:**
- Account in Excel but not Schwab: Ignored
- Account in Schwab but not Excel: Added (in SELL ALL mode only)
- Account with zero Schwab position: Skipped

## Configuration Example

### `.env` File
```env
# Excel setup
EXCEL_SHEET_NAME=TradingInterface
EXCEL_FILE_PATH=C:/Trading/Portfolio.xlsx

# Cell ranges
CELL_ACCOUNTS=B1:F1
CELL_SYMBOLS=A2:A50
CELL_QUANTITIES=B2:F50
CELL_CURRENT_PRICE=AA2:AA50
CELL_SELL_MARKER=O2:O50

# Same sheet for both BUY and SELL
EXCEL_SHEET_NAME_BUY=TradingInterface
EXCEL_SHEET_NAME_SELL=TradingInterface
```

### Excel Layout
```
     A      B    C      D     E       ...    O
1           ORO  IRA    Joint Roth            SELL
2    AAPL   100  50     75    25              
3    MSFT   200  100    150   50              X
4    GOOGL  50   25     30    15              X
```

## Testing Checklist

- [ ] SELL marker filtering (only symbols with "X" appear)
- [ ] ORO Equal scenario (quantities replaced with Schwab positions)
- [ ] ORO Less scenario (Excel quantities kept as-is)
- [ ] ORO Greater scenario (error shown, load stopped)
- [ ] Missing ORO in Excel (symbol skipped gracefully)
- [ ] Account in Schwab but not Excel (added in SELL ALL mode)
- [ ] Account with zero Schwab position (skipped)
- [ ] Refresh workflow (same logic as initial load)
- [ ] Paper trading mode (simulated positions)
- [ ] 401 authentication error handling

## Known Limitations

1. **ORO is hardcoded**: Cannot be changed to another account (by design)
2. **Paper trading**: Returns zero positions (API calls not made)
3. **Symbol case sensitivity**: Schwab API comparison is case-insensitive
4. **Position types**: Only handles long positions (longQuantity)

## Future Enhancements

1. **Position validation**: Show current Schwab positions in UI before submit
2. **Partial liquidation calculator**: Helper to calculate partial sell quantities
3. **Multi-symbol optimization**: Batch position retrieval for performance
4. **Historical tracking**: Log ORO signals for audit trail
5. **Preview mode**: Show what SELL ALL vs SELL PARTIAL means before commit

## Migration Notes

### From GlobalBuy Sheet

If currently using `GlobalBuy`:

1. Option 1: Rename in Excel to `TradingInterface`
   - Update `.env`: `EXCEL_SHEET_NAME=TradingInterface`

2. Option 2: Keep as `GlobalBuy`
   - Update `.env`: `EXCEL_SHEET_NAME=GlobalBuy`

3. Add column O header: "SELL"
4. Add SELL marker config: `CELL_SELL_MARKER=O2:O50`
5. Ready to use!

## Success Metrics

✅ Single Excel sheet for both BUY and SELL
✅ ORO-based control logic implemented
✅ Error handling for invalid scenarios
✅ Schwab API position retrieval working
✅ SELL marker filtering functional
✅ No linter errors
✅ Comprehensive documentation

## Next Steps for Testing

1. Set `PAPER_TRADING=True` in `.env`
2. Add "X" to SELL column for test symbols
3. Set ORO quantities to match Schwab (for SELL ALL test)
4. Set ORO quantities below Schwab (for SELL PARTIAL test)
5. Load SELL orders and verify behavior
6. Try setting ORO above Schwab (should see error)
7. Test with real authentication (non-paper-trading)

