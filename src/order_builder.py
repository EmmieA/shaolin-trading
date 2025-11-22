"""
Builds order objects from Excel data.
"""
from typing import List, Dict, Any
from loguru import logger

from src.utils.validator import Order, OrderValidator, OrderType


class OrderBuilder:
    """Constructs validated order objects from Excel data."""
    
    @staticmethod
    def build_orders(excel_data: Dict[str, List[Any]]) -> List[Order]:
        """
        Build Order objects from Excel data.
        
        Args:
            excel_data: Dictionary with accounts, symbols, quantities, actions, etc.
        
        Returns:
            List of validated Order objects
        
        Raises:
            ValueError: If validation fails
        """
        # Combine data into order dictionaries
        orders_raw = []
        
        accounts = excel_data['accounts']
        symbols = excel_data['symbols']
        quantities = excel_data['quantities']
        actions = excel_data['actions']
        order_types = excel_data.get('order_types') or ['MARKET'] * len(accounts)
        limit_prices = excel_data.get('limit_prices') or [None] * len(accounts)
        stop_prices = excel_data.get('stop_prices') or [None] * len(accounts)
        durations = excel_data.get('durations') or ['DAY'] * len(accounts)
        current_prices = excel_data.get('current_prices') or [None] * len(accounts)
        brokers = excel_data.get('brokers') or [None] * len(accounts)  # Get broker info
        
        for account, symbol, quantity, action, order_type, limit_price, stop_price, duration, current_price, broker in zip(
            accounts, symbols, quantities, actions, order_types, 
            limit_prices, stop_prices, durations, current_prices, brokers
        ):
            order_dict = {
                'account': str(account),
                'symbol': str(symbol),
                'quantity': int(quantity),
                'action': str(action).upper(),
                'order_type': str(order_type).upper() if order_type else 'MARKET',
                'duration': str(duration).upper() if duration else 'DAY'
            }
            
            # Add broker field if present
            if broker is not None:
                order_dict['broker'] = broker
            
            # Add optional price fields if present
            if limit_price is not None and limit_price != '':
                order_dict['limit_price'] = float(limit_price)
            
            if stop_price is not None and stop_price != '':
                order_dict['stop_price'] = float(stop_price)
            
            if current_price is not None and current_price != '':
                order_dict['current_price'] = float(current_price)
            
            orders_raw.append(order_dict)
        
        # Validate orders
        valid_orders, errors = OrderValidator.validate_orders(orders_raw)
        
        if errors:
            error_msg = f"Order validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        if not valid_orders:
            logger.info("No valid orders found in Excel data (this is OK - Excel may be empty)")
            return []  # Return empty list gracefully
        
        logger.info(f"Built {len(valid_orders)} valid orders")
        return valid_orders
    
    @staticmethod
    def orders_to_dict(orders: List[Order]) -> List[Dict[str, Any]]:
        """
        Convert Order objects to dictionaries for API submission.
        
        Args:
            orders: List of Order objects
        
        Returns:
            List of order dictionaries
        """
        return [order.dict() for order in orders]
    
    @staticmethod
    def group_orders_by_symbol(orders: List[Order]) -> Dict[str, List[Order]]:
        """
        Group orders by symbol (useful for allocation groups).
        
        Args:
            orders: List of Order objects
        
        Returns:
            Dictionary mapping symbol to list of orders
        """
        grouped = {}
        for order in orders:
            if order.symbol not in grouped:
                grouped[order.symbol] = []
            grouped[order.symbol].append(order)
        
        return grouped
    
    @staticmethod
    def format_order_summary(orders: List[Order]) -> str:
        """
        Create human-readable summary of orders.
        
        Args:
            orders: List of Order objects
        
        Returns:
            Formatted string summary
        """
        lines = [f"Total Orders: {len(orders)}\n"]
        
        # Group by symbol for better readability
        grouped = OrderBuilder.group_orders_by_symbol(orders)
        
        for symbol, symbol_orders in grouped.items():
            lines.append(f"\n{symbol}:")
            for order in symbol_orders:
                price_info = ""
                if order.order_type == OrderType.LIMIT and order.limit_price:
                    price_info = f" @ ${order.limit_price:.2f}"
                elif order.order_type == OrderType.STOP and order.stop_price:
                    price_info = f" stop ${order.stop_price:.2f}"
                elif order.order_type == OrderType.STOP_LIMIT and order.stop_price and order.limit_price:
                    price_info = f" stop ${order.stop_price:.2f} limit ${order.limit_price:.2f}"
                
                lines.append(
                    f"  {order.account}: {order.action} {order.quantity} shares "
                    f"({order.order_type}{price_info}) [{order.duration}]"
                )
        
        return "\n".join(lines)

