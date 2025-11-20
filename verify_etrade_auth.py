"""
eTrade authentication setup and verification.
Run this script to authenticate with eTrade and generate API tokens.

This script uses OAuth 1.0a which is different from Schwab's OAuth 2.0.
"""
import os
import sys
from pathlib import Path
from loguru import logger

# Configure logger
logger.remove()
logger.add(sys.stderr, level="INFO")

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from config import Config
from src.etrade_client import ETradeClient


def main():
    """Main authentication flow."""
    print("=" * 60)
    print("eTrade Authentication Setup")
    print("=" * 60)
    print()
    
    # Check configuration
    if not Config.ETRADE_CONSUMER_KEY:
        print("❌ ERROR: ETRADE_CONSUMER_KEY not set in .env file")
        print()
        print("Please add the following to your .env file:")
        print("  ETRADE_CONSUMER_KEY=your_consumer_key")
        print("  ETRADE_CONSUMER_SECRET=your_consumer_secret")
        print("  ETRADE_SANDBOX=True  # Use sandbox for testing")
        return 1
    
    if not Config.ETRADE_CONSUMER_SECRET:
        print("❌ ERROR: ETRADE_CONSUMER_SECRET not set in .env file")
        return 1
    
    print(f"✓ Consumer Key: {Config.ETRADE_CONSUMER_KEY[:20]}...")
    print(f"✓ Sandbox Mode: {Config.ETRADE_SANDBOX}")
    print()
    
    # Initialize eTrade client
    print("Initializing eTrade client...")
    client = ETradeClient(paper_trading=False, sandbox=Config.ETRADE_SANDBOX)
    
    # Check if already authenticated
    token_path = Path("tokens") / "etrade_token.json"
    if token_path.exists():
        print()
        print("⚠️  Existing token file found!")
        response = input("Delete existing token and re-authenticate? (y/N): ")
        if response.lower() != 'y':
            print("Keeping existing token. Testing authentication...")
            if client.authenticate():
                print("✓ Existing token is valid!")
                
                # Test API call
                print()
                print("Testing API by listing accounts...")
                accounts = client.list_accounts()
                if accounts:
                    print(f"✓ Found {len(accounts)} account(s):")
                    for acc in accounts:
                        print(f"  - {acc.get('accountDesc', 'Unknown')}: {acc.get('accountId', 'N/A')}")
                else:
                    print("⚠️  No accounts found or API call failed")
                
                return 0
            else:
                print("❌ Existing token is invalid. Will re-authenticate...")
                token_path.unlink()
    
    print()
    print("=" * 60)
    print("STEP 1: Get Authorization URL")
    print("=" * 60)
    
    try:
        oauth_url, request_token, request_token_secret = client.get_oauth_url()
        print()
        print("✓ Authorization URL generated!")
        print()
        print("Please follow these steps:")
        print()
        print("1. Open this URL in your browser:")
        print()
        print(f"   {oauth_url}")
        print()
        print("2. Log into your eTrade account")
        print("3. Click 'Accept' to authorize the application")
        print("4. Copy the VERIFICATION CODE displayed on the page")
        print()
        
    except Exception as e:
        print(f"❌ Failed to get authorization URL: {e}")
        return 1
    
    print("=" * 60)
    print("STEP 2: Enter Verification Code")
    print("=" * 60)
    print()
    
    verification_code = input("Enter verification code: ").strip()
    
    if not verification_code:
        print("❌ No verification code provided")
        return 1
    
    print()
    print("Exchanging verification code for access token...")
    
    try:
        success = client.complete_oauth_flow(
            request_token,
            request_token_secret,
            verification_code
        )
        
        if success:
            print()
            print("=" * 60)
            print("✓ SUCCESS! eTrade authentication complete!")
            print("=" * 60)
            print()
            print(f"Token saved to: {token_path}")
            print()
            
            # Test API call
            print("Testing API by listing accounts...")
            accounts = client.list_accounts()
            if accounts:
                print(f"✓ Found {len(accounts)} account(s):")
                for acc in accounts:
                    print(f"  - {acc.get('accountDesc', 'Unknown')}: {acc.get('accountId', 'N/A')}")
            else:
                print("⚠️  No accounts found or API call failed")
            
            print()
            print("You can now use the eTrade client in the application!")
            print()
            print("Note: eTrade tokens expire at midnight Eastern Time.")
            print("      You'll need to re-authenticate daily.")
            return 0
        else:
            print("❌ Authentication failed")
            return 1
            
    except Exception as e:
        print(f"❌ Failed to complete authentication: {e}")
        logger.exception("Full error:")
        return 1


if __name__ == "__main__":
    sys.exit(main())

