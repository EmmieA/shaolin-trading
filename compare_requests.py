"""
Compare the EXACT requests made by test script vs main app OAuth session creation.
This will help us find the subtle difference causing the 500 error.
"""

import json
import os
from pathlib import Path
from requests_oauthlib import OAuth1Session
from dotenv import load_dotenv
import sys

# Add src to path to import ETradeClient
sys.path.insert(0, str(Path(__file__).parent))

from config import Config

load_dotenv()

print("=" * 80)
print("COMPARING TEST SCRIPT vs MAIN APP OAUTH SESSION")
print("=" * 80)
print()

# Load token
token_file = Path("tokens/etrade_token.json")
with open(token_file, 'r') as f:
    token_data = json.load(f)

oauth_token = token_data.get("access_token")
oauth_token_secret = token_data.get("access_token_secret")

BASE_URL = "https://api.etrade.com"

# Get account key
print("Getting account key...")
test_session = OAuth1Session(
    Config.ETRADE_CONSUMER_KEY,
    client_secret=Config.ETRADE_CONSUMER_SECRET,
    resource_owner_key=oauth_token,
    resource_owner_secret=oauth_token_secret,
    signature_method='HMAC-SHA1'
)

list_response = test_session.get(f"{BASE_URL}/v1/accounts/list.json")
accounts = list_response.json()["AccountListResponse"]["Accounts"]["Account"]
account_id_key = accounts[0]["accountIdKey"]
print(f"Account Key: {account_id_key}")
print()

# Build test XML
import time
symbol = "GOOG"
price = 275.0
client_order_id = f"TEST_COMPARE_{int(time.time())}"

xml_payload = f"""<?xml version="1.0" encoding="UTF-8"?>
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
            <quantity>1</quantity>
        </Instrument>
    </Order>
</PreviewOrderRequest>"""

url = f"{BASE_URL}/v1/accounts/{account_id_key}/orders/preview.json"
headers = {"Content-Type": "application/xml"}

print("=" * 80)
print("METHOD 1: Fresh OAuth1Session (Like Test Script)")
print("=" * 80)

session1 = OAuth1Session(
    Config.ETRADE_CONSUMER_KEY,
    client_secret=Config.ETRADE_CONSUMER_SECRET,
    resource_owner_key=oauth_token,
    resource_owner_secret=oauth_token_secret,
    signature_method='HMAC-SHA1'
)

print(f"Session ID: {id(session1)}")
print(f"Session cookies before: {len(session1.cookies)} cookies")
print(f"Session auth: {session1.auth}")
print()

response1 = session1.post(url, headers=headers, data=xml_payload)

print(f"Status: {response1.status_code}")
print(f"Request headers: {dict(response1.request.headers)}")
print(f"Session cookies after: {len(session1.cookies)} cookies")
if session1.cookies:
    print(f"Cookie names: {list(session1.cookies.keys())}")
print()

print("=" * 80)
print("METHOD 2: Reused OAuth1Session (Like Main App)")
print("=" * 80)

# Create session and use it twice (simulating main app behavior)
session2 = OAuth1Session(
    Config.ETRADE_CONSUMER_KEY,
    client_secret=Config.ETRADE_CONSUMER_SECRET,
    resource_owner_key=oauth_token,
    resource_owner_secret=oauth_token_secret,
    signature_method='HMAC-SHA1'
)

print(f"Session ID: {id(session2)}")
print(f"Session cookies before first call: {len(session2.cookies)} cookies")

# First call (like getting accounts or a previous operation)
_ = session2.get(f"{BASE_URL}/v1/accounts/list.json")
print(f"Session cookies after first call: {len(session2.cookies)} cookies")
if session2.cookies:
    print(f"Cookie names: {list(session2.cookies.keys())}")
print()

# Now make the preview request (WITH cookies accumulated)
print("Making preview request WITHOUT clearing cookies...")
response2 = session2.post(url, headers=headers, data=xml_payload)

print(f"Status: {response2.status_code}")
print(f"Request headers: {dict(response2.request.headers)}")
print()

print("=" * 80)
print("METHOD 3: Reused OAuth1Session WITH Cookie Clearing")
print("=" * 80)

session3 = OAuth1Session(
    Config.ETRADE_CONSUMER_KEY,
    client_secret=Config.ETRADE_CONSUMER_SECRET,
    resource_owner_key=oauth_token,
    resource_owner_secret=oauth_token_secret,
    signature_method='HMAC-SHA1'
)

# First call to accumulate cookies
_ = session3.get(f"{BASE_URL}/v1/accounts/list.json")
print(f"Session cookies after first call: {len(session3.cookies)} cookies")

# Clear cookies before preview
session3.cookies.clear()
print(f"Session cookies after clearing: {len(session3.cookies)} cookies")
print()

print("Making preview request AFTER clearing cookies...")
response3 = session3.post(url, headers=headers, data=xml_payload)

print(f"Status: {response3.status_code}")
print(f"Request headers: {dict(response3.request.headers)}")
print()

print("=" * 80)
print("SUMMARY")
print("=" * 80)
print(f"Method 1 (Fresh session):        {response1.status_code}")
print(f"Method 2 (Reused with cookies):  {response2.status_code}")
print(f"Method 3 (Reused, cleared):      {response3.status_code}")
print()

if response1.status_code == 200 and response2.status_code != 200:
    print("✓ CONFIRMED: Cookies are the problem!")
elif response3.status_code == 200:
    print("✓ CONFIRMED: Clearing cookies fixes it!")
else:
    print("? Unexpected results - need more investigation")

