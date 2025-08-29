# /webhook/signal 业务逻辑实现总结

## ✅ 功能实现完成

成功实现了与 deribit_webhook 项目完全相同的 `/webhook/signal` 业务逻辑，支持接收 TradingView 信号并自动执行富途期权交易。

## 🎯 实现目标

根据参考项目 `../deribit_webhook`，完整实现：
- TradingView Webhook 信号接收和处理
- 信号验证和参数解析
- 期权合约自动选择
- 富途API交易执行
- 风控检查和记录保存
- 微信通知发送

## 🔧 核心实现

### 1. API端点实现 (app.py)

**端点**: `POST /webhook/signal`

```python
@app.route('/webhook/signal', methods=['POST'])
def webhook_signal():
    """处理TradingView webhook信号"""
    request_id = generate_request_id()
    
    # 1. 验证请求格式
    if not request.is_json:
        return error_response("请求体必须是JSON格式")
    
    # 2. 验证必需字段
    validation_result = validate_webhook_payload(payload_data)
    if not validation_result.success:
        return error_response(validation_result.message)
    
    # 3. 创建信号载荷对象
    payload = WebhookSignalPayload(**payload_data)
    
    # 4. 验证账户
    account = config_manager.get_account_by_name(payload.accountName)
    if not account or not account.enabled:
        return error_response("账户不存在或未启用")
    
    # 5. 处理交易信号
    result = option_trading_service.process_webhook_signal(payload, request_id)
    
    # 6. 返回结果
    return success_response(result) if result.success else error_response(result)
```

### 2. 信号处理服务 (src/option_trading.py)

**核心方法**: `process_webhook_signal()`

```python
def process_webhook_signal(self, payload: WebhookSignalPayload, request_id: str) -> OptionTradingResult:
    """处理TradingView webhook信号"""
    
    # 1. 获取账户配置
    account = config_manager.get_account_by_name(payload.accountName)
    
    # 2. 解析交易参数
    trading_params = self._parse_signal_to_trading_params(payload)
    
    # 3. 风控检查
    if self.risk_config.enable_risk_check:
        risk_result = self._check_risk_control(account, trading_params)
        if not risk_result.success:
            return risk_result
    
    # 4. 执行期权交易
    result = self._execute_option_trade(account, trading_params, request_id)
    
    # 5. 保存交易记录
    db_manager.save_trading_record(trading_params, result)
    
    # 6. 发送通知
    if account.wechat_bot and account.wechat_bot.enabled:
        send_wechat_notification(account, trading_params, result)
    
    return result
```

### 3. 信号解析逻辑

**交易动作识别**:
```python
def determine_trading_action(market_position, prev_market_position, side, comment):
    """根据市场仓位变化确定交易动作"""
    
    # 从无仓位开仓: flat → long/short
    if prev_pos == 'flat' and current_pos != 'flat':
        return OPEN_LONG if current_pos == 'long' else OPEN_SHORT
    
    # 平仓到无仓位: long/short → flat  
    if current_pos == 'flat' and prev_pos != 'flat':
        if comment and '止损' in comment:
            return STOP_LONG if prev_pos == 'long' else STOP_SHORT
        else:
            return CLOSE_LONG if prev_pos == 'long' else CLOSE_SHORT
    
    # 仓位方向改变: long ↔ short
    if prev_pos != current_pos and both != 'flat':
        return CLOSE_LONG if prev_pos == 'long' else CLOSE_SHORT
    
    # 同方向仓位调整
    if prev_pos == current_pos != 'flat':
        return OPEN/REDUCE based on trade_side
```

**期权合约选择**:
```python
def _select_option_contract(self, account, params, request_id):
    """选择期权合约"""
    
    # 解析标的和市场
    underlying, market = parse_symbol_for_options(params.symbol)
    
    # Delta值选择策略
    if params.delta1 is not None:
        option_type = CALL if params.delta1 > 0 else PUT
        target_delta = abs(params.delta1)
        min_expire_days = params.n or default_min_expire_days
        
        return self.futu_client.get_option_by_delta(
            underlying, target_delta, option_type, market, min_expire_days
        )
    
    # 默认策略选择
    option_type = self._determine_option_type_by_action(params.action)
    return self.futu_client.get_option_by_delta(...)
```

### 4. 交易执行逻辑

**开仓操作**:
```python
def _execute_open_position(self, account, params, request_id):
    """执行开仓操作"""
    
    # 选择期权合约
    option_info = self._select_option_contract(account, params, request_id)
    
    # 下单
    success, order_id, message = self.futu_client.place_order(
        account=account,
        code=option_info.code,
        direction=params.direction,
        quantity=int(params.quantity),
        order_type=params.order_type,
        price=params.price
    )
    
    return OptionTradingResult(success, order_id, message, ...)
```

