"""
Helper script to get Schwab account hashes.
Run this ONCE after your first authentication to get your account hashes.
"""
from src.schwab_client import SchwabClient
from config import Config
from loguru import logger

def main():
    print("=" * 60)
    print("Schwab Account Hash Retriever")
    print("=" * 60)
    print()
    
    # Check if we're in paper trading mode
    if Config.PAPER_TRADING:
        print("⚠️  WARNING: PAPER_TRADING is set to True in .env")
        print("Set PAPER_TRADING=False to get real account hashes")
        print()
        response = input("Continue anyway? (y/n): ")
        if response.lower() != 'y':
            print("Exiting...")
            return
    
    try:
        print("Authenticating with Schwab...")
        print("(A browser window may open for first-time authentication)")
        print()
        
        client = SchwabClient(paper_trading=False)
        client.authenticate()
        
        print("✅ Authentication successful!")
        print()
        print("Fetching accounts...")
        print()
        
        # Get all accounts
        response = client.client.get_accounts()
        
        if response.status_code == 200:
            accounts = response.json()
            
            if not accounts:
                print("No accounts found!")
                return
            
            print(f"Found {len(accounts)} account(s):")
            print()
            print("=" * 60)
            
            for idx, account_data in enumerate(accounts, 1):
                account = account_data.get('securitiesAccount', {})
                account_number = account.get('accountNumber', 'Unknown')
                account_hash = account.get('hashValue', 'Unknown')
                account_type = account.get('type', 'Unknown')
                
                print(f"\nAccount {idx}:")
                print(f"  Type: {account_type}")
                print(f"  Number: {account_number}")
                print(f"  Hash: {account_hash}")
                print()
                print(f"  Add to .env:")
                print(f"  ACCOUNT_HASH_{account_number.upper().replace(' ', '_')}={account_hash}")
                print("-" * 60)
            
            print()
            print("✅ Copy the ACCOUNT_HASH_* lines above to your .env file")
            print()
            print("⚠️  Important:")
            print("   - Match the account names to what's in your Excel file")
            print("   - Keep these hashes secret (they're like passwords)")
            print("   - The app will use these to place orders in the correct accounts")
            
        else:
            print(f"❌ Failed to fetch accounts: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        logger.exception("Error fetching account hashes")
        print()
        print(f"❌ Error: {e}")
        print()
        print("Troubleshooting:")
        print("  1. Check that SCHWAB_API_KEY and SCHWAB_API_SECRET are correct in .env")
        print("  2. Make sure you completed the OAuth flow (browser authentication)")
        print("  3. Check the logs folder for more details")
        print("  4. Verify your app is registered at https://developer.schwab.com/")


if __name__ == "__main__":
    main()

