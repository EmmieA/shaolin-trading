# E*TRADE Order API Documentation

## Overview

These APIs retrieve order-related information for E*TRADE brokerage accounts.

---

## List Orders

**Description:** Retrieves order details for a selected brokerage account based on search criteria.

**HTTP Method:** `GET`

**Live URL:**
```
https://api.etrade.com/v1/accounts/{accountIdKey}/orders
```

**Sandbox URL:**
```
https://apisb.etrade.com/v1/accounts/{accountIdKey}/orders
```

### Request Parameters

| Property | Type | Required? | Description | Allowable Values |
|----------|------|-----------|-------------|------------------|
| accountIdKey | path | yes | The unique account key. Retrievable by calling the List Accounts API. | |
| marker | query | no | Specifies the desired starting point of the set of items to return. Used for paging. | |
| count | query | no | Number of transactions to return in the response. If not specified, defaults to 25 and maximum count is 100. | |
| status | query | no | The status | OPEN, EXECUTED, CANCELLED, INDIVIDUAL_FILLS, CANCEL_REQUESTED, EXPIRED, REJECTED |
| fromDate | query | no | The earliest date to include in the date range, formatted as MMDDYYYY. History is available for two years. Both fromDate and toDate should be provided, toDate should be greater than fromDate. | |
| toDate | query | no | The latest date to include in the date range, formatted as MMDDYYYY. Both fromDate and toDate should be provided, toDate should be greater than fromDate. | |
| symbol | query | no | The market symbol for the security being bought or sold. API supports only 25 symbols separated by delimiter ",". | |
| securityType | query | no | The security type | EQ, OPTN, MF, MMF |
| transactionType | query | no | Type of transaction | ATNM, BUY, SELL, SELL_SHORT, BUY_TO_COVER, MF_EXCHANGE |
| marketSession | query | no | Session in which the equity order will be placed | REGULAR, EXTENDED |

### Response / Error Codes

| Status Code | Reason | Response Model | Error Code |
|-------------|--------|----------------|------------|
| 200 | Successful operation | OrdersResponse | |
| 400 | Account key does not belong to user. | | 100 |
| 400 | Please enter valid account key. | | 102 |

---

## Preview Order

**Description:** Submit an order request for preview before placing it.

**HTTP Method:** `POST`

**Live URL:**
```
https://api.etrade.com/v1/accounts/{accountIdKey}/orders/preview
```

**Sandbox URL:**
```
https://apisb.etrade.com/v1/accounts/{accountIdKey}/orders/preview
```

### Request Parameters

| Property | Type | Required? | Description | Allowable Values |
|----------|------|-----------|-------------|------------------|
| accountIdKey | path | yes | The unique account key. Retrievable by calling the List Accounts API. | |
| PreviewOrderRequest | body | yes | The body of the preview order request | |

### Response / Error Codes

| Status Code | Reason | Response Model | Error Code |
|-------------|--------|----------------|------------|
| 200 | Successful operation | PreviewOrderResponse | |
| 400 | Account key does not belong to user. | | 100 |
| 400 | Please enter valid account key. | | 102 |

---

## Place Order

**Description:** Submit an order after it has been successfully previewed.

**HTTP Method:** `POST`

**Live URL:**
```
https://api.etrade.com/v1/accounts/{accountIdKey}/orders/place
```

**Sandbox URL:**
```
https://apisb.etrade.com/v1/accounts/{accountIdKey}/orders/place
```

### Request Parameters

| Property | Type | Required? | Description | Allowable Values |
|----------|------|-----------|-------------|------------------|
| accountIdKey | path | yes | The unique account key. Retrievable by calling the List Accounts API. | |
| PlaceOrderRequest | body | yes | The body of the place order request | |

### Response / Error Codes

| Status Code | Reason | Response Model | Error Code |
|-------------|--------|----------------|------------|
| 200 | Successful operation | PlaceOrderResponse | |
| 400 | Account key does not belong to user. | | 100 |
| 400 | Please enter valid account key. | | 102 |

---

## Cancel Order

**Description:** Cancel an existing order.

**HTTP Method:** `PUT`

**Live URL:**
```
https://api.etrade.com/v1/accounts/{accountIdKey}/orders/cancel
```