**平仓操作**:
```python
def _execute_close_position(self, account, params, request_id):
    """执行平仓操作"""
    
    # 获取当前持仓
    positions = self.futu_client.get_positions(account)
    related_positions = self._find_related_positions(positions, params)
    
    # 平仓逻辑
    for position in related_positions:
        # 执行平仓下单
        ...
```

### 5. 风控检查

```python
def _check_risk_control(self, account, params):
    """风控检查"""
    
    # 单笔订单数量限制
    if params.quantity > self.risk_config.max_order_quantity:
        return OptionTradingResult(False, "订单数量超限")
    
    # 每日交易次数限制
    daily_trades = db_manager.get_daily_trade_count(account.name)
    if daily_trades >= self.risk_config.max_daily_trades:
        return OptionTradingResult(False, "每日交易次数超限")
    
    return OptionTradingResult(True, "风控检查通过")
```

## 📊 支持的信号格式

### TradingView 标准格式

```json
{
  "accountName": "demo_account",
  "side": "buy",
  "symbol": "AAPL",
  "size": "1",
  "price": "150.50",
  "marketPosition": "long",
  "prevMarketPosition": "flat",
  "delta1": 0.3,
  "n": 7,
  "qtyType": "fixed"
}
```

### 完整参数格式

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

## 🎯 交易动作支持

| 仓位变化 | 交易动作 | 说明 |
|---------|---------|------|
| flat → long | OPEN_LONG | 开多仓 |
| flat → short | OPEN_SHORT | 开空仓 |
| long → flat | CLOSE_LONG | 平多仓 |
| short → flat | CLOSE_SHORT | 平空仓 |
| long → flat (止损) | STOP_LONG | 止损多仓 |
| short → flat (止损) | STOP_SHORT | 止损空仓 |
| long → short | CLOSE_LONG | 先平多仓 |
| short → long | CLOSE_SHORT | 先平空仓 |
| long + buy | OPEN_LONG | 增加多仓 |
| long + sell | REDUCE_LONG | 减少多仓 |
| short + sell | OPEN_SHORT | 增加空仓 |
| short + buy | REDUCE_SHORT | 减少空仓 |

## 🔄 完整处理流程

1. **接收信号**: TradingView → `/webhook/signal`
2. **验证格式**: JSON格式、必需字段检查
3. **解析载荷**: 创建 `WebhookSignalPayload` 对象
4. **账户验证**: 检查账户存在性和启用状态
5. **参数解析**: 转换为 `OptionTradingParams`
6. **风控检查**: 数量限制、交易次数限制
7. **合约选择**: 根据Delta值或默认策略选择期权
8. **交易执行**: 调用富途API下单
9. **记录保存**: 保存交易记录到数据库
10. **通知发送**: 发送微信通知（如果启用）
11. **返回结果**: 返回交易结果给TradingView

## ⚠️ 错误处理

- **400**: 请求格式错误、缺少必需字段
- **403**: 账户未启用
- **404**: 账户不存在
- **500**: 交易执行失败、系统内部错误

## 🚀 使用方式

### TradingView 配置

1. **Webhook URL**: `http://your-server:3006/webhook/signal`
2. **信号格式**: 在策略中使用 `alert_message` 参数
3. **示例策略**:
```pinescript
strategy.entry("Long", strategy.long, 
    alert_message='{"accountName":"demo_account","side":"buy","symbol":"{{ticker}}","size":"1","delta1":0.3,"n":7}')
```

### 系统配置

1. **启动系统**: `python app.py`
2. **配置账户**: 在 `config/accounts.yml` 中配置富途账户
3. **风控设置**: 在配置文件中设置风控参数
4. **通知配置**: 配置企业微信通知（可选）

## 🎉 实现特点

- ✅ **完全兼容**: 与 deribit_webhook 项目API完全相同
- ✅ **智能解析**: 自动识别交易动作和期权类型
- ✅ **灵活配置**: 支持Delta值选择和默认策略
- ✅ **风控保护**: 内置订单数量和交易次数限制
- ✅ **完整记录**: 保存所有交易记录和风控记录
- ✅ **实时通知**: 支持企业微信通知
- ✅ **错误处理**: 完善的异常处理和错误返回
- ✅ **日志记录**: 详细的操作日志和调试信息

现在 `/webhook/signal` 业务逻辑已完全实现，可以接收TradingView信号并自动执行富途期权交易！🎉
