"""
Main entry point for PyQt6 Shaolin Trading application.
"""
import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont
from loguru import logger

from config import Config
from src.gui_pyqt.main_window import MainWindow

# Configure loguru to write to files
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

# Remove default handler and add file handler
logger.remove()  # Remove default stderr handler

# Only add stderr logging if available (not available in PyInstaller frozen exe with console=False)
if sys.stderr is not None:
    logger.add(sys.stderr, level="INFO")  # Console output for development

# Always add file logging
logger.add(
    logs_dir / "shaolin_trading_{time:YYYY-MM-DD}.log",
    rotation="00:00",  # New file each day at midnight
    retention="30 days",  # Keep logs for 30 days
    level="DEBUG",  # Log everything to file
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}"
)


def apply_custom_styles(app: QApplication):
    """
    Apply cohesive custom dark theme with professional styling.
    QSS (Qt Style Sheets) uses CSS-like syntax.
    
    Color Palette:
    - Primary Accent: #14b8a6 (teal) 
    - Background: #1e1e1e (dark gray)
    - Surface: #252525 (slightly lighter)
    - Border: #3a3a3a (subtle)
    - Text: #e0e0e0 (light gray)
    - Success: #22c55e (green)
    - Danger: #ef4444 (red)
    """
    custom_qss = """
    /* ===== BASE STYLES ===== */
    QMainWindow, QWidget, QDialog {
        background-color: #1e1e1e;
        color: #e0e0e0;
        font-family: 'Segoe UI', 'Roboto', 'Arial', sans-serif;
        font-size: 12pt;
    }
    
    /* ===== TABS ===== */
    QTabWidget::pane {
        background-color: #1e1e1e;
        border: 1px solid #3a3a3a;
        border-radius: 6px;
        top: -1px;
    }
    
    QTabBar::tab {
        background-color: #252525;
        color: #a0a0a0;
        border: 1px solid #3a3a3a;
        border-bottom: none;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
        padding: 12px 24px;
        margin-right: 4px;
        font-weight: 500;
    }
    
    QTabBar::tab:selected {
        background-color: #1e1e1e;
        color: #14b8a6;
        border-bottom: 2px solid #14b8a6;
    }
    
    QTabBar::tab:hover:!selected {
        background-color: #2a2a2a;
        color: #c0c0c0;
    }
    
    /* ===== BUTTONS ===== */
    QPushButton {
        background-color: #252525;
        color: #e0e0e0;
        border: 1px solid #3a3a3a;
        border-radius: 6px;
        padding: 8px 16px;
        font-weight: 500;
        min-height: 32px;
    }
    
    QPushButton:hover {
        background-color: #2d2d2d;
        border-color: #4a4a4a;
    }
    
    QPushButton:pressed {
        background-color: #1a1a1a;
    }
    
    QPushButton:disabled {
        background-color: #1a1a1a;
        color: #5a5a5a;
        border-color: #2a2a2a;
    }
    
    /* Submit button - teal accent */
    QPushButton#submit_button {
        background-color: #14b8a6;
        color: white;
        border: none;
        font-weight: 600;
        font-size: 13pt;
    }
    
    QPushButton#submit_button:hover {
        background-color: #0d9488;
    }
    
    QPushButton#submit_button:pressed {
        background-color: #0f766e;
    }
    
    QPushButton#submit_button:disabled {
        background-color: #2a2a2a;
        color: #5a5a5a;
    }
    
    /* ===== TABLES ===== */
    QTableWidget {
        background-color: #252525;
        alternate-background-color: #2a2a2a;
        gridline-color: #3a3a3a;
        border: 1px solid #3a3a3a;
        border-radius: 6px;
        font-size: 12pt;
        selection-background-color: rgba(20, 184, 166, 0.2);
        selection-color: #e0e0e0;
    }
    
    QTableWidget::item {
        padding: 10px 14px;
        border: none;
    }
    
    QTableWidget::item:selected {
        background-color: rgba(20, 184, 166, 0.15);
    }
    
    /* Table headers */
    QHeaderView::section {
        background-color: #1a1a1a;
        color: #c0c0c0;
        padding: 10px 14px;
        font-weight: 700;
        font-size: 12pt;
        border: none;
        border-right: 1px solid #3a3a3a;
        border-bottom: 2px solid #3a3a3a;
    }
    
    QHeaderView::section:horizontal:first {
        border-top-left-radius: 6px;
    }
    
    QHeaderView::section:horizontal:last {
        border-top-right-radius: 6px;
        border-right: none;
    }
    
    QHeaderView::section:hover {
        background-color: #252525;
    }
    
    /* Vertical header (row numbers) - if shown */
    QHeaderView::section:vertical {
        border-right: 2px solid #3a3a3a;
        border-bottom: 1px solid #3a3a3a;
    }
    
    /* ===== DROPDOWNS / COMBO BOXES ===== */
    QComboBox {
        background-color: #252525;
        color: #e0e0e0;
        border: 1px solid #3a3a3a;
        border-radius: 6px;
        padding: 8px 12px;
        min-height: 32px;
    }
    
    QComboBox:hover {
        border-color: #4a4a4a;
        background-color: #2a2a2a;
    }
    
    QComboBox:focus {
        border-color: #14b8a6;
    }
    
    QComboBox::drop-down {
        border: none;
        width: 24px;
    }
    
    QComboBox::down-arrow {
        image: none;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 6px solid #a0a0a0;
        width: 0;
        height: 0;
    }
    
    QComboBox QAbstractItemView {
        background-color: #2a2a2a;
        color: #e0e0e0;
        border: 1px solid #4a4a4a;
        border-radius: 4px;
        selection-background-color: #14b8a6;
        selection-color: white;
        outline: none;
        padding: 4px;
    }
    
    QComboBox QAbstractItemView::item {
        min-height: 32px;
        padding: 6px 12px;
        border-radius: 4px;
    }
    
    QComboBox QAbstractItemView::item:hover {
        background-color: rgba(20, 184, 166, 0.15);
    }
    
    QComboBox QAbstractItemView::item:selected {
        background-color: #14b8a6;
        color: white;
    }
    
    /* ===== LINE EDITS / TEXT INPUTS ===== */
    QLineEdit {
        background-color: #252525;
        color: #e0e0e0;
        border: 1px solid #3a3a3a;
        border-radius: 6px;
        padding: 8px 12px;
        min-height: 32px;
    }
    
    QLineEdit:hover {
        border-color: #4a4a4a;
    }
    
    QLineEdit:focus {
        border-color: #14b8a6;
        background-color: #2a2a2a;
    }
    
    /* ===== CHECKBOXES ===== */
    QCheckBox {
        spacing: 8px;
        color: #e0e0e0;
    }
    
    QCheckBox::indicator {
        width: 18px;
        height: 18px;
        border: 2px solid #3a3a3a;
        border-radius: 4px;
        background-color: #252525;
    }
    
    QCheckBox::indicator:hover {
        border-color: #4a4a4a;
    }
    
    QCheckBox::indicator:checked {
        background-color: #14b8a6;
        border-color: #14b8a6;
        image: none;
    }
    
    /* Table checkboxes (different from QCheckBox) */
    QTableWidget::indicator {
        width: 18px;
        height: 18px;
        border: 2px solid #3a3a3a;
        border-radius: 4px;
        background-color: #252525;
    }
    
    QTableWidget::indicator:hover {
        border-color: #4a4a4a;
        background-color: #2a2a2a;
    }
    
    QTableWidget::indicator:checked {
        background-color: #14b8a6;
        border-color: #14b8a6;
        image: url(assets/checkmark.svg);
    }
    
    /* ===== LABELS ===== */
    QLabel {
        color: #e0e0e0;
        background: transparent;
    }
    
    /* ===== SCROLL BARS ===== */
    QScrollBar:vertical {
        background-color: #1e1e1e;
        width: 12px;
        border-radius: 6px;
    }
    
    QScrollBar::handle:vertical {
        background-color: #3a3a3a;
        border-radius: 6px;
        min-height: 30px;
    }
    
    QScrollBar::handle:vertical:hover {
        background-color: #4a4a4a;
    }
    
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }
    
    QScrollBar:horizontal {
        background-color: #1e1e1e;
        height: 12px;
        border-radius: 6px;
    }
    
    QScrollBar::handle:horizontal {
        background-color: #3a3a3a;
        border-radius: 6px;
        min-width: 30px;
    }
    
    QScrollBar::handle:horizontal:hover {
        background-color: #4a4a4a;
    }
    
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
        width: 0px;
    }
    
    /* ===== GROUP BOXES ===== */
    QGroupBox {
        background-color: #252525;
        border: 1px solid #3a3a3a;
        border-radius: 6px;
        margin-top: 12px;
        padding-top: 20px;
        font-weight: 600;
        color: #c0c0c0;
    }
    
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 12px;
        padding: 0 8px;
    }
    
    /* ===== MESSAGE BOXES / DIALOGS ===== */
    QMessageBox {
        background-color: #2a2a2a;
    }
    
    QMessageBox QLabel {
        color: #e0e0e0;
    }
    
    QMessageBox QPushButton {
        min-width: 80px;
    }
    """
    
    app.setStyleSheet(custom_qss)


