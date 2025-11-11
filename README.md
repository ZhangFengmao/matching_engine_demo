# 交易撮合系统框架

Python 3.10+开发的交易撮合系统框架demo，遵循价格优先、时间优先、T+0和市价单优先等规则

## 项目结构

```
matching_system_demo/
├── README.md               # 项目说明文档
├── requirements.txt        # 项目依赖
├── matching_engine/        # 撮合引擎核心包
│   ├── __init__.py         # 包初始化文件
│   ├── constants.py        # 常量定义
│   ├── models.py           # 数据模型（订单、成交记录等）
│   ├── order_book.py       # 订单簿实现
│   ├── matcher.py          # 撮合引擎核心逻辑
│   └── exceptions.py       # 自定义异常
├── examples/               # 示例代码
│   └── simple_example.py   # 简单使用示例
```

## 撮合规则

1. **价格优先**：较高价格的买单优先于较低价格的买单；较低价格的卖单优先于较高价格的卖单
2. **时间优先**：在相同价格下，先到达的订单优先撮合
3. **T+0**：支持同一交易品种的即时交易
4. **市价单优先**：市价单（价格为0.0）可以与任何价格的对手盘撮合，并享有撮合优先权

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 使用示例

参见 examples/simple_example.py


