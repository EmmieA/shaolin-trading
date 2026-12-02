"""
Settings tab - configuration and preferences.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QGroupBox, QFormLayout, QFileDialog, QMessageBox, QScrollArea, QDialog,
    QApplication
)
from PyQt6.QtCore import Qt, QSize
from pathlib import Path
from loguru import logger
import qtawesome as qta

from config import Config
from src.schwab_client import get_account_hash_mapping
from src.user_settings import get_control_account, set_control_account
from src.gui_pyqt.schwab_oauth_dialog import SchwabOAuthDialog
from src.gui_pyqt.components import IconLabel, ScrollResistantComboBox


class SettingsTab(QWidget):
    """Tab for application settings."""
    
    def __init__(self, schwab_client=None):
        """
        Initialize settings tab.
        
        Args:
            schwab_client: Shared SchwabClient instance (optional)
        """
        super().__init__()
        self.schwab_client = schwab_client
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface."""
        # Main layout for the tab
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)
        
        # Create scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        main_layout.addWidget(scroll)
        
        # Create content widget
        content_widget = QWidget()
        scroll.setWidget(content_widget)
        
        # Content layout
        layout = QVBoxLayout()
        content_widget.setLayout(layout)
        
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
        if Config.PAPER_TRADING:
            paper_trading_label = IconLabel(
                text="ON",
                icon="mdi6.check-circle",
                icon_color="#22c55e",  # Green
                icon_size=24
            )
            paper_trading_label.setStyleSheet("font-weight: bold; color: #22c55e;")
        else:
            paper_trading_label = IconLabel(
                text="OFF",
                icon="mdi6.close-circle",
                icon_color="#ef4444",  # Red
                icon_size=24
            )
            paper_trading_label.setStyleSheet("font-weight: bold; color: #ef4444;")
        trading_layout.addRow("Paper Trading Mode:", paper_trading_label)
        
        # Default order type
        self.order_type = QLineEdit(Config.DEFAULT_ORDER_TYPE)
        trading_layout.addRow("Default Order Type:", self.order_type)
        
        # Control account for the SELL workflow (saved immediately, persists across restarts)
        self.control_account_combo = ScrollResistantComboBox()  # not editable; ignores wheel unless focused
        self.control_account_combo.setToolTip(
            "SELL logic compares this account's Excel quantity to its Schwab position.\n"
            "Equal: sell all shares in every account. Less: sell the Excel quantities."
        )
        self._populate_control_accounts()
        self.control_account_combo.currentTextChanged.connect(self.on_control_account_changed)
        trading_layout.addRow("SELL Control Account:", self.control_account_combo)
        
        trading_group.setLayout(trading_layout)
        layout.addWidget(trading_group)
        
        # Schwab authentication group
        auth_group = QGroupBox("Schwab Authentication")
        auth_layout = QVBoxLayout()
        
        # Token expiry display
        expiry_layout = QHBoxLayout()
        expiry_layout.addWidget(QLabel("Token Expiry:"))
        self.token_expiry_label = IconLabel(
            text="Loading...",
            icon="mdi6.progress-clock",
            icon_color="#888888",
            icon_size=24
        )
        self.token_expiry_label.setStyleSheet("font-weight: bold;")
        expiry_layout.addWidget(self.token_expiry_label)
        expiry_layout.addStretch()
        auth_layout.addLayout(expiry_layout)
        
        # Re-authenticate button (text will be updated based on token status)
        self.schwab_auth_btn = QPushButton(qta.icon('mdi6.account-lock', color='white'), " Authenticate with Schwab")
        self.schwab_auth_btn.setIconSize(QSize(24, 24))  # Adjust icon size if needed
        self.schwab_auth_btn.clicked.connect(self.reauthenticate)
        self.schwab_auth_btn.setToolTip("Authenticate with Schwab using OAuth 2.0")
        auth_layout.addWidget(self.schwab_auth_btn)
        
        auth_group.setLayout(auth_layout)
        layout.addWidget(auth_group)
        
        # Load initial token info
        self.refresh_token_info()
        
        # Account mappings group
        mappings_group = QGroupBox("Account Mappings")
        mappings_layout = QVBoxLayout()
        
        mappings_info = QLabel(
            "Account mappings are configured in your .env file:\n\n"
            "CRITICAL: The suffix must MATCH your Excel column header!\n\n"
            "Schwab accounts:\n"
            "  ACCOUNT_HASH_[ExcelName]=...\n"
            "  Example: ACCOUNT_HASH_MIRA=...\n\n"
            "If Excel has 'MIRA' in row 1, use ACCOUNT_HASH_MIRA"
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
    
    def _populate_control_accounts(self):
        """Fill the dropdown with the configured accounts and select the saved one."""
        current = get_control_account()
        names = {name.upper() for name in get_account_hash_mapping()}
        names.add(current)  # keep the saved choice selectable even if its hash is missing
        self.control_account_combo.blockSignals(True)
        self.control_account_combo.clear()
        self.control_account_combo.addItems(sorted(names))
        self.control_account_combo.setCurrentText(current)
        self.control_account_combo.blockSignals(False)
    
    def on_control_account_changed(self, name):
        """Persist the control account as soon as it is changed."""
        try:
            set_control_account(name)
            self.status_label.setText(f"SELL control account set to {name}")
        except Exception as e:
            logger.error(f"Failed to save control account: {e}")
            QMessageBox.critical(self, "Save Failed", f"Could not save the control account:\n\n{e}")
            self._populate_control_accounts()  # revert the display to what is actually saved
    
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
            
            schwab_mappings = get_account_hash_mapping()
            
            if not schwab_mappings:
                QMessageBox.warning(
                    self,
                    "No Mappings",
                    "No account mappings found in .env file.\n\n"
                    "Add lines like:\n"
                    "ACCOUNT_HASH_IRA=abc123..."
                )
                return
            
            # Show mappings
            text = "Account Mappings Found:\n\n"
            text += "Schwab Accounts:\n"
            for account, hash_val in schwab_mappings.items():
                text += f"  {account}: {hash_val[:20]}...\n"
                        
            QMessageBox.information(self, "Account Mappings", text)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error testing mappings:\n\n{str(e)}")
    
    def refresh_token_info(self):
        """Refresh the token expiry information display."""
        logger.info("Refreshing Schwab token expiry display...")
        
        if not self.schwab_client:
            logger.warning("No Schwab client available for token refresh")
            self.token_expiry_label.setText("No Schwab client available")
            self.token_expiry_label.setIcon("mdi6.alert-circle", "#888888")
            self.token_expiry_label.setStyleSheet("font-weight: bold; color: #888888;")
            self.schwab_auth_btn.setText(" Authenticate with Schwab")
            return
        
        # Show token info even in paper trading mode (authentication is real)
        # Paper trading only affects order submission, not authentication
        
        try:
            expiry_str = self.schwab_client.get_token_expiry()
            logger.debug(f"Schwab token expiry string: {expiry_str}")
            
            if not expiry_str:
                logger.warning("No Schwab token expiry - user not authenticated")
                self.token_expiry_label.setText("Not authenticated")
                self.token_expiry_label.setIcon("mdi6.close-circle", "#ef4444")
                self.token_expiry_label.setStyleSheet("font-weight: bold; color: #ef4444;")
                self.schwab_auth_btn.setText(" Authenticate with Schwab")
                self.schwab_auth_btn.setToolTip("Authenticate with Schwab using OAuth 2.0")
                if hasattr(self, 'status_label'):
                    self.status_label.setText("ℹ️ No Schwab token found")
                    self.status_label.setStyleSheet("color: #888888;")
                return
            
            # Parse and format the expiry date
            from datetime import datetime
            expiry = datetime.fromisoformat(expiry_str)
            now = datetime.now()
            days_until_expiry = (expiry - now).days
            
            formatted_expiry = expiry.strftime("%Y-%m-%d %I:%M %p")
            
            # Color code based on how soon it expires
            if days_until_expiry < 1:
                icon = "mdi6.alert-circle"
                color = "#ef4444"  # Red
                status = f"EXPIRED"
            elif days_until_expiry < 2:
                icon = "mdi6.alert"
                color = "#f59e0b"  # Orange
                status = f"Expires in {days_until_expiry} day"
            elif days_until_expiry < 3:
                icon = "mdi6.alert"
                color = "#f59e0b"  # Orange
                status = f"Expires in {days_until_expiry} days"
            else:
                icon = "mdi6.check-circle"
                color = "#22c55e"  # Green
                status = f"Expires in {days_until_expiry} days"
            
            display_text = f"{formatted_expiry} ({status})"
            logger.info(f"Schwab token expiry display updated: {display_text}")
            
            self.token_expiry_label.setText(display_text)
            self.token_expiry_label.setIcon(icon, color)
            self.token_expiry_label.setStyleSheet(f"font-weight: bold; color: {color};")
            
            # Update button text - token exists
            self.schwab_auth_btn.setText(" Re-authenticate with Schwab")
            self.schwab_auth_btn.setToolTip("Force re-authentication if your token has expired or you're having API issues")
            
            # Force UI update
            self.token_expiry_label.update()
            self.token_expiry_label.repaint()
            
            # Show success message
            if hasattr(self, 'status_label'):
                from datetime import datetime
                now_time = datetime.now().strftime("%I:%M:%S %p")
                self.status_label.setText(f"✓ Schwab token info refreshed at {now_time}")
                self.status_label.setStyleSheet("color: #22c55e; font-weight: bold;")
            
            logger.info("Schwab token expiry display refresh completed successfully")
            
        except Exception as e:
            logger.error(f"Failed to refresh Schwab token info: {e}")
            logger.exception("Full traceback:")
            self.token_expiry_label.setText("Error reading token")
            self.token_expiry_label.setIcon("mdi6.close-circle", "#ef4444")
            self.token_expiry_label.setStyleSheet("font-weight: bold; color: #ef4444;")
            self.schwab_auth_btn.setText(" Authenticate with Schwab")
            self.schwab_auth_btn.setToolTip("Authenticate with Schwab using OAuth 2.0")
            self.token_expiry_label.update()
            self.token_expiry_label.repaint()
            if hasattr(self, 'status_label'):
                self.status_label.setText("✗ Failed to refresh Schwab token info")
                self.status_label.setStyleSheet("color: #ef4444; font-weight: bold;")
    
    def reauthenticate(self):
        """Force re-authentication with Schwab using GUI OAuth flow."""
        if not self.schwab_client:
            QMessageBox.warning(
                self,
                "No Client",
                "No Schwab client is available for re-authentication."
            )
            return
        
        # Allow re-authentication even in paper trading mode (for testing)
        # Paper trading only affects order submission, not authentication
        if Config.PAPER_TRADING:
            logger.info("Paper trading mode - allowing re-authentication for testing purposes")
        
        # Confirm action
        reply = QMessageBox.question(
            self,
            "Re-authenticate with Schwab",
            "This will delete your current token and open a browser window for Schwab login.\n\n"
            "Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        try:
            self.status_label.setText("Generating OAuth URL...")
            logger.info("User initiated re-authentication from Settings")
            
            # Get OAuth URL
            oauth_url = self.schwab_client.get_oauth_url()
            
            # Show OAuth dialog
            dialog = SchwabOAuthDialog(oauth_url, self)
            result = dialog.exec()
            
            if result == QDialog.DialogCode.Accepted:
                callback_url = dialog.get_callback_url()
                
                if callback_url:
                    self.status_label.setText("Exchanging authorization code for token...")
                    
                    # Complete OAuth flow
                    self.schwab_client.complete_oauth_flow(callback_url)
                    
                    # Refresh token display
                    logger.info("Refreshing Schwab token expiry display...")
                    self.refresh_token_info()
                    
                    # Force UI update before showing success dialog
                    QApplication.processEvents()
                    
                    self.status_label.setText("✓ Re-authentication successful!")
                    self.status_label.setStyleSheet("color: #22c55e; font-weight: bold;")
                    
                    # Get the updated expiry info for the success message
                    expiry_info = ""
                    try:
                        expiry_str = self.schwab_client.get_token_expiry()
                        if expiry_str:
                            from datetime import datetime
                            expiry = datetime.fromisoformat(expiry_str)
                            expiry_info = f"\n\nToken expires: {expiry.strftime('%Y-%m-%d %I:%M %p')}"
                    except:
                        pass
                    
                    QMessageBox.information(
                        self,
                        "Success",
                        f"Re-authentication successful!\n\n"
                        f"Your new token is valid for 7 days.{expiry_info}"
                    )
                else:
                    self.status_label.setText("✗ No callback URL provided")
                    self.status_label.setStyleSheet("color: #ef4444; font-weight: bold;")
            else:
                self.status_label.setText("Re-authentication cancelled")
            
        except Exception as e:
            logger.error(f"Re-authentication failed: {e}")
            self.status_label.setText("✗ Re-authentication failed")
            self.status_label.setStyleSheet("color: #ef4444; font-weight: bold;")
            QMessageBox.critical(
                self,
                "Re-authentication Failed",
                f"Failed to re-authenticate with Schwab:\n\n{str(e)}\n\n"
                f"Check the logs for more details."
            )
    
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

