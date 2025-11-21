"""
Verify eTrade account hash by listing accounts and comparing with env var.
"""
import os
from src.etrade_client import ETradeClient
from config import Config

def verify_account_hash():
    print("=" * 80)
    print("eTrade Account Hash Verification")
    print("=" * 80)
    
    # Check environment variables
    etrade_account_hash = os.getenv("ETRADE_ACCOUNT_HASH_ETRADE")
    print(f"\n1. Environment Variable Check:")
    print(f"   ETRADE_ACCOUNT_HASH_ETRADE = {etrade_account_hash[:20] if etrade_account_hash else 'NOT SET'}...")
    
    if not etrade_account_hash:
        print("\n   ❌ ERROR: ETRADE_ACCOUNT_HASH_ETRADE is not set!")
        print("   Please set this in your .env file")
        return
    
    # Check sandbox vs production mode
    print(f"\n2. Mode Check:")
    print(f"   ETRADE_SANDBOX = {Config.ETRADE_SANDBOX}")
    print(f"   Mode: {'SANDBOX' if Config.ETRADE_SANDBOX else 'PRODUCTION'}")
    
    # Initialize client
    print(f"\n3. Initializing eTrade client...")
    client = ETradeClient(paper_trading=False, sandbox=Config.ETRADE_SANDBOX)
    
    # Authenticate
    print(f"4. Authenticating...")
    if not client.authenticate():
        print("   ❌ Authentication failed!")
        print("   Please authenticate in the Settings tab first")
        return
    
    print("   ✓ Authenticated successfully")
    
    # List accounts
    print(f"\n5. Fetching account list from eTrade...")
    accounts = client.list_accounts()
    
    if not accounts:
        print("   ❌ No accounts returned!")
        return
    
    print(f"   ✓ Found {len(accounts)} account(s):")
    print()
    
    found_match = False
    for i, account in enumerate(accounts, 1):
        account_id = account.get('accountId', 'N/A')
        account_id_key = account.get('accountIdKey', 'N/A')
        account_name = account.get('accountName', 'N/A')
        account_type = account.get('accountType', 'N/A')
        
        print(f"   Account {i}:")
        print(f"      Account ID: {account_id}")
        print(f"      Account ID Key (hash): {account_id_key}")
        print(f"      Account Name: {account_name}")
        print(f"      Account Type: {account_type}")
        
        # Check if this matches the env var
        if account_id_key == etrade_account_hash:
            print(f"      ✓✓✓ MATCHES ETRADE_ACCOUNT_HASH_ETRADE ✓✓✓")
            found_match = True
        else:
            print(f"      ⚠ Does NOT match ETRADE_ACCOUNT_HASH_ETRADE")
        
        print()
    
    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY:")
    print("=" * 80)
    
    if found_match:
        print("✅ Your ETRADE_ACCOUNT_HASH_ETRADE is CORRECT!")
        print("   The account hash matches one of your eTrade accounts.")
        print()
        print("   This means the '500 service not available' error is NOT due to")
        print("   an incorrect account hash. The issue is something else.")
    else:
        print("❌ Your ETRADE_ACCOUNT_HASH_ETRADE is INCORRECT!")
        print()
        print("   Your environment variable does not match any of the accounts")
        print(f"   returned by eTrade in {'SANDBOX' if Config.ETRADE_SANDBOX else 'PRODUCTION'} mode.")
        print()
        print("   ACTION REQUIRED:")
        print("   1. Check if you're using the correct mode (ETRADE_SANDBOX=True/False)")
        print("   2. Update your .env file with the correct 'Account ID Key' from above")
        print("   3. The format should be:")
        print("      ETRADE_ACCOUNT_HASH_ETRADE=<Account ID Key from above>")
    
    print("=" * 80)

if __name__ == "__main__":
    try:
        verify_account_hash()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

