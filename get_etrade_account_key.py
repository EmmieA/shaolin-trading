"""
Quick script to get your eTrade accountIdKey for .env configuration.

This will call the eTrade list_accounts API and show you the correct
accountIdKey to use in your ETRADE_ACCOUNT_HASH_ETRADE environment variable.
"""
from src.etrade_client import ETradeClient
from loguru import logger
import json

def get_account_keys():
    """Get eTrade account keys from API."""
    print("\n" + "="*60)
    print("eTrade Account Key Retriever")
    print("="*60)
    
    # Initialize eTrade client
    client = ETradeClient()
    
    # Check if authenticated
    print("\n1. Checking authentication...")
    if not client.authenticate():
        print("❌ Not authenticated!")
        print("\nPlease authenticate first:")
        print("  1. Run the app")
        print("  2. Go to Settings tab")
        print("  3. Click 'Authenticate with eTrade'")
        print("  4. Complete the OAuth flow")
        print("  5. Run this script again")
        return
    
    print("✓ Authenticated successfully!")
    
    # List accounts
    print("\n2. Fetching accounts from eTrade API...")
    try:
        accounts = client.list_accounts()
        
        if not accounts:
            print("❌ No accounts returned from eTrade")
            print("\nThis might mean:")
            print("  - Using wrong credentials (sandbox vs production)")
            print("  - Account not properly set up in eTrade")
            return
        
        print(f"✓ Found {len(accounts)} account(s)!\n")
        
        # Display accounts
        print("="*60)
        print("Your eTrade Accounts:")
        print("="*60)
        
        for idx, account in enumerate(accounts, 1):
            print(f"\n--- Account {idx} ---")
            
            # Pretty print the account data
            for key, value in account.items():
                print(f"  {key}: {value}")
            
            # Highlight the accountIdKey
            if 'accountIdKey' in account:
                account_id_key = account['accountIdKey']
                print(f"\n  ⭐ USE THIS IN .env:")
                print(f"     ETRADE_ACCOUNT_HASH_ETRADE={account_id_key}")
        
        print("\n" + "="*60)
        print("Configuration Instructions:")
        print("="*60)
        print("\n1. Copy the accountIdKey shown above")
        print("2. Open your .env file")
        print("3. Replace the current ETRADE_ACCOUNT_HASH_ETRADE value")
        print("4. Restart the app")
        print("\nNote: The accountIdKey is NOT your account number!")
        print("      It's a special encoded key from eTrade's API.")
        
    except Exception as e:
        print(f"❌ Error fetching accounts: {e}")
        logger.exception("Full error:")

if __name__ == "__main__":
    get_account_keys()

