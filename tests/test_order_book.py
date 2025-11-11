#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
订单簿单元测试
"""

import unittest
from typing import List, Dict

from matching_engine.order_book import OrderBook
from matching_engine.models import Order
from matching_engine.constants import SIDE_BUY, SIDE_SELL
from matching_engine.exceptions import OrderBookError, OrderNotFoundError


class TestOrderBook(unittest.TestCase):
    """
    订单簿测试类
    """
    
    def setUp(self):
        """
        每个测试用例执行前的设置
        """
        self.symbol = "BTC/USD"
        self.order_book = OrderBook(self.symbol)
    
    def test_add_order(self):
        """
        测试添加订单功能
        """
        # 创建买单
        buy_order = Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user1")
        self.order_book.add_order(buy_order)
        
        # 创建卖单
        sell_order = Order(self.symbol, SIDE_SELL, 10100.0, 0.5, "user2")
        self.order_book.add_order(sell_order)
        
        # 验证订单是否成功添加
        self.assertIn(buy_order.order_id, self.order_book.order_map)
        self.assertIn(sell_order.order_id, self.order_book.order_map)
        
        # 验证最优订单
        best_buy = self.order_book.get_best_buy_order()
        best_sell = self.order_book.get_best_sell_order()
        
        self.assertEqual(best_buy, buy_order)
        self.assertEqual(best_sell, sell_order)
    
    def test_add_order_wrong_symbol(self):
        """
        测试添加交易对不匹配的订单
        """
        order = Order("ETH/USD", SIDE_BUY, 10000.0, 1.0, "user1")
        
        with self.assertRaises(OrderBookError):
            self.order_book.add_order(order)
    
    def test_add_duplicate_order(self):
        """
        测试添加重复订单ID
        """
        order_id = "duplicate-id"
        order1 = Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user1", order_id=order_id)
        self.order_book.add_order(order1)
        
        order2 = Order(self.symbol, SIDE_SELL, 10100.0, 0.5, "user2", order_id=order_id)
        with self.assertRaises(OrderBookError):
            self.order_book.add_order(order2)
    
    def test_remove_order(self):
        """
        测试移除订单功能
        """
        # 添加订单
        buy_order = Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user1")
        self.order_book.add_order(buy_order)
        
        # 移除订单
        removed_order = self.order_book.remove_order(buy_order.order_id)
        
        # 验证订单已移除
        self.assertEqual(removed_order, buy_order)
        self.assertNotIn(buy_order.order_id, self.order_book.order_map)
        self.assertIn(buy_order.order_id, self.order_book.removed_orders)
        
        # 验证最优买单为空
        self.assertIsNone(self.order_book.get_best_buy_order())
    
    def test_remove_nonexistent_order(self):
        """
        测试移除不存在的订单
        """
        with self.assertRaises(OrderNotFoundError):
            self.order_book.remove_order("nonexistent-id")
    
    def test_get_order(self):
        """
        测试获取订单功能
        """
        # 添加订单
        order = Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user1")
        self.order_book.add_order(order)
        
        # 获取订单
        retrieved_order = self.order_book.get_order(order.order_id)
        
        # 验证获取的订单正确
        self.assertEqual(retrieved_order, order)
        
        # 获取不存在的订单
        self.assertIsNone(self.order_book.get_order("nonexistent-id"))
    
    def test_best_order_selection(self):
        """
        测试最优订单选择
        """
        # 添加多个买单，价格不同
        buy_order1 = Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user1")  # 价格最低
        buy_order2 = Order(self.symbol, SIDE_BUY, 10200.0, 1.0, "user2")  # 价格最高
        buy_order3 = Order(self.symbol, SIDE_BUY, 10100.0, 1.0, "user3")  # 价格中等
        
        self.order_book.add_order(buy_order1)
        self.order_book.add_order(buy_order2)
        self.order_book.add_order(buy_order3)
        
        # 最优买单应该是价格最高的
        best_buy = self.order_book.get_best_buy_order()
        self.assertEqual(best_buy, buy_order2)
        
        # 添加多个卖单，价格不同
        sell_order1 = Order(self.symbol, SIDE_SELL, 10300.0, 0.5, "user4")  # 价格最高
        sell_order2 = Order(self.symbol, SIDE_SELL, 10100.0, 0.5, "user5")  # 价格最低
        sell_order3 = Order(self.symbol, SIDE_SELL, 10200.0, 0.5, "user6")  # 价格中等
        
        self.order_book.add_order(sell_order1)
        self.order_book.add_order(sell_order2)
        self.order_book.add_order(sell_order3)
        
        # 最优卖单应该是价格最低的
        best_sell = self.order_book.get_best_sell_order()
        self.assertEqual(best_sell, sell_order2)
    
    def test_time_priority(self):
        """
        测试时间优先规则
        """
        # 添加多个相同价格的买单
        buy_order1 = Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user1")  # 时间最早
        buy_order2 = Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user2")  # 时间次之
        buy_order3 = Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user3")  # 时间最晚
        
        # 修改时间戳以确保顺序正确（在实际测试中可能需要更精确的控制）
        buy_order1.timestamp = 100
        buy_order2.timestamp = 200
        buy_order3.timestamp = 300
        
        self.order_book.add_order(buy_order1)
        self.order_book.add_order(buy_order2)
        self.order_book.add_order(buy_order3)
        
        # 最优买单应该是时间最早的
        best_buy = self.order_book.get_best_buy_order()
        self.assertEqual(best_buy, buy_order1)
        
        # 移除第一个买单后，第二个买单应该成为最优
        self.order_book.remove_order(buy_order1.order_id)
        best_buy = self.order_book.get_best_buy_order()
        self.assertEqual(best_buy, buy_order2)
    
    def test_matchable(self):
        """
        测试价格匹配判断
        """
        # 限价买单和限价卖单匹配
        self.assertTrue(self.order_book.matchable(10000.0, 10000.0))  # 价格相等
        self.assertTrue(self.order_book.matchable(10100.0, 10000.0))  # 买价高于卖价
        self.assertFalse(self.order_book.matchable(9900.0, 10000.0))  # 买价低于卖价
        
        # 市价单匹配
        self.assertTrue(self.order_book.matchable(0.0, 10000.0))  # 市价买单
        self.assertTrue(self.order_book.matchable(10000.0, 0.0))  # 市价卖单
        self.assertTrue(self.order_book.matchable(0.0, 0.0))  # 市价买单和市价卖单
    
    def test_update_order_quantity(self):
        """
        测试更新订单数量
        """
        # 添加订单
        order = Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user1")
        self.order_book.add_order(order)
        
        # 更新数量
        updated_order = self.order_book.update_order_quantity(order.order_id, 0.5)
        
        # 验证更新后的数量
        self.assertEqual(updated_order.remaining_quantity, 0.5)
        
        # 完全成交后订单应该被移除
        updated_order = self.order_book.update_order_quantity(order.order_id, 0.5)
        self.assertEqual(updated_order.remaining_quantity, 0.0)
        self.assertNotIn(order.order_id, self.order_book.order_map)
    
    def test_update_nonexistent_order(self):
        """
        测试更新不存在的订单
        """
        with self.assertRaises(OrderNotFoundError):
            self.order_book.update_order_quantity("nonexistent-id", 0.5)
    
    def test_get_order_book_snapshot(self):
        """
        测试获取订单簿快照
        """
        # 添加多个价格不同的订单
        self.order_book.add_order(Order(self.symbol, SIDE_BUY, 10200.0, 2.0, "user1"))
        self.order_book.add_order(Order(self.symbol, SIDE_BUY, 10100.0, 3.0, "user2"))
        self.order_book.add_order(Order(self.symbol, SIDE_BUY, 10200.0, 1.0, "user3"))  # 相同价格
        
        self.order_book.add_order(Order(self.symbol, SIDE_SELL, 10300.0, 1.5, "user4"))
        self.order_book.add_order(Order(self.symbol, SIDE_SELL, 10400.0, 2.5, "user5"))
        self.order_book.add_order(Order(self.symbol, SIDE_SELL, 10300.0, 0.5, "user6"))  # 相同价格
        
        # 获取快照
        snapshot = self.order_book.get_order_book_snapshot(depth=2)
        
        # 验证买单快照（按价格降序，相同价格合并）
        self.assertEqual(len(snapshot["bids"]), 2)
        self.assertEqual(snapshot["bids"][0]["price"], 10200.0)
        self.assertEqual(snapshot["bids"][0]["quantity"], 3.0)  # 2.0 + 1.0
        self.assertEqual(snapshot["bids"][1]["price"], 10100.0)
        self.assertEqual(snapshot["bids"][1]["quantity"], 3.0)
        
        # 验证卖单快照（按价格升序，相同价格合并）
        self.assertEqual(len(snapshot["asks"]), 2)
        self.assertEqual(snapshot["asks"][0]["price"], 10300.0)
        self.assertEqual(snapshot["asks"][0]["quantity"], 2.0)  # 1.5 + 0.5
        self.assertEqual(snapshot["asks"][1]["price"], 10400.0)
        self.assertEqual(snapshot["asks"][1]["quantity"], 2.5)
    
    def test_get_total_volume(self):
        """
        测试获取总成交量
        """
        # 添加订单
        self.order_book.add_order(Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user1"))
        self.order_book.add_order(Order(self.symbol, SIDE_BUY, 10100.0, 2.0, "user2"))
        self.order_book.add_order(Order(self.symbol, SIDE_SELL, 10200.0, 0.5, "user3"))
        self.order_book.add_order(Order(self.symbol, SIDE_SELL, 10300.0, 1.5, "user4"))
        
        # 获取总成交量
        volume = self.order_book.get_total_volume()
        
        # 验证总成交量
        self.assertEqual(volume["buy_volume"], 3.0)  # 1.0 + 2.0
        self.assertEqual(volume["sell_volume"], 2.0)  # 0.5 + 1.5
    
    def test_get_order_count(self):
        """
        测试获取订单数量
        """
        # 添加订单
        self.order_book.add_order(Order(self.symbol, SIDE_BUY, 10000.0, 1.0, "user1"))
        self.order_book.add_order(Order(self.symbol, SIDE_BUY, 10100.0, 2.0, "user2"))
        self.order_book.add_order(Order(self.symbol, SIDE_SELL, 10200.0, 0.5, "user3"))
        
        # 获取订单数量
        count = self.order_book.get_order_count()
        
        # 验证订单数量
        self.assertEqual(count["buy_count"], 2)
        self.assertEqual(count["sell_count"], 1)
        self.assertEqual(count["total_count"], 3)


if __name__ == "__main__":
    unittest.main()