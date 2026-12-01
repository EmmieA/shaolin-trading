# Order Grouping Metadata

## Overview

This document explains how orders are grouped to maintain the "allocation order" concept from ThinkOrSwim, even though Schwab's API treats each account's order as independent.

---

## 🎯 The Problem

When your husband submits orders from Excel for AAPL:
```
ORO:    50 shares
MAIN:   30 shares  
M_IRA:  20 shares
```

These are **conceptually one action** ("buy AAPL across all accounts"), but Schwab's API creates **three separate orders**. We need to remember they belong together so we can:
- Cancel all at once
- Replace all at once
- Show them as a group in the UI

---

## 📊 Current Implementation: Implicit Grouping

### **How It Works**
Orders are grouped **at display time** by matching:
- `symbol` (e.g., "AAPL")
- `action` (e.g., "BUY")

### **In the Database**
```python
# TrackedOrder model (models.py)
class TrackedOrder:
    id: int
    account: str        # "ORO", "MAIN", "M_IRA"
    symbol: str         # "AAPL"
    action: str         # "BUY"
    quantity: int       # 50, 30, 20
    # ... other fields
```

### **In the Active Orders Tab**
```python
# Active Orders Tab groups by (symbol, action)
self.order_groups = defaultdict(list)
for order in orders:
    key = (order.symbol, order.action)  # ("AAPL", "BUY")
    self.order_groups[key].append(order)
```

### **Advantages**
✅ Simple - no extra fields needed  
✅ Flexible - automatically groups orders by symbol+action  
✅ Works retroactively - groups existing orders  

### **Disadvantages**
❌ Can't distinguish between submissions  
❌ If you submit AAPL twice, both batches get grouped together  
❌ No way to know which orders were "originally together"  

### **Example Problem**
```
10:00 AM - Submit: AAPL BUY (ORO: 50, MAIN: 30, M_IRA: 20)
10:05 AM - Submit: AAPL BUY (ORO: 25, MAIN: 15, M_IRA: 10)

Active Orders tab shows:
┌─────────────────────────────────────────────┐
│ AAPL [BUY] - 6 orders (mixed from 2 batches)│
│ ├─ ORO:    50 shares                        │
│ ├─ MAIN:   30 shares                        │
│ ├─ M_IRA:  20 shares                        │
│ ├─ ORO:    25 shares                        │
│ ├─ MAIN:   15 shares                        │
│ └─ M_IRA:  10 shares                        │
└─────────────────────────────────────────────┘
```
**Problem**: Can't tell which 3 orders were submitted together!

---

## 🚀 Future Enhancement: Explicit Grouping

### **Add to TrackedOrder Model**
```python
class TrackedOrder:
    # ... existing fields ...
    allocation_group_id: Optional[str] = None  # NEW FIELD
```

### **When Submitting Orders**
```python
# In buy_tab.py and sell_tab.py, submit_orders method
import uuid

# Generate a unique ID for this submission batch
group_id = str(uuid.uuid4())  # e.g., "a3d5c7f9-1234-5678-abcd-ef1234567890"

for order in orders_to_submit:
    tracked_order = TrackedOrder(
        account=order.account,
        symbol=order.symbol,
        # ... other fields ...
        allocation_group_id=group_id  # All orders get same ID
    )
    self.db.add_order(tracked_order)
```

### **Updated Database Schema**
```sql
CREATE TABLE orders (
    -- ... existing columns ...
    allocation_group_id TEXT,  -- NEW COLUMN
    -- ... rest of columns ...
)
```

### **Querying Grouped Orders**
```python
# Option 1: Get all orders in a specific allocation group
orders = db.get_orders_by_allocation_group(group_id)

# Option 2: Get all allocation groups for a symbol+action
groups = db.get_allocation_groups(symbol="AAPL", action="BUY")
# Returns: {
#   "a3d5c7f9-...": [order1, order2, order3],  # 10:00 AM batch
#   "b8f2e1d4-...": [order4, order5, order6]   # 10:05 AM batch
# }
```

### **Updated Active Orders Display**
```
┌─────────────────────────────────────────────┐
│ AAPL [BUY] - Batch 1 (10:00:15 AM)         │
│ ├─ ORO:    50 shares                        │
│ ├─ MAIN:   30 shares                        │
│ └─ M_IRA:  20 shares                        │
│ [Cancel All] [Cancel & Replace]             │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│ AAPL [BUY] - Batch 2 (10:05:20 AM)         │
│ ├─ ORO:    25 shares                        │
│ ├─ MAIN:   15 shares                        │
│ └─ M_IRA:  10 shares                        │
│ [Cancel All] [Cancel & Replace]             │
└─────────────────────────────────────────────┘
```

### **Advantages**
✅ Clear tracking - know exactly which orders were submitted together  
✅ Separate batches - two AAPL submissions stay separate  
✅ Better Cancel & Replace - only affects the intended batch  
✅ Audit trail - can see submission history clearly  

### **Disadvantages**
❌ More complex - need to manage UUIDs  
❌ Not retroactive - old orders won't have group IDs  
❌ Slightly more storage  

---

## 🤔 Which Approach for Your Use Case?

### **Current Implicit Grouping Works Well If:**
- ✅ Your husband typically has only ONE active order per symbol at a time
- ✅ He submits AAPL, waits for it to fill, then might submit again later
- ✅ He doesn't need to distinguish between multiple active submissions

### **Explicit Grouping Needed If:**
- ✅ He might have MULTIPLE active submissions for the same symbol
- ✅ Example: AAPL BUY order at $150 limit, separate AAPL BUY at $148 limit
- ✅ He wants to cancel/replace only ONE of the batches

---

## 🔧 Implementation Options

### **Option A: Keep Current Implicit Grouping** (Simplest)
No changes needed. Works great for typical workflow.

### **Option B: Add Explicit Grouping** (More Robust)
1. Add `allocation_group_id` to `TrackedOrder` model
2. Add migration to update database schema
3. Generate UUID when submitting orders
4. Update Active Orders tab to group by `allocation_group_id` first, then by `(symbol, action)`

### **Option C: Hybrid Approach** (Best of Both)
1. Add `allocation_group_id` as optional field
2. If `allocation_group_id` exists → group by that
3. If `allocation_group_id` is NULL → fall back to grouping by `(symbol, action)`
4. Start adding `allocation_group_id` to new orders, old orders work fine with implicit grouping

---

## 📋 Recommendation

**Start with current implicit grouping** (no changes needed). 

**Add explicit grouping later** if your husband's workflow requires distinguishing between multiple active submissions of the same symbol.

For most trading workflows, having only one active order per symbol at a time is the norm, so implicit grouping is sufficient.

---

## 🔗 Related Concepts

### **Replacement Chains**
The `replaces` and `replaced_by` fields already track order history:
```
Order 101 (allocation_group_id: "abc123")
  ├─ ORO:    50 shares  [replaced_by: 105]
  ├─ MAIN:   30 shares  [replaced_by: 106]
  └─ M_IRA:  20 shares  [replaced_by: 107]

Order 105 (allocation_group_id: "def456")
  ├─ ORO:    75 shares  [replaces: 101]
  ├─ MAIN:   45 shares  [replaces: 102]
  └─ M_IRA:  30 shares  [replaces: 103]
```

Even with replacement, the `allocation_group_id` would change for each new batch, while `replaces` tracks the parent-child relationship.

---

**Last Updated**: November 16, 2025  
**Status**: Current implementation uses implicit grouping. Explicit grouping documented for future enhancement.