**Sandbox URL:**
```
https://apisb.etrade.com/v1/accounts/{accountIdKey}/orders/cancel
```

### Request Parameters

| Property | Type | Required? | Description | Allowable Values |
|----------|------|-----------|-------------|------------------|
| accountIdKey | path | yes | The unique account key. Retrievable by calling the List Accounts API. | |
| CancelOrderRequest | body | yes | The body of the request | |

### Response / Error Codes

| Status Code | Reason | Response Model | Error Code |
|-------------|--------|----------------|------------|
| 200 | Successful operation | CancelOrderResponse | |
| 400 | Account key does not belong to user. | | 100 |
| 400 | Please enter valid account key. | | 102 |

---

## Change Previewed Order

**Description:** Preview a modified order.

**HTTP Method:** `PUT`

**Live URL:**
```
https://api.etrade.com/v1/accounts/{accountIdKey}/orders/{orderId}/change/preview
```

**Sandbox URL:**
```
https://apisb.etrade.com/v1/accounts/{accountIdKey}/orders/{orderId}/change/preview
```

### Request Parameters

| Property | Type | Required? | Description | Allowable Values |
|----------|------|-----------|-------------|------------------|
| accountIdKey | path | yes | The unique account key. Retrievable by calling the List Accounts API. | |
| orderId | path | yes | The order Id | |
| PreviewOrderRequest | body | yes | The body of the preview order request | |

### Response / Error Codes

| Status Code | Reason | Response Model | Error Code |
|-------------|--------|----------------|------------|
| 200 | Successful operation | PreviewOrderResponse | |
| 400 | Account key does not belong to user. | | 100 |
| 400 | Please enter valid account key. | | 102 |

---

## Place Changed Order

**Description:** Place a modified order.

**HTTP Method:** `PUT`

**Live URL:**
```
https://api.etrade.com/v1/accounts/{accountIdKey}/orders/{orderId}/change/place
```

**Sandbox URL:**
```
https://apisb.etrade.com/v1/accounts/{accountIdKey}/orders/{orderId}/change/place
```

### Request Parameters

| Property | Type | Required? | Description | Allowable Values |
|----------|------|-----------|-------------|------------------|
| accountIdKey | path | yes | The unique account key. Retrievable by calling the List Accounts API. | |
| orderId | path | yes | The numeric order ID | |
| PlaceOrderRequest | body | yes | The body of the place changed order request | |

### Response / Error Codes

| Status Code | Reason | Response Model | Error Code |
|-------------|--------|----------------|------------|
| 200 | Successful operation | PlaceOrderResponse | |
| 400 | Account key does not belong to user. | | 100 |
| 400 | Please enter valid account key. | | 102 |

---

## Data Models

### CancelOrderRequest

| Property | Type | Description | Possible Values |
|----------|------|-------------|-----------------|
| orderId | integer (int64) | Order confirmation Id for the order placed. | |

### CancelOrderResponse

| Property | Type | Description | Possible Values |
|----------|------|-------------|-----------------|
| accountId | string | The numeric account ID for the cancelled order | |
| orderId | integer (int64) | The order ID | |
| cancelTime | integer (int64) | The time, in Epoch time, that the cancel request was submitted | |
| messages | Messages | The messages relating to the order cancellation | |

### PreviewOrderRequest

| Property | Type | Description | Possible Values |
|----------|------|-------------|-----------------|
| orderType | string | The type of order being placed | EQ, OPTN, SPREADS, BUY_WRITES, BUTTERFLY, IRON_BUTTERFLY, CONDOR, IRON_CONDOR, MF, MMF |
| order | array[OrderDetail] | The order details for the preview order request | |
| clientOrderId | string | A reference number generated by the developer used to ensure that a duplicate order is not being submitted. This ID may be any value of 20 or less alphanumeric characters, but it must be unique within this account. This field does not appear in any API responses. | |

### PlaceOrderRequest

| Property | Type | Description | Possible Values |
|----------|------|-------------|-----------------|
| orderType | string | The type of order being placed | EQ, OPTN, SPREADS, BUY_WRITES, BUTTERFLY, IRON_BUTTERFLY, CONDOR, IRON_CONDOR, MF, MMF |
| clientOrderId | string | A reference ID generated by the developer that is used to ensure that a duplicate order is not being submitted. This reference ID may be any value of 20 or less alphanumeric characters but must be unique within the account. This field does not appear in any API responses. | |
| order | array[OrderDetail] | The details of the order | |
| previewIds | array[PreviewId] | This parameter is required and must specify the numeric preview ID from the preview and the other parameters of this request must match the parameters of the preview. | |

