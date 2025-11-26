"""
Excel integration for reading portfolio calculations in matrix format.

Expected layout:
    Row 1: Account names as column headers
    Column A: Stock symbols
    Matrix: Quantities for each account/symbol combination
"""
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from loguru import logger

from config import Config
from src.utils.validator import OrderValidator

# Lazy import xlwings to avoid COM initialization errors on startup
# xlwings will only be imported when actually needed
xw = None

def _ensure_xlwings():
    """Import xlwings only when needed."""
    global xw
    if xw is None:
        try:
            import xlwings as xlwings_module
            xw = xlwings_module
        except Exception as e:
            raise ImportError(
                f"Failed to import xlwings. Make sure Excel is installed. Error: {e}"
            )
    return xw


class ExcelMatrixReader:
    """Reads order data from Excel in matrix format."""
    
    # Class-level set to track Excel app PIDs we create (for cleanup)
    _created_excel_pids = set()
    
    def __init__(self, file_path: str = None):
        """
        Initialize Excel reader.
        
        Args:
            file_path: Path to Excel file (uses config default if not provided)
        """
        self.file_path = Path(file_path or Config.EXCEL_FILE_PATH)
        if not self.file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {self.file_path}")
    
    def read_order_data(self, 
                        sheet_name: str = None,
                        action: str = "BUY",
                        order_type: str = "MARKET",
                        duration: str = "DAY") -> Dict[str, List[Any]]:
        """
        Read order data from Excel matrix format.
        
        Args:
            sheet_name: Sheet name (uses config default if not provided)
            action: BUY or SELL (determined by sheet)
            order_type: Order type (defaults to MARKET)
            duration: Order duration (defaults to DAY)
        
        Returns:
            Dictionary with keys: accounts, symbols, quantities, actions, order_types, limit_prices, stop_prices, durations
        
        Raises:
            ValueError: If data validation fails
        """
        _ensure_xlwings()  # Import xlwings only when needed
        
        sheet_name = sheet_name or Config.EXCEL_SHEET_NAME
        
        app = None
        wb = None
        
        try:
            # Open workbook (or connect to existing instance)
            logger.debug("Opening Excel application...")
            app = xw.App(visible=False)
            
            # Track this Excel instance for cleanup
            ExcelMatrixReader._created_excel_pids.add(app.pid)
            logger.debug(f"Created Excel app with PID {app.pid}")
            
            logger.debug(f"Opening workbook: {self.file_path}")
            wb = app.books.open(self.file_path)
            
            logger.debug(f"Accessing sheet: {sheet_name}")
            sheet = wb.sheets[sheet_name]
            
            # Read account headers (row 1, starting from column B)
            accounts_range = Config.CELL_ACCOUNTS  # e.g., "B1:Z1"
            logger.debug(f"Reading accounts from: {accounts_range}")
            account_names = self._read_range(sheet, accounts_range)
            
            # Read symbol column (column A, starting from row 2)
            symbols_range = Config.CELL_SYMBOLS  # e.g., "A2:A50"
            logger.debug(f"Reading symbols from: {symbols_range}")
            symbols = self._read_range(sheet, symbols_range)
            
            # Read current prices column (optional, from RTD)
            current_prices = []
            if Config.CELL_CURRENT_PRICE:
                prices_range = Config.CELL_CURRENT_PRICE  # e.g., "AA2:AA50"
                logger.debug(f"Reading current prices from: {prices_range}")
                current_prices = self._read_range(sheet, prices_range)
            
            # Read SELL marker column (optional, for SELL filtering)
            sell_markers = []
            if Config.CELL_SELL_MARKER:
                markers_range = Config.CELL_SELL_MARKER  # e.g., "O2:O50"
                logger.debug(f"Reading SELL markers from: {markers_range}")
                sell_markers = self._read_range(sheet, markers_range)
            
            # Read quantities matrix (starting from B2)
            quantities_range = Config.CELL_QUANTITIES  # e.g., "B2:Z50"
            logger.debug(f"Reading quantities from: {quantities_range}")
            quantities_matrix = self._read_matrix(sheet, quantities_range)
            
            # Convert matrix to order list
            logger.debug("Converting matrix to orders...")
            data = self._matrix_to_orders(
                account_names,
                symbols,
                quantities_matrix,
                current_prices,
                sell_markers,
                action,
                order_type,
                duration
            )
            
            # Validate raw data
            logger.debug("Validating order data...")
            errors = OrderValidator.validate_excel_data(data)
            if errors:
                raise ValueError(f"Excel data validation failed: {'; '.join(errors)}")
            
            logger.info(f"Successfully read {len(data['accounts'])} orders from Excel matrix")
            return data
            
        except Exception as e:
            logger.error(f"Error reading Excel file: {e}")
            raise
            
        finally:
            # Always close workbook and quit app, even if there was an error
            try:
                if wb is not None:
                    logger.debug("Closing workbook...")
                    wb.close()
            except Exception as e:
                logger.warning(f"Error closing workbook: {e}")
            
            try:
                if app is not None:
                    logger.debug("Quitting Excel application...")
                    app.quit()
            except Exception as e:
                logger.warning(f"Error quitting Excel app: {e}")
    
    def _read_range(self, sheet, range_str: str) -> List[Any]:
        """
        Read a single row or column range.
        PRESERVES blank cells to maintain alignment with matrix.
        
        Args:
            sheet: xlwings sheet object
            range_str: Excel range like "B1:Z1" or "A2:A50"
        
        Returns:
            List of values (with blanks preserved as empty strings)
        """
        if not range_str:
            return []
        
        try:
            values = sheet.range(range_str).value
            
            # Handle single cell
            if not isinstance(values, list):
                return [str(values).strip() if values is not None else '']
            
            # Flatten if needed (for row/column ranges)
            if isinstance(values[0], list):
                # Column range: [[val1], [val2]] -> [val1, val2]
                values = [item[0] if item else None for item in values]
            
            # Convert to strings, preserving blanks as empty strings
            result = []
            for v in values:
                if v is None or v == '':
                    result.append('')
                else:
                    result.append(str(v).strip())
            
            return result
            
        except Exception as e:
            logger.error(f"Error reading range {range_str}: {e}")
            return []
    
    def _read_matrix(self, sheet, range_str: str) -> List[List[Any]]:
        """
        Read a 2D matrix of values.
        
        Args:
            sheet: xlwings sheet object
            range_str: Excel range like "B2:Z50"
        
        Returns:
            2D list of values (rows x columns)
        """
        if not range_str:
            return []
        
        try:
            values = sheet.range(range_str).value
            
            # Handle single cell
            if not isinstance(values, list):
                return [[values]] if values is not None else [[]]
            
            # Handle single row
            if not isinstance(values[0], list):
                return [values]
            
            # Already a 2D matrix
            return values
            
        except Exception as e:
            logger.error(f"Error reading matrix {range_str}: {e}")
            return []
    
    def _matrix_to_orders(self,
                         account_names: List[str],
                         symbols: List[str],
                         quantities_matrix: List[List[Any]],
                         current_prices: List[str],
                         sell_markers: List[str],
                         action: str,
                         order_type: str,
                         duration: str = "DAY") -> Dict[str, List[Any]]:
        """
        Convert matrix format to order list format.
        
        Args:
            account_names: List of account names from header row
            symbols: List of stock symbols from first column
            quantities_matrix: 2D array of quantities
            current_prices: List of current prices (from RTD, parallel to symbols)
            sell_markers: List of SELL markers (from column O, parallel to symbols)
            action: BUY or SELL
            order_type: Order type
            duration: Order duration (DAY, GTC, etc.)
        
        Returns:
            Dictionary with parallel lists for orders, including sell_markers
        """
        accounts = []
        order_symbols = []
        quantities = []
        actions = []
        order_types = []
        prices = []
        brokers = []  # Track broker for each order
        
        # Iterate through matrix
        for row_idx, symbol in enumerate(symbols):
            # Skip blank symbol rows
            if not symbol or symbol.strip() == '':
                continue
            
            # Get quantities for this symbol across all accounts
            if row_idx >= len(quantities_matrix):
                continue
            
            row_quantities = quantities_matrix[row_idx]
            
            # Get current price for this symbol (if available)
            current_price = None
            if current_prices and row_idx < len(current_prices):
                price_val = current_prices[row_idx]
                if price_val and not self._is_error_value(price_val):
                    try:
                        current_price = float(price_val)
                    except (ValueError, TypeError):
                        logger.warning(f"Invalid price for {symbol}: {price_val}")
            
            for col_idx, account in enumerate(account_names):
                # Skip blank account columns
                if not account or account.strip() == '':
                    continue
                
                # Get quantity for this account/symbol
                if col_idx >= len(row_quantities):
                    continue
                
                qty = row_quantities[col_idx]
                
                # Skip if empty, None, or error
                if qty is None or qty == '' or self._is_error_value(qty):
                    continue
                
                # Try to convert to number with rounding
                try:
                    qty_num = float(qty)
                    if qty_num <= 0:
                        continue
                    qty_int = round(qty_num)  # Round to nearest integer
                except (ValueError, TypeError):
                    continue
                
                # Detect if this is a Schwab account
                account_upper = account.strip().upper()
                schwab_key = f"ACCOUNT_HASH_{account_upper}"
                broker = "SCHWAB" if os.getenv(schwab_key) else None
                
                # Add this order
                accounts.append(account)
                order_symbols.append(symbol)
                quantities.append(qty_int)
                actions.append(action)
                order_types.append(order_type)
                prices.append(current_price)  # Add price (may be None)
                brokers.append(broker)  # Add broker (SCHWAB or None)
        
        # For LIMIT orders, use current price as limit price
        # For STOP orders, use current price as stop price
        limit_prices = []
        stop_prices = []
        durations = []
        
        for i, ot in enumerate(order_types):
            # Use current price as limit price for LIMIT/STOP_LIMIT orders
            if ot in ['LIMIT', 'STOP_LIMIT']:
                limit_prices.append(prices[i])
            else:
                limit_prices.append(None)
            
            # Use current price (Buy At) as stop price for STOP/STOP_LIMIT orders
            if ot in ['STOP', 'STOP_LIMIT', 'TRAILSTOP']:
                stop_prices.append(prices[i])
            else:
                stop_prices.append(None)
            
            # Use the duration passed in (DAY, GTC, etc.)
            durations.append(duration)
        
        # Build a dictionary mapping symbol to sell marker for easy lookup
        symbol_sell_markers = {}
        for idx, symbol in enumerate(symbols):
            if symbol and idx < len(sell_markers):
                marker = sell_markers[idx]
                # Normalize: check if marker contains "X" or "x"
                has_marker = marker and ('X' in str(marker).upper())
                symbol_sell_markers[symbol] = has_marker
            else:
                symbol_sell_markers[symbol] = False
        
        return {
            'accounts': accounts,
            'symbols': order_symbols,
            'quantities': quantities,
            'actions': actions,
            'order_types': order_types,
            'limit_prices': limit_prices,
            'stop_prices': stop_prices,
            'durations': durations,
            'current_prices': prices,
            'brokers': brokers,  # Include broker information
            'sell_markers': symbol_sell_markers  # Map of symbol -> has_sell_marker (bool)
        }
    
    def _is_error_value(self, value: Any) -> bool:
        """
        Check if value is an Excel error (like #DIV/0!).
        
        Args:
            value: Cell value to check
        
        Returns:
            True if it's an error value
        """
        if value is None:
            return True
        
        value_str = str(value).upper()
        
        # Common Excel errors
        error_values = [
            '#DIV/0!', '#N/A', '#NAME?', '#NULL!', 
            '#NUM!', '#REF!', '#VALUE!', '#ERROR'
        ]
        
        return any(err in value_str for err in error_values)
    
    def get_account_order(self, sheet_name: str = None) -> List[str]:
        """
        Get the account names in the order they appear in the Excel sheet.
        Useful for maintaining consistent account order across the app.
        
        Args:
            sheet_name: Sheet name (defaults to Config.EXCEL_SHEET_NAME)
            
        Returns:
            List of account names in Excel order
        """
        _ensure_xlwings()  # Import xlwings only when needed
        
        sheet_name = sheet_name or Config.EXCEL_SHEET_NAME
        app = None
        wb = None
        created_app = False
        
        try:
            # Try to use existing Excel instance first
            try:
                for existing_app in xw.apps:
                    for book in existing_app.books:
                        if Path(book.fullname).resolve() == Path(self.file_path).resolve():
                            app = existing_app
                            wb = book
                            logger.debug(f"Using existing Excel instance for {self.file_path}")
                            break
                    if wb:
                        break
            except:
                pass
            
            # If not found in existing instances, open new
            if not wb:
                app = xw.App(visible=False)
                created_app = True
                
                # Track this Excel instance for cleanup
                ExcelMatrixReader._created_excel_pids.add(app.pid)
                logger.debug(f"Created Excel app with PID {app.pid} for account order")
                
                wb = app.books.open(self.file_path)
            
            sheet = wb.sheets[sheet_name]
            
            # Read account names from header row
            account_names = self._read_range(sheet, Config.CELL_ACCOUNTS)
            
            # Only close if we created the app
            if created_app:
                wb.close()
                app.quit()
            
            # Filter out empty/None values
            return [name for name in account_names if name and str(name).strip()]
            
        except Exception as e:
            logger.error(f"Failed to read account order from Excel: {e}")
            if created_app and app:
                try:
                    if wb:
                        wb.close()
                    app.quit()
                except:
                    pass
            return []
    
    def get_symbol_order(self, sheet_name: str = None) -> List[str]:
        """
        Get the stock symbols in the order they appear in the Excel sheet.
        Useful for maintaining consistent symbol order across the app.
        
        Args:
            sheet_name: Sheet name (defaults to Config.EXCEL_SHEET_NAME)
            
        Returns:
            List of symbols in Excel order (filtered to non-empty)
        """
        _ensure_xlwings()  # Import xlwings only when needed
        
        sheet_name = sheet_name or Config.EXCEL_SHEET_NAME
        app = None
        wb = None
        created_app = False
        
        try:
            # Try to use existing Excel instance first
            try:
                for existing_app in xw.apps:
                    for book in existing_app.books:
                        if Path(book.fullname).resolve() == Path(self.file_path).resolve():
                            app = existing_app
                            wb = book
                            logger.debug(f"Using existing Excel instance for {self.file_path}")
                            break
                    if wb:
                        break
            except:
                pass
            
            # If not found in existing instances, open new
            if not wb:
                app = xw.App(visible=False)
                created_app = True
                
                # Track this Excel instance for cleanup
                ExcelMatrixReader._created_excel_pids.add(app.pid)
                logger.debug(f"Created Excel app with PID {app.pid} for symbol order")
                
                wb = app.books.open(self.file_path)
            
            sheet = wb.sheets[sheet_name]
            
            # Read symbols from first column
            symbols = self._read_range(sheet, Config.CELL_SYMBOLS)
            
            # Only close if we created the app
            if created_app:
                wb.close()
                app.quit()
            
            # Filter out empty/None values
            return [symbol for symbol in symbols if symbol and str(symbol).strip()]
            
        except Exception as e:
            logger.error(f"Failed to read symbol order from Excel: {e}")
            if created_app and app:
                try:
                    if wb:
                        wb.close()
                    app.quit()
                except:
                    pass
            return []
    
    def read_order_data_static(self,
                               sheet_name: str = None,
                               action: str = "BUY",
                               order_type: str = "MARKET",
                               duration: str = "DAY") -> Dict[str, List[Any]]:
        """
        Read order data using openpyxl (for static Excel files).
        Alternative that doesn't require Excel to be installed.
        
        Args:
            sheet_name: Sheet name
            action: BUY or SELL
            order_type: Order type
            duration: Order duration (DAY, GTC, etc.)
        
        Returns:
            Dictionary with order data
        """
        from openpyxl import load_workbook
        
        sheet_name = sheet_name or Config.EXCEL_SHEET_NAME
        
        try:
            wb = load_workbook(self.file_path, data_only=True)
            sheet = wb[sheet_name]
            
            # Read account headers
            account_names = self._read_range_openpyxl(sheet, Config.CELL_ACCOUNTS)
            
            # Read symbols
            symbols = self._read_range_openpyxl(sheet, Config.CELL_SYMBOLS)
            
            # Read current prices (optional, from RTD)
            current_prices = []
            if Config.CELL_CURRENT_PRICE:
                current_prices = self._read_range_openpyxl(sheet, Config.CELL_CURRENT_PRICE)
            
            # Read quantities matrix
            quantities_matrix = self._read_matrix_openpyxl(sheet, Config.CELL_QUANTITIES)
            
            wb.close()
            
            # Convert to orders
            data = self._matrix_to_orders(
                account_names,
                symbols,
                quantities_matrix,
                current_prices,
                action,
                order_type,
                duration
            )
            
            # Validate
            errors = OrderValidator.validate_excel_data(data)
            if errors:
                raise ValueError(f"Excel data validation failed: {'; '.join(errors)}")
            
            return data
            
        except Exception as e:
            logger.error(f"Error reading Excel file with openpyxl: {e}")
            raise
    
    def _read_range_openpyxl(self, sheet, range_str: str) -> List[Any]:
        """
        Read range using openpyxl (single row or column).
        PRESERVES blank cells to maintain alignment with matrix.
        """
        if not range_str:
            return []
        
        try:
            cells = sheet[range_str]
            
            # Extract values
            if isinstance(cells, tuple):
                # Multiple cells
                if isinstance(cells[0], tuple):
                    # 2D range, flatten
                    values = [cell.value for row in cells for cell in row]
                else:
                    # 1D range
                    values = [cell.value for cell in cells]
            else:
                # Single cell
                values = [cells.value]
            
            # Convert to strings, preserving blanks as empty strings
            result = []
            for v in values:
                if v is None or v == '':
                    result.append('')
                else:
                    result.append(str(v).strip())
            
            return result
            
        except Exception as e:
            logger.error(f"Error reading range {range_str} with openpyxl: {e}")
            return []
    
    def _read_matrix_openpyxl(self, sheet, range_str: str) -> List[List[Any]]:
        """Read 2D matrix using openpyxl."""
        if not range_str:
            return []
        
        try:
            cells = sheet[range_str]
            
            # Convert to 2D list
            if isinstance(cells, tuple) and isinstance(cells[0], tuple):
                # Already 2D
                return [[cell.value for cell in row] for row in cells]
            elif isinstance(cells, tuple):
                # 1D, make it 2D
                return [[cell.value for cell in cells]]
            else:
                # Single cell
                return [[cells.value]]
            
        except Exception as e:
            logger.error(f"Error reading matrix {range_str} with openpyxl: {e}")
            return []
    
    @classmethod
    def cleanup_excel_instances(cls):
        """
        Kill all Excel processes that this class created.
        Safe to call - only kills background Excel instances we opened, 
        never touches the user's active Excel window.
        """
        import psutil
        
        if not cls._created_excel_pids:
            logger.debug("No Excel instances to clean up")
            return
        
        logger.info(f"Cleaning up {len(cls._created_excel_pids)} Excel instance(s)...")
        
        for pid in list(cls._created_excel_pids):
            try:
                process = psutil.Process(pid)
                
                # Verify it's actually Excel before killing
                if 'excel' in process.name().lower():
                    logger.info(f"Killing background Excel process (PID {pid})")
                    process.terminate()
                    
                    # Give it a moment to terminate gracefully
                    try:
                        process.wait(timeout=2)
                    except psutil.TimeoutExpired:
                        # Force kill if it doesn't terminate
                        logger.warning(f"Force killing Excel process (PID {pid})")
                        process.kill()
                else:
                    logger.warning(f"PID {pid} is not Excel ({process.name()}), skipping")
                    
            except psutil.NoSuchProcess:
                logger.debug(f"Excel process (PID {pid}) already terminated")
            except Exception as e:
                logger.error(f"Failed to kill Excel process (PID {pid}): {e}")
        
        # Clear the set
        cls._created_excel_pids.clear()
        logger.info("Excel cleanup complete")

