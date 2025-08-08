# 富途牛牛期权交易系统

基于富途牛牛API的期权交易系统，支持TradingView信号接收和自动化期权交易。

## 功能特性

- 🔗 **富途API集成**: 连接富途OpenD，支持真实和模拟交易
- 📊 **期权交易**: 自动化期权合约选择、下单、仓位管理
- 📡 **TradingView集成**: 接收TradingView webhook信号
- 🎯 **智能选择**: 基于Delta值的期权合约选择策略
- 🛡️ **风险控制**: 订单数量限制、每日交易次数限制
- 📱 **企业微信通知**: 交易结果实时通知
- 📈 **多市场支持**: 支持美股、港股期权交易
- 🗄️ **数据记录**: 完整的交易记录和仓位管理

## 系统架构

```
富途牛牛期权交易系统
├── TradingView信号接收
├── 富途API客户端
├── 期权交易逻辑
├── 风险控制模块
├── 数据库记录
└── 企业微信通知
```

## 安装部署

### 1. 环境要求

- Python 3.8+
- 富途OpenD客户端
- 富途牛牛账户

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置富途OpenD

1. 下载并安装富途OpenD
2. 启动OpenD，默认监听 `127.0.0.1:11111`
3. 在OpenD中登录富途账户

### 4. 配置系统

1. 复制配置文件模板：
```bash
cp config/accounts.example.yml config/accounts.yml
cp .env.example .env
```

2. 编辑 `config/accounts.yml`，配置账户信息：
```yaml
accounts:
  - name: "account_1"
    description: "主交易账户"
    enabled: true
    futu_config:
      account_id: "your_account_id_here"
      trade_env: "SIMULATE"  # REAL 或 SIMULATE
      trade_market: "US"     # US 或 HK
      trade_pwd_md5: "your_trade_password_md5_here"
    wechat_bot:
      webhook_url: "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=your_key"
      enabled: true
```

3. 编辑 `.env` 文件，配置环境变量

### 5. 启动系统

```bash
python app.py
```

系统将在 `http://127.0.0.1:5000` 启动。

## API接口

### 健康检查
```
GET /health
```

### TradingView Webhook
```
POST /webhook/signal
Content-Type: application/json

{
  "accountName": "account_1",
  "side": "buy",
  "symbol": "AAPL",
  "size": "1",
  "price": "150.50",
  "marketPosition": "long",
  "prevMarketPosition": "flat",
  "delta1": 0.3,
  "n": 7
}
```

### 账户列表
```
GET /api/accounts
```

### 交易状态
```
GET /api/trading/status
```

## TradingView配置

在TradingView中配置Webhook URL：
```
http://your-server:5000/webhook/signal
```

信号格式示例：
```json
{
  "accountName": "{{strategy.account}}",
  "side": "{{strategy.order.action}}",
  "symbol": "{{ticker}}",
  "size": "{{strategy.order.contracts}}",
  "price": "{{close}}",
  "marketPosition": "{{strategy.market_position}}",
  "prevMarketPosition": "{{strategy.prev_market_position}}",
  "delta1": 0.3,
  "n": 7
}
```

## 期权交易策略

### Delta值策略
系统支持基于Delta值的期权选择：
- `delta1 > 0`: 选择看涨期权(Call)
- `delta1 < 0`: 选择看跌期权(Put)
- 系统会自动选择最接近目标Delta值的期权合约

### 到期日选择
- `n`: 最小到期天数，默认7天
- 系统会选择满足最小到期天数要求的期权合约

### 交易动作
- `open_long`: 开多仓
- `open_short`: 开空仓
- `close_long`: 平多仓
- `close_short`: 平空仓
- `reduce_long`: 减多仓
- `reduce_short`: 减空仓
- `stop_long`: 止损多仓
- `stop_short`: 止损空仓

## 风险控制

### 订单限制
- 单笔订单最大数量限制
- 每日最大交易次数限制

### 账户保护
- 交易密码加密存储
- 模拟/真实环境隔离
- 详细的交易记录和审计

## 监控和通知

### 企业微信通知
- 交易成功/失败通知
- 系统启动/关闭通知
- 错误和异常通知

### 日志记录
- 详细的操作日志
- 错误日志单独记录
- 日志文件自动轮转

## 测试

运行测试脚本：
```bash
python test_webhook.py
```

## 目录结构

```
futu-options-trading/
├── app.py                 # 主应用
├── requirements.txt       # 依赖包
├── README.md             # 说明文档
├── test_webhook.py       # 测试脚本
├── .env.example          # 环境变量模板
├── config/
│   └── accounts.example.yml  # 配置文件模板
├── src/
│   ├── __init__.py
│   ├── types.py          # 类型定义
│   ├── config.py         # 配置管理
│   ├── logger.py         # 日志管理
│   ├── database.py       # 数据库管理
│   ├── futu_client.py    # 富途API客户端
│   ├── option_trading.py # 期权交易逻辑
│   ├── utils.py          # 工具函数
│   └── notifications.py  # 通知模块
├── data/                 # 数据目录
└── logs/                 # 日志目录
```

## 注意事项

1. **安全性**: 
   - 交易密码使用MD5加密
   - 建议先在模拟环境测试
   - 生产环境请设置适当的风控参数

2. **网络连接**:
   - 确保富途OpenD正常运行
   - 检查网络连接稳定性
   - 配置适当的超时时间

3. **期权交易风险**:
   - 期权交易具有高风险
   - 请充分了解期权交易规则
   - 建议设置合理的仓位大小

## 技术支持

如有问题，请检查：
1. 富途OpenD是否正常运行
2. 账户配置是否正确
3. 网络连接是否稳定
4. 日志文件中的错误信息

## 许可证

本项目仅供学习和研究使用，请遵守相关法律法规和交易所规则。
