# Architecture Overview

## System Architecture: Hybrid Database + API Model

This application uses a **hybrid architecture** combining a local SQLite database with live Schwab API calls. This document explains why this approach is used and how data flows through the system.

---

## 🏗️ Core Components

### 1. **Local SQLite Database** (`data/orders.db`)
**Purpose**: Application's memory and audit trail

**Stores**:
- All orders submitted through this application
- Replacement chains (order A → order B → order C)
- Historical records (even after orders are filled/cancelled)
- User's intended actions and quantities
- Order details used for implicit grouping by (symbol, action)

**Key Tables**:
- `orders` - Complete order history with status tracking

**Note**: Order grouping is currently done *implicitly* at display time by matching symbol+action. See [GROUPING_METADATA.md](docs/GROUPING_METADATA.md) for details and future enhancements.

### 2. **Schwab API** (via `schwab-py` library)
**Purpose**: Live source of truth for order execution

**Provides**:
- Order submission and cancellation
- Real-time order status (FILLED, CANCELLED, PARTIALLY_FILLED)
- Actual fill prices and timestamps
- Account-level order history
- Market data and quotes

---

## 🔄 Data Flow

### **Order Submission Flow**

```
┌─────────────┐
│ Excel Sheet │ (User's calculated quantities)
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│  Submit Orders  │
│      Tab        │
└──────┬──────────┘
       │ User clicks "Submit"
       ▼
┌─────────────────┐
│ Schwab API Call │ ──► POST /orders (for each account)
└──────┬──────────┘
       │ Returns: schwab_order_id
       ▼
┌─────────────────┐
│  Local Database │ ──► Save with status: SUBMITTED (or SIMULATED)
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│ Active Orders   │ ──► Display grouped by symbol + action
│      Tab        │
└─────────────────┘
```

### **Status Refresh Flow**

```
┌─────────────────┐
│ Active Orders   │
│      Tab        │
└──────┬──────────┘
       │ User clicks "Refresh Status" (Phase 2)
       ▼
┌─────────────────┐
│  Local Database │ ──► Load all active orders
└──────┬──────────┘
       │ For each order:
       ▼
┌─────────────────┐
│ Schwab API Call │ ──► GET /orders/{schwab_order_id}
└──────┬──────────┘
       │ Returns: current status, fill price, fill time
       ▼
┌─────────────────┐
│  Local Database │ ──► Update status, fill_price, filled_at
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│ Active Orders   │ ──► Re-display with updated info
│      Tab        │
└─────────────────┘
```

### **Cancel & Replace Flow**

```
┌─────────────────┐
│ Active Orders   │ ──► User selects: "AAPL BUY" group
│      Tab        │
└──────┬──────────┘
       │ User clicks "Cancel & Replace"
       ▼
┌─────────────────┐
│  Excel Sheet    │ ──► Read NEW quantities for AAPL
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│ Confirmation    │ ──► Show: Old (50,30,20) → New (75,45,30)
│     Dialog      │
└──────┬──────────┘
       │ User confirms
       ▼
┌─────────────────┐
│ Schwab API Call │ ──► DELETE /orders/{old_order_id} (3 calls)
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  Local Database │ ──► Mark old orders: status=CANCELLED, replaced_by=new_id
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│ Schwab API Call │ ──► POST /orders (3 new orders)
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  Local Database │ ──► Save new orders: status=SUBMITTED, replaces=old_id
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│ Active Orders   │ ──► Refresh display (old group gone, new group appears)
│      Tab        │
└─────────────────┘
```

---

## 🎯 Why This Hybrid Approach?

### **Why Not API-Only?**
❌ **No grouping concept** - Schwab doesn't know about "allocation orders"  
❌ **Limited history** - Filled orders disappear from active lists  
❌ **No replacement tracking** - Can't see order A was replaced 5 times  
❌ **Slower** - Must wait for API on every page load  
❌ **No audit trail** - Can't prove what you submitted vs. what executed  

### **Why Not Database-Only?**
❌ **Stale data** - Status might be wrong (order filled but DB says active)  
❌ **No real execution** - Can't actually place orders!  
❌ **Missing external orders** - Husband places order in ThinkOrSwim, app doesn't know  
❌ **No fill prices** - Don't know actual execution price  

### **Why Hybrid? ✅**
✅ **Fast initial display** - Load from DB instantly  
✅ **Accurate status** - Sync with Schwab API on demand  
✅ **Grouping preserved** - Maintain allocation order concept  
✅ **Complete history** - Track entire lifecycle and replacements  
✅ **Audit trail** - Know exactly what you submitted and when  
✅ **Offline capability** - Can view history without API access  

---

## 📊 Database Schema

### **orders** Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER PRIMARY KEY | Internal order ID (auto-increment) |
| `schwab_order_id` | TEXT | Schwab's order ID (from API response) |
| `account` | TEXT | Account name (ORO, MAIN, M_IRA) |
| `symbol` | TEXT | Stock symbol (AAPL, TSLA, etc.) |
| `quantity` | INTEGER | Number of shares |
| `action` | TEXT | BUY or SELL |
| `order_type` | TEXT | MARKET, LIMIT, STOP, STOP_LIMIT |
| `limit_price` | REAL | Limit price (if applicable) |
| `stop_price` | REAL | Stop price (if applicable) |
| `status` | TEXT | PENDING, SUBMITTED, FILLED, CANCELLED, etc. |
| `submitted_at` | TIMESTAMP | When order was submitted |
| `filled_at` | TIMESTAMP | When order was filled (NULL if not filled) |
| `filled_quantity` | INTEGER | How many shares actually filled |
| `filled_price` | REAL | Actual execution price |
| `notes` | TEXT | User notes or error messages |
| `replaced_by` | INTEGER | ID of order that replaced this one (NULL if not replaced) |
| `replaces` | INTEGER | ID of order this one replaced (NULL if new order) |

