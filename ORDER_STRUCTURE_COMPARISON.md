# Order Structure Comparison: EtradePythonClient vs wetrade

## Summary

Both repositories build eTrade orders differently but achieve the same result.

---

## 1. EtradePythonClient (Official eTrade Sample)

### Approach
- **Manually constructs XML string** with formatting
- Uses `rauth` OAuth library
- Includes `consumerKey` in headers

### Order Structure (XML)
```xml
<PreviewOrderRequest>
    <orderType>EQ</orderType>
    <clientOrderId>{client_order_id}</clientOrderId>
    <Order>
        <allOrNone>false</allOrNone>
        <priceType>{price_type}</priceType>
        <orderTerm>{order_term}</orderTerm>
        <marketSession>REGULAR</marketSession>
        <stopPrice></stopPrice>
        <limitPrice>{limit_price}</limitPrice>
        <Instrument>
            <Product>
                <securityType>EQ</securityType>
                <symbol>{symbol}</symbol>
            </Product>
            <orderAction>{order_action}</orderAction>
            <quantityType>QUANTITY</quantityType>
            <quantity>{quantity}</quantity>
        </Instrument>
    </Order>
</PreviewOrderRequest>
```

### Key Details
- ❌ **No XML declaration** (`<?xml version="1.0"?>`)
- ❌ **No stopLimitPrice**
- ✅ Uses `.json` URL extension
- ✅ Headers: `Content-Type: application/xml` + `consumerKey`
- ✅ Uses `header_auth=True` (rauth-specific)
- 📝 Order/Instrument are **singular elements** (not arrays)

---

## 2. wetrade Repository

### Approach
- **Builds Python dict first**, then converts to XML using `xmltodict.unparse()`
- Uses `requests_oauthlib` (OAuth1Session)
- Does NOT include `consumerKey` in headers

### Order Structure (Python Dict)
```python
{
  'PreviewOrderRequest': {
    'orderType': 'EQ',
    'clientOrderId': client_order_id,
    'Order': {  # Note: Dict, not list!
      'allOrNone': 'false',
      'priceType': order_type,
      'orderTerm': 'GOOD_FOR_DAY',
      'marketSession': 'REGULAR',
      'stopPrice': price,
      'limitPrice': price,
      'stopLimitPrice': price,  # ← Always included!
      'Instrument': {  # Note: Dict, not list!
        'Product': {
          'securityType': 'EQ',
          'symbol': symbol
        },
        'orderAction': action,
        'quantityType': 'QUANTITY',
        'quantity': quantity
      }
    }
  }
}
```

### After xmltodict.unparse()
```xml
<?xml version="1.0" encoding="utf-8"?>
<PreviewOrderRequest>
    <orderType>EQ</orderType>
    <clientOrderId>{client_order_id}</clientOrderId>
    <Order>
        <allOrNone>false</allOrNone>
        <priceType>{price_type}</priceType>
        <orderTerm>GOOD_FOR_DAY</orderTerm>
        <marketSession>REGULAR</marketSession>
        <stopPrice>{price}</stopPrice>
        <limitPrice>{price}</limitPrice>
        <stopLimitPrice>{price}</stopLimitPrice>
        <Instrument>
            <Product>
                <securityType>EQ</securityType>
                <symbol>{symbol}</symbol>
            </Product>
            <orderAction>{action}</orderAction>
            <quantityType>QUANTITY</quantityType>
            <quantity>{quantity}</quantity>
        </Instrument>
    </Order>
</PreviewOrderRequest>
```

### Key Details
- ✅ **XML declaration auto-added** by xmltodict
- ✅ **Includes stopLimitPrice** (always)
- ✅ Uses `.json` URL extension
- ✅ Headers: `Content-Type: application/xml` only
- ✅ OAuth1Session handles auth automatically
- 📝 Order/Instrument are **dict** in Python, become **singular elements** in XML

---

## Key Differences

| Feature | EtradePythonClient | wetrade | Our Implementation (Before) | Our Implementation (After Fix) |
|---------|-------------------|---------|----------------------------|-------------------------------|
| **XML Declaration** | ❌ No | ✅ Yes (auto) | ❌ No | ✅ Yes |
| **stopLimitPrice** | ❌ No | ✅ Yes (always) | ❌ No | ✅ Yes |
| **consumerKey header** | ✅ Yes | ❌ No | ✅ Yes (wrong!) | ❌ No |
| **OAuth Library** | rauth | requests_oauthlib | requests_oauthlib | requests_oauthlib |
| **XML Building** | Manual string | xmltodict.unparse | Manual string | Manual string |
| **URL Extension** | `.json` | `.json` | `.json` | `.json` |
| **Content-Type** | application/xml | application/xml | application/xml | application/xml |

---

## Critical Insights

### 1. XML Declaration
- **wetrade includes it** (via xmltodict.unparse)
- **EtradePythonClient doesn't** but still works (?)
- **Official docs show it** in examples
- **We added it** to be safe

### 2. stopLimitPrice Field
- **wetrade always includes it** (set to same value as limitPrice/stopPrice)
- **EtradePythonClient doesn't include it**
- **We added it** following wetrade's pattern

### 3. consumerKey Header
- **EtradePythonClient includes it** because `rauth` needs it
- **wetrade doesn't include it** because `OAuth1Session` handles it automatically
- **This was our bug!** We copied from EtradePythonClient but use OAuth1Session like wetrade

### 4. Data Structure
Both use:
- `Order` as singular element (not array)
- `Instrument` as singular element (not array)
- Same field names and structure
- Same nesting hierarchy

The official docs show JSON examples with arrays (`Order: [...]`), but the XML uses singular elements.

---

## What We Changed

### Before (Broken)
```python
headers = {
    "Content-Type": "application/xml",
    "consumerKey": Config.ETRADE_CONSUMER_KEY  # ❌ Wrong with OAuth1Session!
}

payload = f"""<PreviewOrderRequest>  # ❌ No XML declaration
    <orderType>EQ</orderType>
    ...
    <stopPrice>{stop_price}</stopPrice>
    <limitPrice>{limit_price}</limitPrice>
    <!-- ❌ No stopLimitPrice -->
    ...
</PreviewOrderRequest>"""
```

### After (Fixed)
```python
headers = {
    "Content-Type": "application/xml"  # ✅ OAuth1Session handles auth
}

payload = f"""<?xml version="1.0" encoding="UTF-8"?>  # ✅ Added
<PreviewOrderRequest>
    <orderType>EQ</orderType>
    ...
    <stopPrice>{stop_price}</stopPrice>
    <limitPrice>{limit_price}</limitPrice>
    <stopLimitPrice>{stop_limit_price}</stopLimitPrice>  # ✅ Added
    ...
</PreviewOrderRequest>"""
```

---

## Remaining Question

**Why does EtradePythonClient work without XML declaration and stopLimitPrice?**

Possible explanations:
1. eTrade API is lenient and accepts both formats
2. The `rauth` library might add the declaration automatically
3. Different API versions or endpoints
4. Our specific combination (OAuth1Session + manual XML) has stricter requirements

**Next Step**: Test with these changes. If it still fails, the issue is likely:
- Symbol not available in sandbox (PTIR vs FB/GOOG)
- Account/credential mismatch
- Sandbox-specific quirk

---

## References

- EtradePythonClient: `order/order.py` lines 40-74
- wetrade: `order/base_order.py` lines 33-51, `api.py` lines 105-108
- Official docs: ETRADE_ORDER_API.md line 339 (shows XML declaration in example)

