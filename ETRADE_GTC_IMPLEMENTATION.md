# eTrade GTC Order Implementation

## Overview

eTrade does not support true `GOOD_UNTIL_CANCEL` (GTC) orders through their API in the traditional sense. Instead, they provide "Good for 60 days" orders, which serve as their GTC equivalent.

## Implementation

### How It Works

1. **Duration Mapping**: When a user selects GTC for an eTrade order, the system automatically:
   - Maps GTC to `GOOD_TILL_DATE` order term
   - Calculates an expiration date 60 days from the current date
   - Includes this expiration date in the `stopTime` field

2. **Expiration Date Format**: The expiration date is formatted as ISO 8601 (YYYY-MM-DD)
   - Example: `2026-01-20` for an order placed on 2025-11-21

3. **API Fields**:
   ```xml
   <orderTerm>GOOD_TILL_DATE</orderTerm>
   <stopTime>2026-01-20</stopTime>
   ```

## Key Changes

### Modified Files

1. **`src/broker_order_mapper.py`**
   - Updated `map_duration_to_etrade()` to map GTC → GOOD_TILL_DATE
   - Added `get_etrade_gtc_expiration_date()` function to calculate 60-day expiration

2. **`src/etrade_client.py`**
   - Updated `_build_order_detail()` to add stopTime for GOOD_TILL_DATE orders
   - Updated `_preview_order()` XML generation to include stopTime element
   - Updated `_place_order()` XML generation to include stopTime element

## Why GOOD_UNTIL_CANCEL Doesn't Work

Even though eTrade's API documentation lists `GOOD_UNTIL_CANCEL` as a valid orderTerm value:
- Using it results in HTTP 500 errors with code 100 ("service not currently available")
- Their official Python sample code never demonstrates GOOD_UNTIL_CANCEL working
- Only shows examples of: GOOD_FOR_DAY, IMMEDIATE_OR_CANCEL, FILL_OR_KILL

## User Experience

When a user places a GTC order on eTrade:

✅ **Order will be active for 60 days** (instead of indefinitely)  
✅ **Automatic expiration date calculation** (no user input needed)  
✅ **Transparent logging** (debug logs show calculated expiration date)  
✅ **Consistent with eTrade's platform** (matches their web/app behavior)

## Comparison: Schwab vs eTrade GTC

| Feature | Schwab | eTrade |
|---------|--------|--------|
| **Duration Name** | GTC | Good for 60 Days |
| **API Term** | `GTC` | `GOOD_TILL_DATE` |
| **Max Duration** | Indefinite | 60 days |
| **Expiration Date** | None | Required (stopTime field) |
| **Auto-cancellation** | Never (unless user cancels) | After 60 days |

## Testing

To verify GTC orders work on eTrade:
1. Place an order with GTC duration
2. Check logs for: `"Calculated eTrade GTC expiration date: YYYY-MM-DD"`
3. Verify order is accepted by eTrade API
4. Check eTrade web/app to confirm order shows "Good for 60 days"

## Future Enhancements

Possible improvements:
- Allow users to customize expiration days (instead of fixed 60)
- Implement automatic order renewal before expiration
- Add configuration option for default eTrade order duration

## Technical Notes

- Expiration date is calculated at order placement time
- Date calculation uses Python's `datetime` + `timedelta`
- The stopTime field is only included when orderTerm is GOOD_TILL_DATE
- For GOOD_FOR_DAY orders, stopTime is omitted (not required)

## Troubleshooting

If GTC orders fail on eTrade:
1. Check logs for calculated expiration date
2. Verify stopTime appears in preview request XML
3. Ensure date format is YYYY-MM-DD
4. Confirm order term is GOOD_TILL_DATE (not GOOD_UNTIL_CANCEL)

## References

- eTrade API Documentation: Order Terms
- Official eTrade Python Client Sample
- Testing verified against eTrade Production API (November 2025)

