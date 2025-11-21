# eTrade Price Fields Fix

## Issue Discovered
Date: 2025-11-21

After extensive debugging with OAuth logging, discovered that eTrade's API requires **ALL price fields** (`stopPrice`, `limitPrice`, `stopLimitPrice`) to be populated with the **same value**, even for simple LIMIT orders.

## Discovery
From analyzing the working `wetrade` implementation (`wetrade/order/base_order.py` lines 42-44):

```python
'stopPrice': self.price,
'limitPrice': self.price,
'stopLimitPrice': self.price,
```

**wetrade ALWAYS sends all three price fields with the same value**, regardless of order type.

## Our Previous Behavior
We were sending:
```xml
<stopPrice></stopPrice>
<limitPrice>275.0</limitPrice>
<stopLimitPrice>275.0</stopLimitPrice>
```

This resulted in error 500, code 100: "The requested service is not currently available"

## Fix Applied
Changed both `_preview_order` and `_place_order` methods to:
1. Extract the non-empty price value (either `limitPrice` or `stopPrice`)
2. Use that **same value for all three price fields**

New behavior:
```xml
<stopPrice>275.0</stopPrice>
<limitPrice>275.0</limitPrice>
<stopLimitPrice>275.0</stopLimitPrice>
```

## Code Changes
In `src/etrade_client.py`:

```python
# Use the non-empty price value for ALL price fields (matching wetrade behavior)
price_value = limit_price if limit_price else stop_price

# ...then in XML:
<stopPrice>{price_value}</stopPrice>
<limitPrice>{price_value}</limitPrice>
<stopLimitPrice>{price_value}</stopLimitPrice>
```

## Key Insight
eTrade's API documentation does NOT clearly state this requirement, and the official eTrade Python sample uses empty tags:
```xml
<stopPrice></stopPrice>
```

However, the **working production implementation** (wetrade) shows that all price fields must be populated. This is an undocumented API requirement.

## Testing
This fix needs to be tested in production environment to confirm it resolves the 500 error.

