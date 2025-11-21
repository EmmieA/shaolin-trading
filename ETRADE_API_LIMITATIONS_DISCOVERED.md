# eTrade API Limitations - Discovered Issues

## Summary

During testing with eTrade's live and sandbox environments, we discovered that several documented API features **do not actually work**, despite being listed in their official documentation. This document catalogs these issues.

## Issue: GOOD_UNTIL_CANCEL and GOOD_TILL_DATE Order Terms Don't Work

### Problem Description

eTrade's API documentation lists the following as valid `orderTerm` values:
- `GOOD_UNTIL_CANCEL`
- `GOOD_FOR_DAY`
- `GOOD_TILL_DATE`
- `IMMEDIATE_OR_CANCEL`
- `FILL_OR_KILL`

**However**, attempts to use `GOOD_UNTIL_CANCEL` or `GOOD_TILL_DATE` result in:
- **HTTP 500** error
- **Error Code 100**: "The requested service is not currently available, please try after sometime"

This is a generic error message that eTrade uses when there's something wrong with the request payload, but they don't provide specific details (possibly for "security" reasons according to forum posts).

### Evidence

1. **Official Documentation Lists These Values**:
   - See `ETRADE_ORDER_API.md` line 263: orderTerm includes `GOOD_UNTIL_CANCEL` and `GOOD_TILL_DATE`

2. **But No Examples Show Their Usage**:
   - All XML/JSON examples in documentation only show `GOOD_FOR_DAY`
   - Lines 338-422 of `ETRADE_ORDER_API.md`: Only GOOD_FOR_DAY demonstrated

3. **Official Python Client Doesn't Use Them**:
   - eTrade's own `EtradePythonClient` sample code only implements:
     - `GOOD_FOR_DAY` ✅
     - `IMMEDIATE_OR_CANCEL` ✅
     - `FILL_OR_KILL` ✅
   - Never demonstrates GOOD_UNTIL_CANCEL or GOOD_TILL_DATE

4. **No Documentation for stopTime Field**:
   - For `GOOD_TILL_DATE` to work, it would logically need an expiration date field
   - The OrderDetail data model (lines 253-270) does **NOT** include any `stopTime`, `expirationDate`, or similar field
   - Only includes: limitPrice, stopPrice, marketSession, allOrNone, instrument, messages

### Testing Performed

#### Test 1: GOOD_UNTIL_CANCEL
- **Request**: Used `<orderTerm>GOOD_UNTIL_CANCEL</orderTerm>`
- **Result**: HTTP 500, Error Code 100
- **Environment**: Both Production and Sandbox

#### Test 2: GOOD_TILL_DATE with stopTime
- **Request**: Used `<orderTerm>GOOD_TILL_DATE</orderTerm>` with `<stopTime>2026-01-20</stopTime>`
- **Result**: HTTP 500, Error Code 100
- **Environment**: Both Production and Sandbox
- **Note**: We added stopTime based on logical assumption, but it's not documented

#### Test 3: GOOD_FOR_DAY (Control)
- **Request**: Used `<orderTerm>GOOD_FOR_DAY</orderTerm>`
- **Result**: ✅ Works correctly
- **Environment**: Sandbox

### Root Cause Analysis

This appears to be a classic case of **documentation rot** where:
1. Features are listed in API documentation
2. But the features were never fully implemented or have been deprecated
3. The documentation was never updated to reflect reality
4. The official sample code avoids these features entirely

The generic "service not available" error is eTrade's catch-all for "your request format is invalid but we won't tell you why."

## Implemented Solution

### Approach
Map GTC orders to `GOOD_FOR_DAY` for eTrade, with clear warnings to users.

### Code Changes

1. **`src/broker_order_mapper.py`**:
   ```python
   mapping: Dict[str, str] = {
       "DAY": "GOOD_FOR_DAY",
       "GTC": "GOOD_FOR_DAY",  # eTrade API limitation - expires end of day
       "FOK": "FILL_OR_KILL",
       "IOC": "IMMEDIATE_OR_CANCEL",
   }
   ```

2. **Documentation**:
   - Added clear warnings in docstrings
   - Explains that GTC orders will expire at end of trading day on eTrade
   - References official examples that only demonstrate GOOD_FOR_DAY

### User Impact

**For eTrade Orders:**
- ✅ Orders work and are accepted by the API
- ⚠️ GTC orders expire at end of trading day (not indefinitely)
- 📋 Users need to re-submit orders daily for GTC-like behavior
- 🔄 Consider implementing automatic daily order resubmission feature

**For Schwab Orders:**
- ✅ GTC works normally (remains open indefinitely)
- 🎯 No impact from eTrade limitations

## Recommendations

### For Users
1. **Accept the limitation**: eTrade API cannot do true GTC orders
2. **Daily resubmission**: Submit important GTC orders each trading day
3. **Use Schwab for GTC**: If GTC functionality is critical, use Schwab accounts

### For Future Development
1. **Automatic Resubmission**: Add feature to automatically resubmit eTrade day orders
2. **Order Expiration Warnings**: Alert users when eTrade orders are about to expire
3. **Documentation**: Add prominent warning in UI about eTrade GTC limitation

## Related Forum Posts

Based on user reports online:
- Error code 100 is a generic "something's wrong with your request" error
- eTrade deliberately doesn't provide detailed error messages (security?)
- Many developers have encountered this with undocumented limitations
- The official samples are the "source of truth" - not the documentation

## Lessons Learned

1. **Trust the samples over docs**: Official sample code reveals what actually works
2. **Test exhaustively**: Even documented features may not work
3. **Sandbox is your friend**: Sandbox errors are just as unhelpful, but at least it's free
4. **Community knowledge**: Forums reveal patterns in eTrade's error messages

## File References

- Official Documentation: `ETRADE_ORDER_API.md`
- Official Sample: `EtradePythonClient/etrade_python_client/order/order.py`
- Our Implementation: `src/broker_order_mapper.py`, `src/etrade_client.py`
- Previous Attempt: `ETRADE_GTC_IMPLEMENTATION.md` (kept for reference)

## Status

**RESOLVED**: eTrade orders now work with GOOD_FOR_DAY duration. GTC orders on eTrade will expire daily.

---

*Last Updated: November 21, 2025*
*Tested on: eTrade Production and Sandbox APIs*

