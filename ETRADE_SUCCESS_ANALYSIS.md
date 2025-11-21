# eTrade Order Preview SUCCESS! 🎉

## Date: 2025-11-21

## What Worked

Using the standalone test script `test_etrade_preview.py`, we successfully previewed an order with eTrade production API!

### Successful Request Details

**Environment:** Production (`https://api.etrade.com`)

**XML Payload:**
```xml
<?xml version="1.0" encoding="UTF-8"?>
<PreviewOrderRequest>
    <orderType>EQ</orderType>
    <clientOrderId>TEST_GOOG_1763764943</clientOrderId>
    <Order>
        <allOrNone>false</allOrNone>
        <priceType>LIMIT</priceType>
        <orderTerm>GOOD_FOR_DAY</orderTerm>
        <marketSession>REGULAR</marketSession>
        <stopPrice>275.0</stopPrice>
        <limitPrice>275.0</limitPrice>
        <stopLimitPrice>275.0</stopLimitPrice>
        <Instrument>
            <Product>
                <securityType>EQ</securityType>
                <symbol>GOOG</symbol>
            </Product>
            <orderAction>BUY</orderAction>
            <quantityType>QUANTITY</quantityType>
            <quantity>1</quantity>
        </Instrument>
    </Order>
</PreviewOrderRequest>
```

**Key Elements:**
- ✅ XML declaration: `<?xml version="1.0" encoding="UTF-8"?>`
- ✅ **All three price fields set to SAME value (275.0)**
- ✅ `stopPrice`: 275.0 (NOT empty, even for LIMIT order)
- ✅ `limitPrice`: 275.0
- ✅ `stopLimitPrice`: 275.0
- ✅ `orderTerm`: GOOD_FOR_DAY
- ✅ `Content-Type`: application/xml
- ✅ URL: `/v1/accounts/{accountKey}/orders/preview.json`

**Response: 200 OK**
```json
{
  "PreviewOrderResponse": {
    "orderType": "EQ",
    "totalOrderValue": 275,
    "Order": [{
      "orderTerm": "GOOD_FOR_DAY",
      "priceType": "LIMIT",
      "limitPrice": 275,
      "stopPrice": 0,  // eTrade normalized this to 0
      ...
    }],
    "PreviewIds": [{"previewId": 64363584200}]
  }
}
```

## Critical Discovery

**eTrade requires ALL three price fields to be populated**, even for simple LIMIT orders:
- `stopPrice` must have a value (not empty)
- `limitPrice` must have a value
- `stopLimitPrice` must have a value

For LIMIT orders, all three should be set to the limit price value.

This requirement is **NOT documented** in eTrade's API documentation and only discovered by:
1. Comparing with working implementation (wetrade)
2. Creating standalone test script to isolate the issue

## Why Previous Attempts Failed

Our earlier requests had:
```xml
<stopPrice></stopPrice>          <!-- EMPTY! This caused 500 error -->
<limitPrice>275.0</limitPrice>
<stopLimitPrice>275.0</stopLimitPrice>
```

eTrade rejected this with error 500, code 100: "The requested service is not currently available"

## OAuth Configuration

**Working configuration:**
```python
OAuth1Session(
    CONSUMER_KEY,
    client_secret=CONSUMER_SECRET,
    resource_owner_key=access_token,
    resource_owner_secret=access_token_secret,
    signature_method='HMAC-SHA1'  # Explicitly set in test script
)
```

Note: Main app doesn't explicitly set `signature_method`, but it defaults to 'HMAC-SHA1' anyway.

## Main App Status

The fix has been applied to `src/etrade_client.py`:
- ✅ `_preview_order` method updated to use `price_value` for all three fields
- ✅ `_place_order` method updated to use `price_value` for all three fields

**The main app should now work!** The test script uses identical XML structure.

## Next Steps

1. ✅ Test standalone script - **SUCCESS!**
2. ⏳ Test main app with GUI
3. ⏳ Test place order (after successful preview)
4. ⏳ Test different order types (STOP, STOP_LIMIT, etc.)

## Lessons Learned

1. **eTrade's documentation is incomplete** - undocumented requirements exist
2. **Generic error messages are misleading** - "service not available" meant "invalid request"
3. **Working examples are invaluable** - wetrade implementation was key
4. **Standalone test scripts accelerate debugging** - faster iteration than full app
5. **All price fields must be populated** - even if logically they shouldn't be needed

