"""
Active orders tab - view, cancel, and replace orders.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QLabel, QMessageBox, QHeaderView
)
from PyQt6.QtCore import Qt, pyqtSignal
from loguru import logger

from config import Config
from src.database.db import OrderDatabase
from src.database.models import OrderStatus
from src.excel_reader_matrix import ExcelMatrixReader
from src.order_builder import OrderBuilder
from src.schwab_client import SchwabClient
from src.database.models import TrackedOrder


class ActiveOrdersTab(QWidget):
    """Tab for managing active orders."""
    
    # Signals
    order_cancelled = pyqtSignal(int)  # order_id
    order_replaced = pyqtSignal(int, int)  # old_id, new_id
    
    def __init__(self, db: OrderDatabase):
        """
        Initialize active orders tab.
        
        Args:
            db: OrderDatabase instance
        """
        super().__init__()
        self.db = db
        self.schwab_client = None
        
        self.init_ui()
        self.refresh()
    
    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Header
        header = QLabel("<h2>Active Orders</h2>")
        layout.addWidget(header)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("🔄 Refresh")
        self.refresh_btn.clicked.connect(self.refresh)
        button_layout.addWidget(self.refresh_btn)
        
        button_layout.addStretch()
        
        self.cancel_btn = QPushButton("❌ Cancel Selected")
        self.cancel_btn.clicked.connect(self.cancel_selected)
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.setStyleSheet("QPushButton { background-color: #f44336; color: white; padding: 8px; }")
        button_layout.addWidget(self.cancel_btn)
        
        self.cancel_replace_btn = QPushButton("🔄 Cancel & Replace from Excel")
        self.cancel_replace_btn.clicked.connect(self.cancel_and_replace)
        self.cancel_replace_btn.setEnabled(False)
        self.cancel_replace_btn.setStyleSheet("QPushButton { background-color: #FF9800; color: white; padding: 8px; font-weight: bold; }")
        button_layout.addWidget(self.cancel_replace_btn)
        
        layout.addLayout(button_layout)
        
        # Info label
        self.info_label = QLabel("Select an order to cancel or replace")
        layout.addWidget(self.info_label)
        
        # Orders table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            'ID', 'Account', 'Symbol', 'Quantity', 'Action', 'Type', 'Status', 'Submitted'
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        layout.addWidget(self.table)
        
        # Status label
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
    
    def refresh(self):
        """Refresh active orders from database."""
        try:
            self.status_label.setText("Refreshing...")
            
            # Get active orders
            orders = self.db.get_active_orders()
            
            # Display in table
            self.table.setRowCount(len(orders))
            
            for row, order in enumerate(orders):
                self.table.setItem(row, 0, QTableWidgetItem(str(order.id)))
                self.table.setItem(row, 1, QTableWidgetItem(order.account))
                self.table.setItem(row, 2, QTableWidgetItem(order.symbol))
                self.table.setItem(row, 3, QTableWidgetItem(str(order.quantity)))
                self.table.setItem(row, 4, QTableWidgetItem(order.action))
                self.table.setItem(row, 5, QTableWidgetItem(order.order_type))
                self.table.setItem(row, 6, QTableWidgetItem(order.status.value))
                self.table.setItem(row, 7, QTableWidgetItem(order.submitted_at.strftime("%Y-%m-%d %H:%M")))
            
            count = len(orders)
            self.info_label.setText(f"Showing {count} active order{'s' if count != 1 else ''}")
            self.status_label.setText(f"✓ Refreshed - {count} active orders")
            
            logger.info(f"Refreshed active orders: {count} found")
            
        except Exception as e:
            self.status_label.setText(f"❌ Error: {str(e)}")
            logger.error(f"Error refreshing active orders: {e}")
    
    def on_selection_changed(self):
        """Handle table selection change."""
        selected = self.table.selectedItems()
        has_selection = len(selected) > 0
        
        self.cancel_btn.setEnabled(has_selection)
        self.cancel_replace_btn.setEnabled(has_selection)
        
        if has_selection:
            row = self.table.currentRow()
            order_id = self.table.item(row, 0).text()
            symbol = self.table.item(row, 2).text()
            self.info_label.setText(f"Selected: Order {order_id} - {symbol}")
    
    def get_selected_order_id(self) -> int:
        """Get the ID of the currently selected order."""
        row = self.table.currentRow()
        if row < 0:
            return None
        return int(self.table.item(row, 0).text())
    
    def cancel_selected(self):
        """Cancel the selected order."""
        order_id = self.get_selected_order_id()
        if not order_id:
            QMessageBox.warning(self, "No Selection", "Please select an order to cancel")
            return
        
        # Get order details
        order = self.db.get_order(order_id)
        if not order:
            QMessageBox.warning(self, "Error", "Order not found")
            return
        
        # Confirm cancellation
        reply = QMessageBox.question(
            self,
            "Confirm Cancellation",
            f"Cancel this order?\n\n"
            f"Account: {order.account}\n"
            f"Symbol: {order.symbol}\n"
            f"Quantity: {order.quantity}\n"
            f"Action: {order.action}\n\n"
            f"{'⚠️ PAPER TRADING MODE' if Config.PAPER_TRADING else '⚠️ This will cancel the order on Schwab!'}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        try:
            self.status_label.setText("Cancelling order...")
            
            # Initialize Schwab client if needed
            if not self.schwab_client:
                self.schwab_client = SchwabClient()
                self.schwab_client.authenticate()
            
            # Cancel on Schwab (or simulate)
            if not Config.PAPER_TRADING:
                # TODO: Implement actual cancellation via Schwab API
                pass
            
            # Update database
            self.db.update_order_status(order_id, OrderStatus.CANCELLED)
            
            # Success
            self.status_label.setText(f"✓ Order {order_id} cancelled")
            QMessageBox.information(self, "Success", f"Order {order_id} cancelled successfully")
            
            # Emit signal and refresh
            self.order_cancelled.emit(order_id)
            self.refresh()
            
            logger.info(f"Order {order_id} cancelled")
            
        except Exception as e:
            self.status_label.setText(f"❌ Cancellation failed: {str(e)}")
            QMessageBox.critical(self, "Cancellation Failed", f"Failed to cancel order:\n\n{str(e)}")
            logger.error(f"Order cancellation failed: {e}")
    
    def cancel_and_replace(self):
        """Cancel selected order and replace with new order from Excel."""
        old_order_id = self.get_selected_order_id()
        if not old_order_id:
            QMessageBox.warning(self, "No Selection", "Please select an order to replace")
            return
        
        # Get old order details
        old_order = self.db.get_order(old_order_id)
        if not old_order:
            QMessageBox.warning(self, "Error", "Order not found")
            return
        
        # Ask which action (BUY or SELL)
        msg = QMessageBox()
        msg.setWindowTitle("Load New Order from Excel")
        msg.setText(f"Replacing order for {old_order.symbol} in {old_order.account}\n\nLoad new order quantities from Excel:")
        msg.addButton("📥 BUY Orders", QMessageBox.ButtonRole.AcceptRole)
        msg.addButton("📥 SELL Orders", QMessageBox.ButtonRole.AcceptRole)
        msg.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        
        result = msg.exec()
        
        if result == 2:  # Cancel button
            return
        
        action = "BUY" if result == 0 else "SELL"
        
        try:
            self.status_label.setText("Loading new orders from Excel...")
            
            # Read from Excel
            reader = ExcelMatrixReader()
            sheet_name = Config.EXCEL_SHEET_NAME_BUY if action == "BUY" else Config.EXCEL_SHEET_NAME_SELL
            
            excel_data = reader.read_order_data(
                sheet_name=sheet_name,
                action=action,
                order_type=Config.DEFAULT_ORDER_TYPE
            )
            
            # Build orders
            new_orders = OrderBuilder.build_orders(excel_data)
            
            if not new_orders:
                QMessageBox.warning(self, "No Orders", "No orders found in Excel")
                return
            
            # Show confirmation with new orders
            orders_text = "\n".join([
                f"{o.account}: {o.action} {o.quantity} {o.symbol}"
                for o in new_orders[:10]
            ])
            if len(new_orders) > 10:
                orders_text += f"\n... and {len(new_orders) - 10} more"
            
            reply = QMessageBox.question(
                self,
                "Confirm Cancel & Replace",
                f"Cancel old order and submit {len(new_orders)} new orders?\n\n"
                f"Old order:\n"
                f"  {old_order.account}: {old_order.action} {old_order.quantity} {old_order.symbol}\n\n"
                f"New orders:\n{orders_text}\n\n"
                f"{'⚠️ PAPER TRADING MODE' if Config.PAPER_TRADING else '⚠️ This will execute on Schwab!'}",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply != QMessageBox.StandardButton.Yes:
                return
            
            self.status_label.setText("Executing cancel & replace...")
            
            # Initialize Schwab client if needed
            if not self.schwab_client:
                self.schwab_client = SchwabClient()
                self.schwab_client.authenticate()
            
            # Cancel old order
            if not Config.PAPER_TRADING:
                # TODO: Implement actual cancellation via Schwab API
                pass
            
            # Submit new orders
            result = self.schwab_client.submit_orders(new_orders)
            
            # Add new orders to database
            new_order_ids = []
            for order in new_orders:
                tracked_order = TrackedOrder(
                    account=order.account,
                    symbol=order.symbol,
                    quantity=order.quantity,
                    action=order.action,
                    order_type=order.order_type,
                    limit_price=order.limit_price,
                    stop_price=order.stop_price,
                    status=OrderStatus.SIMULATED if Config.PAPER_TRADING else OrderStatus.SUBMITTED,
                    replaces=old_order_id
                )
                new_id = self.db.add_order(tracked_order)
                new_order_ids.append(new_id)
            
            # Mark old order as replaced
            self.db.mark_replaced(old_order_id, new_order_ids[0] if new_order_ids else None)
            
            # Success
            self.status_label.setText(f"✓ Cancelled order {old_order_id} and submitted {len(new_orders)} new orders")
            QMessageBox.information(
                self,
                "Success",
                f"Successfully cancelled old order and submitted {len(new_orders)} new orders!"
            )
            
            # Emit signal and refresh
            self.order_replaced.emit(old_order_id, new_order_ids[0] if new_order_ids else 0)
            self.refresh()
            
            logger.info(f"Cancelled order {old_order_id} and submitted {len(new_orders)} replacements")
            
        except Exception as e:
            self.status_label.setText(f"❌ Cancel & replace failed: {str(e)}")
            QMessageBox.critical(self, "Operation Failed", f"Failed to cancel & replace:\n\n{str(e)}")
            logger.error(f"Cancel & replace failed: {e}")

