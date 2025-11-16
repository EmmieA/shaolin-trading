"""
Order history tab - view all past orders.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QLabel, QHeaderView
)
from PyQt6.QtCore import Qt
from loguru import logger

from src.gui_pyqt.components import ChipButton, TabTitle

from src.database.db import OrderDatabase


class HistoryTab(QWidget):
    """Tab for viewing order history."""
    
    def __init__(self, db: OrderDatabase):
        """
        Initialize history tab.
        
        Args:
            db: OrderDatabase instance
        """
        super().__init__()
        self.db = db
        
        self.init_ui()
        self.refresh()
    
    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Header
        header = TabTitle("Order History")
        layout.addWidget(header)
        
        # Action buttons
        button_layout = QHBoxLayout()

        self.refresh_btn = ChipButton(
            text="Refresh",
            icon="mdi6.refresh",
            color="#2196F3",
            icon_size=24
        )
        self.refresh_btn.clicked.connect(self.refresh)
        button_layout.addWidget(self.refresh_btn)
        
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # Info label
        self.info_label = QLabel("All orders (most recent first)")
        layout.addWidget(self.info_label)
        
        # Orders table
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            'ID', 'Account', 'Symbol', 'Quantity', 'Action', 'Type', 'Status', 'Submitted', 'Notes'
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)
        
        # Status label
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
    
    def refresh(self, limit: int = 100):
        """
        Refresh order history from database.
        
        Args:
            limit: Maximum number of orders to display
        """
        try:
            self.status_label.setText("Loading history...")
            
            # Get all orders
            orders = self.db.get_all_orders(limit=limit)
            
            # Display in table
            self.table.setRowCount(len(orders))
            
            for row, order in enumerate(orders):
                self.table.setItem(row, 0, QTableWidgetItem(str(order.id)))
                self.table.setItem(row, 1, QTableWidgetItem(order.account))
                self.table.setItem(row, 2, QTableWidgetItem(order.symbol))
                self.table.setItem(row, 3, QTableWidgetItem(str(order.quantity)))
                self.table.setItem(row, 4, QTableWidgetItem(order.action))
                self.table.setItem(row, 5, QTableWidgetItem(order.order_type))
                
                # Color-code status
                status_item = QTableWidgetItem(order.status.value)
                if order.status.value == "FILLED":
                    status_item.setBackground(Qt.GlobalColor.green)
                elif order.status.value == "CANCELLED":
                    status_item.setBackground(Qt.GlobalColor.red)
                elif order.status.value == "REPLACED":
                    status_item.setBackground(Qt.GlobalColor.yellow)
                
                self.table.setItem(row, 6, status_item)
                self.table.setItem(row, 7, QTableWidgetItem(order.submitted_at.strftime("%Y-%m-%d %H:%M")))
                
                # Notes (show if replaced)
                notes = order.notes or ""
                if order.replaces:
                    notes += f" Replaces #{order.replaces}"
                if order.replaced_by:
                    notes += f" Replaced by #{order.replaced_by}"
                self.table.setItem(row, 8, QTableWidgetItem(notes))
            
            count = len(orders)
            self.info_label.setText(f"Showing {count} most recent order{'s' if count != 1 else ''}")
            self.status_label.setText(f"✓ Loaded {count} orders")
            
            logger.info(f"Refreshed order history: {count} orders")
            
        except Exception as e:
            self.status_label.setText(f"❌ Error: {str(e)}")
            logger.error(f"Error refreshing history: {e}")

