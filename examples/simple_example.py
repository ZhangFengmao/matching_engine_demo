#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
撮合系统使用示例
"""

import sys
import os


sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from matching_engine.matcher import MatchingEngine
from matching_engine.constants import SIDE_BUY, SIDE_SELL


def simple_matching_example():
    """
    简单撮合示例
    """
    print("===== 交易撮合系统示例 =====")
    
    # 创建撮合引擎实例
    engine = MatchingEngine("BTC/USD")
    
    print("\n1. 添加限价买单和限价卖单")
    # 添加一个限价买单：价格10000.0，数量1.0
    buy_order1, buy_trades1 = engine.add_order(SIDE_BUY, 10000.0, 1.0, "user1")
    print(f"添加买单: {buy_order1.order_id}, 价格: 10000.0, 数量: 1.0, 用户: user1")
    print(f"买单成交: {len(buy_trades1)}笔")
    
    # 添加一个限价卖单：价格10100.0，数量0.5（与买单价格不匹配，不会成交）
    sell_order1, sell_trades1 = engine.add_order(SIDE_SELL, 10100.0, 0.5, "user2")
    print(f"添加卖单: {sell_order1.order_id}, 价格: 10100.0, 数量: 0.5, 用户: user2")
    print(f"卖单成交: {len(sell_trades1)}笔")
    
    # 查看当前订单簿
    order_book = engine.get_order_book()
    print("\n当前订单簿:")
    print(f"买单: {order_book['bids']}")
    print(f"卖单: {order_book['asks']}")
    
    print("\n2. 添加可匹配的限价单")
    # 添加一个限价卖单：价格9999.0，数量0.8（与买单价格匹配，会成交）
    sell_order2, sell_trades2 = engine.add_order(SIDE_SELL, 9999.0, 0.8, "user3")
    print(f"添加卖单: {sell_order2.order_id}, 价格: 9999.0, 数量: 0.8, 用户: user3")
    print(f"卖单成交: {len(sell_trades2)}笔")
    
    # 显示成交记录
    if sell_trades2:
        trade = sell_trades2[0]
        print(f"成交详情: 价格={trade.price}, 数量={trade.quantity}")
    
    # 查看更新后的订单簿
    order_book = engine.get_order_book()
    print("\n更新后的订单簿:")
    print(f"买单: {order_book['bids']}")
    print(f"卖单: {order_book['asks']}")
    
    print("\n3. 添加市价单")
    # 添加一个市价买单：数量0.3
    market_buy_order, market_buy_trades = engine.add_order(SIDE_BUY, 0.0, 0.3, "user4")
    print(f"添加市价买单: {market_buy_order.order_id}, 数量: 0.3, 用户: user4")
    print(f"市价买单成交: {len(market_buy_trades)}笔")
    
    # 显示成交记录
    for i, trade in enumerate(market_buy_trades):
        print(f"成交{i+1}详情: 价格={trade.price}, 数量={trade.quantity}")
    
    # 查看更新后的订单簿
    order_book = engine.get_order_book()
    print("\n更新后的订单簿:")
    print(f"买单: {order_book['bids']}")
    print(f"卖单: {order_book['asks']}")
    
    print("\n4. 取消订单")
    # 尝试取消之前的卖单
    try:
        cancelled_order = engine.cancel_order(sell_order1.order_id)
        print(f"成功取消订单: {cancelled_order.order_id}")
    except Exception as e:
        print(f"取消订单失败: {e}")
    
    # 查看最终订单簿
    order_book = engine.get_order_book()
    print("\n最终订单簿:")
    print(f"买单: {order_book['bids']}")
    print(f"卖单: {order_book['asks']}")
    
    # 显示统计信息
    stats = engine.get_statistics()
    print("\n撮合引擎统计信息:")
    print(f"总成交笔数: {stats['total_trades']}")
    print(f"订单总数: {stats['total_count']}")
    print(f"买单数量: {stats['buy_count']}")
    print(f"卖单数量: {stats['sell_count']}")
    print(f"未匹配订单数: {stats['unmatched_orders_count']}")
    print(f"买单总量: {stats['buy_volume']}")
    print(f"卖单总量: {stats['sell_volume']}")


def time_priority_example():
    """
    时间优先规则示例
    """
    print("\n===== 时间优先规则示例 =====")
    
    # 创建新的撮合引擎实例
    engine = MatchingEngine("ETH/USD")
    
    # 添加两个相同价格的买单
    buy_order1, _ = engine.add_order(SIDE_BUY, 2000.0, 2.0, "user1")
    print(f"添加买单1: {buy_order1.order_id}, 价格: 2000.0, 数量: 2.0")
    
    buy_order2, _ = engine.add_order(SIDE_BUY, 2000.0, 3.0, "user2")
    print(f"添加买单2: {buy_order2.order_id}, 价格: 2000.0, 数量: 3.0")
    
    # 添加一个卖单，会优先与先到达的买单匹配
    sell_order, trades = engine.add_order(SIDE_SELL, 1999.0, 1.0, "user3")
    print(f"添加卖单: {sell_order.order_id}, 价格: 1999.0, 数量: 1.0")
    
    # 显示成交信息
    if trades:
        trade = trades[0]
        print(f"成交详情: 买方订单ID={trade.buyer_order_id}, 价格={trade.price}, 数量={trade.quantity}")
        # 应该看到与buy_order1成交
    
    # 查看买单1的剩余数量
    order1 = engine.get_order(buy_order1.order_id)
    print(f"买单1剩余数量: {order1.remaining_quantity}")  # 应该是1.0
    
    order2 = engine.get_order(buy_order2.order_id)
    print(f"买单2剩余数量: {order2.remaining_quantity}")  # 应该是3.0


def market_order_priority_example():
    """
    市价单优先规则示例
    """
    print("\n===== 市价单优先规则示例 =====")
    
    # 创建新的撮合引擎实例
    engine = MatchingEngine("SOL/USD")
    
    # 添加限价买单和限价卖单
    limit_buy, _ = engine.add_order(SIDE_BUY, 100.0, 5.0, "user1")
    print(f"添加限价买单: {limit_buy.order_id}, 价格: 100.0, 数量: 5.0")
    
    limit_sell1, _ = engine.add_order(SIDE_SELL, 101.0, 2.0, "user2")
    print(f"添加限价卖单1: {limit_sell1.order_id}, 价格: 101.0, 数量: 2.0")
    
    limit_sell2, _ = engine.add_order(SIDE_SELL, 102.0, 3.0, "user3")
    print(f"添加限价卖单2: {limit_sell2.order_id}, 价格: 102.0, 数量: 3.0")
    
    # 添加市价买单，应该优先匹配
    market_buy, market_trades = engine.add_order(SIDE_BUY, 0.0, 4.0, "user4")
    print(f"添加市价买单: {market_buy.order_id}, 数量: 4.0")
    
    # 显示成交信息
    print(f"市价单成交笔数: {len(market_trades)}")
    for i, trade in enumerate(market_trades):
        print(f"成交{i+1}详情: 价格={trade.price}, 数量={trade.quantity}, 卖方订单ID={trade.seller_order_id}")
    
    # 查看限价卖单的剩余数量
    sell1 = engine.get_order(limit_sell1.order_id)
    print(f"限价卖单1剩余数量: {sell1.remaining_quantity if sell1 else 0.0}")  # 应该是0.0
    
    sell2 = engine.get_order(limit_sell2.order_id)
    print(f"限价卖单2剩余数量: {sell2.remaining_quantity if sell2 else 0.0}")  # 应该是1.0


if __name__ == "__main__":
    # 运行示例
    simple_matching_example()
    time_priority_example()
    market_order_priority_example()
    
    print("\n===== 示例运行完成 =====")