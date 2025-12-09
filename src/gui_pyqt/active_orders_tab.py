"""
Active orders tab - view, cancel, and replace orders.
Displays orders grouped by symbol, action (BUY/SELL), and batch_id.
Each order submission creates a unique batch_id so separate submissions
of the same symbol can be managed independently.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QMessageBox, QScrollArea, QFrame, QGroupBox, QComboBox, QDialog
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont
from loguru import logger
from collections import defaultdict
from datetime import datetime
import qtawesome as qta
import uuid

from config import Config
from src.database.db import OrderDatabase
from src.database.models import OrderStatus, TrackedOrder
from src.excel_reader_matrix import ExcelMatrixReader
from src.order_builder import OrderBuilder
from src.schwab_client import SchwabClient, Schwab401Error
from src.gui_pyqt.components import TabTitle, ChipButton, OutlinedButton, StyledConfirmationDialog
from src.gui_pyqt.spacing import add_vertical_spacer


class ActiveOrdersTab(QWidget):
    """Tab for managing active orders, grouped by symbol, action, and batch_id."""
    
    # Signals
    order_cancelled = pyqtSignal(int)  # order_id
    order_replaced = pyqtSignal(int, int)  # old_id, new_id
    
    def __init__(self, db: OrderDatabase, schwab_client=None, main_window=None):
        """
        Initialize active orders tab.
        
        Args:
            db: OrderDatabase instance
            schwab_client: Shared SchwabClient instance (optional)
            main_window: Reference to MainWindow for 401 handling (optional)
        """
        super().__init__()
        self.db = db
        self.schwab_client = schwab_client  # Use shared client if provided
        self.main_window = main_window  # For 401 error handling
        
        # Schwab client should always be provided by MainWindow (singleton pattern)
        if not self.schwab_client:
            logger.error("No Schwab client provided - Active Orders tab may not function correctly")
            logger.error("This indicates an initialization problem - check MainWindow setup")
        
        self.order_groups = {}  # Will store {(symbol, action, batch_id): [orders]}
        self.account_order = []  # Account names in Excel order for sorting
        self.symbol_order = []  # Symbol names in Excel order for sorting
        self.duration_combos = {}  # Will store {(symbol, action, batch_id): QComboBox}
        self.last_synced_time = None  # Track when we last synced with Schwab
        
        self.init_ui()
        self.load_excel_order()
        self.refresh()
    
    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Header
        header = TabTitle("Active Orders")
        layout.addWidget(header)
        
        # Top action buttons
        button_layout = QHBoxLayout()
        
        self.refresh_btn = ChipButton(
            text="Refresh",
            icon="mdi6.refresh",
            color="#2196F3",
            icon_size=24
        )
        self.refresh_btn.clicked.connect(self.refresh)
        button_layout.addWidget(self.refresh_btn)
        
        self.clear_all_btn = ChipButton(
            text="Empty Order Database",
            icon="mdi6.delete-sweep",
            color="#F44336",
            icon_size=24
        )
        self.clear_all_btn.clicked.connect(self.clear_all_orders)
        button_layout.addWidget(self.clear_all_btn)
        
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        add_vertical_spacer(layout, "md")
        
        # Info label
        self.info_label = QLabel("No active orders")
        self.info_label.setStyleSheet("color: rgba(255, 255, 255, 0.7); font-size: 11pt;")
        layout.addWidget(self.info_label)
        
        add_vertical_spacer(layout, "sm")
        
        # Last synced timestamp
        self.sync_label = QLabel("Not yet synced with Schwab")
        self.sync_label.setStyleSheet("color: rgba(255, 255, 255, 0.5); font-size: 10pt; font-style: italic;")
        layout.addWidget(self.sync_label)
        
        add_vertical_spacer(layout, "sm")
        
        # Scroll area for order groups
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        
        # Container for all order groups
        self.groups_container = QWidget()
        self.groups_layout = QVBoxLayout()
        self.groups_layout.setSpacing(16)
        self.groups_container.setLayout(self.groups_layout)
        
        scroll.setWidget(self.groups_container)
        layout.addWidget(scroll)
        
        # Status label at bottom
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
    
    def load_excel_order(self):
        """Load account and symbol order from Excel to preserve display order."""
        try:
            reader = ExcelMatrixReader(Config.EXCEL_FILE_PATH)
            # Use BUY sheet for now (most common case)
            # TODO: Could be enhanced to detect which sheet based on order actions in DB
            sheet_name = Config.EXCEL_SHEET_NAME_BUY
            self.account_order = reader.get_account_order(sheet_name=sheet_name)
            self.symbol_order = reader.get_symbol_order(sheet_name=sheet_name)
            logger.info(f"Loaded account order from Excel ({sheet_name}): {self.account_order}")
            logger.info(f"Loaded symbol order from Excel ({sheet_name}): {self.symbol_order}")
        except Exception as e:
            logger.warning(f"Could not load order from Excel: {e}")
            self.account_order = []
            self.symbol_order = []
    
    def refresh(self, sync_with_schwab: bool = True):
        """
        Refresh active orders from database and optionally sync with Schwab.
        
        Args:
            sync_with_schwab: If True, fetches current status from Schwab API and updates DB
        """
        try:
            self.status_label.setText("Refreshing...")
            logger.info("Refreshing active orders...")
            
            # Get active orders from database
            orders = self.db.get_active_orders()
            
            # Group by (symbol, action, batch_id) - batch_id allows separate order groups
            # for the same symbol when submitted at different times with different parameters
            self.order_groups = defaultdict(list)
            for order in orders:
                # Use batch_id if available, otherwise fall back to legacy behavior (None)
                batch_id = order.batch_id if hasattr(order, 'batch_id') else None
                key = (order.symbol, order.action, batch_id)
                self.order_groups[key].append(order)
            
            # Clear existing groups
            self.clear_groups()
            
            # Display grouped orders (from database first - fast)
            if not self.order_groups:
                self.info_label.setText("No active orders")
                self.status_label.setText("✓ No active orders")
                self.sync_label.setText("No orders to sync")
            else:
                total_orders = len(orders)
                total_groups = len(self.order_groups)
                self.info_label.setText(
                    f"Showing {total_orders} active order{'s' if total_orders != 1 else ''} "
                    f"in {total_groups} group{'s' if total_groups != 1 else ''}"
                )
                
                # Create a card for each group (sorted by Excel symbol order, then by submission time)
                sorted_groups = self._sort_groups_by_symbol_order(self.order_groups)
                for (symbol, action, batch_id), group_orders in sorted_groups:
                    self.create_order_group_card(symbol, action, batch_id, group_orders)
                
                # Add stretch at the end to push groups to top
                self.groups_layout.addStretch()
                
                self.status_label.setText(f"✓ Refreshed - {total_orders} active orders")
            
            logger.info(f"Refreshed: {len(orders)} active orders in {len(self.order_groups)} groups")
            
            # Sync with Schwab to get current statuses
            if sync_with_schwab and orders:
                self._sync_order_statuses(orders)
            
        except Exception as e:
            self.status_label.setText(f"❌ Error: {str(e)}")
            logger.error(f"Error refreshing active orders: {e}")
            QMessageBox.critical(self, "Refresh Error", f"Failed to refresh orders:\n\n{str(e)}")
    
    def _sync_order_statuses(self, orders: list):
        """
        Sync order statuses with Schwab API and update database.
        
        Args:
            orders: List of TrackedOrder objects to sync
        """
        try:
            from datetime import datetime
            
            self.status_label.setText("Syncing with Schwab...")
            self.sync_label.setText("Syncing order statuses...")
            logger.info(f"Syncing {len(orders)} orders with Schwab API...")
            
            updated_count = 0
            failed_count = 0
            status_changed_count = 0
            
            for order in orders:
                try:
                    # Get current status from Schwab
                    schwab_order = self.schwab_client.get_order_status(
                        order.account,
                        order.schwab_order_id
                    )
                    
                    if schwab_order:
                        schwab_status = schwab_order.get('status')
                        current_status = order.status.value if isinstance(order.status, OrderStatus) else str(order.status)
                        
                        logger.info(f"Order {order.id} ({order.symbol}): DB status={current_status}, Schwab status={schwab_status}")
                        
                        # Use Schwab's status directly - no mapping!
                        # Check if status changed
                        if schwab_status != current_status:
                            logger.info(f"Order {order.id} status changed: {current_status} → {schwab_status}")
                            
                            # Convert to OrderStatus enum or create new one
                            try:
                                new_status = OrderStatus(schwab_status)
                            except ValueError:
                                # If Schwab status isn't in our enum, we'll need to handle it
                                # For now, log it and keep the current status
                                logger.warning(f"Unknown Schwab status '{schwab_status}' - adding to system")
                                # Store it as a string in the database (our DB should handle this)
                                new_status = schwab_status
                            
                            # Update database with Schwab's status
                            filled_qty = schwab_order.get('filledQuantity', 0)
                            self.db.update_order_status(
                                order.id,
                                new_status,
                                filled_quantity=filled_qty if filled_qty > 0 else None
                            )
                            status_changed_count += 1
                        
                        updated_count += 1
                        
                    else:
                        logger.warning(f"Could not get status for order {order.id} (Schwab ID: {order.schwab_order_id})")
                        failed_count += 1
                
                except Schwab401Error as e:
                    # Handle 401 authentication error
                    self.status_label.setText("❌ Authentication expired")
                    self.sync_label.setText("Sync failed - authentication expired")
                    
                    if self.main_window and hasattr(self.main_window, 'handle_401_error'):
                        self.main_window.handle_401_error()
                    else:
                        QMessageBox.critical(
                            self,
                            "Authentication Expired",
                            f"{str(e)}\n\nPlease go to Settings and click 'Re-authenticate with Schwab'."
                        )
                    return  # Stop syncing
                
                except Exception as e:
                    logger.error(f"Error syncing order {order.id}: {e}")
                    failed_count += 1
            
            # Update sync timestamp
            self.last_synced_time = datetime.now()
            sync_time_str = self.last_synced_time.strftime("%I:%M:%S %p")
            
            # Update UI
            if failed_count == 0:
                self.sync_label.setText(f"✓ Synced with Schwab at {sync_time_str}")
                self.status_label.setText(
                    f"✓ Synced {updated_count} orders" +
                    (f" ({status_changed_count} status changes)" if status_changed_count > 0 else "")
                )
            else:
                self.sync_label.setText(f"⚠ Partially synced at {sync_time_str} ({failed_count} failed)")
                self.status_label.setText(f"⚠ Synced {updated_count}/{len(orders)} orders")
            
            logger.info(f"Sync complete: {updated_count} updated, {status_changed_count} changed, {failed_count} failed")
            
            # If any statuses changed, refresh the display
            if status_changed_count > 0:
                logger.info("Refreshing display after status changes...")
                self.refresh(sync_with_schwab=False)  # Refresh display without re-syncing
        
        except Exception as e:
            self.sync_label.setText(f"❌ Sync failed: {str(e)}")
            logger.error(f"Error syncing with Schwab: {e}")
    
    def clear_groups(self):
        """Remove all order group cards from the layout."""
        while self.groups_layout.count() > 0:
            item = self.groups_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Clear the duration combo box references
        self.duration_combos.clear()
    
    def create_order_group_card(self, symbol: str, action: str, batch_id: str, orders: list):
        """
        Create a visual card for a group of orders.
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            action: BUY or SELL
            batch_id: UUID identifying this batch of orders (or None for legacy orders)
            orders: List of TrackedOrder objects
        """
        # Create group box (card)
        group_box = QGroupBox()
        group_box.setStyleSheet("""
            QGroupBox {
                border: 2px solid rgba(255, 255, 255, 0.2);
                border-radius: 8px;
                margin-top: 8px;
                padding: 16px;
                background-color: rgba(255, 255, 255, 0.05);
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        card_layout = QVBoxLayout()
        group_box.setLayout(card_layout)
        
        # Header row: Symbol, Action, Total Shares
        header_layout = QHBoxLayout()
        
        # Symbol (bold, large)
        symbol_label = QLabel(symbol)
        symbol_font = QFont()
        symbol_font.setBold(True)
        symbol_font.setPointSize(16)
        symbol_label.setFont(symbol_font)
        header_layout.addWidget(symbol_label)
        
        # Action badge
        action_color = "#4CAF50" if action == "BUY" else "#F44336"
        action_label = QLabel(f"  {action}  ")
        action_label.setStyleSheet(f"""
            background-color: {action_color};
            color: white;
            border-radius: 4px;
            padding: 4px 12px;
            font-weight: bold;
            font-size: 10pt;
        """)
        header_layout.addWidget(action_label)
        
        # Order type badge (show the order type for this batch)
        order_type = orders[0].order_type if orders else "UNKNOWN"
        type_color = "#9C27B0" if order_type in ["STOP", "STOP_LIMIT"] else "#607D8B"
        type_label = QLabel(f"  {order_type}  ")
        type_label.setStyleSheet(f"""
            background-color: {type_color};
            color: white;
            border-radius: 4px;
            padding: 4px 8px;
            font-weight: bold;
            font-size: 9pt;
        """)
        header_layout.addWidget(type_label)
        
        # Total shares
        total_shares = sum(order.quantity for order in orders)
        total_label = QLabel(f"Total: {total_shares} shares")
        total_label.setStyleSheet("font-size: 12pt; color: rgba(255, 255, 255, 0.8);")
        header_layout.addWidget(total_label)

        
        
        # Submitted time (first order's time)
        submitted_time = orders[0].submitted_at.strftime("%I:%M:%S %p")
        time_label = QLabel(f"Submitted: {submitted_time}")
        time_label.setStyleSheet("font-size: 10pt; color: rgba(255, 255, 255, 0.6);")
        header_layout.addWidget(time_label)
        
        # Batch ID reference (short version for display - last 8 chars)
        if batch_id:
            batch_short = batch_id[-8:]
            batch_label = QLabel(f"Batch: {batch_short}")
            batch_label.setStyleSheet("font-size: 9pt; color: rgba(255, 255, 255, 0.4); font-family: 'Courier New';")
            batch_label.setToolTip(f"Full batch ID: {batch_id}")
            header_layout.addWidget(batch_label)
        
        header_layout.addStretch()
        
        card_layout.addLayout(header_layout)
        
        add_vertical_spacer(card_layout, "sm")
        
        # Individual orders details
        details_layout = QVBoxLayout()
        details_layout.setSpacing(8)
        
        # Sort orders by Excel account order
        sorted_orders = self._sort_orders_by_account(orders)
        
        for order in sorted_orders:
            order_row = self.create_order_detail_row(order)
            details_layout.addLayout(order_row)
        
        card_layout.addLayout(details_layout)
        
        add_vertical_spacer(card_layout, "md")
        
        # Action buttons row
        actions_layout = QHBoxLayout()
        
        # Duration combo box (for Cancel & Replace)
        duration_label = QLabel("Duration:")
        duration_label.setStyleSheet("font-size: 11pt; font-weight: 600; color: rgba(255, 255, 255, 0.9);")
        actions_layout.addWidget(duration_label)
        
        duration_combo = QComboBox()
        duration_combo.addItems(['DAY', 'GTC', 'GTC_EXT', 'EXT', 'EXTO', 'GTC_EXTO', 'AM', 'PM'])
        duration_combo.setCurrentText(orders[0].duration)  # Set to current duration
        duration_combo.setMinimumWidth(120)
        actions_layout.addWidget(duration_combo)
        
        # Store reference to combo box for this group (keyed by symbol, action, batch_id)
        self.duration_combos[(symbol, action, batch_id)] = duration_combo
        
        actions_layout.addSpacing(20)  # Add space between combo and buttons
        
        # Cancel All button
        cancel_all_btn = OutlinedButton(
            text="Cancel All",
            icon="mdi6.close-circle",
            color="#F44336"  # Material Red
        )
        # Capture batch_id in lambda to ensure correct group is cancelled
        cancel_all_btn.clicked.connect(lambda checked, s=symbol, a=action, b=batch_id: self.cancel_all_for_group(s, a, b))
        actions_layout.addWidget(cancel_all_btn)
        
        # Cancel & Replace button
        cancel_replace_btn = OutlinedButton(
            text="Cancel && Replace",
            icon="mdi6.swap-horizontal",
            color="#FF9800"  # Material Orange
        )
        # Capture batch_id in lambda to ensure correct group is replaced
        cancel_replace_btn.clicked.connect(lambda checked, s=symbol, a=action, b=batch_id: self.cancel_and_replace_group(s, a, b))
        actions_layout.addWidget(cancel_replace_btn)
        
        actions_layout.addStretch()
        
        card_layout.addLayout(actions_layout)
        
        # Add the card to the main layout
        self.groups_layout.addWidget(group_box)
    
    def _sort_groups_by_symbol_order(self, order_groups):
        """
        Sort order groups by symbol according to Excel row order, then by submission time.
        
        Args:
            order_groups: Dict of {(symbol, action, batch_id): [orders]}
            
        Returns:
            List of ((symbol, action, batch_id), [orders]) tuples sorted by symbol order from Excel,
            then by submission time (oldest first within same symbol)
        """
        if not self.symbol_order:
            # If we don't have the symbol order, sort by submission time only
            def sort_key_time_only(item):
                orders = item[1]
                # Use the earliest submission time in the group
                min_time = min(o.submitted_at for o in orders if o.submitted_at)
                return min_time
            return sorted(order_groups.items(), key=sort_key_time_only)
        
        # Create a mapping of symbol to its position in Excel
        symbol_position = {symbol: i for i, symbol in enumerate(self.symbol_order)}
        
        # Sort groups: by symbol order first, then by submission time within same symbol
        def sort_key(item):
            (symbol, action, batch_id) = item[0]  # Extract from the key tuple
            orders = item[1]
            symbol_pos = symbol_position.get(symbol, 999)  # 999 for symbols not in the list
            # Use the earliest submission time in the group
            min_time = min(o.submitted_at for o in orders if o.submitted_at)
            return (symbol_pos, min_time)
        
        return sorted(order_groups.items(), key=sort_key)
    
    def _apply_oro_logic_for_symbol(self, excel_data: dict, symbol: str) -> dict:
        """
        Apply ORO-based position logic for a single SELL symbol.
        
        This implements the same logic as SellTab._apply_oro_logic but for a single symbol.
        Used during Cancel & Replace to ensure quantities match the original logic.
        
        ORO Logic:
        - ORO Excel == ORO Schwab: SELL ALL (use Schwab positions for all accounts)
        - ORO Excel < ORO Schwab: SELL PARTIAL (use Excel quantities)
        - ORO Excel > ORO Schwab: ERROR (cannot sell more than owned)
        """
        # Build a map of existing data by (account, symbol)
        existing_map = {}
        for i, account in enumerate(excel_data['accounts']):
            sym = excel_data['symbols'][i]
            if sym == symbol:
                key = (account, sym)
                existing_map[key] = {
                    'index': i,
                    'quantity': excel_data['quantities'][i],
                    'current_price': excel_data['current_prices'][i],
                    'broker': excel_data['brokers'][i]
                }
        
        # Get unique account names from this symbol's data
        all_accounts = list(set(acc for acc, sym in existing_map.keys()))
        
        # Get ORO quantity from Excel
        oro_key = ("ORO", symbol)
        if oro_key not in existing_map:
            logger.warning(f"ORO account not found for {symbol} in Excel, skipping ORO logic")
            return excel_data
        
        oro_excel_qty = existing_map[oro_key]['quantity']
        logger.info(f"{symbol}: ORO Excel quantity = {oro_excel_qty}")
        
        # Get Schwab positions for this symbol
        try:
            positions = self.schwab_client.get_positions_for_symbol(symbol, all_accounts)
        except Exception as e:
            logger.error(f"Failed to get positions for {symbol}: {e}")
            QMessageBox.critical(
                self,
                "Position Retrieval Failed",
                f"Failed to get Schwab positions for {symbol}:\n\n{str(e)}\n\n"
                "Cannot proceed with SELL order replacement."
            )
            raise
        
        oro_schwab_qty = positions.get("ORO", 0)
        logger.info(f"{symbol}: ORO Schwab position = {oro_schwab_qty}")
        
        # Apply ORO logic
        if oro_excel_qty > oro_schwab_qty:
            # ERROR: Trying to sell more than owned
            error_msg = (
                f"SELL ORDER ERROR for {symbol}:\n\n"
                f"ORO Excel quantity ({oro_excel_qty}) is GREATER THAN "
                f"ORO Schwab position ({oro_schwab_qty}).\n\n"
                f"You cannot sell more shares than you own.\n\n"
                f"Please correct the Excel sheet and try again."
            )
            logger.error(f"ORO Excel ({oro_excel_qty}) > ORO Schwab ({oro_schwab_qty}) for {symbol}")
            QMessageBox.critical(self, "Invalid SELL Quantity", error_msg)
            raise ValueError(f"ORO Excel ({oro_excel_qty}) > ORO Schwab ({oro_schwab_qty}) for {symbol}")
        
        elif oro_excel_qty == oro_schwab_qty:
            # SELL ALL: Replace quantities with Schwab positions for all accounts
            logger.info(f"{symbol}: ORO Excel == ORO Schwab ({oro_excel_qty}) → SELL ALL positions")
            
            for account in all_accounts:
                schwab_qty = positions.get(account, 0)
                
                if schwab_qty == 0:
                    logger.debug(f"{symbol}/{account}: No Schwab position, skipping")
                    continue
                
                key = (account, symbol)
                if key in existing_map:
                    # Update existing order quantity
                    idx = existing_map[key]['index']
                    excel_data['quantities'][idx] = schwab_qty
                    logger.info(f"{symbol}/{account}: Updated quantity to {schwab_qty} (from Schwab)")
                else:
                    # Add new order for this account (exists in Schwab but not Excel)
                    excel_data['accounts'].append(account)
                    excel_data['symbols'].append(symbol)
                    excel_data['quantities'].append(schwab_qty)
                    excel_data['actions'].append("SELL")
                    excel_data['order_types'].append(excel_data['order_types'][0] if excel_data['order_types'] else "MARKET")
                    excel_data['limit_prices'].append(None)
                    excel_data['stop_prices'].append(None)
                    excel_data['durations'].append(excel_data['durations'][0] if excel_data['durations'] else "DAY")
                    excel_data['current_prices'].append(existing_map[oro_key]['current_price'])
                    excel_data['brokers'].append("SCHWAB")
                    logger.info(f"{symbol}/{account}: Added new order with quantity {schwab_qty} (from Schwab)")
        
        else:  # oro_excel_qty < oro_schwab_qty
            # SELL PARTIAL: Keep Excel quantities as-is
            logger.info(f"{symbol}: ORO Excel ({oro_excel_qty}) < ORO Schwab ({oro_schwab_qty}) → SELL PARTIAL (use Excel quantities)")
            # No changes needed
        
        return excel_data
    
    def _sort_orders_by_account(self, orders):
        """
        Sort orders by account name according to Excel column order.
        
        Args:
            orders: List of TrackedOrder objects
            
        Returns:
            List of orders sorted by account order from Excel
        """
        if not self.account_order:
            # If we don't have the account order, return as-is
            return orders
        
        # Create a mapping of account name to its position in Excel
        account_position = {account: i for i, account in enumerate(self.account_order)}
        
        # Sort orders: those in account_order come first (by position), others at the end
        def sort_key(order):
            return account_position.get(order.account, 999)  # 999 for accounts not in the list
        
        return sorted(orders, key=sort_key)
    
    def create_order_detail_row(self, order) -> QHBoxLayout:
        """
        Create a row showing individual order details.
        
        Args:
            order: TrackedOrder object
            
        Returns:
            QHBoxLayout with order details
        """
        row = QHBoxLayout()
        
        # Account name
        account_label = QLabel(f"├─ {order.account}:")
        account_label.setStyleSheet("font-size: 11pt; font-weight: 600; color: rgba(255, 255, 255, 0.9);")
        account_label.setMinimumWidth(150)
        row.addWidget(account_label)
        
        # Quantity
        qty_label = QLabel(f"{order.quantity} shares")
        qty_label.setStyleSheet("font-size: 11pt; color: rgba(255, 255, 255, 0.8);")
        qty_label.setMinimumWidth(100)
        row.addWidget(qty_label)
        
        # Order type and price
        if order.order_type == "LIMIT" and order.limit_price:
            type_label = QLabel(f"@ LIMIT ${order.limit_price:.2f}")
        elif order.order_type == "STOP" and order.stop_price:
            type_label = QLabel(f"@ STOP ${order.stop_price:.2f}")
        elif order.order_type == "STOP_LIMIT" and order.stop_price and order.limit_price:
            type_label = QLabel(f"@ STOP ${order.stop_price:.2f} / LIMIT ${order.limit_price:.2f}")
        elif order.order_type == "MARKET":
            type_label = QLabel("@ MARKET")
        else:
            # Fallback for other order types
            type_label = QLabel(f"@ {order.order_type}")
        type_label.setStyleSheet("font-size: 11pt; color: rgba(255, 255, 255, 0.7);")
        type_label.setMinimumWidth(180)  # Increased for STOP_LIMIT display
        row.addWidget(type_label)
        
        # Duration
        duration_label = QLabel(order.duration)
        duration_label.setStyleSheet("font-size: 11pt; color: rgba(255, 255, 255, 0.6); font-weight: 500;")
        duration_label.setMinimumWidth(60)
        row.addWidget(duration_label)
        
        # Order ID
        id_label = QLabel(f"(ID: {order.id})")
        id_label.setStyleSheet("font-size: 10pt; color: rgba(255, 255, 255, 0.5); font-family: 'Courier New';")
        row.addWidget(id_label)
        
        # Status badge
        status_text = order.status.value.upper() if isinstance(order.status, OrderStatus) else str(order.status).upper()
        
        # Color mapping for all statuses
        if status_text in ["FILLED"]:
            status_color = "#4CAF50"  # Green - Complete
        elif status_text in ["PARTIALLY_FILLED"]:
            status_color = "#FF9800"  # Orange - Partial
        elif status_text in ["CANCELED", "CANCELLED", "REJECTED", "EXPIRED"]:
            status_color = "#9E9E9E"  # Gray - Cancelled/Done
        elif status_text in ["WORKING", "QUEUED"]:
            status_color = "#2196F3"  # Blue - Active
        elif status_text in ["PENDING_ACTIVATION", "AWAITING_PARENT_ORDER", "AWAITING_CONDITION", 
                             "AWAITING_STOP_CONDITION", "AWAITING_MANUAL_REVIEW", "AWAITING_UR_OUT",
                             "ACCEPTED", "PENDING"]:
            status_color = "#FFC107"  # Amber - Waiting
        elif status_text == "SUBMITTED":
            status_color = "#2196F3"  # Blue - Submitted
        elif status_text == "SIMULATED":
            status_color = "#9C27B0"  # Purple - Paper trading
        elif status_text == "REPLACED":
            status_color = "#9C27B0"  # Purple - Replaced
        else:
            status_color = "#757575"  # Gray - Unknown
        
        status_label = QLabel(f"  {status_text}  ")
        status_label.setStyleSheet(f"""
            background-color: rgba({int(status_color[1:3], 16)}, {int(status_color[3:5], 16)}, {int(status_color[5:7], 16)}, 0.2);
            color: {status_color};
            border-radius: 3px;
            padding: 2px 8px;
            font-size: 9pt;
            font-weight: bold;
        """)
        row.addWidget(status_label)
        
        row.addStretch()
        
        return row
    
    def cancel_all_for_group(self, symbol: str, action: str, batch_id: str = None):
        """
        Cancel all orders for a specific symbol/action/batch group.
        
        Args:
            symbol: Stock symbol
            action: BUY or SELL
            batch_id: UUID identifying the batch (or None for legacy orders)
        """
        orders = self.order_groups.get((symbol, action, batch_id), [])
        if not orders:
            return
        
        # Confirmation dialog
        total_shares = sum(order.quantity for order in orders)
        order_type = orders[0].order_type if orders else "UNKNOWN"
        batch_ref = f" (batch: {batch_id[-8:]})" if batch_id else ""
        message = (
            f"Cancel ALL {action} {order_type} orders for {symbol}{batch_ref}?\n\n"
            f"This will cancel {len(orders)} order(s) totaling {total_shares} shares:\n" +
            "\n".join([f"  • {order.account}: {order.quantity} shares (ID: {order.id})" for order in orders]) +
            "\n\nThis action cannot be undone."
        )
        
        dialog = StyledConfirmationDialog(
            parent=self,
            message=message,
            is_paper_trading=False  # Cancel operations use live theme (not paper)
        )
        
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        
        try:
            self.status_label.setText("Cancelling orders...")
            
            cancelled_count = 0
            failed_count = 0
            
            for order in orders:
                # Call Schwab API to cancel the order
                success = self.schwab_client.cancel_order(order.account, order.schwab_order_id)
                
                if success:
                    # Update database
                    self.db.update_order_status(order.id, OrderStatus.CANCELLED)
                    self.order_cancelled.emit(order.id)
                    cancelled_count += 1
                    logger.info(f"Cancelled order {order.id}: {symbol} {order.quantity} shares in {order.account}")
                else:
                    failed_count += 1
                    logger.error(f"Failed to cancel order {order.id}: {symbol} {order.quantity} shares in {order.account}")
            
            # Show results
            if failed_count == 0:
                self.status_label.setText(f"✓ Cancelled {cancelled_count} orders for {symbol} {action}")
                QMessageBox.information(
                    self,
                    "Orders Cancelled",
                    f"Successfully cancelled {cancelled_count} {action} order(s) for {symbol}"
                )
            else:
                self.status_label.setText(f"⚠ Cancelled {cancelled_count}/{len(orders)} orders")
                QMessageBox.warning(
                    self,
                    "Partial Cancellation",
                    f"Cancelled {cancelled_count} order(s), but {failed_count} failed.\n\n"
                    f"Check the logs for details."
                )
            
            # Refresh display
            self.refresh()
            
        except Schwab401Error as e:
            # Handle 401 authentication error
            self.status_label.setText("❌ Authentication expired")
            
            # Prompt user to re-authenticate via MainWindow
            if self.main_window and hasattr(self.main_window, 'handle_401_error'):
                self.main_window.handle_401_error()
            else:
                QMessageBox.critical(
                    self,
                    "Authentication Expired",
                    f"{str(e)}\n\nPlease go to Settings and click 'Re-authenticate with Schwab'."
                )
            
        except Exception as e:
            self.status_label.setText(f"❌ Cancel failed: {str(e)}")
            QMessageBox.critical(self, "Cancel Failed", f"Failed to cancel orders:\n\n{str(e)}")
            logger.error(f"Cancel failed for {symbol} {action}: {e}")
    
    def cancel_and_replace_group(self, symbol: str, action: str, batch_id: str = None):
        """
        Cancel existing orders and replace with new orders from Excel.
        
        Args:
            symbol: Stock symbol
            action: BUY or SELL
            batch_id: UUID identifying the batch (or None for legacy orders)
        """
        orders = self.order_groups.get((symbol, action, batch_id), [])
        if not orders:
            return
        
        try:
            # Step 1: Read NEW quantities from Excel
            self.status_label.setText("Reading from Excel...")
            
            reader = ExcelMatrixReader()
            sheet_name = Config.EXCEL_SHEET_NAME_BUY if action == "BUY" else Config.EXCEL_SHEET_NAME_SELL
            
            # Get order type from first existing order
            order_type = orders[0].order_type
            
            # Get duration from the combo box for this group (keyed by symbol, action, batch_id)
            duration_combo = self.duration_combos.get((symbol, action, batch_id))
            if duration_combo:
                duration = duration_combo.currentText()
                logger.info(f"Using selected duration: {duration}")
            else:
                # Fallback to existing order's duration if combo not found
                duration = orders[0].duration
                logger.warning(f"Duration combo not found, using existing: {duration}")
            
            excel_data = reader.read_order_data(
                sheet_name=sheet_name,
                action=action,
                order_type=order_type,
                duration=duration
            )
            
            # For SELL orders, apply ORO position logic (same as sell_tab does)
            if action == "SELL":
                # Filter to only symbols marked for SELL
                sell_markers = excel_data.get('sell_markers', {})
                symbols_to_sell = [sym for sym, has_marker in sell_markers.items() if has_marker]
                
                if symbol not in symbols_to_sell:
                    QMessageBox.warning(
                        self,
                        "Symbol Not Marked for SELL",
                        f"{symbol} is not marked for selling in Excel (no 'X' in SELL column).\n\n"
                        f"Cannot create replacement SELL orders."
                    )
                    return
                
                # Apply ORO logic to get correct quantities (may fetch from Schwab)
                logger.info(f"Applying ORO position logic for {symbol}...")
                excel_data = self._apply_oro_logic_for_symbol(excel_data, symbol)
                
                # Filter excel_data to only include this symbol
                filtered_indices = [i for i, sym in enumerate(excel_data['symbols']) if sym == symbol]
                filtered_excel_data = {
                    'accounts': [excel_data['accounts'][i] for i in filtered_indices],
                    'symbols': [excel_data['symbols'][i] for i in filtered_indices],
                    'quantities': [excel_data['quantities'][i] for i in filtered_indices],
                    'actions': [excel_data['actions'][i] for i in filtered_indices],
                    'order_types': [excel_data['order_types'][i] for i in filtered_indices],
                    'durations': [excel_data['durations'][i] for i in filtered_indices],
                    'limit_prices': [excel_data['limit_prices'][i] for i in filtered_indices],
                    'stop_prices': [excel_data['stop_prices'][i] for i in filtered_indices],
                    'current_prices': [excel_data['current_prices'][i] for i in filtered_indices],
                    'brokers': [excel_data['brokers'][i] for i in filtered_indices],
                    'sell_markers': {k: v for k, v in excel_data['sell_markers'].items() if k == symbol}
                }
                excel_data = filtered_excel_data
            
            # Build new orders
            new_orders = OrderBuilder.build_orders(excel_data)
            
            # Filter to only this symbol (already filtered for SELL above)
            symbol_new_orders = [o for o in new_orders if o.symbol == symbol] if action != "SELL" else new_orders
            
            if not symbol_new_orders:
                QMessageBox.warning(
                    self,
                    "No New Orders",
                    f"No {action} orders found for {symbol} in Excel.\n\n"
                    f"Make sure the symbol exists in the Excel sheet with quantities."
                )
                return
            
            # Step 2: Show confirmation dialog comparing old vs new
            old_total = sum(order.quantity for order in orders)
            new_total = sum(order.quantity for order in symbol_new_orders)
            
            # Get price info for display
            old_price = orders[0].limit_price if orders[0].limit_price else None
            new_price = symbol_new_orders[0].limit_price if symbol_new_orders[0].limit_price else \
                        (symbol_new_orders[0].current_price if hasattr(symbol_new_orders[0], 'current_price') else None)
            
            # Sort orders by Excel account order for consistent display
            sorted_old_orders = self._sort_orders_by_account(orders)
            sorted_new_orders = self._sort_orders_by_account(symbol_new_orders)
            
            comparison = "Old Orders:\n"
            for order in sorted_old_orders:
                price_str = f" @ ${order.limit_price:.2f}" if order.limit_price else ""
                comparison += f"  • {order.account}: {order.quantity} shares{price_str}\n"
            
            comparison += f"\nNew Orders from Excel:\n"
            for order in sorted_new_orders:
                price = order.limit_price if order.limit_price else \
                        (order.current_price if hasattr(order, 'current_price') else None)
                price_str = f" @ ${price:.2f}" if price else ""
                comparison += f"  • {order.account}: {order.quantity} shares{price_str}\n"
            
            comparison += f"\nTotal: {old_total} → {new_total} shares"
            
            # Add price change summary if applicable
            if old_price and new_price and old_price != new_price:
                change = new_price - old_price
                change_pct = (change / old_price) * 100
                comparison += f"\nPrice: ${old_price:.2f} → ${new_price:.2f} ({change_pct:+.2f}%)"
            elif new_price:
                comparison += f"\nPrice: ${new_price:.2f}"
            
            message = (
                f"Cancel & Replace {action} orders for {symbol}?\n\n{comparison}\n\n"
                f"This will cancel {len(orders)} old order(s) and submit {len(symbol_new_orders)} new order(s)."
            )
            
            dialog = StyledConfirmationDialog(
                parent=self,
                message=message,
                is_paper_trading=Config.PAPER_TRADING
            )
            
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            
            # Step 3: Cancel old orders via Schwab API
            self.status_label.setText("Cancelling old orders...")
            cancel_failed = []
            for order in orders:
                success = self.schwab_client.cancel_order(order.account, order.schwab_order_id)
                if success:
                    self.db.update_order_status(order.id, OrderStatus.CANCELLED)
                    logger.info(f"Cancelled order {order.id} via API")
                else:
                    cancel_failed.append(order)
                    logger.error(f"Failed to cancel order {order.id}")
            
            if cancel_failed:
                QMessageBox.warning(
                    self,
                    "Cancel Failed",
                    f"Failed to cancel {len(cancel_failed)} order(s).\n\n"
                    f"Cannot proceed with replacement. Check logs for details."
                )
                self.refresh()
                return
            
            # Step 4: Submit new orders via Schwab API
            self.status_label.setText("Submitting new orders...")
            
            # Map old orders by account for replacement chain tracking
            old_orders_by_account = {order.account: order for order in orders}
            
            # Submit all new orders
            submit_result = self.schwab_client.submit_orders(symbol_new_orders)
            
            if submit_result.get('status') not in ['success', 'simulated']:
                QMessageBox.critical(
                    self,
                    "Submission Failed",
                    f"Failed to submit new orders:\n\n{submit_result.get('message', 'Unknown error')}"
                )
                self.refresh()
                return
            
            # Generate a new batch_id for the replacement orders
            new_batch_id = str(uuid.uuid4())
            logger.info(f"Generated new batch_id for replacement orders: {new_batch_id}")
            
            # Process results and save to database
            for result in submit_result.get('results', []):
                order = result['order']
                schwab_order_id = result.get('order_id')
                
                # Find the old order this is replacing (by matching account)
                old_order = old_orders_by_account.get(order.account)
                
                # Save new order to database with new batch_id
                tracked_order = TrackedOrder(
                    account=order.account,
                    symbol=order.symbol,
                    quantity=order.quantity,
                    action=order.action,
                    order_type=order.order_type,
                    limit_price=order.limit_price,
                    stop_price=order.stop_price,
                    duration=order.duration,
                    status=OrderStatus.SIMULATED if Config.PAPER_TRADING else OrderStatus.SUBMITTED,
                    schwab_order_id=schwab_order_id,
                    batch_id=new_batch_id
                )
                new_order_id = self.db.add_order(tracked_order)
                
                # Link old and new orders in replacement chain
                if old_order:
                    self.db.mark_replaced(old_order.id, new_order_id)
                    logger.info(f"Saved new order {new_order_id}: {order.symbol} {order.quantity} shares in {order.account} (replaces order {old_order.id}), batch={new_batch_id}")
                else:
                    logger.info(f"Saved new order {new_order_id}: {order.symbol} {order.quantity} shares in {order.account}, batch={new_batch_id}")
                
                self.order_cancelled.emit(old_order.id if old_order else None)
                self.order_replaced.emit(old_order.id if old_order else None, new_order_id)
            
            self.status_label.setText(f"✓ Replaced {len(orders)} orders with {len(symbol_new_orders)} new orders")
            QMessageBox.information(
                self,
                "Orders Replaced",
                f"Successfully replaced {action} orders for {symbol}!\n\n"
                f"Cancelled: {len(orders)} orders\n"
                f"Submitted: {len(symbol_new_orders)} new orders"
            )
            
            # Refresh display
            self.refresh()
            
        except Schwab401Error as e:
            # Handle 401 authentication error
            self.status_label.setText("❌ Authentication expired")
            
            # Prompt user to re-authenticate via MainWindow
            if self.main_window and hasattr(self.main_window, 'handle_401_error'):
                self.main_window.handle_401_error()
            else:
                QMessageBox.critical(
                    self,
                    "Authentication Expired",
                    f"{str(e)}\n\nPlease go to Settings and click 'Re-authenticate with Schwab'."
                )
            
        except Exception as e:
            self.status_label.setText(f"❌ Replace failed: {str(e)}")
            QMessageBox.critical(self, "Replace Failed", f"Failed to replace orders:\n\n{str(e)}")
            logger.error(f"Cancel & replace failed for {symbol} {action}: {e}")
    
    def clear_all_orders(self):
        """
        Clear ALL orders from the database (useful for testing/development).
        Shows a strong confirmation dialog before proceeding.
        """
        # Count total orders (including ALL statuses, not just active)
        all_orders = self.db.get_all_orders(limit=None)
        if not all_orders:
            QMessageBox.information(
                self,
                "No Orders",
                "There are no orders in the database to clear."
            )
            return
        
        # Build summary of what will be deleted
        total_count = len(all_orders)
        
        # Group orders by (symbol, action) for display
        from collections import defaultdict
        display_groups = defaultdict(list)
        for order in all_orders:
            key = (order.symbol, order.action)
            display_groups[key].append(order)
        
        group_count = len(display_groups)
        
        summary = "This will DELETE ALL orders from the database:\n\n"
        for (symbol, action), orders in display_groups.items():
            total_shares = sum(o.quantity for o in orders)
            status_summary = {}
            for o in orders:
                status_summary[o.status.value] = status_summary.get(o.status.value, 0) + 1
            status_str = ", ".join([f"{count} {status}" for status, count in status_summary.items()])
            summary += f"  • {symbol} {action}: {len(orders)} order(s) ({status_str}), {total_shares} shares\n"
        summary += f"\n⚠️  Total: {total_count} orders in {group_count} groups"
        summary += "\n\n❌ THIS ACTION CANNOT BE UNDONE ❌"
        summary += "\n\nAre you absolutely sure?"
        
        # Show confirmation dialog
        reply = QMessageBox.warning(
            self,
            "⚠️  CLEAR ALL ORDERS - Confirm",
            summary,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            self.status_label.setText("Clear cancelled")
            return
        
        # Second confirmation (extra safety)
        reply2 = QMessageBox.critical(
            self,
            "⚠️  FINAL CONFIRMATION",
            f"You are about to DELETE {total_count} orders.\n\n"
            "Type 'DELETE' to confirm this is really what you want to do.",
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel
        )
        
        if reply2 != QMessageBox.StandardButton.Ok:
            self.status_label.setText("Clear cancelled")
            return
        
        try:
            self.status_label.setText("Clearing all orders...")
            
            # Delete all orders from database
            deleted_count = self.db.clear_all_orders()
            
            logger.warning(f"CLEARED ALL ORDERS: {deleted_count} orders deleted from database")
            
            self.status_label.setText(f"✓ Cleared {deleted_count} orders from database")
            QMessageBox.information(
                self,
                "Orders Cleared",
                f"Successfully deleted {deleted_count} order(s) from the database."
            )
            
            # Refresh display
            self.refresh()
            
        except Exception as e:
            self.status_label.setText(f"❌ Clear failed: {str(e)}")
            QMessageBox.critical(self, "Clear Failed", f"Failed to clear orders:\n\n{str(e)}")
            logger.error(f"Clear all orders failed: {e}")
