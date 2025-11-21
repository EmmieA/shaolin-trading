# Broker Order Type Mapping - Schwab vs eTrade

## TL;DR

**Good News!** 🎉 Schwab and eTrade use **similar order type values** for the most common types. You'll need minimal mapping.

## Order Types Comparison

### Common Order Types (Same Values)

| UI Display | Schwab API | eTrade API | Notes |
|------------|------------|------------|-------|
| MARKET | `MARKET` | `MARKET` | ✅ Same |
| LIMIT | `LIMIT` | `LIMIT` | ✅ Same |
| STOP | `STOP` | `STOP` | ✅ Same |
| STOP_LIMIT | `STOP_LIMIT` | `STOP_LIMIT` | ✅ Same |

### Order Durations

| UI Display | Schwab API | eTrade API | Compatible? |
|------------|------------|------------|-------------|
| DAY | `DAY` | `GOOD_FOR_DAY` | ⚠️ Need mapping |
| GTC | `GTC` (Good Till Cancel) | `GOOD_UNTIL_CANCEL` | ⚠️ Need mapping |
| FOK | `FILL_OR_KILL` | `FILL_OR_KILL` | ✅ Same |
| IOC | `IMMEDIATE_OR_CANCEL` | `IMMEDIATE_OR_CANCEL` | ✅ Same |

### Additional eTrade Order Types

eTrade also supports:
- `TRAILING_STOP_CNST` (Trailing stop with constant value)
- `TRAILING_STOP_PRCT` (Trailing stop with percentage)
- `MARKET_ON_CLOSE` - Execute at market close
- `LIMIT_ON_CLOSE` - Execute at limit price at close

### Additional Schwab Order Types

Schwab also supports:
- `LOC` (Limit on Close)
- `MOC` (Market on Close)
- Various conditional orders

## Recommended Approach

### Option 1: Universal Values (Recommended)

Use **common values** in your UI and map them during order submission:

```python
# In your combo box, use universal values
ORDER_TYPES = ["MARKET", "LIMIT", "STOP", "STOP_LIMIT"]
DURATIONS = ["DAY", "GTC", "IOC", "FOK"]

# Map when submitting to each broker
def map_duration_to_schwab(duration: str) -> str:
    mapping = {
        "DAY": "DAY",
        "GTC": "GTC",
        "IOC": "IMMEDIATE_OR_CANCEL",
        "FOK": "FILL_OR_KILL"
    }
    return mapping.get(duration, duration)

def map_duration_to_etrade(duration: str) -> str:
    mapping = {
        "DAY": "GOOD_FOR_DAY",
        "GTC": "GOOD_UNTIL_CANCEL",
        "IOC": "IMMEDIATE_OR_CANCEL",
        "FOK": "FILL_OR_KILL"
    }
    return mapping.get(duration, duration)
```

### Option 2: Intersection of Features

Support only order types that work on **both** brokers:

```python
# Guaranteed to work on both
SUPPORTED_ORDER_TYPES = ["MARKET", "LIMIT", "STOP", "STOP_LIMIT"]
SUPPORTED_DURATIONS = ["DAY", "GTC"]  # Most common
```

## Implementation Plan

### 1. Add Mapping Functions

Create `src/broker_order_mapper.py`:

```python
"""Map order types and durations between brokers."""

def map_order_to_schwab(order):
    """Convert universal order to Schwab-specific format."""
    # Order types are same
    # Durations need mapping
    if order.duration == "GTC":
        return "GTC"  # Schwab uses GTC directly
    return order.duration

def map_order_to_etrade(order):
    """Convert universal order to eTrade-specific format."""
    # Order types are same
    # Durations need mapping
    duration_map = {
        "DAY": "GOOD_FOR_DAY",
        "GTC": "GOOD_UNTIL_CANCEL"
    }
    return duration_map.get(order.duration, order.duration)
```

### 2. Update Order Builder

In `src/order_builder.py`, use universal values that work for both:

```python
# Current approach is fine - use universal values
order_type = "MARKET"  # Works for both
duration = "DAY"       # Will be mapped during submission
```

### 3. Update Clients

In `schwab_client.py` and `etrade_client.py`, add mapping:

```python
# In SchwabClient.submit_orders()
for order in orders:
    # Map duration if needed
    schwab_duration = map_order_to_schwab(order)
    order_spec = self._build_order_spec(order, schwab_duration)
    ...

# In ETradeClient.submit_orders()
for order in orders:
    # Map duration if needed
    etrade_duration = map_order_to_etrade(order)
    order_spec = self._build_order_spec(order, etrade_duration)
    ...
```

## Current Combo Box Values

Your current combo boxes likely have Schwab-specific values. Let's check what needs to change:

### Order Type Combo
```python
# Current (Schwab-specific)
["MARKET", "LIMIT", "STOP", "STOP_LIMIT", "LOC", "MOC"]

# Recommended (Universal - works for both)
["MARKET", "LIMIT", "STOP", "STOP_LIMIT"]
# Remove LOC, MOC for now (Schwab-only features)
```

### Duration Combo  
```python
# Current (might be Schwab-specific)
["DAY", "GTC", "FILL_OR_KILL", "IMMEDIATE_OR_CANCEL"]

# Recommended (Universal)
["DAY", "GTC"]
# Keep it simple - these work for both and cover 99% of use cases
```

## eTrade API Order Format

When you implement eTrade order submission, the API expects:

```json
{
  "orderType": "EQUITY",
  "session": "REGULAR",
  "priceType": "MARKET",        // "MARKET", "LIMIT", "STOP", "STOP_LIMIT"
  "duration": "GOOD_FOR_DAY",   // "GOOD_FOR_DAY", "GOOD_UNTIL_CANCEL", etc.
  "orderTerm": "GOOD_FOR_DAY",  // Same as duration (eTrade quirk)
  "marketSession": "REGULAR",
  "stopPrice": 100.00,          // For STOP orders
  "limitPrice": 105.00,         // For LIMIT orders
  "quantity": 10,
  "instrument": {
    "securityType": "EQ",       // Equity
    "symbol": "AAPL"
  },
  "messages": {
    "orderAction": "BUY"        // Or "SELL"
  }
}
```

## Answer to Your Question

### Do you need to find eTrade equivalents?

**Short answer:** Only for **durations** (DAY → GOOD_FOR_DAY, GTC → GOOD_UNTIL_CANCEL)

**Long answer:**
- ✅ **Order Types (MARKET, LIMIT, STOP, STOP_LIMIT)** - Same values, no mapping needed!
- ⚠️ **Durations (DAY, GTC)** - Different strings, need simple mapping
- ✅ **Actions (BUY, SELL)** - Same values, no mapping needed!
- ✅ **Prices** - Both use standard float values

## Testing Strategy

1. **Start simple**: Support MARKET orders with DAY duration
2. **Add LIMIT**: Test limit orders on both brokers
3. **Add STOP**: Test stop orders
4. **Add GTC**: Test good-till-cancel
5. **Advanced features**: Add broker-specific types later (optional)

## Conclusion

✅ **Minimal work needed!** Order types are mostly compatible.
⚠️ **Only duration strings need mapping** (DAY ↔ GOOD_FOR_DAY, etc.)
🎯 **Recommended**: Keep UI simple with universal values, map during submission

You can use the same combo box for both brokers - just add a simple duration mapping function in each client!

