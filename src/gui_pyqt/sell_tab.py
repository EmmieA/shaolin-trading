"""
Sell orders submission tab - load SELL orders from Excel and submit to Schwab.

This tab handles SELL orders from the same TradingInterface sheet as BUY orders.
The key difference is that it filters symbols based on the SELL marker column.

Key features:
- Reads from the same sheet as BUY tab (TradingInterface)
- Filters symbols: only shows those with "X" in CELL_SELL_MARKER column (e.g., column O)
- Uses same quantities from the sheet (will be used in sell business logic)
- May involve Schwab API calls to validate positions - TO BE IMPLEMENTED
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QLabel, QMessageBox, QHeaderView, QComboBox, QDialog
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QColor
from loguru import logger
import uuid

from config import Config
from src.user_settings import get_control_account, find_control_key, drop_symbol_rows
from src.excel_reader_matrix import ExcelMatrixReader
from src.order_builder import OrderBuilder
from src.schwab_client import SchwabClient, Schwab401Error
from src.database.db import OrderDatabase
from src.database.models import TrackedOrder, OrderStatus
from src.gui_pyqt.components import TabTitle, ChipButton, StyledCheckboxItem, StyledConfirmationDialog
from src.gui_pyqt.spacing import add_vertical_spacer
from src.gui_pyqt.orders_common import OrderTableManager, apply_order_parameters, filter_orders
import qtawesome as qta


class SellTab(QWidget):
    """Tab for submitting SELL orders from Excel."""
    
    # Signal emitted when orders are submitted
    orders_submitted = pyqtSignal(list)
    
    def __init__(self, db: OrderDatabase, schwab_client=None, main_window=None):
        """
        Initialize sell tab.
        
        Args:
            db: OrderDatabase instance
            schwab_client: Shared SchwabClient instance (optional)
            main_window: Reference to MainWindow for 401 handling (optional)
        """
        super().__init__()
        self.db = db
        self.schwab_client = schwab_client  # Use shared client if provided
        self.main_window = main_window  # For 401 error handling
        self.skipped_symbols = []  # Marked symbols the last SELL load skipped (control account had no quantity)
        self.all_orders = []  # All orders from Excel
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Header (using reusable TabTitle component)
        header = TabTitle("Submit SELL Orders from Excel")
        layout.addWidget(header)
        
        # Action buttons (using reusable ChipButton component)
        button_layout = QHBoxLayout()
        
        # Load SELL chip
        self.load_sell_btn = ChipButton(
            text="Load Sell Orders",
            icon="mdi6.run-fast",
            color="#F42F21",
            icon_size=24
        )
        self.load_sell_btn.clicked.connect(self.load_from_excel)
        button_layout.addWidget(self.load_sell_btn)
                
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
        # Style respects enabled/disabled states - using red theme for SELL
        self.submit_btn.setStyleSheet("""
            QPushButton {
                background-color: #F42F21;
                color: white;
                padding: 10px;
                font-weight: bold;
                border-radius: 8px;
                border: none;  /* Remove theme border */
            }
            QPushButton:hover {
                background-color: #d62916;
                border: none;
            }
            QPushButton:pressed {
                background-color: #b82212;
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
        self.info_label = QLabel("Click 'Load SELL Orders' to read from Excel")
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
        
        # Initialize table manager (shared logic)
        self.table_manager = OrderTableManager(self.table)
        
        # Status label
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
    
    def update_price_columns_state(self):
        """Update Limit Price column based on selected Order Type."""
        if not hasattr(self, 'table_manager'):
            return
        order_type = self.order_type_combo.currentText()
        self.table_manager.update_price_columns_state(order_type)
    
    def set_submit_button_enabled(self, enabled: bool):
        """Enable or disable submit button with appropriate icon color."""
        self.submit_btn.setEnabled(enabled)
        if enabled:
            self.submit_btn.setIcon(qta.icon('mdi6.send', color='white'))
        else:
            self.submit_btn.setIcon(qta.icon('mdi6.send', color='gray'))
    
    def load_from_excel(self):
        """
        Load SELL orders from Excel with ORO-based position logic.
        
        Workflow:
        1. Read from TradingInterface sheet
        2. Filter to symbols with "X" in SELL marker column
        3. For each symbol:
           - Compare ORO Excel quantity to ORO Schwab position
           - If ORO Excel == ORO Schwab: SELL ALL (get positions from Schwab)
           - If ORO Excel < ORO Schwab: SELL PARTIAL (use Excel quantities)
           - If ORO Excel > ORO Schwab: ERROR (stop everything)
        """
        try:
            self.status_label.setText("Loading SELL orders from Excel...")
            
            # Get selected order type and duration (for building orders from Excel)
            order_type = self.order_type_combo.currentText()
            duration = self.duration_combo.currentText()
            
            # Read from Excel (same sheet as BUY, but will be filtered by SELL marker)
            reader = ExcelMatrixReader()
            sheet_name = Config.EXCEL_SHEET_NAME_SELL
            
            self.status_label.setText("Reading Excel data...")
            excel_data = reader.read_order_data(
                sheet_name=sheet_name,
                action="SELL",
                order_type=order_type,
                duration=duration
            )
            
            # Extract sell_markers from excel_data
            sell_markers = excel_data.get('sell_markers', {})
            
            # Filter to only symbols marked for selling
            self.status_label.setText("Filtering symbols marked for SELL...")
            symbols_to_sell = [symbol for symbol, has_marker in sell_markers.items() if has_marker]
            
            if not symbols_to_sell:
                self.info_label.setText("No symbols marked for SELL (no 'X' in SELL column)")
                self.set_submit_button_enabled(False)
                self.refresh_btn.setEnabled(False)
                self.table.setRowCount(0)
                self.status_label.setText("No symbols to sell")
                
                QMessageBox.information(
                    self,
                    "No SELL Markers Found",
                    "No symbols are marked for selling in the Excel sheet.\n\n"
                    "To sell a symbol:\n"
                    "• Put 'X' in the SELL column (column O) for that symbol\n"
                    "• Ensure quantities are set for the accounts\n"
                    "• Reload this tab"
                )
                return
            
            logger.info(f"Found {len(symbols_to_sell)} symbols marked for SELL: {', '.join(symbols_to_sell)}")
            
            # Apply ORO-based position logic
            self.status_label.setText(f"Applying {get_control_account()} position logic...")
            excel_data = self._apply_oro_logic(excel_data, symbols_to_sell)
            
            # Filter excel_data to ONLY include symbols marked for selling
            # (excel_data contains ALL symbols from spreadsheet, we need to filter it)
            filtered_indices = []
            for i, symbol in enumerate(excel_data['symbols']):
                if symbol in symbols_to_sell:
                    filtered_indices.append(i)
            
            # Create filtered excel_data with only symbols_to_sell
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
                'sell_markers': {k: v for k, v in excel_data['sell_markers'].items() if k in symbols_to_sell}
            }
            
            logger.info(f"Filtered to {len(filtered_indices)} orders for {len(symbols_to_sell)} symbols")
            
            # Build orders from the filtered excel_data
            self.all_orders = OrderBuilder.build_orders(filtered_excel_data)
            
            if not self.all_orders:
                self.info_label.setText(
                    "No orders created: control account has no quantity for the marked symbols"
                    if self.skipped_symbols else "No orders found in Excel"
                )
                self.set_submit_button_enabled(False)
                self.refresh_btn.setEnabled(False)
                self.table.setRowCount(0)  # Clear the table
                self.status_label.setText("No orders to display")
                
                # The "Symbols Skipped" dialog already explained why; don't add a misleading one
                if self.skipped_symbols:
                    return
                
                # Show informational dialog
                QMessageBox.information(
                    self,
                    "No Orders in Excel",
                    "No SELL orders found in the Excel sheet.\n\n"
                    "This is normal if:\n"
                    "• All quantities are zero\n"
                    "• The sheet is empty\n"
                    "• No symbols are marked for selling\n\n"
                    "The table will remain empty until you add data to Excel."
                )
                return
            
            # Organize and display using table manager
            self.table_manager.reset_account_exclusions()  # Fresh load: all accounts included
            self.table_manager.organize_by_symbol(self.all_orders)
            self.table_manager.display_orders()
            
            # Update price column states based on current selection
            self.update_price_columns_state()
            
            symbol_count = len(self.table_manager.symbol_data)
            self.info_label.setText(f"Loaded {len(self.all_orders)} SELL orders ({symbol_count} symbols) from Excel")
            self.status_label.setText("✓ Ready to submit orders")
            self.set_submit_button_enabled(True)
            self.refresh_btn.setEnabled(True)
            
            logger.info(f"Loaded {len(self.all_orders)} SELL orders from Excel")
            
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
        try:
            self.status_label.setText("Refreshing from Excel...")
            logger.info("Starting refresh from Excel...")
            
            # Save current checkbox states
            enabled_symbols, all_current_symbols = self.table_manager.save_checkbox_states()
            logger.info(f"Saved {len(enabled_symbols)} enabled symbols from {len(all_current_symbols)} total")
            
            # Get selected order type and duration
            order_type = self.order_type_combo.currentText()
            duration = self.duration_combo.currentText()
            
            # Re-read from Excel (create fresh reader each time)
            # Note: Both BUY and SELL use the same TradingInterface sheet
            self.status_label.setText("Reading Excel file...")
            logger.info("Creating Excel reader...")
            reader = ExcelMatrixReader()
            sheet_name = Config.EXCEL_SHEET_NAME_SELL
            
            logger.info(f"Reading sheet: {sheet_name}")
            excel_data = reader.read_order_data(
                sheet_name=sheet_name,
                action="SELL",
                order_type=order_type,
                duration=duration
            )
            
            logger.info(f"Read {len(excel_data.get('accounts', []))} raw orders from Excel")
            
            # Extract sell_markers and filter
            sell_markers = excel_data.get('sell_markers', {})
            symbols_to_sell = [symbol for symbol, has_marker in sell_markers.items() if has_marker]
            
            if not symbols_to_sell:
                self.status_label.setText("No symbols to sell")
                self.info_label.setText("No symbols marked for SELL")
                QMessageBox.information(
                    self, 
                    "No SELL Markers", 
                    "No symbols marked for selling after refresh.\n\n"
                    "Put 'X' in the SELL column for symbols you want to sell."
                )
                self.table.setRowCount(0)
                self.set_submit_button_enabled(False)
                self.refresh_btn.setEnabled(False)
                return
            
            # Apply ORO-based position logic
            self.status_label.setText(f"Applying {get_control_account()} position logic...")
            excel_data = self._apply_oro_logic(excel_data, symbols_to_sell)
            
            # Filter excel_data to ONLY include symbols marked for selling
            filtered_indices = []
            for i, symbol in enumerate(excel_data['symbols']):
                if symbol in symbols_to_sell:
                    filtered_indices.append(i)
            
            # Create filtered excel_data with only symbols_to_sell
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
                'sell_markers': {k: v for k, v in excel_data['sell_markers'].items() if k in symbols_to_sell}
            }
            
            logger.info(f"Filtered to {len(filtered_indices)} orders for {len(symbols_to_sell)} symbols")
            
            # Rebuild orders (this filters out zero quantities)
            self.status_label.setText("Validating orders...")
            logger.info("Building and validating orders...")
            self.all_orders = OrderBuilder.build_orders(filtered_excel_data)
            
            logger.info(f"Built {len(self.all_orders)} valid orders (zero quantities filtered out)")
            
            if not self.all_orders:
                self.status_label.setText("No orders to display")
                self.info_label.setText(
                    "No orders created: control account has no quantity for the marked symbols"
                    if self.skipped_symbols else "No orders found in Excel"
                )
                if self.skipped_symbols:
                    # The "Symbols Skipped" dialog already explained why
                    self.table.setRowCount(0)
                    self.set_submit_button_enabled(False)
                    self.refresh_btn.setEnabled(False)
                    return
                QMessageBox.information(
                    self, 
                    "No Orders in Excel", 
                    "No SELL orders found in Excel after refresh.\n\n"
                    "This is normal if:\n"
                    "• All quantities are zero\n"
                    "• The sheet is empty\n"
                    "• Excel cells contain errors\n\n"
                    "The table will remain empty until you add data to Excel."
                )
                # Clear the table
                self.table.setRowCount(0)
                self.set_submit_button_enabled(False)
                self.refresh_btn.setEnabled(False)
                return
            
            # Reorganize and display
            self.status_label.setText("Organizing data...")
            logger.info("Organizing orders by symbol...")
            self.table_manager.organize_by_symbol(self.all_orders)
            
            self.status_label.setText("Updating display...")
            logger.info("Displaying orders in table...")
            self.table_manager.display_orders()
            
            # Update price column states
            self.update_price_columns_state()
            
            # Restore checkbox states
            self.status_label.setText("Restoring selections...")
            logger.info("Restoring checkbox states...")
            symbols_removed, symbols_added = self.table_manager.restore_checkbox_states(enabled_symbols, all_current_symbols)
            
            # Log changes
            if symbols_removed:
                logger.info(f"Symbols removed (zero quantities): {', '.join(sorted(symbols_removed))}")
            if symbols_added:
                logger.info(f"Symbols added: {', '.join(sorted(symbols_added))}")
            
            symbol_count = len(self.table_manager.symbol_data)
            removed_count = len(symbols_removed)
            added_count = len(symbols_added)
            
            info_parts = [f"Refreshed {len(self.all_orders)} orders ({symbol_count} symbols)"]
            if removed_count > 0:
                info_parts.append(f"{removed_count} symbols removed (zero quantities)")
            if added_count > 0:
                info_parts.append(f"{added_count} symbols added")
            
            self.info_label.setText(" | ".join(info_parts))
            self.status_label.setText("✓ Refreshed - Ready to submit")
            
            logger.info(f"Refresh complete: {len(self.all_orders)} orders, {symbol_count} symbols")
            
        except Exception as e:
            self.status_label.setText(f"❌ Refresh failed: {str(e)}")
            QMessageBox.critical(self, "Refresh Failed", f"Failed to refresh from Excel:\n\n{str(e)}")
            logger.error(f"Refresh failed: {e}")
    
    def _apply_oro_logic(self, excel_data: dict, symbols_to_sell: list) -> dict:
        """
        Apply ORO-based position logic for sell orders.
        
        ORO account is the control signal:
        - ORO Excel == ORO Schwab: Replace ALL account quantities with Schwab positions (SELL ALL)
        - ORO Excel < ORO Schwab: Keep Excel quantities as-is (SELL PARTIAL)
        - ORO Excel > ORO Schwab: ERROR - stop everything
        
        Args:
            excel_data: Dictionary from ExcelMatrixReader
            symbols_to_sell: List of symbols marked with "X" in SELL column
        
        Returns:
            Modified excel_data with quantities updated according to ORO logic
        
        Raises:
            ValueError: If ORO Excel > ORO Schwab (trying to sell more than owned)
        """
        # Build a map of existing data by (account, symbol) for easy lookup
        existing_map = {}
        for i, account in enumerate(excel_data['accounts']):
            symbol = excel_data['symbols'][i]
            key = (account, symbol)
            existing_map[key] = {
                'index': i,
                'quantity': excel_data['quantities'][i],
                'current_price': excel_data['current_prices'][i],
                'broker': excel_data['brokers'][i]
            }
        
        # Get unique account names
        all_accounts = list(set(excel_data['accounts']))

        # Control account chosen in Settings (read once per load so it can't change mid-run)
        control_setting = get_control_account()
        skipped_symbols = []  # marked symbols with no control-account quantity in Excel
        self.skipped_symbols = skipped_symbols
        
        # For each symbol marked for selling
        for symbol in symbols_to_sell:
            self.status_label.setText(f"Checking {symbol} positions...")
            logger.info(f"Processing SELL logic for {symbol}")
            
            # Get ORO quantity from Excel
            control_name = find_control_key({a for a, _ in existing_map}, control_setting) or control_setting
            control_key = (control_name, symbol)
            if control_key not in existing_map:
                # Control account has no (or zero) quantity: create NO orders for this symbol
                logger.warning(
                    f"{control_name} has no Excel quantity for {symbol}; "
                    f"no SELL orders will be created for any account"
                )
                # Rows are dropped after the loop: existing_map holds row indexes that a
                # mid-loop deletion would shift.
                skipped_symbols.append(symbol)
                continue
            
            control_excel_qty = existing_map[control_key]['quantity']
            logger.info(f"{symbol}: {control_name} Excel quantity = {control_excel_qty}")
            
            # Get Schwab positions for this symbol across all accounts
            if not self.schwab_client:
                logger.error("No Schwab client available, cannot get positions")
                QMessageBox.critical(
                    self,
                    "No Schwab Connection",
                    "Schwab client not available. Please restart the application or re-authenticate in Settings."
                )
                raise Exception("Schwab client not available")
            
            # Check if client is actually initialized (has client property)
            if not hasattr(self.schwab_client, 'client') or not self.schwab_client.client:
                logger.error("Schwab client exists but not authenticated (client.client is None)")
                QMessageBox.critical(
                    self,
                    "Authentication Required",
                    "Schwab client is not authenticated.\n\n"
                    "This can happen if:\n"
                    "• The app started with an expired token\n"
                    "• Token refresh failed during startup\n\n"
                    "Please go to Settings tab and re-authenticate with Schwab."
                )
                raise Exception("Schwab client not authenticated")
            
            try:
                positions = self.schwab_client.get_positions_for_symbol(symbol, all_accounts)
            except Exception as e:
                logger.error(f"Failed to get positions for {symbol}: {e}")
                QMessageBox.critical(
                    self,
                    "Position Retrieval Failed",
                    f"Failed to get Schwab positions for {symbol}:\n\n{str(e)}\n\n"
                    "Cannot proceed with SELL orders."
                )
                raise
            
            control_schwab_qty = positions.get(control_name, 0)
            logger.info(f"{symbol}: {control_name} Schwab position = {control_schwab_qty}")
            
            # Apply ORO logic
            if control_excel_qty > control_schwab_qty:
                # ERROR: Trying to sell more than owned
                error_msg = (
                    f"SELL ORDER ERROR for <b>{symbol}</b>:<br><br>"
                    f"{control_name} Excel quantity ({control_excel_qty}) is GREATER THAN "
                    f"{control_name} Schwab position ({control_schwab_qty}).<br><br>"
                    f"You cannot sell more shares than you own.<br><br>"
                    f"Please correct the Excel sheet and try again."
                )
                logger.error(f"{control_name} Excel ({control_excel_qty}) > {control_name} Schwab ({control_schwab_qty}) for {symbol}")
                QMessageBox.critical(
                    self,
                    "Invalid SELL Quantity",
                    error_msg
                )
                raise ValueError(f"{control_name} Excel ({control_excel_qty}) > {control_name} Schwab ({control_schwab_qty}) for {symbol}")
            
            elif control_excel_qty == control_schwab_qty:
                # SELL ALL: Replace quantities with Schwab positions for all accounts
                logger.info(f"{symbol}: {control_name} Excel == {control_name} Schwab ({control_excel_qty}) → SELL ALL positions")
                
                for account in all_accounts:
                    schwab_qty = positions.get(account, 0)
                    
                    if schwab_qty == 0:
                        # Skip accounts with no position
                        logger.debug(f"{symbol}/{account}: No Schwab position, skipping")
                        continue
                    
                    key = (account, symbol)
                    if key in existing_map:
                        # Update existing order quantity
                        idx = existing_map[key]['index']
                        excel_data['quantities'][idx] = schwab_qty
                        logger.info(f"{symbol}/{account}: Updated quantity to {schwab_qty} (from Schwab)")
                    else:
                        # Add new order for this account (it exists in Schwab but not Excel)
                        excel_data['accounts'].append(account)
                        excel_data['symbols'].append(symbol)
                        excel_data['quantities'].append(schwab_qty)
                        excel_data['actions'].append("SELL")
                        excel_data['order_types'].append(excel_data['order_types'][0] if excel_data['order_types'] else "MARKET")
                        # Same prices as the control account's row for this symbol
                        control_idx = existing_map[control_key]['index']
                        excel_data['limit_prices'].append(excel_data['limit_prices'][control_idx])
                        excel_data['stop_prices'].append(excel_data['stop_prices'][control_idx])
                        excel_data['durations'].append(excel_data['durations'][0] if excel_data['durations'] else "DAY")
                        excel_data['current_prices'].append(existing_map[control_key]['current_price'])
                        excel_data['brokers'].append("SCHWAB")
                        logger.info(f"{symbol}/{account}: Added new order with quantity {schwab_qty} (from Schwab)")
            
            else:  # control_excel_qty < control_schwab_qty
                # SELL PARTIAL: Keep Excel quantities as-is
                logger.info(f"{symbol}: {control_name} Excel ({control_excel_qty}) < {control_name} Schwab ({control_schwab_qty}) → SELL PARTIAL (use Excel quantities)")
                # No changes needed - keep Excel values
        
        for symbol in skipped_symbols:
            drop_symbol_rows(excel_data, symbol)
        
        if skipped_symbols:
            QMessageBox.warning(
                self,
                "Symbols Skipped",
                f"No SELL orders were created for: <b>{', '.join(skipped_symbols)}</b><br><br>"
                f"The control account (<b>{control_setting}</b>) has a blank or zero quantity "
                f"for {'this symbol' if len(skipped_symbols) == 1 else 'these symbols'} in Excel, "
                f"so it can't be used to decide the sell quantities.<br><br>"
                f"If this is unexpected, check the SELL Control Account in Settings."
            )
        
        return excel_data
    
    def on_quantity_changed(self, item):
        """Recalculate total when a quantity is edited."""
        if item is None:
            return
        
        row = item.row()
        col = item.column()
        
        # Only recalculate if a quantity column was changed (columns 4 to 4+num_accounts-1)
        num_accounts = len(self.table_manager.account_names)
        if col < 4 or col >= 4 + num_accounts:
            return
        
        # Validate that the new value is a valid integer
        try:
            qty = self.table_manager.validate_quantity_input(item.text())
        except ValueError:
            # Invalid input, revert to previous value or 0
            self.table.blockSignals(True)
            item.setText("0")
            self.table.blockSignals(False)
            QMessageBox.warning(self, "Invalid Input", "Quantity must be a positive integer or 0.")
            return
        
        # Recalculate the total for this row
        self.table_manager.recalculate_total(row)
    
    def submit_orders(self):
        """Submit SELL orders to Schwab."""
        if not self.all_orders:
            QMessageBox.warning(self, "No Orders", "No orders to submit")
            return
        
        # Get only enabled symbols
        enabled_symbols = self.table_manager.get_enabled_symbols()
        
        if not enabled_symbols:
            QMessageBox.warning(self, "No Orders", "No symbols enabled. Check at least one symbol to submit.")
            return
        
        # Filter orders to only include enabled symbols
        # (and drop accounts unchecked in the column headers)
        excluded_accounts = self.table_manager.get_excluded_accounts()
        orders_to_submit = filter_orders(self.all_orders, enabled_symbols, excluded_accounts)
        
        if not orders_to_submit:
            QMessageBox.warning(
                self, "No Orders",
                "No orders to submit. All accounts for the checked symbols are excluded."
                if excluded_accounts else "No orders to submit"
            )
            return
        
        # Get current selections from combo boxes (at submit time, not load time!)
        current_order_type = self.order_type_combo.currentText()
        current_duration = self.duration_combo.currentText()
        logger.info(f"Applying current selections: order_type='{current_order_type}', duration='{current_duration}'")
        
        # Get symbol prices from table
        symbol_prices = self.table_manager.get_symbol_prices()
        
        # Apply order parameters and validate
        orders_to_submit, validation_errors = apply_order_parameters(
            orders_to_submit, current_order_type, current_duration, symbol_prices
        )
        
        if validation_errors:
            QMessageBox.critical(
                self,
                "Order Validation Failed",
                "\n\n".join(validation_errors)
            )
            return
        
        # Check for unmapped accounts
        unmapped_orders = [o for o in orders_to_submit if o.broker is None]
        
        if unmapped_orders:
            unmapped_accounts = set(o.account for o in unmapped_orders)
            QMessageBox.critical(
                self,
                "Unmapped Accounts",
                f"The following accounts are not mapped to Schwab:\n{', '.join(unmapped_accounts)}\n\n"
                f"Add ACCOUNT_HASH_[NAME] to your .env file."
            )
            self.set_submit_button_enabled(True)
            return
        
        # Show summary
        submit_symbols = {o.symbol for o in orders_to_submit}
        symbol_list = ", ".join(sorted(submit_symbols))
        order_count = len(orders_to_submit)
        excluded_note = (
            f"Excluding accounts: {', '.join(sorted(excluded_accounts))}\n\n"
            if excluded_accounts else ""
        )
        
        # Confirm submission
        message = (
            f"Submit {order_count} SELL orders for {len(submit_symbols)} symbols:\n"
            f"{symbol_list}\n\n"
            f"{excluded_note}"
            f"Schwab: {order_count} orders\n\n"
            f"{'⚠️ PAPER TRADING MODE - Orders will be simulated' if Config.PAPER_TRADING else '⚠️ LIVE TRADING - Orders will be executed for real!'}"
        )
        
        dialog = StyledConfirmationDialog(
            parent=self,
            message=message,
            is_paper_trading=Config.PAPER_TRADING
        )
        
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        
        try:
            self.status_label.setText("Submitting orders...")
            self.set_submit_button_enabled(False)
            
            all_results = []
            submission_errors = []
            
            # Submit orders to Schwab
            logger.info(f"Submitting {len(orders_to_submit)} orders to Schwab...")
            
            if not self.schwab_client:
                error_msg = "Schwab client not available. Please restart the application or re-authenticate in Settings."
                logger.error(error_msg)
                QMessageBox.critical(
                    self,
                    "Schwab Client Not Available",
                    error_msg
                )
                self.set_submit_button_enabled(True)
                return
            
            if self.schwab_client:
                try:
                    result = self.schwab_client.submit_orders(orders_to_submit)
                    if result.get('status') in ['success', 'simulated']:
                        all_results.extend(result.get('results', []))
                        logger.info(f"✓ Schwab: {len(orders_to_submit)} orders submitted")
                    else:
                        error_msg = result.get('message', 'Unknown error')
                        submission_errors.append(f"Schwab: {error_msg}")
                        logger.error(f"✗ Schwab submission failed: {error_msg}")
                except Exception as e:
                    submission_errors.append(f"Schwab: {str(e)}")
                    logger.error(f"✗ Schwab submission error: {e}")
            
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
            
            # Generate a batch_id for this submission - all orders in this batch share the same ID
            batch_id = str(uuid.uuid4())
            logger.info(f"Generated batch_id for this submission: {batch_id}")
            
            # Save to database with Schwab order IDs
            for order_result in result.get('results', []):
                order = order_result['order']
                schwab_order_id = order_result.get('order_id')
                
                logger.info(f"Saving order to database: {order.symbol} - order_type='{order.order_type}', duration='{order.duration}', schwab_id={schwab_order_id}, batch={batch_id}")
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
                    batch_id=batch_id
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
                self.status_label.setText(success_msg)
                QMessageBox.information(
                    self,
                    "Success",
                    f"Successfully {'simulated' if Config.PAPER_TRADING else 'submitted'} {len(orders_to_submit)} orders to Schwab"
                )
            
            # Emit signal
            self.orders_submitted.emit(orders_to_submit)
            
            # Clear orders
            self.all_orders = []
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

