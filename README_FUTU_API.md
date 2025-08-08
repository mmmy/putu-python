# 富途牛牛期权交易系统 - 真实API使用指南

## 📋 概述

本系统已经完全移除了模拟数据，现在直接调用富途OpenAPI获取真实的账户信息、持仓和订单数据。

## 🔧 富途API实现

### 已实现的API调用

1. **账户资金信息** - `accinfo_query`
   - 文档: https://openapi.futunn.com/futu-api-doc/trade/get-acc-info.html
   - 实现: `src/futu_client.py:get_account_info()`
   - 返回: 总资产、现金、市值、盈亏等信息

2. **持仓列表** - `position_list_query`
   - 文档: https://openapi.futunn.com/futu-api-doc/trade/get-position-list.html
   - 实现: `src/futu_client.py:get_positions()`
   - 返回: 持仓代码、数量、成本价、市值、盈亏等

3. **订单列表** - `order_list_query`
   - 文档: https://openapi.futunn.com/futu-api-doc/trade/get-order-list.html
   - 实现: `src/futu_client.py:get_order_history()`
   - 返回: 订单ID、状态、成交信息等

## 🚀 启动步骤

### 1. 安装富途牛牛客户端

1. 下载富途牛牛客户端: https://www.futunn.com/download
2. 安装并登录您的富途账户
3. 确保账户已开通相应的交易权限

### 2. 启动富途OpenD

1. 在富途牛牛客户端中，找到"API接口"或"OpenD"选项
2. 启动OpenD程序
3. 确保OpenD在以下地址运行：
   - 主机: `127.0.0.1`
   - 端口: `11111`

### 3. 配置账户信息

编辑 `config/accounts.yml` 文件：

```yaml
accounts:
  - name: "my_account"
    description: "我的交易账户"
    enabled: true
    futu_config:
      # 您的富途账户ID
      account_id: "your_real_account_id"
      # 交易环境：REAL（真实）或 SIMULATE（模拟）
      trade_env: "SIMULATE"  # 建议先用模拟环境测试
      # 交易市场：HK（港股）、US（美股）
      trade_market: "US"
      # 交易密码MD5（用于解锁交易）
      trade_pwd_md5: "your_trade_password_md5"
```

### 4. 启动系统

```bash
# 使用完整版本（需要富途OpenD连接）
python app.py

# 或使用演示版本（无需富途连接）
python app_no_futu.py
```

## 📊 API端点

### 账户资金信息
```
GET /api/account/{account_name}/info
```

返回示例：
```json
{
  "success": true,
  "data": {
    "account_id": "your_account_id",
    "account_name": "my_account",
    "trade_env": "SIMULATE",
    "trade_market": "US",
    "total_assets": 100000.00,
    "cash": 85000.00,
    "market_val": 15000.00,
    "frozen_cash": 0.00,
    "avl_withdrawal_cash": 85000.00,
    "currency": "USD",
    "unrealized_pl": 1500.00,
    "realized_pl": 2500.00,
    "today_pl": 500.00,
    "max_power_short": 50000.00,
    "max_power_long": 150000.00
  }
}
```

### 持仓信息
```
GET /api/account/{account_name}/positions
```

返回示例：
```json
{
  "success": true,
  "data": [
    {
      "code": "US.AAPL240119C00150000",
      "position_side": "LONG",
      "qty": 5,
      "can_sell_qty": 5,
      "cost_price": 5.25,
      "cost_price_valid": true,
      "market_val": 2750.00,
      "nominal_price": 5.50,
      "unrealized_pl": 125.00,
      "realized_pl": 0.00,
      "today_buy_qty": 0,
      "today_sell_qty": 0
    }
  ]
}
```

### 订单历史
```
GET /api/account/{account_name}/orders
```

返回示例：
```json
{
  "success": true,
  "data": [
    {
      "order_id": "12345678901",
      "code": "US.AAPL240119C00150000",
      "stock_name": "AAPL 240119 150.00 Call",
      "trd_side": "BUY",
      "order_type": "LIMIT",
      "order_status": "FILLED_ALL",
      "qty": 5,
      "price": 5.25,
      "create_time": "2024-01-15 09:30:00",
      "updated_time": "2024-01-15 09:30:15",
      "dealt_qty": 5,
      "dealt_avg_price": 5.25
    }
  ]
}
```

## ⚠️ 注意事项

1. **安全性**: 
   - 建议先在模拟环境中测试
   - 不要在生产环境中使用DEBUG模式
   - 妥善保管您的账户信息和密码

2. **API限制**:
   - 富途API有调用频率限制
   - 某些功能需要相应的交易权限
   - 实盘交易需要足够的资金和权限

3. **错误处理**:
   - 系统会在富途OpenD未连接时返回503错误
   - 账户认证失败时会返回相应错误信息
   - 所有API调用都有完整的错误处理

## 🔧 故障排除

### 富途OpenD连接失败
- 确保富途牛牛客户端已登录
- 检查OpenD是否在127.0.0.1:11111运行
- 检查防火墙设置

### 账户认证失败
- 验证账户ID是否正确
- 检查交易密码MD5是否正确
- 确认账户有相应的交易权限

### API调用失败
- 检查网络连接
- 验证账户配置
- 查看系统日志获取详细错误信息

## 📚 相关文档

- [富途OpenAPI文档](https://openapi.futunn.com/futu-api-doc/)
- [富途Python SDK](https://github.com/FutunnOpen/py-futu-api)
- [富途开发者社区](https://developer.futunn.com/)

## 🎯 下一步

1. 配置您的真实富途账户信息
2. 启动富途OpenD
3. 运行 `python app.py` 启动系统
4. 访问 http://127.0.0.1:3006 查看真实数据
5. 根据需要自定义和扩展功能