### OrderDetail

| Property | Type | Description | Possible Values |
|----------|------|-------------|-----------------|
| orderNumber | integer | The numeric ID for this order in the E*TRADE system | |
| accountId | string | The numeric account ID | |
| previewTime | integer (int64) | The time of the order preview | |
| placedTime | integer (int64) | The time the order was placed (UTC) | |
| executedTime | integer (int64) | The time the order was executed (UTC) | |
| orderValue | number | Total cost or proceeds, including commission | |
| status | string | The status of the order | OPEN, EXECUTED, CANCELLED, INDIVIDUAL_FILLS, CANCEL_REQUESTED, EXPIRED, REJECTED |
| orderType | string | The type of order being placed | EQ, OPTN, SPREADS, BUY_WRITES, BUTTERFLY, IRON_BUTTERFLY, CONDOR, IRON_CONDOR, MF, MMF |
| orderTerm | string | The term for which the order is in effect | GOOD_UNTIL_CANCEL, GOOD_FOR_DAY, GOOD_TILL_DATE, IMMEDIATE_OR_CANCEL, FILL_OR_KILL |
| priceType | string | The type of pricing | MARKET, LIMIT, STOP, STOP_LIMIT, TRAILING_STOP_CNST_BY_LOWER_TRIGGER, UPPER_TRIGGER_BY_TRAILING_STOP_CNST, TRAILING_STOP_PRCT_BY_LOWER_TRIGGER, UPPER_TRIGGER_BY_TRAILING_STOP_PRCT, TRAILING_STOP_CNST, TRAILING_STOP_PRCT, HIDDEN_STOP, HIDDEN_STOP_BY_LOWER_TRIGGER, UPPER_TRIGGER_BY_HIDDEN_STOP, NET_DEBIT, NET_CREDIT, NET_EVEN, MARKET_ON_OPEN, MARKET_ON_CLOSE, LIMIT_ON_OPEN, LIMIT_ON_CLOSE |
| limitPrice | number | The highest price at which to buy or the lowest price at which to sell if specified in a limit order | |
| stopPrice | number | The designated boundary price for a stop order | |
| marketSession | string | The session in which the order will be placed | REGULAR, EXTENDED |
| allOrNone | boolean | If TRUE, the transactions specified in the order must be executed all at once or not at all; default is FALSE | |
| instrument | array[Instrument] | The object for the instrument | |
| messages | Messages | The object for the messages | |

### Instrument

| Property | Type | Description | Possible Values |
|----------|------|-------------|-----------------|
| product | Product | The product details for the security | |
| symbolDescription | string | The text description of the security being bought or sold | |
| orderAction | string | The action that the broker is requested to perform | BUY, SELL, BUY_TO_COVER, SELL_SHORT, BUY_OPEN, BUY_CLOSE, SELL_OPEN, SELL_CLOSE, EXCHANGE |
| quantityType | string | The type of the quantity | QUANTITY, DOLLAR, ALL_I_OWN |
| quantity | number | The number of shares to buy or sell | |
| cancelQuantity | number | The number of shares to cancel ordering | |
| orderedQuantity | number | The number of shares ordered | |
| filledQuantity | number | The number of shares filled | |
| averageExecutionPrice | number | The average execution price | |
| estimatedCommission | number | The cost billed to the user to perform the requested action | |
| estimatedFees | number | The cost or proceeds, including broker commission, resulting from the requested action | |

### Product

| Property | Type | Description | Possible Values |
|----------|------|-------------|-----------------|
| symbol | string | The market symbol for the security being bought or sold | |
| securityType | string | The type code to identify the order or leg request | EQ, OPTN, INDX, MF, MMF |
| callPut | string | The option type | CALL, PUT |
| expiryYear | integer (int32) | The four-digit year the option will expire | |
| expiryMonth | integer (int32) | The month (1-12) the option will expire | |
| expiryDay | integer (int32) | The day (1-31) the option will expire | |
| strikePrice | number | The strike price for the option | |

