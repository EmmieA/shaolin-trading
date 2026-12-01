"""
Shared functionality for order submission tabs (BUY and SELL).
Contains common table display logic and helper functions.
"""
from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QStyledItemDelegate, QStyle
from PyQt6.QtCore import Qt, QSize, QRect
from PyQt6.QtGui import QColor
from loguru import logger
from collections import defaultdict
import qtawesome as qta

from src.gui_pyqt.components import StyledCheckboxItem


def filter_orders(orders, enabled_symbols, excluded_accounts=()):
    """
    Keep only orders whose symbol is checked AND whose account is not excluded.

    Args:
        orders: List of Order objects
        enabled_symbols: Set of symbols checked in the Include column
        excluded_accounts: Accounts unchecked in the column header
    """
    excluded = set(excluded_accounts)
    return [
        o for o in orders
        if o.symbol in enabled_symbols and o.account not in excluded
    ]


class NoFocusRectDelegate(QStyledItemDelegate):
    """
    Delegate for the Include checkbox column: never draws the current-cell focus
    indicator. The checkbox cell has no text, so Qt drew that indicator as a stray
    dark bar next to the checkbox on the last-clicked row.
    """
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.state &= ~QStyle.StateFlag.State_HasFocus


ACCOUNT_CHECK_ROLE = Qt.ItemDataRole.UserRole  # header item data: True = account included


class AccountHeaderView(QHeaderView):
    """
    Horizontal header that draws an include/exclude checkbox at the RIGHT edge of
    account sections. (Qt always draws a header item's icon on the left, so the
    checkbox is painted here instead.) Sections without ACCOUNT_CHECK_ROLE data are
    drawn normally.
    """
    ICON_SIZE = 22   # px
    ICON_GAP = 10    # px between the section's right edge and the icon / text

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setSectionsClickable(True)
        self.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

    def _included(self, logical_index):
        """True/False for account sections, None for all other sections."""
        model = self.model()
        if model is None:
            return None
        return model.headerData(logical_index, Qt.Orientation.Horizontal, ACCOUNT_CHECK_ROLE)

    def sectionSizeFromContents(self, logical_index):
        size = super().sectionSizeFromContents(logical_index)
        if self._included(logical_index) is not None:
            size.setWidth(size.width() + self.ICON_SIZE + self.ICON_GAP)
        return size

    def paintSection(self, painter, rect, logical_index):
        super().paintSection(painter, rect, logical_index)
        included = self._included(logical_index)
        if included is None:
            return
        if included:
            icon = qta.icon('mdi6.checkbox-marked', color='#28a745')
        else:
            icon = qta.icon('mdi6.checkbox-blank-outline', color='#6c757d')
        icon_rect = QRect(
            rect.right() - self.ICON_GAP - self.ICON_SIZE + 1,
            rect.top() + (rect.height() - self.ICON_SIZE) // 2,
            self.ICON_SIZE, self.ICON_SIZE,
        )
        icon.paint(painter, icon_rect)


