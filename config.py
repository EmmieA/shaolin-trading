"""
Configuration management for Shaolin Trading system.
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Determine the directory where the executable/script is located
if getattr(sys, 'frozen', False):
    # Running as compiled executable
    app_dir = Path(sys.executable).parent
else:
    # Running as script
    app_dir = Path(__file__).parent

# Load environment variables from .env file in the app directory
env_path = app_dir / '.env'

# We need to set up a simple file logger before loguru is configured
import logging
debug_logger = logging.getLogger('config_debug')
debug_logger.setLevel(logging.INFO)
if not debug_logger.handlers:
    handler = logging.FileHandler(app_dir / 'config_debug.log', mode='w')
    handler.setFormatter(logging.Formatter('%(message)s'))
    debug_logger.addHandler(handler)

debug_logger.info(f"Looking for .env at: {env_path}")
debug_logger.info(f".env exists: {env_path.exists()}")
debug_logger.info(f"sys.frozen: {getattr(sys, 'frozen', False)}")
debug_logger.info(f"app_dir: {app_dir}")

if env_path.exists():
    load_dotenv(dotenv_path=env_path)
    debug_logger.info(f"Loaded .env file from: {env_path}")
else:
    debug_logger.info(f"WARNING: .env file not found at {env_path}")

class Config:
    """Application configuration."""
    
    # Schwab API Configuration
    SCHWAB_API_KEY = os.getenv("SCHWAB_API_KEY", "")
    SCHWAB_API_SECRET = os.getenv("SCHWAB_API_SECRET", "")
    SCHWAB_CALLBACK_URL = os.getenv("SCHWAB_CALLBACK_URL", "https://localhost:8182")
    
    # Paper trading mode (set to False for live trading)
    PAPER_TRADING = os.getenv("PAPER_TRADING", "True").lower() == "true"
    
    # Excel Configuration
    EXCEL_FILE_PATH = os.getenv("EXCEL_FILE_PATH", "")
    EXCEL_SHEET_NAME = os.getenv("EXCEL_SHEET_NAME", "Orders")
    EXCEL_SHEET_NAME_BUY = os.getenv("EXCEL_SHEET_NAME_BUY", "BuyOrders")
    EXCEL_SHEET_NAME_SELL = os.getenv("EXCEL_SHEET_NAME_SELL", "SellOrders")
    
   
    # Default order type when not specified in Excel
    DEFAULT_ORDER_TYPE = os.getenv("DEFAULT_ORDER_TYPE", "MARKET")

    # Default order duration when not specified in Excel
    DEFAULT_ORDER_DURATION = os.getenv("DEFAULT_ORDER_DURATION", "GTC")
    
    # Cell ranges for reading order data
    # Format: "A2:A10" for account names, "B2:B10" for symbols, etc.
    CELL_ACCOUNTS = os.getenv("CELL_ACCOUNTS", "")
    CELL_SYMBOLS = os.getenv("CELL_SYMBOLS", "")
    CELL_QUANTITIES = os.getenv("CELL_QUANTITIES", "")
    CELL_CURRENT_PRICE = os.getenv("CELL_CURRENT_PRICE", "")  # Optional: from RTD
    
    # Logging
    LOG_DIR = Path(os.getenv("LOG_DIR", "logs"))
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # Safety limits
    MAX_ORDER_VALUE = float(os.getenv("MAX_ORDER_VALUE", "100000"))
    MAX_SHARES_PER_ORDER = int(os.getenv("MAX_SHARES_PER_ORDER", "10000"))
    REQUIRE_CONFIRMATION = os.getenv("REQUIRE_CONFIRMATION", "True").lower() == "true"
    
    @classmethod
    def validate(cls):
        """Validate required configuration."""
        errors = []
        
        if not cls.SCHWAB_API_KEY:
            errors.append("SCHWAB_API_KEY not set")
        
        if not cls.EXCEL_FILE_PATH:
            errors.append("EXCEL_FILE_PATH not set")
        elif not Path(cls.EXCEL_FILE_PATH).exists():
            errors.append(f"Excel file not found: {cls.EXCEL_FILE_PATH}")
        
        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")
        
        return True
    
    @classmethod
    def is_configured(cls):
        """Check if minimum configuration exists."""
        try:
            cls.validate()
            return True
        except ValueError:
            return False

# Debug output - show what was loaded
debug_logger.info(f"SCHWAB_API_KEY set: {bool(Config.SCHWAB_API_KEY)}")
debug_logger.info(f"EXCEL_FILE_PATH: {Config.EXCEL_FILE_PATH}")

