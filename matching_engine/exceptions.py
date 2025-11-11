# 自定义异常类

class MatchingException(Exception):
    """撮合引擎基础异常类"""
    pass


class OrderValidationError(MatchingException):
    """订单验证错误"""
    pass


class OrderNotFoundError(MatchingException):
    """订单未找到错误"""
    pass


class InsufficientVolumeError(MatchingException):
    """交易量不足错误"""
    pass


class InvalidOrderTypeError(MatchingException):
    """无效订单类型错误"""
    pass


class InvalidOrderSideError(MatchingException):
    """无效订单方向错误"""
    pass


class OrderBookError(MatchingException):
    """订单簿错误"""
    pass