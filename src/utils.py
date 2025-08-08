"""
富途牛牛期权交易系统工具函数
"""
import re
import uuid
from typing import Tuple, Dict, Any
from datetime import datetime

from .types import (
    OptionTradingAction, TradingMarket, WebhookSignalPayload
)
from .logger import get_logger

log = get_logger("utils")


def generate_request_id() -> str:
    """生成请求ID"""
    timestamp = int(datetime.now().timestamp() * 1000)
    random_part = str(uuid.uuid4())[:8]
    return f"req_{timestamp}_{random_part}"


def parse_symbol_for_options(symbol: str) -> Tuple[str, TradingMarket]:
    """解析交易对符号，提取标的和市场信息"""
    symbol = symbol.upper().strip()
    
    # 移除常见的后缀
    symbol = re.sub(r'(USD|USDT|USDC)$', '', symbol)
    
    # 美股常见标的
    us_stocks = {
        'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'NFLX',
        'SPY', 'QQQ', 'IWM', 'DIA', 'VIX', 'GLD', 'SLV', 'TLT', 'XLE'
    }
    
    # 港股常见标的（使用数字代码）
    hk_stocks = {
        '00700',  # 腾讯
        '09988',  # 阿里巴巴
        '03690',  # 美团
        '02318',  # 中国平安
        '01299',  # 友邦保险
        '00005',  # 汇丰控股
    }
    
    # 检查是否为港股代码格式
    if re.match(r'^\d{5}$', symbol) or symbol in hk_stocks:
        return symbol, TradingMarket.HK
    
    # 检查是否为美股
    if symbol in us_stocks:
        return symbol, TradingMarket.US
    
    # 默认返回美股市场
    return symbol, TradingMarket.US


def determine_trading_action(market_position: str, prev_market_position: str,
                           side: str, comment: str = None) -> OptionTradingAction:
    """根据市场仓位变化确定交易动作"""
    current_pos = market_position.lower().strip()
    prev_pos = prev_market_position.lower().strip()
    trade_side = side.lower().strip()
    
    log.info(f"确定交易动作: {prev_pos} → {current_pos}, 方向: {trade_side}")
    
    # 情况1: 从无仓位开仓
    if prev_pos == 'flat' and current_pos != 'flat':
        if current_pos == 'long':
            log.info('交易动作: open_long (从无仓位开多仓)')
            return OptionTradingAction.OPEN_LONG
        elif current_pos == 'short':
            log.info('交易动作: open_short (从无仓位开空仓)')
            return OptionTradingAction.OPEN_SHORT
    
    # 情况2: 平仓到无仓位
    if current_pos == 'flat' and prev_pos != 'flat':
        if prev_pos == 'long':
            if comment and '止损' in comment:
                log.info('交易动作: stop_long (止损多仓)')
                return OptionTradingAction.STOP_LONG
            else:
                log.info('交易动作: close_long (平多仓)')
                return OptionTradingAction.CLOSE_LONG
        elif prev_pos == 'short':
            if comment and '止损' in comment:
                log.info('交易动作: stop_short (止损空仓)')
                return OptionTradingAction.STOP_SHORT
            else:
                log.info('交易动作: close_short (平空仓)')
                return OptionTradingAction.CLOSE_SHORT
    
    # 情况3: 仓位方向改变 (long ↔ short)
    if prev_pos != 'flat' and current_pos != 'flat' and prev_pos != current_pos:
        # 先平掉原有仓位
        if prev_pos == 'long':
            log.info('交易动作: close_long (仓位方向改变，先平多仓)')
            return OptionTradingAction.CLOSE_LONG
        elif prev_pos == 'short':
            log.info('交易动作: close_short (仓位方向改变，先平空仓)')
            return OptionTradingAction.CLOSE_SHORT
    
    # 情况4: 同方向仓位调整
    if prev_pos == current_pos and prev_pos != 'flat':
        if current_pos == 'long':
            if trade_side == 'buy':
                log.info('交易动作: open_long (增加多仓)')
                return OptionTradingAction.OPEN_LONG
            else:
                log.info('交易动作: reduce_long (减少多仓)')
                return OptionTradingAction.REDUCE_LONG
        elif current_pos == 'short':
            if trade_side == 'sell':
                log.info('交易动作: open_short (增加空仓)')
                return OptionTradingAction.OPEN_SHORT
            else:
                log.info('交易动作: reduce_short (减少空仓)')
                return OptionTradingAction.REDUCE_SHORT
    
    # 默认情况：根据交易方向判断
    if trade_side == 'buy':
        log.info('交易动作: open_long (默认买入开多)')
        return OptionTradingAction.OPEN_LONG
    else:
        log.info('交易动作: open_short (默认卖出开空)')
        return OptionTradingAction.OPEN_SHORT


class ValidationResult:
    """验证结果"""
    def __init__(self, success: bool, message: str = ""):
        self.success = success
        self.message = message