class OrderTableManager:
    """
    Manages the order table display and interactions.
    Can be used by both BUY and SELL tabs.
    """
    
    def __init__(self, table: QTableWidget):
        """
        Initialize table manager.
        
        Args:
            table: QTableWidget instance to manage
        """
        self.table = table
        self.symbol_data = {}  # Organized by symbol
        self.account_names = []  # List of account names
        self.excluded_accounts = set()  # Accounts unchecked in the column header
        # Header that draws the account checkboxes on the right; click toggles the account
        self.table.setHorizontalHeader(AccountHeaderView(self.table))
        self.table.horizontalHeader().sectionClicked.connect(self.toggle_account_column)
        # No focus bar on the Include checkbox column
        self._include_delegate = NoFocusRectDelegate(self.table)
        self.table.setItemDelegateForColumn(0, self._include_delegate)
    
    def organize_by_symbol(self, all_orders):
        """
        Organize orders by symbol for table display.
        
        Args:
            all_orders: List of Order objects
        
        Returns:
            tuple: (symbol_data dict, account_names list)
        """
        # Group orders by symbol
        symbol_orders = defaultdict(lambda: {'action': '', 'price': None, 'accounts': {}})
        accounts_list = []  # Preserve order from Excel
        accounts_seen = set()
        
        for order in all_orders:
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
        
        return self.symbol_data, self.account_names
    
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
        headers = ['Include', 'Symbol', 'Buy At', 'Limit Price'] + [f'  {name}  ' for name in self.account_names] + ['Action', 'Total Shares']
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
        
        # Header checkboxes and dimming for excluded accounts
        self._refresh_account_headers()
        
        # Re-enable signals now that table is populated
        self.table.blockSignals(False)
    
    # ---- Account exclusion (column header checkboxes) ----
    
    def reset_account_exclusions(self):
        """Re-include every account (used on a fresh load, not on reload)."""
        self.excluded_accounts = set()
    
    def get_excluded_accounts(self):
        """Excluded accounts that are actually columns in the current table."""
        return {a for a in self.account_names if a in self.excluded_accounts}
    
    def toggle_account_column(self, col: int):
        """Toggle an account on/off when its column header is clicked."""
        index = col - 4
        if index < 0 or index >= len(self.account_names):
            return  # Not an account column
        account = self.account_names[index]
        if account in self.excluded_accounts:
            self.excluded_accounts.discard(account)
        else:
            self.excluded_accounts.add(account)
        self.table.blockSignals(True)
        self._refresh_account_headers()
        self.table.blockSignals(False)
    
    def _refresh_account_headers(self):
        """Update each account header's checkbox state and dim excluded columns."""
        dim = QColor('#555555')
        for index, account in enumerate(self.account_names):
            col = 4 + index
            excluded = account in self.excluded_accounts
            # The checkbox itself is painted by AccountHeaderView from this data
            header_item = QTableWidgetItem(f'  {account}')
            header_item.setData(ACCOUNT_CHECK_ROLE, not excluded)
            header_item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            header_item.setToolTip(
                f"{account}: EXCLUDED from submission (click to include)" if excluded
                else f"{account}: included (click to exclude this account for every symbol)"
            )
            self.table.setHorizontalHeaderItem(col, header_item)
            
            for row in range(self.table.rowCount()):
                item = self.table.item(row, col)
                if item is None:
                    continue
                if excluded:
                    item.setForeground(dim)
                elif item.text() == "-":
                    item.setForeground(Qt.GlobalColor.gray)
                else:
                    item.setData(Qt.ItemDataRole.ForegroundRole, None)  # Back to default color
    
    def update_price_columns_state(self, order_type: str):
        """
        Update Limit Price column based on selected Order Type.
        
        Args:
            order_type: The order type (MARKET, LIMIT, STOP, etc.)
        """
        if self.table.rowCount() == 0:
            return
        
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
    
    def get_enabled_symbols(self):
        """
        Get the set of symbols that are checked/enabled in the table.
        
        Returns:
            set: Set of symbol names that are checked
        """
        enabled_symbols = set()
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                symbol = self.table.item(row, 1).text()
                enabled_symbols.add(symbol)
        return enabled_symbols
    
    def get_symbol_prices(self):
        """
        Get price information for all symbols in the table.
        
        Returns:
            dict: Map of symbol -> (buy_at_price, limit_price)
        """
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
        
        return symbol_prices
    
    def save_checkbox_states(self):
        """
        Save current checkbox states for all symbols.
        
        Returns:
            tuple: (enabled_symbols set, all_symbols set)
        """
        enabled_symbols = set()
        all_current_symbols = set()
        for row in range(self.table.rowCount()):
            symbol = self.table.item(row, 1).text()
            all_current_symbols.add(symbol)
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                enabled_symbols.add(symbol)
        
        return enabled_symbols, all_current_symbols
    
    def restore_checkbox_states(self, enabled_symbols: set, all_previous_symbols: set):
        """
        Restore checkbox states after table refresh.
        
        Args:
            enabled_symbols: Set of symbols that were previously enabled
            all_previous_symbols: Set of all symbols that existed before
        
        Returns:
            tuple: (symbols_removed set, symbols_added set)
        """
        current_symbols = set(self.symbol_data.keys())
        symbols_removed = all_previous_symbols - current_symbols
        symbols_added = current_symbols - all_previous_symbols
        
        for row in range(self.table.rowCount()):
            symbol = self.table.item(row, 1).text()
            checkbox_item = self.table.item(row, 0)
            if checkbox_item:
                # If symbol existed before, use its previous state
                # If symbol is new, default to enabled
                if symbol in all_previous_symbols:
                    state = Qt.CheckState.Checked if symbol in enabled_symbols else Qt.CheckState.Unchecked
                    checkbox_item.setCheckState(state)
                else:
                    checkbox_item.setCheckState(Qt.CheckState.Checked)  # New symbol, enable by default
        
        return symbols_removed, symbols_added
    
    def recalculate_total(self, row: int):
        """
        Recalculate the total shares for a specific row.
        
        Args:
            row: Row number to recalculate
        """
        num_accounts = len(self.account_names)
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
    
    def validate_quantity_input(self, text: str):
        """
        Validate quantity input from table cell.
        
        Args:
            text: The text to validate
        
        Returns:
            int: The validated quantity (or raises ValueError)
        """
        text = text.strip()
        if text == "" or text == "-":
            return 0
        
        qty = int(text)
        if qty < 0:
            raise ValueError("Quantity cannot be negative")
        return qty


def apply_order_parameters(orders, order_type: str, duration: str, symbol_prices: dict):
    """
    Apply order type, duration, and prices to a list of orders.
    
    Args:
        orders: List of Order objects to modify
        order_type: Order type (MARKET, LIMIT, etc.)
        duration: Order duration (DAY, GTC, etc.)
        symbol_prices: Dict mapping symbol -> (buy_at_price, limit_price)
    
    Returns:
        tuple: (updated_orders, validation_errors list)
    """
    validation_errors = []
    
    for order in orders:
        order.order_type = order_type
        order.duration = duration
        
        # Get prices from table for this symbol
        if order.symbol in symbol_prices:
            buy_at_price, limit_price = symbol_prices[order.symbol]
            
            # Only set prices based on order type
            if order_type in ['LIMIT', 'STOP_LIMIT', 'LOC']:
                order.limit_price = limit_price
            else:
                order.limit_price = None  # Clear limit price for non-LIMIT orders
            
            if order_type in ['STOP', 'STOP_LIMIT', 'TRAILSTOP']:
                order.stop_price = buy_at_price  # Stop price is the Buy At price
            else:
                order.stop_price = None  # Clear stop price for non-STOP orders
            
            logger.info(f"Applied prices for {order.symbol}: order_type={order_type}, limit=${order.limit_price}, stop=${order.stop_price}")
        
        # Validate that required prices are set
        if order_type in ['LIMIT', 'STOP_LIMIT', 'LOC'] and not order.limit_price:
            validation_errors.append(
                f"Cannot submit {order_type} order for {order.symbol} - no limit price set. "
                "Please ensure the Limit Price column has a valid price."
            )
        
        if order_type in ['STOP', 'STOP_LIMIT'] and not order.stop_price:
            validation_errors.append(
                f"Cannot submit {order_type} order for {order.symbol} - no Buy At price available. "
                "The Buy At price is used as the stop price."
            )
    
    return orders, validation_errors

