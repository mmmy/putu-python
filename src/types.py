"""
富途牛牛期权交易系统类型定义
"""
from typing import Dict, List, Optional, Union, Literal
from dataclasses import dataclass
from enum import Enum


# 富途交易环境
class TradingEnvironment(Enum):
    REAL = "REAL"           # 真实交易
    SIMULATE = "SIMULATE"   # 模拟交易


# 富途交易市场
class TradingMarket(Enum):
    HK = "HK"      # 港股
    US = "US"      # 美股
    CN = "CN"      # A股


# 期权类型
class OptionType(Enum):
    CALL = "CALL"   # 看涨期权
    PUT = "PUT"     # 看跌期权


# 交易方向
class TradingDirection(Enum):
    BUY = "BUY"     # 买入
    SELL = "SELL"   # 卖出


# 订单类型
class OrderType(Enum):
    MARKET = "MARKET"   # 市价单
    LIMIT = "LIMIT"     # 限价单


# 期权交易动作类型
class OptionTradingAction(Enum):
    OPEN_LONG = "open_long"       # 开多仓
    OPEN_SHORT = "open_short"     # 开空仓
    CLOSE_LONG = "close_long"     # 平多仓
    CLOSE_SHORT = "close_short"   # 平空仓
    REDUCE_LONG = "reduce_long"   # 减多仓
    REDUCE_SHORT = "reduce_short" # 减空仓
    STOP_LONG = "stop_long"       # 止损多仓
    STOP_SHORT = "stop_short"     # 止损空仓


@dataclass
class FutuAccountConfig:
    """富途账户配置"""
    account_id: str                    # 富途账户ID
    trade_env: TradingEnvironment      # 交易环境
    trade_market: TradingMarket        # 交易市场
    trade_pwd_md5: str                 # 交易密码MD5


@dataclass
class WeChatBotConfig:
    """企业微信机器人配置"""
    webhook_url: str
    enabled: bool = True
    timeout: int = 10000
    retry_count: int = 3
    retry_delay: int = 1000


@dataclass
class AccountConfig:
    """账户配置"""
    name: str
    description: str
    enabled: bool
    futu_config: FutuAccountConfig
    wechat_bot: Optional[WeChatBotConfig] = None


@dataclass
class OpenDConfig:
    """OpenD连接配置"""
    host: str = "127.0.0.1"
    port: int = 11111
    connection_timeout: int = 30
    max_reconnect_attempts: int = 3


@dataclass
class TradingConfig:
    """交易配置"""
    default_option_strategy: str = "delta_based"
    default_min_expire_days: int = 7
    default_delta: float = 0.3
    order_timeout: int = 30
    enable_progressive_pricing: bool = True


@dataclass
class RiskControlConfig:
    """风控配置"""
    max_order_quantity: int = 100
    max_daily_trades: int = 50
    enable_risk_check: bool = True


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    file_path: str = "logs/futu_options.log"
    max_file_size: int = 100
    backup_count: int = 5


@dataclass
class GlobalSettings:
    """全局设置"""
    opend: OpenDConfig
    trading: TradingConfig
    risk_control: RiskControlConfig
    logging: LoggingConfig


@dataclass
class SystemConfig:
    """系统配置"""
    accounts: List[AccountConfig]
    settings: GlobalSettings


@dataclass
class WebhookSignalPayload:
    """TradingView Webhook信号载荷"""
    accountName: str                    # 账户名
    side: str                          # 交易方向: buy/sell
    symbol: str                        # 交易对符号
    size: str                          # 订单数量/合约数
    exchange: Optional[str] = None     # 交易所名称
    period: Optional[str] = None       # K线周期
    marketPosition: Optional[str] = None # 当前市场仓位: long/short/flat
    prevMarketPosition: Optional[str] = None # 之前的市场仓位
    price: Optional[str] = None        # 当前价格
    timestamp: Optional[str] = None    # 时间戳
    positionSize: Optional[str] = None # 当前仓位大小
    id: Optional[str] = None          # 策略订单ID
    tv_id: Optional[int] = None        # TradingView信号ID
    alertMessage: Optional[str] = None # 警报消息
    comment: Optional[str] = None      # 注释
    qtyType: str = "fixed"            # 数量类型: fixed/cash
    delta1: Optional[float] = None     # 期权Delta值
    n: Optional[int] = None           # 最小到期天数
    delta2: Optional[float] = None     # 目标Delta值


@dataclass
class OptionTradingParams:
    """期权交易参数"""
    account_name: str
    direction: TradingDirection
    action: OptionTradingAction
    symbol: str
    quantity: float
    price: Optional[float] = None
    order_type: OrderType = OrderType.LIMIT
    instrument_name: Optional[str] = None
    qty_type: str = "fixed"
    delta1: Optional[float] = None
    delta2: Optional[float] = None
    n: Optional[int] = None
    tv_id: Optional[int] = None
    close_ratio: Optional[float] = None


@dataclass
class OptionTradingResult:
    """期权交易结果"""
    success: bool
    message: str
    order_id: Optional[str] = None
    instrument_name: Optional[str] = None
    executed_quantity: Optional[float] = None
    executed_price: Optional[float] = None
    order_label: Optional[str] = None
    final_order_state: Optional[str] = None
    error: Optional[str] = None


@dataclass
class WebhookResponse:
    """Webhook响应"""
    success: bool
    message: str
    data: Optional[Dict] = None
    error: Optional[str] = None
    timestamp: str = ""
    request_id: Optional[str] = None


@dataclass
class FutuOptionInfo:
    """富途期权信息"""
    code: str                          # 期权代码
    name: str                          # 期权名称
    option_type: OptionType            # 期权类型
    strike_price: float                # 行权价
    expiry_date: str                   # 到期日期
    underlying: str                    # 标的股票
    lot_size: int                      # 每手股数
    delta: Optional[float] = None      # Delta值
    gamma: Optional[float] = None      # Gamma值
    theta: Optional[float] = None      # Theta值
    vega: Optional[float] = None       # Vega值


@dataclass
class FutuPosition:
    """富途仓位信息"""
    code: str                          # 股票/期权代码
    position_side: str                 # 持仓方向
    qty: float                         # 持仓数量
    can_sell_qty: float               # 可卖数量
    cost_price: float                 # 成本价
    cost_price_valid: bool            # 成本价是否有效
    market_val: float                 # 市值
    nominal_price: float              # 名义价格
    unrealized_pl: float              # 未实现盈亏
    realized_pl: float                # 已实现盈亏
    today_buy_qty: float              # 今日买入数量
    today_sell_qty: float             # 今日卖出数量


@dataclass
class OrderInfo:
    """订单信息"""
    order_id: str                      # 订单ID
    code: str                          # 股票/期权代码
    stock_name: str                    # 股票名称
    trd_side: str                      # 交易方向
    order_type: str                    # 订单类型
    order_status: str                  # 订单状态
    qty: float                         # 订单数量
    price: float                       # 订单价格
    create_time: str                   # 创建时间
    updated_time: str                  # 更新时间
    dealt_qty: float                   # 成交数量
    dealt_avg_price: float            # 成交均价
