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

# Write diagnostic info to help debug path issues
try:
    diagnostic_file = app_dir / 'startup_diagnostic.txt'
    with open(diagnostic_file, 'w') as f:
        f.write(f"=== Shaolin Trading Startup Diagnostic ===\n")
        f.write(f"Frozen: {getattr(sys, 'frozen', False)}\n")
        f.write(f"sys.executable: {sys.executable}\n")
        f.write(f"app_dir: {app_dir}\n")
        f.write(f"env_path: {env_path}\n")
        f.write(f".env exists: {env_path.exists()}\n")
        f.write(f"Current working dir: {Path.cwd()}\n")
        if env_path.parent.exists():
            files_in_dir = list(env_path.parent.glob('*'))
            f.write(f"\nFiles in app directory:\n")
            for file in files_in_dir[:20]:  # Limit to first 20 files
                f.write(f"  - {file.name}\n")
except Exception as e:
    pass  # Silently fail if we can't write diagnostic

if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    # .env file not found - user will see error message at startup
    pass

class Config:
    """Application configuration."""
    
    # Schwab API Configuration
    SCHWAB_API_KEY = os.getenv("SCHWAB_API_KEY", "")
    SCHWAB_API_SECRET = os.getenv("SCHWAB_API_SECRET", "")
    SCHWAB_CALLBACK_URL = os.getenv("SCHWAB_CALLBACK_URL", "https://localhost:8182")
    
    # eTrade API Configuration
    ETRADE_CONSUMER_KEY = os.getenv("ETRADE_CONSUMER_KEY", "")
    ETRADE_CONSUMER_SECRET = os.getenv("ETRADE_CONSUMER_SECRET", "")
    ETRADE_SANDBOX = os.getenv("ETRADE_SANDBOX", "True").lower() == "true"
    
    # Paper trading mode (set to False for live trading)
    PAPER_TRADING = os.getenv("PAPER_TRADING", "True").lower() == "true"
    
    # Excel Configuration
    EXCEL_FILE_PATH = os.getenv("EXCEL_FILE_PATH", "")
    EXCEL_SHEET_NAME = os.getenv("EXCEL_SHEET_NAME", "TradingInterface")
    # Both BUY and SELL use the same sheet by default
    EXCEL_SHEET_NAME_BUY = os.getenv("EXCEL_SHEET_NAME_BUY", os.getenv("EXCEL_SHEET_NAME", "TradingInterface"))
    EXCEL_SHEET_NAME_SELL = os.getenv("EXCEL_SHEET_NAME_SELL", os.getenv("EXCEL_SHEET_NAME", "TradingInterface"))
    
   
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
    CELL_SELL_MARKER = os.getenv("CELL_SELL_MARKER", "")  # Optional: column marking symbols to sell (e.g., "O2:O50")
    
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

