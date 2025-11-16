"""
Verification script to check Excel matrix reading without Schwab connection.
Use this to verify your Excel configuration before authentication is ready.
"""
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment
load_dotenv()

from config import Config
from src.excel_reader_matrix import ExcelMatrixReader
from src.order_builder import OrderBuilder

print("=" * 80)
print("Excel Matrix Reader Test")
print("=" * 80)
print()

# Check configuration
if not Config.EXCEL_FILE_PATH or Config.EXCEL_FILE_PATH == "":
    print("❌ ERROR: EXCEL_FILE_PATH not set in .env")
    print("   Please set the path to your Excel file")
    sys.exit(1)

excel_path = Path(Config.EXCEL_FILE_PATH)
if not excel_path.exists():
    print(f"❌ ERROR: Excel file not found: {excel_path}")
    sys.exit(1)

print(f"✓ Excel file found: {excel_path}")
print()

# Check ranges are configured
if not Config.CELL_ACCOUNTS:
    print("❌ ERROR: CELL_ACCOUNTS not set in .env")
    sys.exit(1)

if not Config.CELL_SYMBOLS:
    print("❌ ERROR: CELL_SYMBOLS not set in .env")
    sys.exit(1)

if not Config.CELL_QUANTITIES:
    print("❌ ERROR: CELL_QUANTITIES not set in .env")
    sys.exit(1)

print("Configuration:")
print(f"  Accounts range: {Config.CELL_ACCOUNTS}")
print(f"  Symbols range:  {Config.CELL_SYMBOLS}")
print(f"  Quantities range: {Config.CELL_QUANTITIES}")
print()

# Test for BUY orders
print("-" * 80)
print("Testing BUY Orders Sheet")
print("-" * 80)
print()

try:
    reader = ExcelMatrixReader()
    
    sheet_name = Config.EXCEL_SHEET_NAME_BUY
    print(f"Reading from sheet: {sheet_name}")
    print()
    
    excel_data = reader.read_order_data(
        sheet_name=sheet_name,
        action="BUY",
        order_type=Config.DEFAULT_ORDER_TYPE
    )
    
    num_orders = len(excel_data['accounts'])
    
    if num_orders == 0:
        print("⚠ No orders found in Excel")
        print("  Possible reasons:")
        print("  - All cells have #DIV/0! or errors")
        print("  - Cell ranges don't match your data")
        print("  - Sheet name is incorrect")
        print()
    else:
        print(f"✓ Found {num_orders} orders!")
        print()
        
        # Build orders to validate
        orders = OrderBuilder.build_orders(excel_data)
        
        print("Order Summary:")
        print(OrderBuilder.format_order_summary(orders))
        print()
        
        # Show first few orders as examples
        print("-" * 80)
        print("First 10 Orders (detailed):")
        print("-" * 80)
        for i, order in enumerate(orders[:10], 1):
            print(f"{i}. {order.account}: {order.action} {order.quantity} {order.symbol} ({order.order_type})")
        
        if num_orders > 10:
            print(f"... and {num_orders - 10} more orders")
        
        print()
        print("=" * 80)
        print("✓ Excel reading successful!")
        print("=" * 80)
        print()
        print("Next steps:")
        print("1. Review the orders above to verify they're correct")
        print("2. Once Schwab authentication is ready, run: python main.py --action BUY")
        print("3. Test in paper trading mode first (PAPER_TRADING=True in .env)")
        
except Exception as e:
    print(f"❌ Error reading Excel: {e}")
    print()
    import traceback
    traceback.print_exc()
    print()
    print("Common issues:")
    print("  - Sheet name doesn't exist")
    print("  - Cell ranges are outside the actual data")
    print("  - Excel file is open (close it and try again)")
    print("  - xlwings/openpyxl not installed (pip install xlwings openpyxl)")
    sys.exit(1)

# Optionally test SELL orders
print()
response = input("Test SELL orders sheet too? (y/n): ").lower().strip()
if response == 'y':
    print()
    print("-" * 80)
    print("Testing SELL Orders Sheet")
    print("-" * 80)
    print()
    
    try:
        sheet_name = Config.EXCEL_SHEET_NAME_SELL
        print(f"Reading from sheet: {sheet_name}")
        print()
        
        excel_data = reader.read_order_data(
            sheet_name=sheet_name,
            action="SELL",
            order_type=Config.DEFAULT_ORDER_TYPE
        )
        
        num_orders = len(excel_data['accounts'])
        
        if num_orders == 0:
            print("⚠ No SELL orders found")
        else:
            print(f"✓ Found {num_orders} SELL orders")
            orders = OrderBuilder.build_orders(excel_data)
            print()
            print(OrderBuilder.format_order_summary(orders))
            
    except Exception as e:
        print(f"❌ Error reading SELL sheet: {e}")
        print("  (This is OK if you don't have a SELL orders sheet yet)")

