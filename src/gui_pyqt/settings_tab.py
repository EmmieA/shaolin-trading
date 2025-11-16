"""
Settings tab - configuration and preferences.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QGroupBox, QFormLayout, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt
from pathlib import Path
from loguru import logger

from config import Config


class SettingsTab(QWidget):
    """Tab for application settings."""
    
    def __init__(self):
        """Initialize settings tab."""
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Header
        header = QLabel("<h2>Settings</h2>")
        layout.addWidget(header)
        
        # Excel settings group
        excel_group = QGroupBox("Excel Configuration")
        excel_layout = QFormLayout()
        
        # Excel file path
        excel_path_layout = QHBoxLayout()
        self.excel_path_input = QLineEdit(Config.EXCEL_FILE_PATH)
        self.excel_path_input.setReadOnly(True)
        excel_path_layout.addWidget(self.excel_path_input)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_excel_file)
        excel_path_layout.addWidget(browse_btn)
        
        excel_layout.addRow("Excel File:", excel_path_layout)
        
        # Cell ranges
        self.accounts_range = QLineEdit(Config.CELL_ACCOUNTS)
        excel_layout.addRow("Accounts Range:", self.accounts_range)
        
        self.symbols_range = QLineEdit(Config.CELL_SYMBOLS)
        excel_layout.addRow("Symbols Range:", self.symbols_range)
        
        self.quantities_range = QLineEdit(Config.CELL_QUANTITIES)
        excel_layout.addRow("Quantities Range:", self.quantities_range)
        
        # Sheet names
        self.buy_sheet = QLineEdit(Config.EXCEL_SHEET_NAME_BUY)
        excel_layout.addRow("BUY Sheet Name:", self.buy_sheet)
        
        self.sell_sheet = QLineEdit(Config.EXCEL_SHEET_NAME_SELL)
        excel_layout.addRow("SELL Sheet Name:", self.sell_sheet)
        
        excel_group.setLayout(excel_layout)
        layout.addWidget(excel_group)
        
        # Trading settings group
        trading_group = QGroupBox("Trading Configuration")
        trading_layout = QFormLayout()
        
        # Paper trading mode
        paper_trading_label = QLabel("✅ ON" if Config.PAPER_TRADING else "❌ OFF")
        paper_trading_label.setStyleSheet(
            "QLabel { font-weight: bold; color: green; }" if Config.PAPER_TRADING 
            else "QLabel { font-weight: bold; color: red; }"
        )
        trading_layout.addRow("Paper Trading Mode:", paper_trading_label)
        
        # Default order type
        self.order_type = QLineEdit(Config.DEFAULT_ORDER_TYPE)
        trading_layout.addRow("Default Order Type:", self.order_type)
        
        trading_group.setLayout(trading_layout)
        layout.addWidget(trading_group)
        
        # Account mappings group
        mappings_group = QGroupBox("Account Mappings")
        mappings_layout = QVBoxLayout()
        
        mappings_info = QLabel(
            "Account mappings are configured in your .env file:\n"
            "ACCOUNT_HASH_IRA=...\n"
            "ACCOUNT_HASH_JOINT=...\n\n"
            "These map your Excel account names to Schwab account hashes."
        )
        mappings_info.setWordWrap(True)
        mappings_layout.addWidget(mappings_info)
        
        test_mappings_btn = QPushButton("Test Account Mappings")
        test_mappings_btn.clicked.connect(self.test_mappings)
        mappings_layout.addWidget(test_mappings_btn)
        
        mappings_group.setLayout(mappings_layout)
        layout.addWidget(mappings_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        info_btn = QPushButton("ℹ️ Info")
        info_btn.clicked.connect(self.show_info)
        button_layout.addWidget(info_btn)
        
        layout.addLayout(button_layout)
        
        layout.addStretch()
        
        # Status label
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
    
    def browse_excel_file(self):
        """Browse for Excel file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Excel File",
            str(Path.home()),
            "Excel Files (*.xlsx *.xls)"
        )
        
        if file_path:
            self.excel_path_input.setText(file_path)
            self.status_label.setText(f"Selected: {file_path}")
    
    def test_mappings(self):
        """Test account mappings."""
        try:
            from src.schwab_client import get_account_hash_mapping
            
            mappings = get_account_hash_mapping()
            
            if not mappings:
                QMessageBox.warning(
                    self,
                    "No Mappings",
                    "No account mappings found in .env file.\n\n"
                    "Add lines like:\n"
                    "ACCOUNT_HASH_IRA=abc123...\n"
                    "ACCOUNT_HASH_JOINT=def456..."
                )
                return
            
            # Show mappings
            text = "Account Mappings Found:\n\n"
            for account, hash_val in mappings.items():
                text += f"{account}: {hash_val[:20]}...\n"
            
            QMessageBox.information(self, "Account Mappings", text)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error testing mappings:\n\n{str(e)}")
    
    def show_info(self):
        """Show application info."""
        QMessageBox.information(
            self,
            "Configuration Info",
            "<h3>Configuration</h3>"
            "<p>Settings are loaded from your <b>.env</b> file.</p>"
            "<p>To change settings:</p>"
            "<ol>"
            "<li>Edit the .env file in the project root</li>"
            "<li>Restart the application</li>"
            "</ol>"
            "<br>"
            "<p><b>Note:</b> Some settings shown here are read-only and must be changed in .env</p>"
        )

