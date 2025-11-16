"""
Verification script to check account hash mappings are configured correctly.
"""
import os
from dotenv import load_dotenv

load_dotenv()

print("=" * 80)
print("Account Hash Mapping Test")
print("=" * 80)
print()

# Find all ACCOUNT_HASH_* environment variables
account_mappings = {}
prefix = "ACCOUNT_HASH_"

for key, value in os.environ.items():
    if key.startswith(prefix):
        account_name = key[len(prefix):]
        account_mappings[account_name] = value

if not account_mappings:
    print("❌ No account mappings found in .env")
    print()
    print("You need to add lines like:")
    print("  ACCOUNT_HASH_IRA=abc123...")
    print("  ACCOUNT_HASH_Joint=def456...")
    print()
    print("Run: python verify_schwab_auth.py")
    print("Then copy the ACCOUNT_HASH lines to your .env file")
    exit(1)

print(f"✓ Found {len(account_mappings)} account mapping(s):")
print()

for account_name, hash_value in account_mappings.items():
    print(f"  {account_name}")
    print(f"    Hash: {hash_value[:20]}...")
    print()

print("-" * 80)
print("Case-Insensitive Matching Test")
print("-" * 80)
print()

# Test case-insensitive matching
from src.schwab_client import get_account_hash

test_names = []
for name in account_mappings.keys():
    test_names.append(name)  # Original
    test_names.append(name.lower())  # Lowercase
    test_names.append(name.upper())  # Uppercase
    test_names.append(name.title())  # Title Case

print("Testing various case combinations:")
print()

for test_name in test_names:
    hash_result = get_account_hash(test_name)
    if hash_result:
        print(f"✓ '{test_name}' → {hash_result[:20]}...")
    else:
        print(f"❌ '{test_name}' → NOT FOUND")

print()
print("=" * 80)
print("Tips for Excel:")
print("=" * 80)
print()
print("In your Excel file, you can use any of these case styles:")
print()
for name in account_mappings.keys():
    print(f"  - {name}")
    print(f"  - {name.lower()}")
    print(f"  - {name.upper()}")
    print(f"  - {name.title()}")
    print()

print("All will match correctly!")