### **Replacement Chain Example**

```
Order 101: AAPL BUY 50 @ MARKET
    └─ replaced_by: 105
    
Order 105: AAPL BUY 75 @ MARKET
    ├─ replaces: 101
    └─ replaced_by: 109
    
Order 109: AAPL BUY 60 @ MARKET
    ├─ replaces: 105
    └─ replaced_by: NULL (current active order)
```

---

## 🚀 Implementation Phases

### **Phase 1: Order Submission & Display** ✅ (Current)
- [x] Submit orders to database (SIMULATED status for paper trading)
- [x] Display in Active Orders tab grouped by (symbol, action)
- [x] Cancel & Replace with Excel refresh
- [ ] **Next**: Integrate real Schwab API submission

### **Phase 2: API Integration** 🔄 (In Progress)
- [ ] Authenticate with Schwab API
- [ ] Submit orders via API → get `schwab_order_id`
- [ ] Save `schwab_order_id` in database
- [ ] Cancel orders via API
- [ ] Handle API errors gracefully

### **Phase 3: Status Synchronization** 📅 (Planned)
- [ ] Add "Refresh Status" button in Active Orders tab
- [ ] Query Schwab API for current status
- [ ] Update local database with latest info
- [ ] Show real fill prices and times
- [ ] Handle partially filled orders

### **Phase 4: Advanced Features** 🔮 (Future)
- [ ] Auto-refresh status every 30 seconds
- [ ] Desktop notifications on order fills
- [ ] Import orders placed in ThinkOrSwim
- [ ] Advanced analytics and reporting
- [ ] Export order history to Excel

---

## 🔐 Data Privacy & Security

### **What's Stored Locally**
- Order details (symbols, quantities, prices)
- Account names (NOT account numbers)
- Timestamps and status
- **NOT stored**: Credentials, API keys, access tokens

### **What's in `.gitignore`**
```
.env                    # API keys and secrets
token.json              # Schwab access token
data/                   # Entire database directory
*.db, *.sqlite          # Any database files
```

### **What's Committed to Git**
✅ Source code  
✅ Configuration templates (`.env.template`)  
✅ Documentation  
❌ NO credentials  
❌ NO personal data  
❌ NO database files  

---

## 🤔 Common Questions

### **Q: What if I place an order in ThinkOrSwim?**
**A**: Phase 3 will add the ability to import/sync orders from Schwab that weren't placed through this app. For now, the app only tracks orders it submitted.

### **Q: What if my database gets out of sync with Schwab?**
**A**: The "Refresh Status" button (Phase 3) will query Schwab and update the database. Schwab is always the source of truth for status.

### **Q: Can I delete the database and start fresh?**
**A**: Yes! Delete `data/orders.db` anytime. A new one will be created automatically. This is safe because Schwab's servers have the real orders.

### **Q: What happens if I lose the database file?**
**A**: You'll lose your grouping metadata and historical records, but actual orders are safe on Schwab's servers. You can query Schwab API to rebuild the active orders.

### **Q: Why SQLite instead of a server database?**
**A**: This is a single-user desktop app. SQLite is perfect for this use case - simple, fast, no server needed, and the entire database is a single file.

### **Q: What if multiple computers run this app?**
**A**: Each computer will have its own database. If you need to sync between computers, you'll need to manually copy the `data/orders.db` file or use a shared folder (Dropbox, OneDrive, etc.). For multi-computer setups, Phase 4 could add cloud sync.

---

## 📚 Related Documentation

- **[START_HERE.md](START_HERE.md)** - First-time setup guide
- **[FIRST_RUN.md](FIRST_RUN.md)** - Initial configuration steps
- **[README.md](README.md)** - Project overview and features
- **[GROUPING_METADATA.md](docs/GROUPING_METADATA.md)** - How order grouping works
- **[SCHWAB_API.md](SCHWAB_API.md)** - API integration details (coming soon)

---

## 🛠️ Technical Details

### **Database Connection Management**
```python
# Singleton pattern - one connection per app instance
class OrderDatabase:
    def __init__(self, db_path: str = "data/orders.db"):
        self.conn = sqlite3.connect(db_path)
        self.create_tables()
```

### **Order Status Lifecycle**
```
PENDING ────► SUBMITTED ────► FILLED
                │
                ├────────────► PARTIALLY_FILLED ────► FILLED
                │
                └────────────► CANCELLED
                               REJECTED
                               
SIMULATED (paper trading only - bypasses API)
```

### **API Error Handling**
```python
try:
    result = schwab_api.place_order(...)
    db.add_order(TrackedOrder(..., schwab_order_id=result.order_id))
except APIException as e:
    db.add_order(TrackedOrder(..., status=REJECTED, notes=str(e)))
    logger.error(f"Order rejected: {e}")
```

---

**Last Updated**: November 16, 2025  
**Version**: 1.0  
**Status**: Living document - updated as features are implemented

