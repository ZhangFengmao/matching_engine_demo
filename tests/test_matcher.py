#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
撮合引擎单元测试
"""

import unittest
from typing import List, Dict

from matching_engine.matcher import MatchingEngine
from matching_engine.constants import SIDE_BUY, SIDE_SELL
from matching_engine.exceptions import OrderNotFoundError


class TestMatchingEngine(unittest.TestCase):
    """
    撮合引擎测试类
    """
    
    def setUp(self):
        """
        每个测试用例执行前的设置
        """
        self.symbol = "BTC/USD"
        self.engine = MatchingEngine(self.symbol)
    
    def test_add_limit_order_no_match(self):
        """
        测试添加不会立即匹配的限价单
        """
        # 添加买单
        buy_order, trades = self.engine.add_order(SIDE_BUY, 10000.0, 1.0, "user1")
        
        # 验证没有成交
        self.assertEqual(len(trades), 0)
        
        # 验证订单在订单簿中
        self.assertIsNotNone(self.engine.get_order(buy_order.order_id))
        
        # 添加价格不匹配的卖单
        sell_order, trades = self.engine.add_order(SIDE_SELL, 10100.0, 0.5, "user2")
        
        # 验证没有成交
        self.assertEqual(len(trades), 0)
        
        # 验证两个订单都在订单簿中
        self.assertIsNotNone(self.engine.get_order(buy_order.order_id))
        self.assertIsNotNone(self.engine.get_order(sell_order.order_id))
    
    def test_add_limit_order_match(self):
        """
        测试添加会立即匹配的限价单
        """
        # 添加买单
        buy_order, buy_trades = self.engine.add_order(SIDE_BUY, 10000.0, 1.0, "user1")
        self.assertEqual(len(buy_trades), 0)
        
        # 添加可匹配的卖单
        sell_order, sell_trades = self.engine.add_order(SIDE_SELL, 9999.0, 0.5, "user2")
        
        # 验证有一笔成交
        self.assertEqual(len(sell_trades), 1)
        
        # 验证成交详情
        trade = sell_trades[0]
        self.assertEqual(trade.symbol, self.symbol)
        self.assertEqual(trade.price, 10000.0)  # 买单先进入订单簿，是被动订单，使用买单价格
        self.assertAlmostEqual(trade.quantity, 0.5, places=8)
        self.assertEqual(trade.buyer_order_id, buy_order.order_id)
        self.assertEqual(trade.seller_order_id, sell_order.order_id)
        self.assertEqual(trade.buyer_user_id, "user1")
        self.assertEqual(trade.seller_user_id, "user2")
        
        # 验证订单状态
        updated_buy_order = self.engine.get_order(buy_order.order_id)
        updated_sell_order = self.engine.get_order(sell_order.order_id)
        
        self.assertEqual(updated_buy_order.remaining_quantity, 0.5)  # 部分成交
        self.assertIsNone(updated_sell_order)  # 卖单应该完全成交并被移除
        
        # 验证成交记录
        all_trades = self.engine.get_trades()
        self.assertEqual(len(all_trades), 1)
        self.assertEqual(all_trades[0], trade)
    
    def test_add_market_order(self):
        """
        测试添加市价单
        """
        # 添加限价卖单
        self.engine.add_order(SIDE_SELL, 10000.0, 0.5, "user1")
        self.engine.add_order(SIDE_SELL, 10100.0, 0.3, "user2")
        
        # 添加市价买单
        market_buy_order, trades = self.engine.add_order(SIDE_BUY, 0.0, 0.7, "user3")
        
        # 验证成交
        self.assertEqual(len(trades), 2)  # 应该与两个卖单成交
        
        # 验证第一笔成交（与价格最低的卖单）
        self.assertEqual(trades[0].price, 10000.0)
        self.assertEqual(trades[0].quantity, 0.5)
        
        # 验证第二笔成交（与下一个卖单）
        self.assertEqual(trades[1].price, 10100.0)
        self.assertAlmostEqual(trades[1].quantity, 0.2, places=8)  # 使用近似相等处理浮点数精度问题
        
        # 验证市价单应该被完全成交
        self.assertEqual(market_buy_order.remaining_quantity, 0.0)
        
        # 验证剩余的限价卖单
        order_book = self.engine.get_order_book()
        self.assertEqual(len(order_book["asks"]), 1)
        self.assertEqual(order_book["asks"][0]["price"], 10100.0)
        self.assertAlmostEqual(order_book["asks"][0]["quantity"], 0.1, places=8)  # 0.3 - 0.2，使用近似相等处理浮点数精度问题
    
    def test_add_market_order_insufficient_volume(self):
        """
        测试添加市场深度不足的市价单
        """
        # 添加少量限价卖单
        self.engine.add_order(SIDE_SELL, 10000.0, 0.5, "user1")
        
        # 添加大量市价买单
        market_buy_order, trades = self.engine.add_order(SIDE_BUY, 0.0, 1.0, "user2")
        
        # 验证部分成交
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].quantity, 0.5)
        
        # 验证市价单剩余数量
        self.assertEqual(market_buy_order.remaining_quantity, 0.5)
        
        # 验证市价单在未匹配订单中
        self.assertIn(market_buy_order.order_id, self.engine.unmatched_orders)
    
    def test_cancel_order(self):
        """
        测试取消订单
        """
        # 添加订单
        buy_order, _ = self.engine.add_order(SIDE_BUY, 10000.0, 1.0, "user1")
        
        # 取消订单
        cancelled_order = self.engine.cancel_order(buy_order.order_id)
        
        # 验证订单已取消
        self.assertEqual(cancelled_order.order_id, buy_order.order_id)
        self.assertEqual(cancelled_order.status, "CANCELLED")
        
        # 验证订单不在订单簿中
        with self.assertRaises(OrderNotFoundError):
            self.engine.cancel_order(buy_order.order_id)
    
    def test_cancel_nonexistent_order(self):
        """
        测试取消不存在的订单
        """
        with self.assertRaises(OrderNotFoundError):
            self.engine.cancel_order("nonexistent-id")
    
    def test_cancel_market_order(self):
        """
        测试取消未匹配的市价单
        """
        # 添加少量限价卖单
        self.engine.add_order(SIDE_SELL, 10000.0, 0.5, "user1")
        
        # 添加大量市价买单
        market_buy_order, _ = self.engine.add_order(SIDE_BUY, 0.0, 1.0, "user2")
        
        # 取消市价单
        cancelled_order = self.engine.cancel_order(market_buy_order.order_id)
        
        # 验证市价单已取消
        self.assertEqual(cancelled_order.status, "CANCELLED")
        self.assertNotIn(market_buy_order.order_id, self.engine.unmatched_orders)
    
    def test_price_priority(self):
        """
        测试价格优先规则
        """
        # 添加不同价格的买单
        self.engine.add_order(SIDE_BUY, 10000.0, 1.0, "user1")  # 价格较低
        self.engine.add_order(SIDE_BUY, 10100.0, 1.0, "user2")  # 价格较高
        
        # 添加卖单
        sell_order, trades = self.engine.add_order(SIDE_SELL, 9999.0, 0.5, "user3")
        
        # 验证与价格较高的买单成交
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].buyer_user_id, "user2")
        
        # 查看买单剩余数量
        order_book = self.engine.get_order_book()
        self.assertEqual(order_book["bids"][0]["price"], 10100.0)  # 高价买单剩余
        self.assertEqual(order_book["bids"][0]["quantity"], 0.5)
        self.assertEqual(order_book["bids"][1]["price"], 10000.0)  # 低价买单完整
        self.assertEqual(order_book["bids"][1]["quantity"], 1.0)
    
    def test_time_priority(self):
        """
        测试时间优先规则
        """
        # 添加相同价格的买单
        order1, _ = self.engine.add_order(SIDE_BUY, 10000.0, 1.0, "user1")  # 先添加
        order2, _ = self.engine.add_order(SIDE_BUY, 10000.0, 1.0, "user2")  # 后添加
        
        # 修改时间戳以确保顺序正确（在实际测试中可能需要更精确的控制）
        order1.timestamp = 100
        order2.timestamp = 200
        
        # 添加卖单
        sell_order, trades = self.engine.add_order(SIDE_SELL, 9999.0, 0.5, "user3")
        
        # 验证与先添加的买单成交
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].buyer_order_id, order1.order_id)
        
        # 查看订单剩余数量
        updated_order1 = self.engine.get_order(order1.order_id)
        updated_order2 = self.engine.get_order(order2.order_id)
        
        self.assertEqual(updated_order1.remaining_quantity, 0.5)
        self.assertEqual(updated_order2.remaining_quantity, 1.0)
    
    def test_market_order_priority(self):
        """
        测试市价单优先规则
        """
        # 添加限价卖单
        self.engine.add_order(SIDE_SELL, 10000.0, 0.5, "user1")
        
        # 添加限价买单和市价买单
        self.engine.add_order(SIDE_BUY, 9999.0, 0.5, "user2")  # 限价买单（价格不匹配）
        market_buy_order, trades = self.engine.add_order(SIDE_BUY, 0.0, 0.5, "user3")  # 市价买单
        
        # 验证市价单与卖单成交
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0].buyer_user_id, "user3")
        
        # 验证卖单已完全成交
        order_book = self.engine.get_order_book()
        self.assertEqual(len(order_book["asks"]), 0)
        self.assertEqual(len(order_book["bids"]), 1)  # 限价买单仍然存在
    
    def test_get_order_book(self):
        """
        测试获取订单簿
        """
        # 添加多个订单
        self.engine.add_order(SIDE_BUY, 10200.0, 2.0, "user1")
        self.engine.add_order(SIDE_BUY, 10100.0, 3.0, "user2")
        self.engine.add_order(SIDE_SELL, 10300.0, 1.5, "user3")
        self.engine.add_order(SIDE_SELL, 10400.0, 2.5, "user4")
        
        # 获取订单簿
        order_book = self.engine.get_order_book()
        
        # 验证订单簿结构
        self.assertIn("bids", order_book)
        self.assertIn("asks", order_book)
        
        # 验证买单（按价格降序）
        self.assertEqual(len(order_book["bids"]), 2)
        self.assertEqual(order_book["bids"][0]["price"], 10200.0)
        self.assertEqual(order_book["bids"][0]["quantity"], 2.0)
        self.assertEqual(order_book["bids"][1]["price"], 10100.0)
        self.assertEqual(order_book["bids"][1]["quantity"], 3.0)
        
        # 验证卖单（按价格升序）
        self.assertEqual(len(order_book["asks"]), 2)
        self.assertEqual(order_book["asks"][0]["price"], 10300.0)
        self.assertEqual(order_book["asks"][0]["quantity"], 1.5)
        self.assertEqual(order_book["asks"][1]["price"], 10400.0)
        self.assertEqual(order_book["asks"][1]["quantity"], 2.5)
    
    def test_get_statistics(self):
        """
        测试获取统计信息
        """
        # 添加订单并撮合
        self.engine.add_order(SIDE_BUY, 10000.0, 1.0, "user1")
        self.engine.add_order(SIDE_SELL, 9999.0, 0.5, "user2")  # 会与买单部分成交
        
        # 获取统计信息
        stats = self.engine.get_statistics()
        
        # 验证统计信息
        self.assertEqual(stats["symbol"], self.symbol)
        self.assertEqual(stats["total_trades"], 1)
        self.assertEqual(stats["buy_count"], 1)  # 买单部分成交，仍在订单簿
        self.assertEqual(stats["sell_count"], 0)  # 卖单完全成交，不在订单簿
        self.assertEqual(stats["total_count"], 1)
        self.assertEqual(stats["unmatched_orders_count"], 0)
        self.assertEqual(stats["buy_volume"], 0.5)  # 买单剩余0.5
        self.assertEqual(stats["sell_volume"], 0.0)
    
    def test_clear(self):
        """
        测试清空撮合引擎
        """
        # 添加订单并撮合
        self.engine.add_order(SIDE_BUY, 10000.0, 1.0, "user1")
        self.engine.add_order(SIDE_SELL, 9999.0, 0.5, "user2")
        
        # 验证有成交记录
        self.assertEqual(len(self.engine.get_trades()), 1)
        
        # 清空引擎
        self.engine.clear()
        
        # 验证清空后状态
        self.assertEqual(len(self.engine.get_trades()), 0)
        self.assertEqual(len(self.engine.get_order_book()["bids"]), 0)
        self.assertEqual(len(self.engine.get_order_book()["asks"]), 0)
        self.assertEqual(len(self.engine.unmatched_orders), 0)


if __name__ == "__main__":
    unittest.main()