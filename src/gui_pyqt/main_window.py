"""
Main application window with tabbed interface.
"""
from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QWidget, QVBoxLayout,
    QStatusBar, QMenuBar, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QAction, QIcon
from loguru import logger

import qtawesome as qta

from src.gui_pyqt.buy_tab import BuyTab
from src.gui_pyqt.sell_tab import SellTab
from src.gui_pyqt.manual_tab import ManualOrderTab
from src.gui_pyqt.active_orders_tab import ActiveOrdersTab
from src.gui_pyqt.history_tab import HistoryTab
from src.gui_pyqt.settings_tab import SettingsTab
from src.gui_pyqt.history_export_tab import HistoryExportTab  # TEMPORARY
from src.database.db import OrderDatabase
from src.schwab_client import SchwabClient
from src.excel_reader_matrix import ExcelMatrixReader
from config import Config


class MainWindow(QMainWindow):
    """Main application window."""
    
    # Signals
    orders_submitted = pyqtSignal(list)  # Emitted when orders are submitted
    
    def __init__(self):
        """Initialize main window."""
        super().__init__()
        
        # Initialize database
        self.db = OrderDatabase()
        
        # Initialize shared Schwab client (single instance for all tabs)
        logger.info("Initializing shared Schwab client...")
        self.schwab_client = SchwabClient()
        self.authenticated = False
        
        try:
            self.authenticated = self.schwab_client.authenticate()
            if self.authenticated:
                logger.info("Schwab client authenticated successfully")
            else:
                logger.warning("Schwab authentication required - please use Settings tab to authenticate")
                # Show notification about authentication needed (non-blocking)
                self.auth_needed = True  # Flag for showing message after UI is set up
        except Exception as e:
            logger.error(f"Failed to authenticate Schwab client: {e}")
            logger.warning("App will continue in limited mode - order submission may fail")
            self.auth_needed = True
        
        # Setup UI
        self.setWindowTitle("Shaolin Trading - Portfolio Manager")
        self.setMinimumSize(1000, 700)
        
        # Create central widget
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        # Create layout
        layout = QVBoxLayout()
        self.central_widget.setLayout(layout)
        
        # Create tab widget
        self.tabs = QTabWidget()
        self.tabs.setIconSize(QSize(24, 24))  # Set icon size (width, height) in pixels
        layout.addWidget(self.tabs)
        
        # Create tabs (pass shared Schwab client and self reference for 401 handling)
        self.buy_tab = BuyTab(self.db, self.schwab_client, self)
        self.sell_tab = SellTab(self.db, self.schwab_client, self)
        self.manual_tab = ManualOrderTab(self.db, self.schwab_client, self)
        self.active_orders_tab = ActiveOrdersTab(self.db, self.schwab_client, self)
        self.history_tab = HistoryTab(self.db)
        self.settings_tab = SettingsTab(self.schwab_client)
        self.history_export_tab = HistoryExportTab(self.schwab_client, self)  # TEMPORARY
        
        # Add tabs
        self.tabs.addTab(self.buy_tab, "Buy Orders")
        # self.tabs.setTabIcon(0, qta.icon('mdi6.book-open-variant', color='#56CB5A', scale_factor=1.25))
        self.tabs.setTabIcon(0, qta.icon('mdi6.tailwind', color='#14b8a6', scale_factor=1.35))
        # mdi6.tailwind
        # mdi6.blur-linear
        # mdi6.crystal-ball
        # mid6.book-open-variant 
        
        self.tabs.addTab(self.sell_tab, "Sell Orders")
        self.tabs.setTabIcon(1, qta.icon('mdi6.run-fast', color='#F42F21', scale_factor=1.25))
        
        self.tabs.addTab(self.active_orders_tab, "Active Orders")
        self.tabs.setTabIcon(2, qta.icon('mdi6.chart-areaspline', color='white'))
        
        self.tabs.addTab(self.manual_tab, "Manual Orders")
        self.tabs.setTabIcon(3, qta.icon('mdi6.keyboard-outline', color='#FFC107'))
        
        self.tabs.addTab(self.history_tab, "History")
        self.tabs.setTabIcon(4, qta.icon('mdi6.archive-clock-outline', color='white'))
        
        self.tabs.addTab(self.settings_tab, "Settings")
        self.tabs.setTabIcon(5, qta.icon('mdi6.cog', color='white'))
        
        # TEMPORARY tab: remove with src/price_history_export.py (see note there)
        self.tabs.addTab(self.history_export_tab, "Price History")
        self.tabs.setTabIcon(6, qta.icon('mdi6.file-chart-outline', color='#4FC3F7'))
        
        # Open wide enough to show every tab without scrolling the tab bar (capped to the screen)
        tab_bar = self.tabs.tabBar()
        tab_bar.ensurePolished()  # apply the stylesheet's tab padding before measuring
        wanted_width = tab_bar.sizeHint().width() + 60
        screen = self.screen()
        max_width = screen.availableGeometry().width() if screen else wanted_width
        self.resize(min(max(wanted_width, 1000), max_width), 700)
        
        # Create menu bar
        self.create_menu_bar()
        
        # Create status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.update_status("Ready")
        
        # Connect signals
        self.buy_tab.orders_submitted.connect(self.on_orders_submitted)
        self.sell_tab.orders_submitted.connect(self.on_orders_submitted)
        self.manual_tab.orders_submitted.connect(self.on_orders_submitted)
        self.active_orders_tab.order_cancelled.connect(self.on_order_cancelled)
        self.active_orders_tab.order_replaced.connect(self.on_order_replaced)
        
        # Show authentication warning if needed (after UI is loaded)
        if not Config.PAPER_TRADING and not self.authenticated:
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(500, self.show_auth_needed_message)
        
        logger.info("Main window initialized")
    
    def create_menu_bar(self):
        """Create application menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        refresh_action = QAction("&Refresh", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_all)
        file_menu.addAction(refresh_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Orders menu
        orders_menu = menubar.addMenu("&Orders")
        
        submit_action = QAction("&Submit from Excel", self)
        submit_action.setShortcut("Ctrl+S")
        submit_action.triggered.connect(self.buy_tab.load_from_excel)
        orders_menu.addAction(submit_action)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        about_action = QAction("&About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def update_status(self, message: str):
        """Update status bar message."""
        self.status_bar.showMessage(message)
    
    def refresh_all(self):
        """Refresh all tabs."""
        self.update_status("Refreshing...")
        self.active_orders_tab.refresh()
        self.history_tab.refresh()
        self.update_status("Refreshed")
    
    def on_orders_submitted(self, orders):
        """Handle orders submitted event."""
        self.update_status(f"Submitted {len(orders)} orders")
        # Refresh active orders tab
        self.active_orders_tab.refresh()
        self.history_tab.refresh()
    
    def on_order_cancelled(self, order_id):
        """Handle order cancelled event."""
        self.update_status(f"Order {order_id} cancelled")
        self.history_tab.refresh()
    
    def on_order_replaced(self, old_id, new_id):
        """Handle order replaced event."""
        self.update_status(f"Order {old_id} replaced with {new_id}")
        self.history_tab.refresh()
    
    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "About Shaolin Trading",
            "<h3>Shaolin Trading</h3>"
            "<p>Portfolio order management system</p>"
            "<p>Automates order submission from Excel to Schwab</p>"
            "<br>"
            f"<p><b>Paper Trading Mode:</b> {'ON' if Config.PAPER_TRADING else 'OFF'}</p>"
        )
    
    def handle_401_error(self):
        """
        Handle 401 authentication errors by directing user to Settings tab.
        
        This method shows a dialog and switches to the Settings tab where
        the user can use the GUI-based re-authentication button.
        
        Returns:
            False (user needs to manually re-authenticate via Settings)
        """
        logger.warning("401 error detected - token expired or invalid")
        
        reply = QMessageBox.warning(
            self,
            "Authentication Expired",
            "Your Schwab session has expired and needs to be renewed.\n\n"
            "You'll be directed to the Settings tab to re-authenticate.\n\n"
            "Click 'Re-authenticate with Schwab' button in Settings.",
            QMessageBox.StandardButton.Ok
        )
        
        # Switch to Settings tab
        settings_tab_index = self.tabs.indexOf(self.settings_tab)
        if settings_tab_index >= 0:
            self.tabs.setCurrentIndex(settings_tab_index)
            logger.info("Switched to Settings tab for re-authentication")
        
        # Refresh token display to show expiration
        if hasattr(self.settings_tab, 'refresh_token_info'):
            self.settings_tab.refresh_token_info()
        
        return False
    
    def show_auth_needed_message(self):
        """Show message informing user that authentication is needed."""
        reply = QMessageBox.warning(
            self,
            "Authentication Required",
            "No Schwab authentication token found or token is expired.\n\n"
            "To submit or cancel orders, you need to authenticate with Schwab.\n\n"
            "Would you like to go to the Settings tab to authenticate now?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Switch to Settings tab
            settings_tab_index = self.tabs.indexOf(self.settings_tab)
            if settings_tab_index >= 0:
                self.tabs.setCurrentIndex(settings_tab_index)
                logger.info("User switched to Settings tab for authentication")
    
    def closeEvent(self, event):
        """Handle window close event."""
        reply = QMessageBox.question(
            self,
            "Confirm Exit",
            "Are you sure you want to exit?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            logger.info("Application closing - cleaning up resources...")
            
            # Close database
            self.db.close()
            
            # Kill any background Excel processes we created
            ExcelMatrixReader.cleanup_excel_instances()
            
            event.accept()
        else:
            event.ignore()

