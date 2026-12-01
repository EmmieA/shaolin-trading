"""
Buy orders submission tab - load BUY orders from Excel and submit to Schwab.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QLabel, QMessageBox, QHeaderView, QComboBox, QDialog
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from loguru import logger
import uuid

from config import Config
from src.excel_reader_matrix import ExcelMatrixReader
from src.order_builder import OrderBuilder
from src.schwab_client import SchwabClient, Schwab401Error
from src.database.db import OrderDatabase
from src.database.models import TrackedOrder, OrderStatus
from src.gui_pyqt.components import TabTitle, ChipButton, StyledCheckboxItem, StyledConfirmationDialog
from src.gui_pyqt.spacing import add_vertical_spacer
from src.gui_pyqt.orders_common import OrderTableManager, apply_order_parameters, filter_orders
import qtawesome as qta


class BuyTab(QWidget):
    """Tab for submitting BUY orders from Excel."""
    
    # Signal emitted when orders are submitted
    orders_submitted = pyqtSignal(list)
    
    def __init__(self, db: OrderDatabase, schwab_client=None, main_window=None):
        """
        Initialize buy tab.
        
        Args:
            db: OrderDatabase instance
            schwab_client: Shared SchwabClient instance (optional)
            main_window: Reference to MainWindow for 401 handling (optional)
        """
        super().__init__()
        self.db = db
        self.schwab_client = schwab_client  # Use shared client if provided
        self.main_window = main_window  # For 401 error handling
        self.all_orders = []  # All orders from Excel
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Header (using reusable TabTitle component)
        header = TabTitle("Submit BUY Orders from Excel")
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
        self.load_buy_btn.clicked.connect(self.load_from_excel)
        button_layout.addWidget(self.load_buy_btn)
        
        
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
        self.info_label = QLabel("Click 'Load BUY Orders' to read from Excel")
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
        Load BUY orders from Excel.
        
        Reads from the TradingInterface sheet and shows all symbols with non-zero quantities.
        Ignores the SELL marker column (column O).
        """
        try:
            self.status_label.setText("Loading BUY orders from Excel...")
            
            # Get selected order type and duration (for building orders from Excel)
            order_type = self.order_type_combo.currentText()
            duration = self.duration_combo.currentText()
            
            # Read from Excel (same sheet used for BUY and SELL)
            reader = ExcelMatrixReader()
            sheet_name = Config.EXCEL_SHEET_NAME_BUY
            
            excel_data = reader.read_order_data(
                sheet_name=sheet_name,
                action="BUY",
                order_type=order_type,
                duration=duration
            )
            
            # Filter out symbols marked for SELL (column O has "X")
            # This prevents accidentally buying something that's marked for selling
            sell_markers = excel_data.get('sell_markers', {})
            if sell_markers:
                # Get symbols marked for SELL
                symbols_to_exclude = {symbol for symbol, has_marker in sell_markers.items() if has_marker}
                
                if symbols_to_exclude:
                    logger.info(f"Excluding {len(symbols_to_exclude)} symbols marked for SELL from BUY tab: {', '.join(sorted(symbols_to_exclude))}")
                    
                    # Filter out orders for symbols marked for SELL
                    indices_to_keep = [
                        i for i in range(len(excel_data['accounts']))
                        if excel_data['symbols'][i] not in symbols_to_exclude
                    ]
                    
                    # Get symbols we want to KEEP (inverse of symbols_to_exclude)
                    symbols_to_keep = set(excel_data['symbols'][i] for i in indices_to_keep)
                    
                    # Rebuild excel_data without the excluded symbols
                    for key in excel_data:
                        if isinstance(excel_data[key], list):
                            excel_data[key] = [excel_data[key][i] for i in indices_to_keep]
                        elif key == 'sell_markers' and isinstance(excel_data[key], dict):
                            # Also filter the sell_markers dict to only include kept symbols
                            excel_data[key] = {k: v for k, v in excel_data[key].items() if k in symbols_to_keep}
            
            # Build orders
            self.all_orders = OrderBuilder.build_orders(excel_data)
            
            if not self.all_orders:
                self.info_label.setText("No orders found in Excel")
                self.set_submit_button_enabled(False)
                self.refresh_btn.setEnabled(False)
                self.table.setRowCount(0)  # Clear the table
                self.status_label.setText("No orders to display")
                
                # Show informational dialog
                QMessageBox.information(
                    self,
                    "No Orders in Excel",
                    "No BUY orders found in the Excel sheet.\n\n"
                    "This is normal if:\n"
                    "• All quantities are zero\n"
                    "• The sheet is empty\n"
                    "• You're not trading this symbol today\n\n"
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
            self.info_label.setText(f"Loaded {len(self.all_orders)} BUY orders ({symbol_count} symbols) from Excel")
            self.status_label.setText("✓ Ready to submit orders")
            self.set_submit_button_enabled(True)
            self.refresh_btn.setEnabled(True)
            
            logger.info(f"Loaded {len(self.all_orders)} BUY orders from Excel")
            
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
            sheet_name = Config.EXCEL_SHEET_NAME_BUY
            
            logger.info(f"Reading sheet: {sheet_name}")
            excel_data = reader.read_order_data(
                sheet_name=sheet_name,
                action="BUY",
                order_type=order_type,
                duration=duration
            )
            
            logger.info(f"Read {len(excel_data.get('accounts', []))} raw orders from Excel")
            
            # Filter out symbols marked for SELL (column O has "X")
            sell_markers = excel_data.get('sell_markers', {})
            if sell_markers:
                symbols_to_exclude = {symbol for symbol, has_marker in sell_markers.items() if has_marker}
                
                if symbols_to_exclude:
                    logger.info(f"Excluding {len(symbols_to_exclude)} symbols marked for SELL: {', '.join(sorted(symbols_to_exclude))}")
                    
                    # Filter out orders for symbols marked for SELL
                    indices_to_keep = [
                        i for i in range(len(excel_data['accounts']))
                        if excel_data['symbols'][i] not in symbols_to_exclude
                    ]
                    
                    # Get symbols we want to KEEP (inverse of symbols_to_exclude)
                    symbols_to_keep = set(excel_data['symbols'][i] for i in indices_to_keep)
                    
                    # Rebuild excel_data without the excluded symbols
                    for key in excel_data:
                        if isinstance(excel_data[key], list):
                            excel_data[key] = [excel_data[key][i] for i in indices_to_keep]
                        elif key == 'sell_markers' and isinstance(excel_data[key], dict):
                            # Also filter the sell_markers dict to only include kept symbols
                            excel_data[key] = {k: v for k, v in excel_data[key].items() if k in symbols_to_keep}
            
            # Rebuild orders (this filters out zero quantities)
            self.status_label.setText("Validating orders...")
            logger.info("Building and validating orders...")
            self.all_orders = OrderBuilder.build_orders(excel_data)
            
            logger.info(f"Built {len(self.all_orders)} valid orders (zero quantities filtered out)")
            
            if not self.all_orders:
                self.status_label.setText("No orders to display")
                self.info_label.setText("No orders found in Excel")
                QMessageBox.information(
                    self, 
                    "No Orders in Excel", 
                    "No BUY orders found in Excel after refresh.\n\n"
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
        """Submit BUY orders to Schwab."""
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
            f"Submit {order_count} BUY orders for {len(submit_symbols)} symbols:\n"
            f"{symbol_list}\n\n"
            f"{excluded_note}"
            f"Schwab: {order_count} orders\n\n"
            f"{'⚠️ PAPER TRADING MODE - Orders will be simulated' if Config.PAPER_TRADING else '⚠️ LIVE TRADING - Orders will be executed for real!'}"
        )
        
        dialog = StyledConfirmationDialog(
            parent=self,
            message=message,
            submit_text="Send It!",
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

