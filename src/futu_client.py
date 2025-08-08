"""
富途牛牛API客户端
"""
import time
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timedelta
import pandas as pd

try:
    from futu import *
except ImportError:
    raise ImportError("请安装富途API: pip install futu-api")

from .config import config_manager
from .logger import get_logger
from .types import (
    AccountConfig, TradingEnvironment, TradingMarket, TradingDirection,
    OrderType, OptionType, FutuOptionInfo, FutuPosition, OrderInfo
)

log = get_logger("futu_client")


class FutuClient:
    """富途API客户端"""
    
    def __init__(self):
        self.opend_config = config_manager.get_opend_config()
        self.quote_ctx: Optional[OpenQuoteContext] = None
        self.trade_ctx: Optional[OpenSecTradeContext] = None
        self._connected = False
        self._authenticated_accounts = {}  # 缓存已认证的账户
        
        self._init_connections()
    
    def _init_connections(self):
        """初始化连接"""
        try:
            # 初始化行情连接
            self.quote_ctx = OpenQuoteContext(
                host=self.opend_config.host,
                port=self.opend_config.port
            )

            # 初始化交易连接 - 使用港股市场作为默认
            self.trade_ctx = OpenSecTradeContext(
                filter_trdmarket=TrdMarket.HK,
                host=self.opend_config.host,
                port=self.opend_config.port,
                security_firm=SecurityFirm.FUTUSECURITIES
            )

            self._connected = True
            log.info(f"富途API连接成功: {self.opend_config.host}:{self.opend_config.port}")

        except Exception as e:
            log.warning(f"富途API连接失败: {e}")
            log.warning("系统将在无富途连接模式下运行")
            self._connected = False
            self.quote_ctx = None
            self.trade_ctx = None
    
    def is_connected(self) -> bool:
        """检查连接状态"""
        return self._connected and self.quote_ctx is not None and self.trade_ctx is not None
    
    def authenticate_account(self, account: AccountConfig) -> bool:
        """认证账户（解锁交易）"""
        if not self.is_connected():
            log.error("富途API未连接")
            return False
        
        try:
            # 检查是否已认证
            if account.name in self._authenticated_accounts:
                log.info(f"账户 {account.name} 已认证")
                return True
            
            # 模拟环境不需要解锁
            if account.futu_config.trade_env == TradingEnvironment.SIMULATE:
                log.info(f"模拟账户 {account.name} 无需解锁")
                self._authenticated_accounts[account.name] = True
                return True
            
            # 真实环境需要解锁
            if not account.futu_config.trade_pwd_md5:
                log.error(f"账户 {account.name} 缺少交易密码")
                return False
            
            ret, data = self.trade_ctx.unlock_trade(account.futu_config.trade_pwd_md5)
            if ret == RET_OK:
                log.info(f"账户 {account.name} 解锁成功")
                self._authenticated_accounts[account.name] = True
                return True
            else:
                log.error(f"账户 {account.name} 解锁失败: {data}")
                return False
                
        except Exception as e:
            log.error(f"账户 {account.name} 认证异常: {e}")
            return False
    
    def get_option_chain(self, underlying: str, market: TradingMarket = TradingMarket.US,
                        option_type: Optional[OptionType] = None,
                        min_expire_days: int = 7) -> List[FutuOptionInfo]:
        """获取期权链"""
        if not self.is_connected():
            log.error("富途API未连接")
            return []
        
        try:
            # 构造标的代码
            if market == TradingMarket.US:
                stock_code = f"US.{underlying}"
            elif market == TradingMarket.HK:
                stock_code = f"HK.{underlying}"
            else:
                log.error(f"不支持的市场: {market}")
                return []
            
            # 获取期权链
            ret, data = self.quote_ctx.get_option_chain(stock_code)
            if ret != RET_OK:
                log.error(f"获取期权链失败: {data}")
                return []
            
            options = []
            current_time = datetime.now()
            min_expire_date = current_time + timedelta(days=min_expire_days)
            
            for _, row in data.iterrows():
                # 解析到期日期
                try:
                    expire_date = datetime.strptime(row['expiry_date'], '%Y-%m-%d')
                    if expire_date < min_expire_date:
                        continue
                except:
                    continue
                
                # 过滤期权类型
                row_option_type = OptionType.CALL if row['option_type'] == 'CALL' else OptionType.PUT
                if option_type and row_option_type != option_type:
                    continue
                
                option_info = FutuOptionInfo(
                    code=row['code'],
                    name=row['name'],
                    option_type=row_option_type,
                    strike_price=row['strike_price'],
                    expiry_date=row['expiry_date'],
                    underlying=underlying,
                    lot_size=row.get('lot_size', 100)
                )
                options.append(option_info)
            
            log.info(f"获取到 {len(options)} 个期权合约")
            return options
            
        except Exception as e:
            log.error(f"获取期权链异常: {e}")
            return []
    
    def get_option_by_delta(self, underlying: str, target_delta: float,
                           option_type: OptionType, market: TradingMarket = TradingMarket.US,
                           min_expire_days: int = 7) -> Optional[FutuOptionInfo]:
        """根据Delta值选择期权"""
        options = self.get_option_chain(underlying, market, option_type, min_expire_days)

        if not options:
            return None

        # 获取期权的希腊字母
        best_option = None
        min_delta_diff = float('inf')

        for option in options:
            try:
                # 获取期权详情（包含希腊字母）
                ret, data = self.quote_ctx.get_option_greek(option.code)
                if ret == RET_OK and not data.empty:
                    delta = data.iloc[0]['delta']
                    delta_diff = abs(delta - target_delta)

                    if delta_diff < min_delta_diff:
                        min_delta_diff = delta_diff
                        best_option = option
                        best_option.delta = delta

            except Exception as e:
                log.warning(f"获取期权 {option.code} 希腊字母失败: {e}")
                continue

        if best_option:
            log.info(f"选择期权: {best_option.code}, Delta: {best_option.delta}, 目标Delta: {target_delta}")

        return best_option

    def get_current_price(self, code: str) -> Optional[float]:
        """获取当前价格"""
        if not self.is_connected():
            return None

        try:
            ret, data = self.quote_ctx.get_market_snapshot([code])
            if ret == RET_OK and not data.empty:
                return data.iloc[0]['last_price']
            return None
        except Exception as e:
            log.error(f"获取 {code} 价格失败: {e}")
            return None

    def get_account_info(self, account: AccountConfig) -> Dict[str, Any]:
        """获取账户信息"""
        if not self.is_connected():
            log.error("富途API未连接")
            return {}

        if not self.authenticate_account(account):
            log.error(f"账户 {account.name} 认证失败")
            return {}

        try:
            # 转换交易环境
            trd_env = TrdEnv.REAL if account.futu_config.trade_env == TradingEnvironment.REAL else TrdEnv.SIMULATE

            # 获取账户资金
            ret, data = self.trade_ctx.accinfo_query(trd_env=trd_env)
            if ret != RET_OK:
                log.error(f"获取账户资金失败: {data}")
                return {}

            account_info = {}
            if not data.empty:
                row = data.iloc[0]
                account_info = {
                    "account_id": account.futu_config.account_id,
                    "account_name": account.name,
                    "trade_env": account.futu_config.trade_env.value,
                    "trade_market": account.futu_config.trade_market.value,
                    "total_assets": row.get('total_assets', 0),
                    "cash": row.get('cash', 0),
                    "market_val": row.get('market_val', 0),
                    "frozen_cash": row.get('frozen_cash', 0),
                    "avl_withdrawal_cash": row.get('avl_withdrawal_cash', 0),
                    "currency": row.get('currency', 'USD'),
                    "unrealized_pl": row.get('unrealized_pl', 0),
                    "realized_pl": row.get('realized_pl', 0),
                    "today_pl": row.get('today_pl', 0),
                    "max_power_short": row.get('max_power_short', 0),
                    "max_power_long": row.get('max_power_long', 0)
                }

            log.info(f"获取账户 {account.name} 信息成功")
            return account_info

        except Exception as e:
            log.error(f"获取账户信息异常: {e}")
            return {}

    def get_order_history(self, account: AccountConfig, days: int = 30) -> List[Dict[str, Any]]:
        """获取订单历史"""
        if not self.is_connected():
            log.error("富途API未连接")
            return []

        if not self.authenticate_account(account):
            log.error(f"账户 {account.name} 认证失败")
            return []

        try:
            # 转换交易环境
            trd_env = TrdEnv.REAL if account.futu_config.trade_env == TradingEnvironment.REAL else TrdEnv.SIMULATE

            # 获取订单历史
            ret, data = self.trade_ctx.order_list_query(trd_env=trd_env)
            if ret != RET_OK:
                log.error(f"获取订单历史失败: {data}")
                return []

            orders = []
            for _, row in data.iterrows():
                order = {
                    "order_id": row['order_id'],
                    "code": row['code'],
                    "stock_name": row['stock_name'],
                    "trd_side": row['trd_side'],
                    "order_type": row['order_type'],
                    "order_status": row['order_status'],
                    "qty": row['qty'],
                    "price": row['price'],
                    "create_time": row['create_time'],
                    "updated_time": row['updated_time'],
                    "dealt_qty": row['dealt_qty'],
                    "dealt_avg_price": row['dealt_avg_price'],
                    "last_err_msg": row.get('last_err_msg', ''),
                    "remark": row.get('remark', ''),
                    "time_in_force": row.get('time_in_force', ''),
                    "fill_outside_rth": row.get('fill_outside_rth', False)
                }
                orders.append(order)

            log.info(f"获取到 {len(orders)} 个订单记录")
            return orders

        except Exception as e:
            log.error(f"获取订单历史异常: {e}")
            return []
    
    def place_order(self, account: AccountConfig, code: str, direction: TradingDirection,
                   quantity: int, order_type: OrderType = OrderType.LIMIT,
                   price: Optional[float] = None) -> Tuple[bool, Optional[str], str]:
        """下单"""
        if not self.is_connected():
            return False, None, "富途API未连接"
        
        if not self.authenticate_account(account):
            return False, None, f"账户 {account.name} 认证失败"
        
        try:
            # 转换交易方向
            trd_side = TrdSide.BUY if direction == TradingDirection.BUY else TrdSide.SELL
            
            # 转换交易环境
            trd_env = TrdEnv.REAL if account.futu_config.trade_env == TradingEnvironment.REAL else TrdEnv.SIMULATE
            
            # 获取当前价格（如果是市价单或未指定价格）
            if order_type == OrderType.MARKET or price is None:
                ret, data = self.quote_ctx.get_market_snapshot([code])
                if ret == RET_OK and not data.empty:
                    current_price = data.iloc[0]['last_price']
                    if price is None:
                        price = current_price
                else:
                    return False, None, f"获取 {code} 当前价格失败"
            
            # 下单
            ret, data = self.trade_ctx.place_order(
                price=price,
                qty=quantity,
                code=code,
                trd_side=trd_side,
                order_type=OrderType.NORMAL if order_type == OrderType.LIMIT else OrderType.MARKET,
                trd_env=trd_env
            )
            
            if ret == RET_OK:
                order_id = data.iloc[0]['order_id']
                log.info(f"下单成功: {code}, 方向: {direction.value}, 数量: {quantity}, 价格: {price}, 订单ID: {order_id}")
                return True, order_id, "下单成功"
            else:
                log.error(f"下单失败: {data}")
                return False, None, str(data)
                
        except Exception as e:
            log.error(f"下单异常: {e}")
            return False, None, str(e)
    
    def get_positions(self, account: AccountConfig) -> List[FutuPosition]:
        """获取持仓"""
        if not self.is_connected():
            log.error("富途API未连接")
            return []
        
        if not self.authenticate_account(account):
            log.error(f"账户 {account.name} 认证失败")
            return []
        
        try:
            # 转换交易环境
            trd_env = TrdEnv.REAL if account.futu_config.trade_env == TradingEnvironment.REAL else TrdEnv.SIMULATE
            
            ret, data = self.trade_ctx.position_list_query(trd_env=trd_env)
            if ret != RET_OK:
                log.error(f"获取持仓失败: {data}")
                return []
            
            positions = []
            for _, row in data.iterrows():
                position = FutuPosition(
                    code=row['code'],
                    position_side=row['position_side'],
                    qty=row['qty'],
                    can_sell_qty=row['can_sell_qty'],
                    cost_price=row['cost_price'],
                    cost_price_valid=row['cost_price_valid'],
                    market_val=row['market_val'],
                    nominal_price=row['nominal_price'],
                    unrealized_pl=row['unrealized_pl'],
                    realized_pl=row['realized_pl'],
                    today_buy_qty=row['today_buy_qty'],
                    today_sell_qty=row['today_sell_qty']
                )
                positions.append(position)
            
            log.info(f"获取到 {len(positions)} 个持仓")
            return positions
            
        except Exception as e:
            log.error(f"获取持仓异常: {e}")
            return []
    
    def get_order_status(self, account: AccountConfig, order_id: str) -> Optional[OrderInfo]:
        """获取订单状态"""
        if not self.is_connected():
            log.error("富途API未连接")
            return None
        
        if not self.authenticate_account(account):
            log.error(f"账户 {account.name} 认证失败")
            return None
        
        try:
            # 转换交易环境
            trd_env = TrdEnv.REAL if account.futu_config.trade_env == TradingEnvironment.REAL else TrdEnv.SIMULATE
            
            ret, data = self.trade_ctx.order_list_query(trd_env=trd_env)
            if ret != RET_OK:
                log.error(f"查询订单失败: {data}")
                return None
            
            # 查找指定订单
            order_row = data[data['order_id'] == order_id]
            if order_row.empty:
                log.warning(f"未找到订单: {order_id}")
                return None
            
            row = order_row.iloc[0]
            order_info = OrderInfo(
                order_id=row['order_id'],
                code=row['code'],
                stock_name=row['stock_name'],
                trd_side=row['trd_side'],
                order_type=row['order_type'],
                order_status=row['order_status'],
                qty=row['qty'],
                price=row['price'],
                create_time=row['create_time'],
                updated_time=row['updated_time'],
                dealt_qty=row['dealt_qty'],
                dealt_avg_price=row['dealt_avg_price']
            )
            
            return order_info
            
        except Exception as e:
            log.error(f"获取订单状态异常: {e}")
            return None
    
    def close(self):
        """关闭连接"""
        try:
            if self.quote_ctx:
                self.quote_ctx.close()
            if self.trade_ctx:
                self.trade_ctx.close()
            self._connected = False
            log.info("富途API连接已关闭")
        except Exception as e:
            log.error(f"关闭富途API连接异常: {e}")
    
    def __del__(self):
        """析构函数"""
        self.close()
