# 订单簿实现

from typing import Dict, List, Optional, Set, Tuple
import heapq

from .models import Order
from .constants import SIDE_BUY, SIDE_SELL, PRICE_PRECISION
from .exceptions import OrderBookError, OrderNotFoundError


class OrderBook:
    """
    订单簿类，负责维护买单和卖单的集合，并按照价格和时间优先级排序
    
    买单按价格从高到低排序（价格相同按时间先后）
    卖单按价格从低到高排序（价格相同按时间先后）
    市价单享有最高优先级
    """
    
    def __init__(self, symbol: str):
        """
        初始化订单簿
        
        Args:
            symbol: 交易对符号
        """
        self.symbol = symbol
        
        # 内部数据结构
        self.buy_orders: List[Tuple[float, float, str, Order]] = []  # 买单优先队列
        self.sell_orders: List[Tuple[float, float, str, Order]] = []  # 卖单优先队列
        
        # 用于快速查找订单的映射
        self.order_map: Dict[str, Order] = {}  # order_id -> Order
        
        # 用于标记已删除的订单ID
        self.removed_orders: Set[str] = set()
    
    def add_order(self, order: Order) -> None:
        """
        添加订单到订单簿
        
        Args:
            order: 要添加的订单
        """
        if order.symbol != self.symbol:
            raise OrderBookError(f"订单交易对 {order.symbol} 与订单簿交易对 {self.symbol} 不匹配")
        
        # 检查订单ID是否已存在
        if order.order_id in self.order_map:
            raise OrderBookError(f"订单ID {order.order_id} 已存在")
        
        # 根据订单方向添加到对应的优先队列
        if order.is_buy_order():
            # 买单：价格高的优先，使用负价格实现最大堆
            priority_key = (-order.price if order.price > 0 else float('-inf'), order.timestamp)
            heapq.heappush(self.buy_orders, (priority_key[0], priority_key[1], order.order_id, order))
        else:  # SELL
            # 卖单：价格低的优先，使用正价格实现最小堆
            priority_key = (order.price if order.price > 0 else float('-inf'), order.timestamp)
            heapq.heappush(self.sell_orders, (priority_key[0], priority_key[1], order.order_id, order))
        
        # 添加到订单映射
        self.order_map[order.order_id] = order
    
    def remove_order(self, order_id: str) -> Optional[Order]:
        """
        从订单簿中移除订单
        
        Args:
            order_id: 要移除的订单ID
        
        Returns:
            移除的订单对象，如果不存在则返回None
        """
        if order_id not in self.order_map:
            raise OrderNotFoundError(f"订单 {order_id} 不存在于订单簿中")
        
        # 获取订单并从映射中移除
        order = self.order_map.pop(order_id)
        
        # 添加到已删除集合（延迟删除）
        self.removed_orders.add(order_id)
        
        return order
    
    def get_order(self, order_id: str) -> Optional[Order]:
        """
        获取指定ID的订单
        
        Args:
            order_id: 订单ID
        
        Returns:
            订单对象，如果不存在则返回None
        """
        return self.order_map.get(order_id)
    
    def get_best_buy_order(self) -> Optional[Order]:
        """
        获取最优买单（价格最高的买单）
        
        Returns:
            最优买单对象，如果没有买单则返回None
        """
        return self._get_best_order(self.buy_orders)
    
    def get_best_sell_order(self) -> Optional[Order]:
        """
        获取最优卖单（价格最低的卖单）
        
        Returns:
            最优卖单对象，如果没有卖单则返回None
        """
        return self._get_best_order(self.sell_orders)
    
    def _get_best_order(self, orders_heap: List[Tuple[float, float, str, Order]]) -> Optional[Order]:
        """
        从优先队列中获取最优订单，跳过已删除的订单
        
        Args:
            orders_heap: 订单优先队列
        
        Returns:
            最优订单对象，如果没有有效订单则返回None
        """
        # 清理已删除的订单
        while orders_heap:
            _, _, order_id, order = orders_heap[0]
            
            # 如果订单已被删除，弹出并继续
            if order_id in self.removed_orders:
                heapq.heappop(orders_heap)
                self.removed_orders.remove(order_id)
                continue
            
            # 返回有效订单
            return order
        
        return None
    
    def matchable(self, buy_price: float, sell_price: float) -> bool:
        """
        判断买卖价格是否可撮合
        
        Args:
            buy_price: 买入价格（0.0表示市价单）
            sell_price: 卖出价格（0.0表示市价单）
        
        Returns:
            如果可撮合返回True，否则返回False
        """
        # 市价单可以与任何价格的对手盘撮合
        if buy_price == 0.0 or sell_price == 0.0:
            return True
        
        # 限价单：买入价格大于等于卖出价格时可撮合
        return buy_price >= sell_price
    
    def update_order_quantity(self, order_id: str, filled_quantity: float) -> Optional[Order]:
        """
        更新订单的剩余数量
        
        Args:
            order_id: 订单ID
            filled_quantity: 已成交的数量
        
        Returns:
            更新后的订单对象，如果订单不存在则返回None
        """
        order = self.get_order(order_id)
        if not order:
            raise OrderNotFoundError(f"订单 {order_id} 不存在")
        
        # 更新订单剩余数量
        order.update_remaining(filled_quantity)
        
        # 如果订单已完全成交，从订单簿中移除
        if order.remaining_quantity == 0:
            self.remove_order(order_id)
        
        return order
    
    def get_order_book_snapshot(self, depth: int = 10) -> Dict[str, List[Dict[str, float]]]:
        """
        获取订单簿快照
        
        Args:
            depth: 深度，返回的价格档位数量
        
        Returns:
            包含买单和卖单的订单簿快照
        """
        buy_book = self._get_side_book(self.buy_orders, depth)
        sell_book = self._get_side_book(self.sell_orders, depth)
        
        return {
            "bids": buy_book,  # 买单列表，按价格降序
            "asks": sell_book  # 卖单列表，按价格升序
        }
    
    def _get_side_book(self, orders_heap: List[Tuple[float, float, str, Order]], depth: int) -> List[Dict[str, float]]:
        """
        获取一侧（买单或卖单）的订单簿快照
        
        Args:
            orders_heap: 订单优先队列
            depth: 深度，返回的价格档位数量
        
        Returns:
            格式化的订单簿快照列表
        """
        # 创建一个临时堆用于遍历，避免修改原始堆
        temp_heap = orders_heap.copy()
        removed = set()
        price_levels: Dict[float, float] = {}  # 价格 -> 总数量
        
        # 收集有效订单并按价格合并
        while temp_heap and len(price_levels) < depth:
            neg_price, timestamp, order_id, order = heapq.heappop(temp_heap)
            
            # 跳过已删除的订单
            if order_id in self.removed_orders or order_id in removed:
                removed.add(order_id)
                continue
            
            # 对于买单，需要将负价格转回正价格
            price = -neg_price if order.is_buy_order() else order.price
            
            # 市价单不显示在订单簿快照中
            if price == 0.0:
                continue
            
            # 合并相同价格的订单数量
            if price in price_levels:
                price_levels[price] += order.remaining_quantity
            else:
                price_levels[price] = order.remaining_quantity
        
        # 转换为列表并排序
        result = [{"price": price, "quantity": quantity} for price, quantity in price_levels.items()]
        
        # 买单按价格降序，卖单按价格升序
        if orders_heap == self.buy_orders:
            result.sort(key=lambda x: -x["price"])
        else:
            result.sort(key=lambda x: x["price"])
        
        return result[:depth]  # 限制返回深度
    
    def get_total_volume(self) -> Dict[str, float]:
        """
        获取订单簿总成交量
        
        Returns:
            包含买单和卖单总数量的字典
        """
        buy_volume = sum(order.remaining_quantity for order in self.order_map.values() if order.is_buy_order())
        sell_volume = sum(order.remaining_quantity for order in self.order_map.values() if order.is_sell_order())
        
        return {
            "buy_volume": buy_volume,
            "sell_volume": sell_volume
        }
    
    def get_order_count(self) -> Dict[str, int]:
        """
        获取订单簿订单数量
        
        Returns:
            包含买单和卖单数量的字典
        """
        buy_count = sum(1 for order in self.order_map.values() if order.is_buy_order())
        sell_count = sum(1 for order in self.order_map.values() if order.is_sell_order())
        
        return {
            "buy_count": buy_count,
            "sell_count": sell_count,
            "total_count": buy_count + sell_count
        }