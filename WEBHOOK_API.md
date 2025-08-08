# 富途牛牛期权交易系统 - Webhook API 文档

## 概述

本系统提供与 deribit_webhook 相同的 API 接口，支持接收 TradingView 信号并自动执行期权交易。

## 基础信息

- **基础URL**: `http://127.0.0.1:5000`
- **内容类型**: `application/json`
- **字符编码**: `UTF-8`

## API 接口

### 1. 健康检查

检查系统运行状态和服务连接情况。

**请求**
```
GET /health
```

**响应示例**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00",
  "version": "1.0.0",
  "services": {
    "config": "loaded",
    "futu_client": "connected",
    "option_trading": "ready"
  },
  "accounts": {
    "total": 2,
    "enabled": 1
  }
}
```

### 2. TradingView Webhook 信号

接收 TradingView 发送的交易信号并执行期权交易。

**请求**
```
POST /webhook/signal
Content-Type: application/json
```

**请求体参数**

| 参数 | 类型 | 必需 | 描述 |
|------|------|------|------|
| accountName | string | 是 | 账户名称 |
| side | string | 是 | 交易方向: "buy" 或 "sell" |
| symbol | string | 是 | 交易标的符号 (如: "AAPL", "SPY") |
| size | string | 是 | 交易数量 |
| price | string | 否 | 交易价格 |
| marketPosition | string | 否 | 当前市场仓位: "long", "short", "flat" |
| prevMarketPosition | string | 否 | 之前的市场仓位 |
| exchange | string | 否 | 交易所名称 |
| period | string | 否 | K线周期 |
| timestamp | string | 否 | 时间戳 |
| positionSize | string | 否 | 当前仓位大小 |
| id | string | 否 | 策略订单ID |
| tv_id | integer | 否 | TradingView信号ID |
| alertMessage | string | 否 | 警报消息 |
| comment | string | 否 | 注释 |
| qtyType | string | 否 | 数量类型: "fixed" 或 "cash" |
| delta1 | number | 否 | 期权Delta值 (-1 到 1) |
| n | integer | 否 | 最小到期天数 |
| delta2 | number | 否 | 目标Delta值 |

**请求示例**
```json
{
  "accountName": "account_1",
  "side": "buy",
  "exchange": "NASDAQ",
  "period": "5",
  "marketPosition": "long",
  "prevMarketPosition": "flat",
  "symbol": "AAPL",
  "price": "150.50",
  "timestamp": "1704067200000",
  "size": "1",
  "positionSize": "1",
  "id": "strategy_order_123",
  "tv_id": 12345,
  "alertMessage": "AAPL Long Signal",
  "comment": "Strategy triggered buy signal",
  "qtyType": "fixed",
  "delta1": 0.3,
  "n": 7
}
```

**响应示例**

成功响应:
```json
{
  "success": true,
  "message": "开仓下单成功: US.AAPL240119C00150000",
  "data": {
    "order_id": "12345678",
    "instrument_name": "US.AAPL240119C00150000",
    "executed_quantity": 1,
    "executed_price": 5.25
  },
  "timestamp": "2024-01-01T12:00:00",
  "request_id": "req_1704067200000_abc12345"
}
```

失败响应:
```json
{
  "success": false,
  "message": "账户不存在: invalid_account",
  "error": "Account not found",
  "timestamp": "2024-01-01T12:00:00",
  "request_id": "req_1704067200000_abc12345"
}
```

### 3. 账户列表

获取系统中配置的账户列表。

**请求**
```
GET /api/accounts
```

**响应示例**
```json
{
  "success": true,
  "data": [
    {
      "name": "account_1",
      "description": "主交易账户",
      "trade_env": "SIMULATE",
      "trade_market": "US",
      "enabled": true
    }
  ],
  "timestamp": "2024-01-01T12:00:00"
}
```

### 4. 交易状态

获取系统交易状态和配置信息。

**请求**
```
GET /api/trading/status
```

**响应示例**
```json
{
  "success": true,
  "data": {
    "service": "Futu Options Trading Service",
    "status": "active",
    "futu_connection": "connected",
    "enabled_accounts": 1,
    "accounts": [
      {
        "name": "account_1",
        "trade_env": "SIMULATE",
        "trade_market": "US"
      }
    ],
    "config": {
      "default_delta": 0.3,
      "default_min_expire_days": 7,
      "max_order_quantity": 100,
      "max_daily_trades": 50
    },
    "timestamp": "2024-01-01T12:00:00"
  }
}
```

## TradingView 配置

### Webhook URL 设置

在 TradingView 策略中设置 Webhook URL:
```
http://your-server-ip:5000/webhook/signal
```

### 信号格式模板

在 TradingView 策略的 `strategy.entry()` 或 `strategy.close()` 函数中添加 `alert_message`:

```pinescript
strategy.entry("Long", strategy.long, alert_message='{"accountName":"account_1","side":"buy","symbol":"{{ticker}}","size":"1","price":"{{close}}","marketPosition":"{{strategy.market_position}}","prevMarketPosition":"{{strategy.prev_market_position}}","delta1":0.3,"n":7}')
```

### 常用变量

| TradingView 变量 | 描述 |
|------------------|------|
| {{ticker}} | 交易标的符号 |
| {{close}} | 当前收盘价 |
| {{strategy.market_position}} | 当前策略仓位 |
| {{strategy.prev_market_position}} | 之前的策略仓位 |
| {{strategy.order.action}} | 订单动作 |
| {{strategy.order.contracts}} | 订单数量 |

## 期权交易逻辑

### 交易动作映射

系统根据 `marketPosition` 和 `prevMarketPosition` 的变化自动判断交易动作:

| 之前仓位 | 当前仓位 | 交易方向 | 动作 |
|----------|----------|----------|------|
| flat | long | buy | open_long |
| flat | short | sell | open_short |
| long | flat | sell | close_long |
| short | flat | buy | close_short |
| long | long | buy | open_long (加仓) |
| long | long | sell | reduce_long (减仓) |
| short | short | sell | open_short (加仓) |
| short | short | buy | reduce_short (减仓) |

### 期权选择策略

1. **基于 Delta 值选择**:
   - `delta1 > 0`: 选择看涨期权 (Call)
   - `delta1 < 0`: 选择看跌期权 (Put)
   - 系统选择最接近目标 Delta 值的期权合约

2. **到期日选择**:
   - `n`: 最小到期天数，默认 7 天
   - 系统选择满足最小到期天数的期权合约

3. **默认策略**:
   - 如果未指定 `delta1`，使用配置文件中的默认值
   - 根据交易动作自动选择期权类型

## 错误代码

| HTTP状态码 | 错误类型 | 描述 |
|------------|----------|------|
| 200 | 成功 | 请求处理成功 |
| 400 | 请求错误 | 请求参数错误或格式不正确 |
| 403 | 禁止访问 | 账户未启用或权限不足 |
| 404 | 未找到 | 账户或资源不存在 |
| 500 | 服务器错误 | 系统内部错误 |

## 风险控制

系统内置多层风险控制机制:

1. **订单限制**: 单笔订单最大数量限制
2. **频率限制**: 每日最大交易次数限制
3. **账户验证**: 交易前验证账户状态和权限
4. **参数验证**: 严格验证所有输入参数

## 监控和通知

### 企业微信通知

系统支持通过企业微信机器人发送交易通知:

- 交易成功/失败通知
- 系统启动/关闭通知
- 错误和异常通知

### 日志记录

所有操作都会记录详细日志:

- 请求日志: 记录所有 API 请求
- 交易日志: 记录所有交易操作
- 错误日志: 记录系统错误和异常

## 测试

使用提供的测试脚本验证系统功能:

```bash
python test_webhook.py
```

测试脚本会依次测试:
1. 健康检查接口
2. 账户列表接口
3. 交易状态接口
4. Webhook 信号接口

## 注意事项

1. **安全性**: 
   - 生产环境请使用 HTTPS
   - 设置适当的防火墙规则
   - 定期更新交易密码

2. **稳定性**:
   - 确保富途 OpenD 稳定运行
   - 监控网络连接状态
   - 设置合理的超时时间

3. **风险管理**:
   - 建议先在模拟环境测试
   - 设置合理的仓位大小
   - 定期检查交易记录