def validate_webhook_payload(payload_data: Dict[str, Any]) -> ValidationResult:
    """验证webhook载荷"""
    if not payload_data:
        return ValidationResult(False, "请求体为空")
    
    # 检查必需字段
    required_fields = ['accountName', 'side', 'symbol', 'size']
    missing_fields = []
    
    for field in required_fields:
        if field not in payload_data or not payload_data[field]:
            missing_fields.append(field)
    
    if missing_fields:
        return ValidationResult(False, f"缺少必需字段: {', '.join(missing_fields)}")
    
    # 验证字段格式
    try:
        # 验证交易方向
        side = payload_data['side'].lower()
        if side not in ['buy', 'sell']:
            return ValidationResult(False, f"无效的交易方向: {payload_data['side']}")
        
        # 验证数量
        size = float(payload_data['size'])
        if size <= 0:
            return ValidationResult(False, f"无效的数量: {payload_data['size']}")
        
        # 验证价格（如果提供）
        if 'price' in payload_data and payload_data['price']:
            price = float(payload_data['price'])
            if price <= 0:
                return ValidationResult(False, f"无效的价格: {payload_data['price']}")
        
        # 验证Delta值（如果提供）
        if 'delta1' in payload_data and payload_data['delta1'] is not None:
            delta1 = float(payload_data['delta1'])
            if abs(delta1) > 1:
                return ValidationResult(False, f"无效的Delta值: {payload_data['delta1']}")
        
        # 验证最小到期天数（如果提供）
        if 'n' in payload_data and payload_data['n'] is not None:
            n = int(payload_data['n'])
            if n < 0:
                return ValidationResult(False, f"无效的最小到期天数: {payload_data['n']}")
        
    except (ValueError, TypeError) as e:
        return ValidationResult(False, f"字段格式错误: {e}")
    
    return ValidationResult(True, "验证通过")


def format_option_code(underlying: str, expiry_date: str, strike_price: float,
                      option_type: str, market: TradingMarket) -> str:
    """格式化期权代码"""
    if market == TradingMarket.US:
        # 美股期权格式: AAPL240119C00150000
        expiry_str = expiry_date.replace('-', '')[-6:]  # YYMMDD
        strike_str = f"{int(strike_price * 1000):08d}"
        type_str = option_type[0].upper()  # C or P
        return f"{underlying}{expiry_str}{type_str}{strike_str}"
    elif market == TradingMarket.HK:
        # 港股期权格式: HK.00700240119C150.000
        expiry_str = expiry_date.replace('-', '')[-6:]  # YYMMDD
        type_str = option_type[0].upper()  # C or P
        return f"HK.{underlying}{expiry_str}{type_str}{strike_price:.3f}"
    else:
        return f"{underlying}_{expiry_date}_{strike_price}_{option_type}"


def calculate_option_value(spot_price: float, strike_price: float, time_to_expiry: float,
                         volatility: float, risk_free_rate: float = 0.05,
                         option_type: str = 'call') -> float:
    """计算期权理论价值（Black-Scholes模型简化版）"""
    try:
        import math
        from scipy.stats import norm
        
        # Black-Scholes公式
        d1 = (math.log(spot_price / strike_price) + 
              (risk_free_rate + 0.5 * volatility ** 2) * time_to_expiry) / (volatility * math.sqrt(time_to_expiry))
        d2 = d1 - volatility * math.sqrt(time_to_expiry)
        
        if option_type.lower() == 'call':
            option_value = (spot_price * norm.cdf(d1) - 
                          strike_price * math.exp(-risk_free_rate * time_to_expiry) * norm.cdf(d2))
        else:  # put
            option_value = (strike_price * math.exp(-risk_free_rate * time_to_expiry) * norm.cdf(-d2) - 
                          spot_price * norm.cdf(-d1))
        
        return max(option_value, 0)
        
    except ImportError:
        log.warning("scipy未安装，无法计算期权理论价值")
        return 0.0
    except Exception as e:
        log.error(f"计算期权价值失败: {e}")
        return 0.0


def get_next_expiry_date(min_days: int = 7) -> str:
    """获取下一个到期日期"""
    from datetime import datetime, timedelta
    
    current_date = datetime.now()
    target_date = current_date + timedelta(days=min_days)
    
    # 找到下一个周五
    days_until_friday = (4 - target_date.weekday()) % 7
    if days_until_friday == 0 and target_date.weekday() != 4:
        days_until_friday = 7
    
    next_friday = target_date + timedelta(days=days_until_friday)
    return next_friday.strftime('%Y-%m-%d')


def safe_float(value: Any, default: float = 0.0) -> float:
    """安全转换为浮点数"""
    try:
        return float(value) if value is not None else default
    except (ValueError, TypeError):
        return default


def safe_int(value: Any, default: int = 0) -> int:
    """安全转换为整数"""
    try:
        return int(value) if value is not None else default
    except (ValueError, TypeError):
        return default
