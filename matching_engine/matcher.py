# 撮合引擎核心逻辑实现

from typing import List, Dict, Optional, Tuple

from .models import Order, Trade
from .order_book import OrderBook
from .constants import SIDE_BUY, SIDE_SELL, DEFAULT_SYMBOL
from .exceptions import (
    OrderValidationError,
    OrderNotFoundError,
    InsufficientVolumeError
)


class MatchingEngine:
    """
    撮合引擎类，负责处理订单的添加、取消和撮合逻辑
    
    遵循撮合规则：
    1. 价格优先：较高价格的买单优先于较低价格的买单；较低价格的卖单优先于较高价格的卖单
    2. 时间优先：在相同价格下，先到达的订单优先撮合
    3. T+0：支持同一交易品种的即时交易
    4. 市价单优先：市价单（价格为0.0）可以与任何价格的对手盘撮合，并享有撮合优先权
    """
    
    def __init__(self, symbol: str = DEFAULT_SYMBOL):
        """
        初始化撮合引擎
        
        Args:
            symbol: 交易对符号
        """
        self.symbol = symbol
        self.order_book = OrderBook(symbol)
        self.trades: List[Trade] = []  # 成交记录列表
        self.unmatched_orders: Dict[str, Order] = {}  # 未匹配的市价单
    
    def add_order(self, side: str, price: float, quantity: float, user_id: str, order_id: str = None) -> Tuple[Order, List[Trade]]:
        """
        添加订单到撮合引擎
        
        Args:
            side: 订单方向，"BUY" 或 "SELL"
            price: 订单价格，0.0 表示市价单
            quantity: 订单数量
            user_id: 用户ID
            order_id: 可选的订单ID，如果不提供则自动生成
        
        Returns:
            订单对象和成交记录列表的元组
        """
        # 创建订单对象
        if order_id:
            order = Order(self.symbol, side, price, quantity, user_id, order_id=order_id)
        else:
            order = Order(self.symbol, side, price, quantity, user_id)
        
        # 尝试撮合订单
        trades = []
        
        # 对于市价单，我们需要特殊处理
        if order.is_market_order():
            # 市价单直接尝试撮合，不进入订单簿
            trades = self._match_market_order(order)
            
            # 如果市价单未完全成交，记录下来（实际系统中可能会拒绝部分成交的市价单）
            if order.remaining_quantity > 0:
                self.unmatched_orders[order.order_id] = order
                # 注意：在实际系统中，可能需要设置市价单的有效期，或直接拒绝未完全成交的部分
        else:
            # 限价单先尝试撮合，剩余部分进入订单簿
            trades = self._match_limit_order(order)
            
            # 如果限价单未完全成交，将其添加到订单簿
            if order.remaining_quantity > 0:
                self.order_book.add_order(order)
        
        return order, trades
    
    def cancel_order(self, order_id: str) -> Optional[Order]:
        """
        取消订单
        
        Args:
            order_id: 要取消的订单ID
        
        Returns:
            取消的订单对象，如果订单不存在则返回None
        """
        # 检查是否为未匹配的市价单
        if order_id in self.unmatched_orders:
            order = self.unmatched_orders.pop(order_id)
            order.cancel()
            return order
        
        # 尝试从订单簿中移除
        try:
            order = self.order_book.remove_order(order_id)
            if order:
                order.cancel()
                return order
        except OrderNotFoundError:
            pass
        
        raise OrderNotFoundError(f"订单 {order_id} 不存在或已被撮合完成")
    
    def _match_market_order(self, order: Order) -> List[Trade]:
        """
        匹配市价单
        
        Args:
            order: 要匹配的市价单
        
        Returns:
            成交记录列表
        """
        trades = []
        
        if order.is_buy_order():
            # 市价买单匹配卖单
            while order.remaining_quantity > 0:
                best_sell_order = self.order_book.get_best_sell_order()
                if not best_sell_order:
                    break  # 没有可匹配的卖单
                
                # 计算成交数量（取两者较小值）
                match_quantity = min(order.remaining_quantity, best_sell_order.remaining_quantity)
                
                # 创建成交记录，使用卖单价格（最优卖出价）
                trade = Trade(
                    symbol=self.symbol,
                    price=best_sell_order.price,  # 买单匹配卖单时使用卖单价格
                    quantity=round(match_quantity, 8),  # 解决浮点数精度问题
                    buyer_order_id=order.order_id,
                    seller_order_id=best_sell_order.order_id,
                    buyer_user_id=order.user_id,
                    seller_user_id=best_sell_order.user_id
                )
                trades.append(trade)
                self.trades.append(trade)
                
                # 更新订单剩余数量
                order.update_remaining(match_quantity)
                self.order_book.update_order_quantity(best_sell_order.order_id, match_quantity)
        else:  # SELL
            # 市价卖单匹配买单
            while order.remaining_quantity > 0:
                best_buy_order = self.order_book.get_best_buy_order()
                if not best_buy_order:
                    break  # 没有可匹配的买单
                
                # 计算成交数量（取两者较小值）
                match_quantity = min(order.remaining_quantity, best_buy_order.remaining_quantity)
                
                # 创建成交记录，使用买单价格（最优买入价）
                trade = Trade(
                    symbol=self.symbol,
                    price=best_buy_order.price,  # 卖单匹配买单时使用买单价格
                    quantity=round(match_quantity, 8),  # 解决浮点数精度问题
                    buyer_order_id=best_buy_order.order_id,
                    seller_order_id=order.order_id,
                    buyer_user_id=best_buy_order.user_id,
                    seller_user_id=order.user_id
                )
                trades.append(trade)
                self.trades.append(trade)
                
                # 更新订单剩余数量
                order.update_remaining(match_quantity)
                self.order_book.update_order_quantity(best_buy_order.order_id, match_quantity)
        
        return trades
    
    def _match_limit_order(self, order: Order) -> List[Trade]:
        """
        匹配限价单
        
        Args:
            order: 要匹配的限价单
        
        Returns:
            成交记录列表
        """
        trades = []
        
        if order.is_buy_order():
            # 买单匹配卖单
            while order.remaining_quantity > 0:
                best_sell_order = self.order_book.get_best_sell_order()
                if not best_sell_order or not self.order_book.matchable(order.price, best_sell_order.price):
                    break  # 没有可匹配的卖单或价格不匹配
                
                # 计算成交数量（取两者较小值）
                match_quantity = min(order.remaining_quantity, best_sell_order.remaining_quantity)
                
                # 创建成交记录，使用卖单价格（最优卖出价）
                trade = Trade(
                    symbol=self.symbol,
                    price=best_sell_order.price,  # 买单匹配卖单时使用卖单价格
                    quantity=round(match_quantity, 8),  # 解决浮点数精度问题
                    buyer_order_id=order.order_id,
                    seller_order_id=best_sell_order.order_id,
                    buyer_user_id=order.user_id,
                    seller_user_id=best_sell_order.user_id
                )
                trades.append(trade)
                self.trades.append(trade)
                
                # 更新订单剩余数量
                order.update_remaining(match_quantity)
                self.order_book.update_order_quantity(best_sell_order.order_id, match_quantity)
        else:  # SELL
            # 卖单匹配买单
            while order.remaining_quantity > 0:
                best_buy_order = self.order_book.get_best_buy_order()
                if not best_buy_order or not self.order_book.matchable(best_buy_order.price, order.price):
                    break  # 没有可匹配的买单或价格不匹配
                
                # 计算成交数量（取两者较小值）
                match_quantity = min(order.remaining_quantity, best_buy_order.remaining_quantity)
                
                # 创建成交记录，使用买单价格（最优买入价）
                trade = Trade(
                    symbol=self.symbol,
                    price=best_buy_order.price,  # 卖单匹配买单时使用买单价格
                    quantity=round(match_quantity, 8),  # 解决浮点数精度问题
                    buyer_order_id=best_buy_order.order_id,
                    seller_order_id=order.order_id,
                    buyer_user_id=best_buy_order.user_id,
                    seller_user_id=order.user_id
                )
                trades.append(trade)
                self.trades.append(trade)
                
                # 更新订单剩余数量
                order.update_remaining(match_quantity)
                self.order_book.update_order_quantity(best_buy_order.order_id, match_quantity)
        
        return trades
    
    def get_order_book(self, depth: int = 10) -> Dict[str, List[Dict[str, float]]]:
        """
        获取订单簿快照
        
        Args:
            depth: 深度，返回的价格档位数量
        
        Returns:
            订单簿快照
        """
        return self.order_book.get_order_book_snapshot(depth)
    
    def get_trades(self) -> List[Trade]:
        """
        获取所有成交记录
        
        Returns:
            成交记录列表
        """
        return self.trades.copy()
    
    def get_order(self, order_id: str) -> Optional[Order]:
        """
        获取指定ID的订单
        
        Args:
            order_id: 订单ID
        
        Returns:
            订单对象，如果不存在则返回None
        """
        # 先检查未匹配的市价单
        if order_id in self.unmatched_orders:
            return self.unmatched_orders[order_id]
        
        # 再检查订单簿
        return self.order_book.get_order(order_id)
    
    def get_statistics(self) -> Dict[str, any]:
        """
        获取撮合引擎的统计信息
        
        Returns:
            统计信息字典
        """
        order_count = self.order_book.get_order_count()
        volume = self.order_book.get_total_volume()
        
        return {
            "symbol": self.symbol,
            "total_trades": len(self.trades),
            "unmatched_orders_count": len(self.unmatched_orders),
            **order_count,
            **volume
        }
    
    def clear(self) -> None:
        """
        清空撮合引擎状态（用于测试）
        """
        self.order_book = OrderBook(self.symbol)
        self.trades = []
        self.unmatched_orders = {}


# 简单的工厂函数，用于创建撮合引擎实例
def create_matching_engine(symbol: str = DEFAULT_SYMBOL) -> MatchingEngine:
    """
    创建撮合引擎实例
    
    Args:
        symbol: 交易对符号
    
    Returns:
        撮合引擎实例
    """
    return MatchingEngine(symbol)