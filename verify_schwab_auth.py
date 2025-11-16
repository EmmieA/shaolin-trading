"""
Schwab authentication setup - optimized for short code expiration.
Run this script to authenticate with Schwab and generate API tokens.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
import webbrowser
from urllib.parse import urlencode, urlparse, parse_qs, unquote
import requests
from base64 import b64encode
import json
import time

load_dotenv()

API_KEY = os.getenv('SCHWAB_API_KEY')
API_SECRET = os.getenv('SCHWAB_API_SECRET')
CALLBACK_URL = os.getenv('SCHWAB_CALLBACK_URL', 'https://127.0.0.1:8182')
TOKEN_PATH = Path('tokens/schwab_token.json')

print("=" * 80)
print("FAST Schwab Authentication")
print("=" * 80)
print()
print("⚠️  IMPORTANT: You have ~2-3 minutes TOTAL from when browser opens!")
print()
print("Go as FAST as possible through:")
print("  1. Login")
print("  2. Select accounts (should be pre-checked)")
print("  3. Click Continue")
print("  4. Accept terms")
print("  5. IMMEDIATELY copy URL when redirect fails")
print()
print("Ready? Let's go!")
print()
input("Press ENTER to start the timer...")
print()

# Build and open auth URL
auth_url_base = "https://api.schwabapi.com/v1/oauth/authorize"
params = {
    'client_id': API_KEY,
    'redirect_uri': CALLBACK_URL,
    'response_type': 'code'
}
auth_url = f"{auth_url_base}?{urlencode(params)}"

print("Opening browser NOW...")
webbrowser.open(auth_url)
print()
print("⏱️  TIMER STARTED - Work fast!")
print()

# Get URL immediately - no extra prompts
redirect_url = input("Paste redirect URL: ").strip()

# Extract and exchange code IMMEDIATELY
try:
    parsed = urlparse(redirect_url)
    params = parse_qs(parsed.query)
    auth_code = unquote(params['code'][0])
    
    print()
    print("Exchanging code NOW...")
    
    # Token exchange
    token_url = "https://api.schwabapi.com/v1/oauth/token"
    credentials = f"{API_KEY}:{API_SECRET}"
    encoded_credentials = b64encode(credentials.encode()).decode()
    
    headers = {
        'Authorization': f'Basic {encoded_credentials}',
        'Content-Type': 'application/x-www-form-urlencoded'
    }
    
    data = {
        'grant_type': 'authorization_code',
        'code': auth_code,
        'redirect_uri': CALLBACK_URL
    }
    
    response = requests.post(token_url, headers=headers, data=data)
    
    if response.status_code == 200:
        token_data = response.json()
        
        # Save token
        TOKEN_PATH.parent.mkdir(exist_ok=True)
        token_with_metadata = {
            'token': token_data,
            'creation_timestamp': time.time()
        }
        
        with open(TOKEN_PATH, 'w') as f:
            json.dump(token_with_metadata, f, indent=2)
        
        print("✓ SUCCESS!")
        print()
        
        # Get accounts
        access_token = token_data.get('access_token')
        api_url = "https://api.schwabapi.com/trader/v1/accounts/accountNumbers"
        headers = {'Authorization': f'Bearer {access_token}'}
        response = requests.get(api_url, headers=headers)
        
        if response.status_code == 200:
            accounts = response.json()
            print(f"✓ Found {len(accounts)} account(s):")
            print()
            
            for idx, account in enumerate(accounts, 1):
                print(f"  {idx}. {account.get('accountNumber', 'N/A')}")
                print(f"     Hash: {account.get('hashValue', 'N/A')}")
            
            print()
            print("=" * 80)
            print("Add these to .env:")
            print("=" * 80)
            for idx, account in enumerate(accounts, 1):
                acct_name = f"Account{idx}"  # Change to IRA, Joint, etc.
                print(f"ACCOUNT_HASH_{acct_name}={account.get('hashValue', 'N/A')}")
            print()
            print("✓ Authentication complete!")
        else:
            print(f"⚠ Could not get accounts: {response.status_code}")
            print("But token was saved successfully!")
    else:
        print(f"❌ Failed: {response.status_code}")
        print(f"Response: {response.json()}")
        print()
        error_data = response.json()
        if 'expired' in str(error_data).lower():
            print("Code expired. You took too long through the Schwab screens.")
            print("Try again and go MUCH faster!")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

