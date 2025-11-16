"""
Main entry point for PyQt6 Shaolin Trading application.
"""
import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont
from loguru import logger
from qt_material import apply_stylesheet

from config import Config
from src.gui_pyqt.main_window import MainWindow

# Configure loguru to write to files
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

# Remove default handler and add file handler
logger.remove()  # Remove default stderr handler
logger.add(sys.stderr, level="INFO")  # Re-add stderr for console output
logger.add(
    logs_dir / "shaolin_trading_{time:YYYY-MM-DD}.log",
    rotation="00:00",  # New file each day at midnight
    retention="30 days",  # Keep logs for 30 days
    level="DEBUG",  # Log everything to file
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}"
)


def apply_custom_styles(app: QApplication):
    """
    Apply custom QSS styling on top of Material Design theme.
    QSS (Qt Style Sheets) uses CSS-like syntax.
    """
    custom_qss = """
    /* Custom font families */
    QWidget {
        font-family: 'Segoe UI', 'Roboto', 'Arial', sans-serif;
        font-size: 12pt;
    }
    
    /* Button styling - rounded corners */
    QPushButton {
        border-radius: 8px;
        padding: 5px 10px;
        font-weight: 500;
        min-height: 28px;
    }
    
    QPushButton:hover {
        border-radius: 8px;
    }
    
    /* Table styling */
    QTableWidget {
        border-radius: 8px;
        gridline-color: rgba(255, 255, 255, 0.1);
        font-size: 12pt;  /* Table content font size */
    }
    
    QTableWidget::item {
        padding: 12px 16px;  /* Vertical | Horizontal spacing */
        min-height: 40px;    /* Row height */
    }
    
    /* Table headers */
    QHeaderView::section {
        background-color: rgba(0, 0, 0, 0.3);
        padding: 12px 16px;  /* Match cell padding */
        font-weight: 700;
        font-size: 12pt;
        border: none;
        border-bottom: 2px solid rgba(255, 255, 255, 0.2);
    }
    
    QHeaderView::section:horizontal {
        border-right: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    /* Tab widget styling */
    QTabWidget::pane {
        border-radius: 8px;
    }
    
    QTabBar::tab {
        border-radius: 8px 8px 0px 0px;
        padding: 10px 20px;
        margin-right: 2px;
    }
    
    /* Input fields */
    QLineEdit, QComboBox {
        border-radius: 6px;
        padding: 8px;
        min-height: 28px;
    }
    
    /* Checkboxes */
    QCheckBox {
        spacing: 8px;
    }
    
    /* Group boxes */
    QGroupBox {
        border-radius: 8px;
        padding-top: 20px;
        margin-top: 10px;
    }
    """
    
    # Apply custom styles on top of material theme
    current_stylesheet = app.styleSheet()
    app.setStyleSheet(current_stylesheet + custom_qss)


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
        
        # Apply Material Design theme
        # Options: dark_teal, dark_blue, dark_purple, light_blue, light_cyan, etc.
        apply_stylesheet(app, theme='dark_purple.xml')
        
        # Apply custom styling (fonts, corners, spacing, etc.)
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

