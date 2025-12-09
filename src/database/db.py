"""
SQLite database operations for order tracking.
"""
import sqlite3
from pathlib import Path
from typing import List, Optional
from datetime import datetime
from loguru import logger

from src.database.models import TrackedOrder, OrderStatus


class OrderDatabase:
    """Manages order persistence in SQLite."""
    
    def __init__(self, db_path: str = "data/orders.db"):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self.conn = None
        self._initialize_db()
    
    def _initialize_db(self):
        """Create tables if they don't exist."""
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                schwab_order_id TEXT,
                account TEXT NOT NULL,
                symbol TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                action TEXT NOT NULL,
                order_type TEXT NOT NULL,
                limit_price REAL,
                stop_price REAL,
                duration TEXT DEFAULT 'DAY',
                status TEXT NOT NULL,
                submitted_at TEXT NOT NULL,
                filled_at TEXT,
                filled_quantity INTEGER DEFAULT 0,
                filled_price REAL,
                notes TEXT,
                replaced_by INTEGER,
                replaces INTEGER,
                batch_id TEXT,
                FOREIGN KEY (replaced_by) REFERENCES orders(id),
                FOREIGN KEY (replaces) REFERENCES orders(id)
            )
        ''')
        
        # Index for faster queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_status ON orders(status)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_symbol ON orders(symbol)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_submitted ON orders(submitted_at)
        ''')
        
        # Migration: Add batch_id column if it doesn't exist (for existing databases)
        # Must run BEFORE creating the batch_id index
        self._migrate_add_batch_id(cursor)
        
        # Now safe to create batch_id index (column exists)
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_batch_id ON orders(batch_id)
        ''')
        
        self.conn.commit()
        logger.info(f"Database initialized: {self.db_path}")
    
    def _migrate_add_batch_id(self, cursor):
        """Add batch_id column to existing databases if not present, and assign batch_ids to existing orders."""
        import uuid
        
        # Check if batch_id column exists
        cursor.execute("PRAGMA table_info(orders)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if 'batch_id' not in columns:
            logger.info("Migrating database: adding batch_id column...")
            cursor.execute('ALTER TABLE orders ADD COLUMN batch_id TEXT')
            logger.info("Migration complete: batch_id column added")
        
        # Always check if there are orders without batch_ids and assign them
        # This handles both fresh migrations and existing databases
        self._assign_batch_ids_to_existing_orders(cursor)
    
    def _assign_batch_ids_to_existing_orders(self, cursor):
        """
        Assign batch_ids to existing orders that don't have one.
        
        Groups orders by (symbol, action, order_type, submitted_at minute) and assigns
        the same batch_id to orders that were likely submitted together.
        """
        import uuid
        
        logger.info("Assigning batch_ids to existing orders...")
        
        # Get all orders without batch_id
        cursor.execute('''
            SELECT id, symbol, action, order_type, submitted_at 
            FROM orders 
            WHERE batch_id IS NULL
            ORDER BY submitted_at
        ''')
        orders = cursor.fetchall()
        
        if not orders:
            logger.info("No orders need batch_id assignment")
            return
        
        # Group orders by (symbol, action, order_type, submitted_at minute)
        # This groups orders that were submitted together
        groups = {}
        for order_id, symbol, action, order_type, submitted_at in orders:
            # Round submitted_at to the minute for grouping
            # Format: "2025-12-08T20:34:07" -> "2025-12-08T20:34"
            time_key = submitted_at[:16] if submitted_at else "unknown"
            group_key = (symbol, action, order_type, time_key)
            
            if group_key not in groups:
                groups[group_key] = {
                    'batch_id': str(uuid.uuid4()),
                    'order_ids': []
                }
            groups[group_key]['order_ids'].append(order_id)
        
        # Update orders with their batch_ids
        updated_count = 0
        for group_key, group_data in groups.items():
            batch_id = group_data['batch_id']
            order_ids = group_data['order_ids']
            
            # Update all orders in this group
            placeholders = ','.join('?' * len(order_ids))
            cursor.execute(f'''
                UPDATE orders 
                SET batch_id = ? 
                WHERE id IN ({placeholders})
            ''', [batch_id] + order_ids)
            
            updated_count += len(order_ids)
            symbol, action, order_type, time_key = group_key
            logger.info(f"Assigned batch {batch_id[-8:]} to {len(order_ids)} orders: {symbol} {action} {order_type} @ {time_key}")
        
        logger.info(f"Migration complete: assigned batch_ids to {updated_count} orders in {len(groups)} groups")
    
    def add_order(self, order: TrackedOrder) -> int:
        """
        Add a new order to the database.
        
        Args:
            order: TrackedOrder object
        
        Returns:
            ID of inserted order
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO orders (
                schwab_order_id, account, symbol, quantity, action, order_type,
                limit_price, stop_price, duration, status, submitted_at, filled_at,
                filled_quantity, filled_price, notes, replaced_by, replaces, batch_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            order.schwab_order_id,
            order.account,
            order.symbol,
            order.quantity,
            order.action,
            order.order_type,
            order.limit_price,
            order.stop_price,
            order.duration,
            order.status.value if isinstance(order.status, OrderStatus) else order.status,
            order.submitted_at.isoformat() if order.submitted_at else datetime.now().isoformat(),
            order.filled_at.isoformat() if order.filled_at else None,
            order.filled_quantity,
            order.filled_price,
            order.notes,
            order.replaced_by,
            order.replaces,
            order.batch_id
        ))
        
        self.conn.commit()
        order_id = cursor.lastrowid
        logger.info(f"Order added to database: ID={order_id}, {order.action} {order.quantity} {order.symbol}, batch={order.batch_id}")
        return order_id
    
    def get_order(self, order_id: int) -> Optional[TrackedOrder]:
        """
        Get order by ID.
        
        Args:
            order_id: Order ID
        
        Returns:
            TrackedOrder or None
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM orders WHERE id = ?', (order_id,))
        row = cursor.fetchone()
        
        if row:
            return self._row_to_order(row)
        return None
    
    def get_active_orders(self) -> List[TrackedOrder]:
        """
        Get all active orders (anything NOT closed/completed).
        
        Closed statuses: FILLED, CANCELED, CANCELLED, REJECTED, EXPIRED, REPLACED
        Active statuses: Everything else (PENDING, SUBMITTED, PENDING_ACTIVATION, WORKING, etc.)
        
        Returns:
            List of TrackedOrder objects
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM orders 
            WHERE status NOT IN ('FILLED', 'CANCELED', 'CANCELLED', 'REJECTED', 'EXPIRED', 'REPLACED')
            ORDER BY submitted_at DESC
        ''')
        
        return [self._row_to_order(row) for row in cursor.fetchall()]
    
    def get_all_orders(self, limit: int = None) -> List[TrackedOrder]:
        """
        Get all orders, most recent first.
        
        Args:
            limit: Maximum number of orders to return (None for all)
        
        Returns:
            List of TrackedOrder objects
        """
        cursor = self.conn.cursor()
        if limit is None:
            cursor.execute('''
                SELECT * FROM orders 
                ORDER BY submitted_at DESC
            ''')
        else:
            cursor.execute('''
                SELECT * FROM orders 
                ORDER BY submitted_at DESC
                LIMIT ?
            ''', (limit,))
        
        return [self._row_to_order(row) for row in cursor.fetchall()]
    
    def update_order_status(self, order_id: int, status, 
                           filled_quantity: Optional[int] = None,
                           filled_price: Optional[float] = None):
        """
        Update order status and fill information.
        
        Args:
            order_id: Order ID
            status: New status (OrderStatus enum or string)
            filled_quantity: Filled quantity (optional)
            filled_price: Fill price (optional)
        """
        cursor = self.conn.cursor()
        
        # Handle both OrderStatus enum and string values
        status_value = status.value if isinstance(status, OrderStatus) else str(status)
        
        if filled_quantity is not None:
            filled_at = datetime.now().isoformat()
            cursor.execute('''
                UPDATE orders 
                SET status = ?, filled_quantity = ?, filled_price = ?, filled_at = ?
                WHERE id = ?
            ''', (status_value, filled_quantity, filled_price, filled_at, order_id))
        else:
            cursor.execute('''
                UPDATE orders 
                SET status = ?
                WHERE id = ?
            ''', (status_value, order_id))
        
        self.conn.commit()
        logger.info(f"Order {order_id} status updated to {status_value}")
    
    def mark_replaced(self, old_order_id: int, new_order_id: int):
        """
        Mark an order as replaced by another order.
        
        Args:
            old_order_id: ID of order being replaced
            new_order_id: ID of replacement order
        """
        cursor = self.conn.cursor()
        
        # Update old order
        cursor.execute('''
            UPDATE orders 
            SET status = 'REPLACED', replaced_by = ?
            WHERE id = ?
        ''', (new_order_id, old_order_id))
        
        # Update new order
        cursor.execute('''
            UPDATE orders 
            SET replaces = ?
            WHERE id = ?
        ''', (old_order_id, new_order_id))
        
        self.conn.commit()
        logger.info(f"Order {old_order_id} replaced by order {new_order_id}")
    
    def _row_to_order(self, row: sqlite3.Row) -> TrackedOrder:
        """Convert database row to TrackedOrder object."""
        # Handle batch_id for backward compatibility (may not exist in old databases)
        batch_id = row['batch_id'] if 'batch_id' in row.keys() else None
        
        return TrackedOrder(
            id=row['id'],
            schwab_order_id=row['schwab_order_id'],
            account=row['account'],
            symbol=row['symbol'],
            quantity=row['quantity'],
            action=row['action'],
            order_type=row['order_type'],
            limit_price=row['limit_price'],
            stop_price=row['stop_price'],
            duration=row['duration'],
            status=OrderStatus(row['status']),
            submitted_at=datetime.fromisoformat(row['submitted_at']) if row['submitted_at'] else None,
            filled_at=datetime.fromisoformat(row['filled_at']) if row['filled_at'] else None,
            filled_quantity=row['filled_quantity'],
            filled_price=row['filled_price'],
            notes=row['notes'],
            replaced_by=row['replaced_by'],
            replaces=row['replaces'],
            batch_id=batch_id
        )
    
    def clear_all_orders(self) -> int:
        """
        Delete ALL orders from the database.
        USE WITH CAUTION - primarily for testing/development.
        
        Returns:
            Number of orders deleted
        """
        cursor = self.conn.cursor()
        
        # Count before deletion
        cursor.execute("SELECT COUNT(*) FROM orders")
        count = cursor.fetchone()[0]
        
        if count == 0:
            return 0
        
        # Delete all orders
        cursor.execute("DELETE FROM orders")
        self.conn.commit()
        
        # Vacuum to reclaim space
        cursor.execute("VACUUM")
        
        logger.warning(f"CLEARED ALL ORDERS: Deleted {count} order(s) from database")
        
        return count
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")

