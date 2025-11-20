# Account Mapping Guide

## How Account Mapping Works

The Shaolin Trading system uses a **suffix-matching pattern** to map Excel account names to broker account hashes.

## The Pattern

```
ACCOUNT_HASH_[ExcelColumnName]=broker_hash
ETRADE_ACCOUNT_HASH_[ExcelColumnName]=broker_account_id
```

**The suffix after the underscore MUST match the Excel column header name exactly** (case-insensitive).

## Visual Example

### Your Excel Spreadsheet

```
         A      B       C         D        E
    ┌─────────┬───────┬─────────┬────────┬────────┐
  1 │         │ MIRA  │  JOINT  │  IRA   │  ROTH  │  ← Account names in row 1
    ├─────────┼───────┼─────────┼────────┼────────┤
  2 │  AAPL   │  10   │   15    │   20   │   5    │
  3 │  MSFT   │  8    │   12    │   10   │   3    │
  4 │  TSLA   │  5    │   8     │   15   │   2    │
    └─────────┴───────┴─────────┴────────┴────────┘
```

### Your .env File

```env
# Schwab Accounts
# Format: ACCOUNT_HASH_[ExcelName]=hash
ACCOUNT_HASH_MIRA=abc123xyz456def789
ACCOUNT_HASH_JOINT=ghi789jkl012mno345
ACCOUNT_HASH_IRA=pqr456stu789vwx012

# eTrade Accounts  
# Format: ETRADE_ACCOUNT_HASH_[ExcelName]=account_id
ETRADE_ACCOUNT_HASH_ROTH=87654321
```

### What Happens

1. **Excel Reader** reads row 1 and finds: `["MIRA", "JOINT", "IRA", "ROTH"]`

2. **Order Builder** creates orders like:
   - Account: "MIRA", Symbol: "AAPL", Quantity: 10
   - Account: "JOINT", Symbol: "AAPL", Quantity: 15
   - etc.

3. **Broker Router** looks up the account hash:
   - For "MIRA" → Looks for `ACCOUNT_HASH_MIRA` or `ETRADE_ACCOUNT_HASH_MIRA`
   - Finds `ACCOUNT_HASH_MIRA=abc123xyz456def789` → Routes to **Schwab**
   - For "ROTH" → Looks for `ACCOUNT_HASH_ROTH` or `ETRADE_ACCOUNT_HASH_ROTH`
   - Finds `ETRADE_ACCOUNT_HASH_ROTH=87654321` → Routes to **eTrade**

4. **Order Submission** sends orders to the correct broker

## Common Mistakes

### ❌ Wrong: Suffix doesn't match Excel

**Excel has:** `MIRA`  
**`.env` has:** `ACCOUNT_HASH_IRA=...`  
**Result:** ❌ No hash found for "MIRA"

### ❌ Wrong: Using generic names

**Excel has:** `MIRA`  
**`.env` has:** `ACCOUNT_HASH_ACCOUNT1=...`  
**Result:** ❌ No hash found for "MIRA"

### ✅ Correct: Suffix matches Excel exactly

**Excel has:** `MIRA`  
**`.env` has:** `ACCOUNT_HASH_MIRA=...`  
**Result:** ✅ Hash found, order routed correctly

## Case Sensitivity

The matching is **case-insensitive**, so these all work:

```env
# All of these work for Excel column "MIRA"
ACCOUNT_HASH_MIRA=...
ACCOUNT_HASH_mira=...
ACCOUNT_HASH_MiRa=...
```

**Recommendation:** Use uppercase for consistency and readability.

## Multi-Broker Accounts

You can have the **same account name** on different brokers:

```env
# Same account name "IRA" on both brokers
ACCOUNT_HASH_IRA=abc123xyz        # Schwab IRA
ETRADE_ACCOUNT_HASH_IRA=87654321  # eTrade IRA
```

**How it works:**
- If Excel has "IRA" in column D
- System checks for `ACCOUNT_HASH_IRA` first → Found → Routes to Schwab
- If you want eTrade instead, remove `ACCOUNT_HASH_IRA` and only keep `ETRADE_ACCOUNT_HASH_IRA`

**Important:** An account name should only have ONE hash (either Schwab OR eTrade, not both). The system will use whichever it finds first.

## Broker Selection Logic

For each order, the system:

1. Gets account name from Excel (e.g., "MIRA")
2. Looks for `ACCOUNT_HASH_MIRA` → If found, route to **Schwab**
3. If not found, looks for `ETRADE_ACCOUNT_HASH_MIRA` → If found, route to **eTrade**
4. If neither found → **Error**: No account hash configured

## Finding Your Account Hashes

### Schwab

Run the account hash retrieval script:
```bash
python get_account_hashes.py
```

This will display your Schwab account hashes.

### eTrade

Run the eTrade authentication script:
```bash
python verify_etrade_auth.py
```

After authentication, it will list your eTrade accounts with their IDs.

## Testing Your Mappings

1. Open the application
2. Go to **Settings** tab
3. Click **"Test Account Mappings"**
4. Verify all your accounts are listed correctly

## Example: Complete Setup

### Excel Spreadsheet
```
Row 1: | M IRA | ORO | JOINT |
```

### .env Configuration
```env
# Schwab accounts
ACCOUNT_HASH_M IRA=abc123xyz      # Note: Spaces are OK!
ACCOUNT_HASH_ORO=def456uvw

# eTrade accounts
ETRADE_ACCOUNT_HASH_JOINT=12345678
```

### Result
- "M IRA" orders → Schwab (using hash abc123xyz)
- "ORO" orders → Schwab (using hash def456uvw)
- "JOINT" orders → eTrade (using account ID 12345678)

## Special Characters and Spaces

Account names with spaces or special characters work fine:

```env
# Excel has "M IRA" (with space)
ACCOUNT_HASH_M IRA=abc123xyz

# Excel has "401(k)" (with parentheses)
ACCOUNT_HASH_401(k)=def456uvw
```

The system handles these correctly with case-insensitive, trimmed matching.

## Troubleshooting

### Error: "No account hash found for account: XYZ"

**Cause:** The suffix in `.env` doesn't match the Excel column name.

**Solution:**
1. Check your Excel file - what is the EXACT name in row 1?
2. Update `.env` to use that exact name after `ACCOUNT_HASH_` or `ETRADE_ACCOUNT_HASH_`
3. Restart the application

### Error: "No Schwab client available" or "No eTrade client available"

**Cause:** You haven't authenticated with that broker yet.

**Solution:**
1. Go to **Settings** tab
2. Click **"Authenticate with Schwab"** or **"Authenticate with eTrade"**
3. Complete the OAuth flow

## Summary

✅ **DO:**
- Match the suffix exactly to your Excel column header
- Use uppercase for consistency
- Test your mappings before submitting orders

❌ **DON'T:**
- Use generic names like "ACCOUNT1", "ACCOUNT2"
- Guess at the suffix - check your Excel file!
- Have the same account name mapped to both brokers (pick one)

The key is simple: **Excel column name = Environment variable suffix**

