# 数据模型定义

import uuid
import time
from dataclasses import dataclass, field
from typing import Optional, Literal

from .constants import (
    ORDER_TYPE_LIMIT,
    ORDER_TYPE_MARKET,
    SIDE_BUY,
    SIDE_SELL,
    ORDER_STATUS_NEW,
    ORDER_STATUS_PARTIALLY_FILLED,
    ORDER_STATUS_FILLED,
    ORDER_STATUS_CANCELLED,
    ORDER_STATUS_REJECTED
)
from .exceptions import (
    OrderValidationError,
    InvalidOrderTypeError,
    InvalidOrderSideError
)


@dataclass
class Order:
    """
    订单模型
    
    Attributes:
        order_id: 订单ID，唯一标识一个订单
        symbol: 交易对符号，如 "BTC/USD"
        side: 订单方向，"BUY" 或 "SELL"
        price: 订单价格，0.0 表示市价单
        quantity: 订单数量
        remaining_quantity: 剩余未成交数量
        order_type: 订单类型，"LIMIT" 或 "MARKET"
        status: 订单状态
        user_id: 用户ID
        timestamp: 订单创建时间戳
        update_timestamp: 订单最后更新时间戳
    """
    symbol: str
    side: str
    price: float
    quantity: float
    user_id: str
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    remaining_quantity: Optional[float] = None
    order_type: Optional[str] = None
    status: str = ORDER_STATUS_NEW
    timestamp: float = field(default_factory=time.time)
    update_timestamp: float = field(default_factory=time.time)
    
    def __post_init__(self):
        """初始化后的验证和处理"""
        # 验证订单方向
        if self.side not in [SIDE_BUY, SIDE_SELL]:
            raise InvalidOrderSideError(f"无效的订单方向: {self.side}")
        
        # 根据价格确定订单类型
        if self.price == 0.0:
            self.order_type = ORDER_TYPE_MARKET
        else:
            self.order_type = ORDER_TYPE_LIMIT
        
        # 验证订单类型
        if self.order_type not in [ORDER_TYPE_LIMIT, ORDER_TYPE_MARKET]:
            raise InvalidOrderTypeError(f"无效的订单类型: {self.order_type}")
        
        # 验证数量
        if self.quantity <= 0:
            raise OrderValidationError("订单数量必须大于0")
        
        # 验证价格（对于限价单）
        if self.order_type == ORDER_TYPE_LIMIT and self.price <= 0:
            raise OrderValidationError("限价单价格必须大于0")
        
        # 初始化剩余数量
        self.remaining_quantity = self.quantity
    
    def update_remaining(self, quantity: float) -> None:
        """
        更新剩余未成交数量
        
        Args:
            quantity: 已成交的数量
        """
        if quantity > self.remaining_quantity:
            raise OrderValidationError("成交数量不能大于剩余数量")
        
        self.remaining_quantity -= quantity
        self.update_timestamp = time.time()
        
        # 更新订单状态
        if self.remaining_quantity == 0:
            self.status = ORDER_STATUS_FILLED
        elif self.remaining_quantity < self.quantity:
            self.status = ORDER_STATUS_PARTIALLY_FILLED
    
    def cancel(self) -> None:
        """取消订单"""
        if self.status in [ORDER_STATUS_FILLED, ORDER_STATUS_CANCELLED]:
            raise OrderValidationError(f"无法取消状态为 {self.status} 的订单")
        
        self.status = ORDER_STATUS_CANCELLED
        self.update_timestamp = time.time()
    
    def is_market_order(self) -> bool:
        """判断是否为市价单"""
        return self.order_type == ORDER_TYPE_MARKET
    
    def is_limit_order(self) -> bool:
        """判断是否为限价单"""
        return self.order_type == ORDER_TYPE_LIMIT
    
    def is_buy_order(self) -> bool:
        """判断是否为买单"""
        return self.side == SIDE_BUY
    
    def is_sell_order(self) -> bool:
        """判断是否为卖单"""
        return self.side == SIDE_SELL
    
    def __lt__(self, other):
        """用于订单簿排序
        买单：价格高的优先，相同价格时间早的优先
        卖单：价格低的优先，相同价格时间早的优先
        """
        if not isinstance(other, Order):
            raise TypeError("只能与Order类型比较")
        
        if self.side != other.side:
            raise ValueError("只能比较相同方向的订单")
        
        # 市价单优先级最高
        if self.is_market_order() and other.is_limit_order():
            return True
        if self.is_limit_order() and other.is_market_order():
            return False
        
        # 限价单的价格优先规则
        if self.side == SIDE_BUY:
            # 买单：价格高的优先
            if abs(self.price - other.price) > 1e-8:  # 使用精度比较浮点数
                return self.price > other.price
        else:  # SIDE_SELL
            # 卖单：价格低的优先
            if abs(self.price - other.price) > 1e-8:
                return self.price < other.price
        
        # 价格相同，时间早的优先
        return self.timestamp < other.timestamp


@dataclass
class Trade:
    """
    成交记录模型
    
    Attributes:
        trade_id: 成交ID，唯一标识一笔成交
        symbol: 交易对符号
        price: 成交价格
        quantity: 成交数量
        buyer_order_id: 买方订单ID
        seller_order_id: 卖方订单ID
        buyer_user_id: 买方用户ID
        seller_user_id: 卖方用户ID
        timestamp: 成交时间戳
    """
    symbol: str
    price: float
    quantity: float
    buyer_order_id: str
    seller_order_id: str
    buyer_user_id: str
    seller_user_id: str
    trade_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)
    
    def __post_init__(self):
        """初始化后的验证"""
        if self.price <= 0:
            raise OrderValidationError("成交价格必须大于0")
        if self.quantity <= 0:
            raise OrderValidationError("成交数量必须大于0")