### Messages

| Property | Type | Description | Possible Values |
|----------|------|-------------|-----------------|
| message | array[Message] | The object for the message | |

### Message

| Property | Type | Description | Possible Values |
|----------|------|-------------|-----------------|
| description | string | The text of the result message, indicating order status, success or failure, additional requirements that must be met before placing the order, and so on. Applications typically display this message to the user, which may result in further user action. | |
| code | integer (int32) | The standard numeric code of the result message. Refer to the Error Messages documentation for examples. May optionally be displayed to the user, but is primarily intended for internal use. | |
| type | string | The type used to identify the message | WARNING, INFO, INFO_HOLD, ERROR |

---

## Important Notes

- For complex options, only the first leg of the option shows the actual order status. Subsequent legs show the status as OPEN.

- For equity and option orders, types STOP and STOP_LIMIT represent the "Stop On Quote" and "Stop Limit on Quote" price types offered by E*TRADE, respectively.

- For equity orders, use limit price for type LIMIT, stop price for type STOP, and both prices for type STOP_LIMIT. For option orders, use limit price for type LIMIT, stop price for type STOP, and stop-limit price for type STOP_LIMIT.

- To page through a large number of items, use the count property to specify how many items to return in a group (the default is 25), and the marker property to specify the starting point (the default is the newest). For instance, a request with no count and no marker retrieves the newest 25 items for the account. Each response includes a marker that points to the beginning of the next group. To page through all the items, repeat the request with the marker from each previous response until you receive a response with an empty marker, indicating that there are no more items.

---

## Examples

### List Orders Request
```
GET https://api.etrade.com/v1/accounts/ZrnXF-hPu853sBzwHfWGBQ/orders
```

### Preview Order Request (Equity)

**XML:**
```xml
<?xml version="1.0" encoding="UTF-8"?>
<PreviewOrderRequest>
   <orderType>EQ</orderType>
   <clientOrderId>sdfer333</clientOrderId>
   <Order>
      <allOrNone>false</allOrNone>
      <priceType>LIMIT</priceType>
      <orderTerm>GOOD_FOR_DAY</orderTerm>
      <marketSession>REGULAR</marketSession>
      <stopPrice />
      <limitPrice>188.51</limitPrice>
      <Instrument>
         <Product>
            <securityType>EQ</securityType>
            <symbol>FB</symbol>
         </Product>
         <orderAction>BUY</orderAction>
         <quantityType>QUANTITY</quantityType>
         <quantity>10</quantity>
      </Instrument>
   </Order>
</PreviewOrderRequest>
```

**JSON:**
```json
{
  "PreviewOrderRequest": {
    "orderType": "EQ",
    "clientOrderId": "1fds311",
    "Order": [
      {
        "allOrNone": "false",
        "priceType": "LIMIT",
        "orderTerm": "GOOD_FOR_DAY",
        "marketSession": "REGULAR",
        "stopPrice": "",
        "limitPrice": "169",
        "Instrument": [
          {
            "Product": {
              "securityType": "EQ",
              "symbol": "FB"
            },
            "orderAction": "BUY",
            "quantityType": "QUANTITY",
            "quantity": "1"
          }
        ]
      }
    ]
  }
}
```

### Place Order Request (Equity)

**XML:**
```xml
<PlaceOrderRequest>
   <orderType>EQ</orderType>
   <clientOrderId>sd464333</clientOrderId>
   <PreviewIds>
      <previewId>730206520</previewId>
   </PreviewIds>
   <Order>
      <allOrNone>false</allOrNone>
      <priceType>LIMIT</priceType>
      <orderTerm>GOOD_FOR_DAY</orderTerm>
      <marketSession>REGULAR</marketSession>
      <stopPrice />
      <limitPrice>188.51</limitPrice>
      <Instrument>
         <Product>
            <securityType>EQ</securityType>
            <symbol>FB</symbol>
         </Product>
         <orderAction>BUY</orderAction>
         <quantityType>QUANTITY</quantityType>
         <quantity>150</quantity>
      </Instrument>
   </Order>
</PlaceOrderRequest>
```

### Cancel Order Request

**XML:**
```xml
<CancelOrderRequest>
   <orderId>11</orderId>
</CancelOrderRequest>
```