def main():
    """Launch the PyQt6 application."""
    try:
        logger.info("=" * 80)
        logger.info("Shaolin Trading - PyQt6 Application Starting")
        logger.info("=" * 80)
        
        # Check configuration
        if not Config.is_configured():
            logger.error("Configuration incomplete. Please set up .env file.")
            print("❌ Configuration incomplete")
            print("Please copy env.template to .env and configure it")
            return 1
        
        # Display mode
        if Config.PAPER_TRADING:
            logger.warning("*" * 80)
            logger.warning("PAPER TRADING MODE - Orders will be simulated")
            logger.warning("*" * 80)
        else:
            logger.warning("LIVE TRADING MODE - Orders will be executed for real!")
        
        # Create QApplication
        app = QApplication(sys.argv)
        app.setApplicationName("Shaolin Trading")
        app.setOrganizationName("Shaolin Trading")
        
        # Apply custom dark theme with cohesive teal accent
        apply_custom_styles(app)
        
        # Set application-wide font (as fallback)
        font = QFont("Segoe UI", 12)
        app.setFont(font)
        
        # Create and show main window
        window = MainWindow()
        window.show()
        
        logger.info("Application window displayed")
        
        # Run event loop
        sys.exit(app.exec())
        
    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        print(f"❌ Fatal error: {e}")
        return 1


if __name__ == "__main__":
    main()

