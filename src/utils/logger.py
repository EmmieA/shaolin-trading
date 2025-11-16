"""
Logging utilities for transaction tracking and debugging.
"""
from loguru import logger
from pathlib import Path
from datetime import datetime
import json
from typing import Any, Dict

from config import Config


class TransactionLogger:
    """Handles logging of all trading transactions and system events."""
    
    def __init__(self):
        """Initialize logger with file and console outputs."""
        # Ensure log directory exists
        Config.LOG_DIR.mkdir(exist_ok=True)
        
        # Create timestamped log file
        log_file = Config.LOG_DIR / f"trading_{datetime.now():%Y%m%d}.log"
        
        # Configure loguru
        logger.add(
            log_file,
            rotation="00:00",  # Rotate daily at midnight
            retention="90 days",
            level=Config.LOG_LEVEL,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}"
        )
        
        # Separate file for order transactions only
        self.transactions_file = Config.LOG_DIR / f"transactions_{datetime.now():%Y%m%d}.json"
    
    def log_order_review(self, orders: list[Dict[str, Any]]):
        """Log when orders are presented for review."""
        logger.info(f"Orders presented for review: {len(orders)} orders")
        for idx, order in enumerate(orders, 1):
            logger.debug(f"  Order {idx}: {order}")
    
    def log_order_submission(self, orders: list[Dict[str, Any]]):
        """Log order submission attempt."""
        logger.info(f"Submitting {len(orders)} orders to Schwab")
        self._write_transaction({
            "timestamp": datetime.now().isoformat(),
            "action": "SUBMIT",
            "orders": orders,
            "status": "PENDING"
        })
    
    def log_order_success(self, orders: list[Dict[str, Any]], response: Any):
        """Log successful order execution."""
        logger.success(f"Orders executed successfully: {len(orders)} orders")
        self._write_transaction({
            "timestamp": datetime.now().isoformat(),
            "action": "EXECUTED",
            "orders": orders,
            "status": "SUCCESS",
            "response": str(response)
        })
    
    def log_order_failure(self, orders: list[Dict[str, Any]], error: Exception):
        """Log failed order execution."""
        logger.error(f"Order execution failed: {error}")
        self._write_transaction({
            "timestamp": datetime.now().isoformat(),
            "action": "FAILED",
            "orders": orders,
            "status": "ERROR",
            "error": str(error)
        })
    
    def log_order_cancelled(self, orders: list[Dict[str, Any]]):
        """Log when user cancels order submission."""
        logger.warning("User cancelled order submission")
        self._write_transaction({
            "timestamp": datetime.now().isoformat(),
            "action": "CANCELLED",
            "orders": orders,
            "status": "CANCELLED"
        })
    
    def log_excel_read(self, file_path: str, num_orders: int):
        """Log Excel data read."""
        logger.info(f"Read {num_orders} orders from Excel: {file_path}")
    
    def log_validation_error(self, errors: list[str]):
        """Log data validation errors."""
        logger.error(f"Validation errors: {', '.join(errors)}")
    
    def _write_transaction(self, transaction: Dict[str, Any]):
        """Write transaction to JSON log file."""
        try:
            # Read existing transactions
            transactions = []
            if self.transactions_file.exists():
                with open(self.transactions_file, 'r') as f:
                    transactions = json.load(f)
            
            # Append new transaction
            transactions.append(transaction)
            
            # Write back
            with open(self.transactions_file, 'w') as f:
                json.dump(transactions, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to write transaction log: {e}")


# Global logger instance
transaction_logger = TransactionLogger()

