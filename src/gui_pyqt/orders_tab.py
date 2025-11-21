"""
Orders submission tab - load from Excel and submit to Schwab/eTrade.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QLabel, QMessageBox, QHeaderView, QComboBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QColor
from loguru import logger
from collections import defaultdict
import qtawesome as qta

from config import Config
from src.excel_reader_matrix import ExcelMatrixReader
from src.order_builder import OrderBuilder
from src.schwab_client import SchwabClient, Schwab401Error
from src.etrade_client import ETradeClient
from src.database.db import OrderDatabase
from src.database.models import TrackedOrder, OrderStatus
from src.gui_pyqt.components import TabTitle, ChipButton, StyledCheckboxItem
from src.gui_pyqt.spacing import add_vertical_spacer
from src.broker_utils import get_broker_icon, get_broker_display_name


class OrdersTab(QWidget):
    """Tab for submitting orders from Excel."""
    
    # Signal emitted when orders are submitted
    orders_submitted = pyqtSignal(list)
    
    def __init__(self, db: OrderDatabase, schwab_client=None, etrade_client=None, main_window=None):
        """
        Initialize orders tab.
        
        Args:
            db: OrderDatabase instance
            schwab_client: Shared SchwabClient instance (optional)
            etrade_client: Shared ETradeClient instance (optional)
            main_window: Reference to MainWindow for 401 handling (optional)
        """
        super().__init__()
        self.db = db
        self.schwab_client = schwab_client  # Use shared client if provided
        self.etrade_client = etrade_client  # Use shared eTrade client if provided
        self.main_window = main_window  # For 401 error handling
        self.all_orders = []  # All orders from Excel
        self.symbol_data = {}  # Organized by symbol
        self.account_names = []  # List of account names
        self.current_action = None  # Track last loaded action (BUY/SELL)
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Header (using reusable TabTitle component)
        header = TabTitle("Submit Orders from Excel")
        layout.addWidget(header)
        
        # Action buttons (using reusable ChipButton component)
        button_layout = QHBoxLayout()
        
        # Load BUY chip
        self.load_buy_btn = ChipButton(
            text="Load Buy Orders",
            icon="mdi6.book-open-variant",
            color="#56CB5A",
            icon_size=24
        )
        self.load_buy_btn.clicked.connect(lambda: self.load_from_excel("BUY"))
        button_layout.addWidget(self.load_buy_btn)
        
        # Spacing between chips
        button_layout.addSpacing(6)
        
        # Load SELL chip
        self.load_sell_btn = ChipButton(
            text="Load Sell Orders",
            icon="mdi6.run-fast",
            color="#F42F21",
            icon_size=24
        )
        self.load_sell_btn.clicked.connect(lambda: self.load_from_excel("SELL"))
        self.load_sell_btn.setEnabled(False)  # Disable until Sell sheet is ready
        button_layout.addWidget(self.load_sell_btn)
        
        # Spacing between chips
        button_layout.addSpacing(24)
        
        # Refresh chip
        self.refresh_btn = ChipButton(
            text="Reload from Excel",
            icon="mdi6.microsoft-excel",
            color="#2196F3",
            icon_size=24
        )
        self.refresh_btn.clicked.connect(self.refresh_from_excel)
        self.refresh_btn.setEnabled(False)
        button_layout.addWidget(self.refresh_btn)

        # Add a stretch to push the button layout to the left
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # Add spacing below button row using spacing system
        add_vertical_spacer(layout, "lg")  # 24px space

        # Order type and duration selection (on same row)
        order_instructions_layout = QHBoxLayout()
        
        # Order Type dropdown
        order_type_label = QLabel("Order Type:")
        order_type_label.setStyleSheet("font-weight: bold;")
        order_instructions_layout.addWidget(order_type_label)
        
        self.order_type_combo = QComboBox()
        self.order_type_combo.addItems(['MARKET', 'LIMIT', 'STOP', 'STOP_LIMIT', 'TRAILSTOP', 'TRAILSTOPLIMIT', 'MOC', 'LOC'])
        self.order_type_combo.setCurrentText(Config.DEFAULT_ORDER_TYPE)
        self.order_type_combo.setMinimumWidth(200)
        self.order_type_combo.currentTextChanged.connect(self.update_price_columns_state)  # Connect to update handler
        order_instructions_layout.addWidget(self.order_type_combo)
        
        # Space between the two dropdowns
        order_instructions_layout.addSpacing(32)  # 32px gap
        
        # Duration dropdown
        duration_label = QLabel("Duration:")
        duration_label.setStyleSheet("font-weight: bold;")
        order_instructions_layout.addWidget(duration_label)
        
        self.duration_combo = QComboBox()
        self.duration_combo.addItems(['DAY', 'GTC', 'GTC_EXT', 'EXT', 'EXTO', 'GTC_EXTO', 'AM', 'PM'])
        self.duration_combo.setCurrentText(Config.DEFAULT_ORDER_DURATION)
        self.duration_combo.setMinimumWidth(150)
        order_instructions_layout.addWidget(self.duration_combo)
        
        # Push everything to the left
        order_instructions_layout.addStretch()
        
        self.submit_btn = QPushButton(" Submit Orders")
        self.submit_btn.setIcon(qta.icon('mdi6.send', color='gray'))  # Start with gray (disabled)
        self.submit_btn.setIconSize(QSize(28, 28))  # Set icon size (width, height) in pixels
        self.submit_btn.clicked.connect(self.submit_orders)
        self.submit_btn.setEnabled(False)
        # Style respects enabled/disabled states
        self.submit_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 10px;
                font-weight: bold;
                border-radius: 8px;
                border: none;  /* Remove theme border */
            }
            QPushButton:hover {
                background-color: #45a049;
                border: none;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
                border: none;
            }
            QPushButton:disabled {
                background-color: rgba(128, 128, 128, 0.3);
                color: rgba(255, 255, 255, 0.5);
                border: none;
            }
            QPushButton:focus {
                border: none;  /* No focus border */
                outline: none;
            }
        """)
        order_instructions_layout.addWidget(self.submit_btn)
        
        # Add the horizontal layout to the vertical layout (only once!)
        layout.addLayout(order_instructions_layout)
                
        # Info label
        self.info_label = QLabel("Click 'Load BUY Orders' or 'Load SELL Orders' to read from Excel")
        layout.addWidget(self.info_label)
        
        # Orders table (will be dynamically sized)
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        
        # Set icon size for the table (needed for icons to display at correct size)
        self.table.setIconSize(QSize(28, 28))
        
        # Connect click handler for checkbox toggling
        self.table.cellClicked.connect(self._handle_cell_click)
        
        # Hide row numbers (vertical header)
        self.table.verticalHeader().setVisible(False)
        
        # Set row height
        self.table.verticalHeader().setDefaultSectionSize(40)
        
        # Center-align headers
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Connect signal for auto-recalculation when quantities are edited
        self.table.itemChanged.connect(self.on_quantity_changed)
        
        layout.addWidget(self.table)
        
        # Status label
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
    
    def update_price_columns_state(self):
        """Update Limit Price column based on selected Order Type."""
        if not hasattr(self, 'table') or self.table.rowCount() == 0:
            return
        
        order_type = self.order_type_combo.currentText()
        
        # Define when Limit Price column is editable
        # Limit Price = column 3
        # Note: Stop Price is always set to Buy At price behind the scenes
        limit_editable = order_type in ['LIMIT', 'STOP_LIMIT', 'TRAILSTOPLIMIT', 'LOC']
        
        logger.info(f"Updating price column for order type '{order_type}': Limit editable={limit_editable}")
        
        # Update all rows
        for row in range(self.table.rowCount()):
            # Update Limit Price column (column 3)
            limit_item = self.table.item(row, 3)
            if limit_item and limit_item.text() != "-":
                if limit_editable:
                    # Make editable with teal highlight
                    limit_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
                    limit_item.setBackground(QColor('#0d4d47'))  # Dark teal - editable
                    limit_item.setForeground(QColor('#14b8a6'))  # Bright teal text
                else:
                    # Make read-only with dark gray background
                    limit_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                    limit_item.setBackground(QColor('#1a1a1a'))  # Very dark gray
                    limit_item.setForeground(QColor('#666666'))  # Dim gray text
    
    def set_submit_button_enabled(self, enabled: bool):
        """Enable or disable submit button with appropriate icon color."""
        self.submit_btn.setEnabled(enabled)
        if enabled:
            self.submit_btn.setIcon(qta.icon('mdi6.send', color='white'))
        else:
            self.submit_btn.setIcon(qta.icon('mdi6.send', color='gray'))
    
    def load_from_excel(self, action: str = "BUY"):
        """
        Load orders from Excel.
        
        Args:
            action: BUY or SELL
        """
        try:
            self.status_label.setText(f"Loading {action} orders from Excel...")
            
            # Get selected order type and duration (for building orders from Excel)
            order_type = self.order_type_combo.currentText()
            duration = self.duration_combo.currentText()
            
            # Read from Excel
            reader = ExcelMatrixReader()
            sheet_name = Config.EXCEL_SHEET_NAME_BUY if action == "BUY" else Config.EXCEL_SHEET_NAME_SELL
            
            excel_data = reader.read_order_data(
                sheet_name=sheet_name,
                action=action,
                order_type=order_type,
                duration=duration
            )
            
            # Build orders
            self.all_orders = OrderBuilder.build_orders(excel_data)
            
            if not self.all_orders:
                self.info_label.setText("No orders found in Excel")
                self.set_submit_button_enabled(False)
                self.refresh_btn.setEnabled(False)
                return
            
            # Save current action for refresh
            self.current_action = action
            
            # Organize by symbol
            self.organize_by_symbol()
            
            # Display in table
            self.display_orders()
            
            symbol_count = len(self.symbol_data)
            self.info_label.setText(f"Loaded {len(self.all_orders)} orders ({symbol_count} symbols) from Excel")
            self.status_label.setText(f"✓ Ready to submit orders")
            self.set_submit_button_enabled(True)
            self.refresh_btn.setEnabled(True)
            
            logger.info(f"Loaded {len(self.all_orders)} {action} orders from Excel")
            
        except Exception as e:
            self.status_label.setText(f"❌ Error: {str(e)}")
            QMessageBox.critical(self, "Error Loading Orders", f"Failed to load orders from Excel:\n\n{str(e)}")
            logger.error(f"Error loading orders: {e}")
    
    def _handle_cell_click(self, row, col):
        """Handle cell clicks to toggle checkboxes in column 0."""
        if col == 0:  # Checkbox column
            checkbox_item = self.table.item(row, col)
            if isinstance(checkbox_item, StyledCheckboxItem):
                # Toggle the checkbox
                checkbox_item.toggle()
    
    def refresh_from_excel(self):
        """Refresh order quantities from Excel, preserving checkbox states."""
        if not self.current_action:
            QMessageBox.warning(self, "No Orders", "Load orders first before refreshing")
            return
        
        try:
            self.status_label.setText("Refreshing from Excel...")
            logger.info("Starting refresh from Excel...")
            
            # Save current checkbox states
            enabled_symbols = set()
            all_current_symbols = set()
            for row in range(self.table.rowCount()):
                symbol = self.table.item(row, 1).text()
                all_current_symbols.add(symbol)
                checkbox_item = self.table.item(row, 0)
                if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                    enabled_symbols.add(symbol)
            
            logger.info(f"Saved {len(enabled_symbols)} enabled symbols from {len(all_current_symbols)} total")
            
            # Get selected order type and duration
            order_type = self.order_type_combo.currentText()
            duration = self.duration_combo.currentText()
            
            # Re-read from Excel (create fresh reader each time)
            self.status_label.setText("Reading Excel file...")
            logger.info("Creating Excel reader...")
            reader = ExcelMatrixReader()
            sheet_name = Config.EXCEL_SHEET_NAME_BUY if self.current_action == "BUY" else Config.EXCEL_SHEET_NAME_SELL
            
            logger.info(f"Reading sheet: {sheet_name}")
            excel_data = reader.read_order_data(
                sheet_name=sheet_name,
                action=self.current_action,
                order_type=order_type,
                duration=duration
            )
            
            logger.info(f"Read {len(excel_data.get('accounts', []))} raw orders from Excel")
            
            # Rebuild orders (this filters out zero quantities)
            self.status_label.setText("Validating orders...")
            logger.info("Building and validating orders...")
            self.all_orders = OrderBuilder.build_orders(excel_data)
            
            logger.info(f"Built {len(self.all_orders)} valid orders (zero quantities filtered out)")
            
            if not self.all_orders:
                self.status_label.setText("⚠️ No orders found")
                QMessageBox.information(
                    self, 
                    "No Orders", 
                    "No orders found in Excel after refresh.\n\nThis can happen if:\n"
                    "- All quantities are zero\n"
                    "- Excel cells contain errors\n"
                    "- The sheet is empty"
                )
                # Clear the table
                self.table.setRowCount(0)
                self.set_submit_button_enabled(False)
                self.refresh_btn.setEnabled(False)
                return
            
            # Reorganize by symbol
            self.status_label.setText("Organizing data...")
            logger.info("Organizing orders by symbol...")
            self.organize_by_symbol()
            
            # Redisplay table
            self.status_label.setText("Updating display...")
            logger.info("Displaying orders in table...")
            self.display_orders()
            
            # Restore checkbox states
            self.status_label.setText("Restoring selections...")
            logger.info("Restoring checkbox states...")
            symbols_removed = all_current_symbols - set(self.symbol_data.keys())
            symbols_added = set(self.symbol_data.keys()) - all_current_symbols
            
            for row in range(self.table.rowCount()):
                symbol = self.table.item(row, 1).text()
                checkbox_item = self.table.item(row, 0)
                if checkbox_item:
                    # If symbol existed before, use its previous state
                    # If symbol is new, default to enabled
                    if symbol in all_current_symbols:
                        state = Qt.CheckState.Checked if symbol in enabled_symbols else Qt.CheckState.Unchecked
                        checkbox_item.setCheckState(state)
                    else:
                        checkbox_item.setCheckState(Qt.CheckState.Checked)  # New symbol, enable by default
            
            # Log changes
            if symbols_removed:
                logger.info(f"Symbols removed (zero quantities): {', '.join(sorted(symbols_removed))}")
            if symbols_added:
                logger.info(f"Symbols added: {', '.join(sorted(symbols_added))}")
            
            symbol_count = len(self.symbol_data)
            removed_count = len(symbols_removed)
            added_count = len(symbols_added)
            
            info_parts = [f"Refreshed {len(self.all_orders)} orders ({symbol_count} symbols)"]
            if removed_count > 0:
                info_parts.append(f"{removed_count} symbols removed (zero quantities)")
            if added_count > 0:
                info_parts.append(f"{added_count} symbols added")
            
            self.info_label.setText(" | ".join(info_parts))
            self.status_label.setText(f"✓ Refreshed - Ready to submit")
            
            logger.info(f"Refresh complete: {len(self.all_orders)} orders, {symbol_count} symbols")
            
        except Exception as e:
            self.status_label.setText(f"❌ Refresh failed: {str(e)}")
            QMessageBox.critical(self, "Refresh Failed", f"Failed to refresh from Excel:\n\n{str(e)}")
            logger.error(f"Refresh failed: {e}")
    
    def organize_by_symbol(self):
        """Organize orders by symbol for table display."""
        # Group orders by symbol
        symbol_orders = defaultdict(lambda: {'action': '', 'price': None, 'accounts': {}})
        accounts_list = []  # Preserve order from Excel
        accounts_seen = set()
        
        for order in self.all_orders:
            symbol = order.symbol
            account = order.account
            symbol_orders[symbol]['action'] = order.action
            symbol_orders[symbol]['price'] = order.current_price  # Current market price from Excel
            symbol_orders[symbol]['accounts'][account] = order.quantity
            
            # Add account to list in order of first appearance (Excel order)
            if account not in accounts_seen:
                accounts_list.append(account)
                accounts_seen.add(account)
        
        self.symbol_data = dict(symbol_orders)
        self.account_names = accounts_list  # Maintains Excel order
    
    def display_orders(self):
        """Display orders in table organized by symbol."""
        if not self.symbol_data:
            return
        
        # Block signals during initial population to avoid triggering itemChanged
        self.table.blockSignals(True)
        
        # Set up table structure
        num_symbols = len(self.symbol_data)
        num_accounts = len(self.account_names)
        
        # Columns: Include | Symbol | Buy At | Limit Price | Account1 | Account2 | ... | Action | Total Shares
        num_columns = 6 + num_accounts
        self.table.setRowCount(num_symbols)
        self.table.setColumnCount(num_columns)
        
        # Set headers with extra spacing
        headers = ['  Include  ', '  Symbol  ', '  Buy At  ', '  Limit Price  '] + [f'  {name}  ' for name in self.account_names] + ['  Action  ', '  Total Shares  ']
        self.table.setHorizontalHeaderLabels(headers)
        
        # Populate rows (preserve Excel order - no sorting)
        for row, (symbol, data) in enumerate(self.symbol_data.items()):
            # Include checkbox (styled component for consistent appearance)
            checkbox_item = StyledCheckboxItem(icon_size=28)
            self.table.setItem(row, 0, checkbox_item)
            
            # Symbol (bold, read-only)
            symbol_item = QTableWidgetItem(symbol)
            symbol_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            font = symbol_item.font()
            font.setBold(True)
            symbol_item.setFont(font)
            self.table.setItem(row, 1, symbol_item)
            
            # Buy At price (formatted as currency, green, right-aligned, read-only)
            price = data.get('price')
            if price is not None:
                price_item = QTableWidgetItem(f"${price:.2f}")
                price_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                price_item.setForeground(Qt.GlobalColor.darkGreen)
                font = price_item.font()
                font.setBold(True)
                price_item.setFont(font)
                price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, 2, price_item)
            else:
                # No price available
                price_item = QTableWidgetItem("-")
                price_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                price_item.setForeground(Qt.GlobalColor.gray)
                price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, 2, price_item)
            
            # Limit Price (editable, defaults to Buy At price)
            if price is not None:
                limit_item = QTableWidgetItem(f"{price:.2f}")
                limit_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                limit_item.setData(Qt.ItemDataRole.UserRole, price)  # Store raw value
                self.table.setItem(row, 3, limit_item)
            else:
                limit_item = QTableWidgetItem("-")
                limit_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                limit_item.setForeground(Qt.GlobalColor.gray)
                limit_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, 3, limit_item)
            
            # Note: Stop Price is not shown in UI but will be set to Buy At price for API calls
            
            # Quantities for each account (right-aligned)
            total_qty = 0
            for col_idx, account in enumerate(self.account_names):
                qty = data['accounts'].get(account, 0)
                if qty > 0:
                    qty_item = QTableWidgetItem(str(qty))
                    qty_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.table.setItem(row, 4 + col_idx, qty_item)
                    total_qty += qty
                else:
                    item = QTableWidgetItem("-")
                    item.setForeground(Qt.GlobalColor.gray)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.table.setItem(row, 4 + col_idx, item)
            
            # Action (read-only)
            action_col = 4 + num_accounts
            action_item = QTableWidgetItem(data['action'])
            action_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, action_col, action_item)
            
            # Total Shares (sum of all accounts, bold, right-aligned, read-only, last column)
            total_col = 4 + num_accounts + 1
            total_item = QTableWidgetItem(str(total_qty))
            total_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            total_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            font = total_item.font()
            font.setBold(True)
            total_item.setFont(font)
            self.table.setItem(row, total_col, total_item)
        
        # Resize columns to fit content (important after font size changes!)
        self.table.resizeColumnsToContents()
        
        # Add generous padding to all columns for breathing room
        for col in range(self.table.columnCount()):
            current_width = self.table.columnWidth(col)
            self.table.setColumnWidth(col, current_width + 40)  # Add 40px padding
        
        # Ensure minimum widths for readability
        action_col = 4 + num_accounts
        total_col = 4 + num_accounts + 1
        min_widths = {
            0: 100,  # Include checkbox column
            1: 120,  # Symbol column
            2: 100,  # Buy At price column
            3: 120,  # Limit Price column
            action_col: 100,  # Action column
            total_col: 120,  # Total Shares column (last)
        }
        for col, min_width in min_widths.items():
            if self.table.columnWidth(col) < min_width:
                self.table.setColumnWidth(col, min_width)
        
        # Account columns get minimum width too
        for col in range(4, action_col):
            if self.table.columnWidth(col) < 90:
                self.table.setColumnWidth(col, 90)
        
        # Re-enable signals now that table is populated
        self.table.blockSignals(False)
        
        # Update price columns based on current order type selection
        self.update_price_columns_state()
    
    def on_quantity_changed(self, item):
        """Recalculate total when a quantity is edited."""
        if item is None:
            return
        
        row = item.row()
        col = item.column()
        
        # Only recalculate if a quantity column was changed (columns 4 to 4+num_accounts-1)
        num_accounts = len(self.account_names)
        if col < 4 or col >= 4 + num_accounts:
            return
        
        # Validate that the new value is a valid integer
        try:
            new_value = item.text().strip()
            if new_value == "" or new_value == "-":
                # Treat empty or "-" as 0
                qty = 0
            else:
                qty = int(new_value)
                if qty < 0:
                    raise ValueError("Quantity cannot be negative")
        except ValueError:
            # Invalid input, revert to previous value or 0
            self.table.blockSignals(True)
            item.setText("0")
            self.table.blockSignals(False)
            QMessageBox.warning(self, "Invalid Input", "Quantity must be a positive integer or 0.")
            return
        
        # Recalculate the total for this row
        total_qty = 0
        for account_col in range(4, 4 + num_accounts):
            cell_item = self.table.item(row, account_col)
            if cell_item:
                cell_text = cell_item.text().strip()
                if cell_text and cell_text != "-":
                    try:
                        total_qty += int(cell_text)
                    except ValueError:
                        pass
        
        # Update the Total Shares column (last column, block signals to avoid infinite loop)
        total_col = 4 + num_accounts + 1
        total_item = self.table.item(row, total_col)
        if total_item:
            self.table.blockSignals(True)
            total_item.setText(str(total_qty))
            self.table.blockSignals(False)
    
    def submit_orders(self):
        """Submit orders to Schwab and/or eTrade based on account broker."""
        if not self.all_orders:
            QMessageBox.warning(self, "No Orders", "No orders to submit")
            return
        
        # Get only enabled symbols
        enabled_symbols = set()
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                symbol = self.table.item(row, 1).text()
                enabled_symbols.add(symbol)
        
        if not enabled_symbols:
            QMessageBox.warning(self, "No Orders", "No symbols enabled. Check at least one symbol to submit.")
            return
        
        # Filter orders to only include enabled symbols
        orders_to_submit = [order for order in self.all_orders if order.symbol in enabled_symbols]
        
        if not orders_to_submit:
            QMessageBox.warning(self, "No Orders", "No orders to submit")
            return
        
        # Get current selections from combo boxes (at submit time, not load time!)
        current_order_type = self.order_type_combo.currentText()
        current_duration = self.duration_combo.currentText()
        logger.info(f"Applying current selections: order_type='{current_order_type}', duration='{current_duration}'")
        print(f"DEBUG: At submit time - order_type='{current_order_type}', duration='{current_duration}'")
        
        # Build a map of symbol -> (buy_at_price, limit_price) from table
        symbol_prices = {}
        for row in range(self.table.rowCount()):
            symbol_item = self.table.item(row, 1)
            if symbol_item:
                symbol = symbol_item.text()
                
                # Read Buy At price from column 2 (this becomes stop_price)
                buy_at_item = self.table.item(row, 2)
                buy_at_price = None
                if buy_at_item and buy_at_item.text() not in ["-", ""]:
                    try:
                        # Remove $ if present
                        price_text = buy_at_item.text().replace('$', '').strip()
                        buy_at_price = float(price_text)
                    except ValueError:
                        logger.warning(f"Invalid buy at price for {symbol}: {buy_at_item.text()}")
                
                # Read Limit Price from column 3
                limit_item = self.table.item(row, 3)
                limit_price = None
                if limit_item and limit_item.text() not in ["-", ""]:
                    try:
                        limit_price = float(limit_item.text())
                    except ValueError:
                        logger.warning(f"Invalid limit price for {symbol}: {limit_item.text()}")
                
                symbol_prices[symbol] = (buy_at_price, limit_price)
        
        # Update all orders with current combo box selections and prices from table
        for order in orders_to_submit:
            order.order_type = current_order_type
            order.duration = current_duration
            
            # Get prices from table for this symbol
            if order.symbol in symbol_prices:
                buy_at_price, limit_price = symbol_prices[order.symbol]
                
                # Only set prices based on order type
                if current_order_type in ['LIMIT', 'STOP_LIMIT', 'LOC']:
                    order.limit_price = limit_price
                else:
                    order.limit_price = None  # Clear limit price for non-LIMIT orders
                
                if current_order_type in ['STOP', 'STOP_LIMIT', 'TRAILSTOP']:
                    order.stop_price = buy_at_price  # Stop price is the Buy At price
                else:
                    order.stop_price = None  # Clear stop price for non-STOP orders
                
                logger.info(f"Applied prices for {order.symbol}: order_type={current_order_type}, limit=${order.limit_price}, stop=${order.stop_price}")
            
            # Validate that required prices are set
            if current_order_type in ['LIMIT', 'STOP_LIMIT', 'LOC'] and not order.limit_price:
                QMessageBox.critical(
                    self,
                    "Missing Limit Price",
                    f"Cannot submit {current_order_type} order for {order.symbol} - no limit price set.\n\n"
                    "Please ensure the Limit Price column has a valid price."
                )
                return
            
            if current_order_type in ['STOP', 'STOP_LIMIT'] and not order.stop_price:
                QMessageBox.critical(
                    self,
                    "Missing Buy At Price",
                    f"Cannot submit {current_order_type} order for {order.symbol} - no Buy At price available.\n\n"
                    "The Buy At price is used as the stop price."
                )
                return
        
        # Separate orders by broker
        schwab_orders = [o for o in orders_to_submit if o.broker == "SCHWAB"]
        etrade_orders = [o for o in orders_to_submit if o.broker == "ETRADE"]
        unmapped_orders = [o for o in orders_to_submit if o.broker is None]
        
        if unmapped_orders:
            unmapped_accounts = set(o.account for o in unmapped_orders)
            QMessageBox.critical(
                self,
                "Unmapped Accounts",
                f"The following accounts are not mapped to any broker:\n{', '.join(unmapped_accounts)}\n\n"
                f"Add ACCOUNT_HASH_[NAME] or ETRADE_ACCOUNT_HASH_[NAME] to your .env file."
            )
            self.set_submit_button_enabled(True)
            return
        
        # Show summary with broker breakdown
        symbol_list = ", ".join(sorted(enabled_symbols))
        broker_summary = []
        if schwab_orders:
            broker_summary.append(f"🔷 Schwab: {len(schwab_orders)} orders")
        if etrade_orders:
            broker_summary.append(f"🟢 eTrade: {len(etrade_orders)} orders")
        
        # Confirm submission
        reply = QMessageBox.question(
            self,
            "Confirm Submission",
            f"Submit {len(orders_to_submit)} orders for {len(enabled_symbols)} symbol(s):\n"
            f"{symbol_list}\n\n"
            f"{chr(10).join(broker_summary)}\n\n"
            f"{'⚠️ PAPER TRADING MODE - Orders will be simulated' if Config.PAPER_TRADING else '⚠️ LIVE TRADING - Orders will be executed for real!'}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        try:
            self.status_label.setText("Submitting orders...")
            self.set_submit_button_enabled(False)
            
            all_results = []
            submission_errors = []
            
            # Submit Schwab orders
            if schwab_orders:
                logger.info(f"Submitting {len(schwab_orders)} orders to Schwab...")
                
                if not self.schwab_client:
                    logger.warning("No shared Schwab client found - creating new instance")
                    self.schwab_client = SchwabClient()
                    try:
                        self.schwab_client.authenticate()
                        logger.info("Schwab client authenticated successfully")
                    except Exception as e:
                        logger.error(f"Failed to authenticate Schwab client: {e}")
                        submission_errors.append(f"Schwab authentication failed: {e}")
                
                if self.schwab_client:
                    try:
                        result = self.schwab_client.submit_orders(schwab_orders)
                        if result.get('status') in ['success', 'simulated']:
                            all_results.extend(result.get('results', []))
                            logger.info(f"✓ Schwab: {len(schwab_orders)} orders submitted")
                        else:
                            error_msg = result.get('message', 'Unknown error')
                            submission_errors.append(f"Schwab: {error_msg}")
                            logger.error(f"✗ Schwab submission failed: {error_msg}")
                    except Exception as e:
                        submission_errors.append(f"Schwab: {str(e)}")
                        logger.error(f"✗ Schwab submission error: {e}")
            
            # Submit eTrade orders
            if etrade_orders:
                logger.info(f"Submitting {len(etrade_orders)} orders to eTrade...")
                
                if not self.etrade_client:
                    logger.warning("No shared eTrade client found - creating new instance")
                    self.etrade_client = ETradeClient()
                    try:
                        self.etrade_client.authenticate()
                        logger.info("eTrade client authenticated successfully")
                    except Exception as e:
                        logger.error(f"Failed to authenticate eTrade client: {e}")
                        submission_errors.append(f"eTrade authentication failed: {e}")
                
                if self.etrade_client:
                    try:
                        result = self.etrade_client.submit_orders(etrade_orders)
                        if result.get('status') in ['success', 'simulated']:
                            all_results.extend(result.get('results', []))
                            logger.info(f"✓ eTrade: {len(etrade_orders)} orders submitted")
                        else:
                            error_msg = result.get('message', 'Unknown error')
                            submission_errors.append(f"eTrade: {error_msg}")
                            logger.error(f"✗ eTrade submission failed: {error_msg}")
                    except Exception as e:
                        submission_errors.append(f"eTrade: {str(e)}")
                        logger.error(f"✗ eTrade submission error: {e}")
            
            # Check if any submissions failed
            if submission_errors and not all_results:
                # All failed
                raise Exception("\n".join(submission_errors))
            
            # Create a consolidated result object
            result = {
                'status': 'simulated' if Config.PAPER_TRADING else 'success',
                'results': all_results
            }
            
            # Check if submission failed
            if result.get('status') not in ['success', 'simulated']:
                raise Exception(result.get('message', 'Unknown error'))
            
            # Save to database with Schwab order IDs
            for order_result in result.get('results', []):
                order = order_result['order']
                schwab_order_id = order_result.get('order_id')
                
                logger.info(f"Saving order to database: {order.symbol} - order_type='{order.order_type}', duration='{order.duration}', schwab_id={schwab_order_id}")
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
                    schwab_order_id=schwab_order_id
                )
                self.db.add_order(tracked_order)
            
            # Success (possibly partial)
            success_count = len(all_results)
            success_msg = f"✓ Successfully submitted {success_count} orders"
            
            if submission_errors:
                # Partial success
                warning_msg = f"⚠️ {len(submission_errors)} broker(s) had errors:\n" + "\n".join(submission_errors)
                self.status_label.setText(f"{success_msg} (with warnings)")
                QMessageBox.warning(
                    self,
                    "Partial Success",
                    f"Successfully {'simulated' if Config.PAPER_TRADING else 'submitted'} {success_count} orders.\n\n{warning_msg}"
                )
            else:
                # Complete success
                broker_counts = []
                if schwab_orders:
                    broker_counts.append(f"🔷 {len(schwab_orders)} Schwab")
                if etrade_orders:
                    broker_counts.append(f"🟢 {len(etrade_orders)} eTrade")
                
                self.status_label.setText(success_msg)
                QMessageBox.information(
                    self,
                    "Success",
                    f"Successfully {'simulated' if Config.PAPER_TRADING else 'submitted'} {len(orders_to_submit)} orders:\n\n"
                    f"{', '.join(broker_counts)}"
                )
            
            # Emit signal
            self.orders_submitted.emit(orders_to_submit)
            
            # Clear orders
            self.all_orders = []
            self.symbol_data = {}
            self.account_names = []
            self.current_action = None
            self.table.setRowCount(0)
            self.set_submit_button_enabled(False)
            self.refresh_btn.setEnabled(False)
            self.info_label.setText("Orders submitted. Load new orders from Excel.")
            
            logger.info(f"Successfully submitted {len(orders_to_submit)} orders")
            
        except Schwab401Error as e:
            # Handle 401 authentication error
            self.status_label.setText("❌ Authentication expired")
            self.set_submit_button_enabled(True)
            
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
            self.status_label.setText(f"❌ Submission failed: {str(e)}")
            QMessageBox.critical(self, "Submission Failed", f"Failed to submit orders:\n\n{str(e)}")
            logger.error(f"Order submission failed: {e}")
            self.set_submit_button_enabled(True)

