"""
Standalone eTrade Preview Order Test Script

This script tests ONLY the preview order endpoint with extensive debugging.
Use the main app to refresh tokens, then run this script to test API calls.

Usage:
    python test_etrade_preview.py
"""

import json
import os
import time
from pathlib import Path
from requests_oauthlib import OAuth1Session
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
CONSUMER_KEY = os.getenv("ETRADE_CONSUMER_KEY")
CONSUMER_SECRET = os.getenv("ETRADE_CONSUMER_SECRET")
SANDBOX = os.getenv("ETRADE_SANDBOX", "false").lower() == "true"

# eTrade API URLs
BASE_URL = "https://apisb.etrade.com" if SANDBOX else "https://api.etrade.com"

print("=" * 80)
print("ETRADE PREVIEW ORDER TEST SCRIPT")
print("=" * 80)
print(f"Environment: {'SANDBOX' if SANDBOX else 'PRODUCTION'}")
print(f"Base URL: {BASE_URL}")
print(f"Consumer Key: {CONSUMER_KEY[:20]}...")
print("=" * 80)
print()

# Load token from file
token_file = Path("tokens/etrade_token.json")
if not token_file.exists():
    print(f"[ERROR] Token file not found: {token_file}")
    print("Please use the main app to authenticate first.")
    exit(1)

with open(token_file, 'r') as f:
    token_data = json.load(f)

# eTrade token file uses 'access_token' and 'access_token_secret'
oauth_token = token_data.get("access_token")
oauth_token_secret = token_data.get("access_token_secret")

if not oauth_token or not oauth_token_secret:
    print("[ERROR] Invalid token file - missing access_token or access_token_secret")
    print(f"Token file contents: {token_data}")
    exit(1)

print(f"[OK] Loaded token from {token_file}")
print(f"  access_token: {oauth_token[:30]}...")
print(f"  access_token_secret: {oauth_token_secret[:20]}...")
print()

# Create OAuth session
oauth_session = OAuth1Session(
    CONSUMER_KEY,
    client_secret=CONSUMER_SECRET,
    resource_owner_key=oauth_token,
    resource_owner_secret=oauth_token_secret,
    signature_method='HMAC-SHA1'
)

print("[OK] OAuth session created")
print()

# Get account list first
print("-" * 80)
print("STEP 1: Get Account List")
print("-" * 80)
list_url = f"{BASE_URL}/v1/accounts/list.json"
print(f"URL: {list_url}")

list_response = oauth_session.get(list_url)
print(f"Response Status: {list_response.status_code}")
print(f"Response Body: {list_response.text[:500]}")
print()

if list_response.status_code != 200:
    print("[ERROR] Failed to get account list. Token may be expired.")
    print("Please use the main app to refresh the token.")
    exit(1)

accounts_data = list_response.json()
accounts = accounts_data.get("AccountListResponse", {}).get("Accounts", {}).get("Account", [])

if not accounts:
    print("[ERROR] No accounts found")
    exit(1)

# Use first account
account = accounts[0]
account_id_key = account["accountIdKey"]
account_name = account.get("accountDesc", "Unknown")

print(f"[OK] Using account: {account_name}")
print(f"  Account Key: {account_id_key}")
print()

# Build preview order request
print("-" * 80)
print("STEP 2: Build Preview Order Request")
print("-" * 80)

# Order details - simple LIMIT BUY order
symbol = "GOOG"
quantity = 1
price = 275.0
client_order_id = f"TEST_{symbol}_{int(time.time())}"

print(f"Symbol: {symbol}")
print(f"Quantity: {quantity}")
print(f"Price: ${price}")
print(f"Client Order ID: {client_order_id}")
print()

# Build XML payload - matching wetrade's approach of setting ALL price fields
# Note: wetrade sets stopPrice, limitPrice, and stopLimitPrice to the SAME value
payload = f"""<?xml version="1.0" encoding="UTF-8"?>
<PreviewOrderRequest>
    <orderType>EQ</orderType>
    <clientOrderId>{client_order_id}</clientOrderId>
    <Order>
        <allOrNone>false</allOrNone>
        <priceType>LIMIT</priceType>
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
            <orderAction>BUY</orderAction>
            <quantityType>QUANTITY</quantityType>
            <quantity>{quantity}</quantity>
        </Instrument>
    </Order>
</PreviewOrderRequest>"""

print("XML Payload:")
print(payload)
print()

# Make preview request
print("-" * 80)
print("STEP 3: Send Preview Order Request")
print("-" * 80)

preview_url = f"{BASE_URL}/v1/accounts/{account_id_key}/orders/preview.json"
headers = {"Content-Type": "application/xml"}

print(f"URL: {preview_url}")
print(f"Headers (before OAuth signing): {headers}")
print()

# Log the actual request that will be sent
print("Making request...")
response = oauth_session.post(
    preview_url,
    headers=headers,
    data=payload
)

print()
print("-" * 80)
print("STEP 4: Response Details")
print("-" * 80)
print(f"Status Code: {response.status_code}")
print(f"Response Headers: {dict(response.headers)}")
print()
print("Response Body:")
print(response.text)
print()

# Parse response
if response.status_code == 200:
    print("=" * 80)
    print("[SUCCESS] Preview order worked!")
    print("=" * 80)
    try:
        response_data = response.json()
        preview_ids = response_data.get("PreviewOrderResponse", {}).get("PreviewIds", [])
        print(f"Preview IDs: {preview_ids}")
    except Exception as e:
        print(f"Note: Could not parse response as JSON: {e}")
else:
    print("=" * 80)
    print("[ERROR] FAILED - Preview order returned error")
    print("=" * 80)
    try:
        error_data = response.json()
        error_code = error_data.get("Error", {}).get("code")
        error_msg = error_data.get("Error", {}).get("message")
        print(f"Error Code: {error_code}")
        print(f"Error Message: {error_msg}")
    except Exception as e:
        print(f"Could not parse error response: {e}")

print()
print("=" * 80)
print("OAuth Signature Details (for debugging)")
print("=" * 80)

# Show what OAuth1Session generated
print("OAuth Session Configuration:")
print(f"  Client Key (Consumer Key): {CONSUMER_KEY[:20]}...")
print(f"  Resource Owner Key (Access Token): {oauth_token[:30]}...")
print(f"  Signature Method: HMAC-SHA1")
print()
print("[OK] OAuth signature was automatically generated by requests_oauthlib")

