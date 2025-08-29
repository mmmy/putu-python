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
            
            # 获取期权链 - 添加时间范围参数（富途API限制最多30天）
            from datetime import datetime, timedelta
            start_date = datetime.now().strftime('%Y-%m-%d')
            end_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')  # 获取未来30天的期权

            log.info(f"获取期权链: {stock_code}, 时间范围: {start_date} 到 {end_date}")
            ret, data = self.quote_ctx.get_option_chain(stock_code, start=start_date, end=end_date)
            if ret != RET_OK:
                log.error(f"获取期权链失败: {data}")
                return []

            log.info(f"富途API返回期权链数据: {len(data) if data is not None else 0} 条记录")
            
            options = []
            current_time = datetime.now()
            min_expire_date = current_time + timedelta(days=min_expire_days)

            log.info(f"开始处理期权数据: 总数={len(data)}, 期权类型过滤={option_type}, 最小到期日={min_expire_date.strftime('%Y-%m-%d')}")

            filtered_count = 0
            expire_filtered = 0
            type_filtered = 0

            for _, row in data.iterrows():
                # 解析到期日期 - 修复字段名
                try:
                    # 富途API返回的字段名是 'strike_time' 而不是 'expiry_date'
                    expiry_date_str = row.get('strike_time') or row.get('expiry_date')
                    if not expiry_date_str:
                        log.warning(f"期权合约缺少到期日期字段: {row.get('code')}")
                        continue

                    expire_date = datetime.strptime(expiry_date_str, '%Y-%m-%d')
                    if expire_date < min_expire_date:
                        expire_filtered += 1
                        continue
                except Exception as e:
                    log.warning(f"解析到期日期失败: {expiry_date_str}, 错误: {e}")
                    continue

                # 过滤期权类型
                row_option_type = OptionType.CALL if row['option_type'] == 'CALL' else OptionType.PUT
                if option_type and row_option_type != option_type:
                    type_filtered += 1
                    continue

                filtered_count += 1
                
                option_info = FutuOptionInfo(
                    code=row['code'],
                    name=row['name'],
                    option_type=row_option_type,
                    strike_price=row['strike_price'],
                    expiry_date=expiry_date_str,  # 使用修复后的到期日期
                    underlying=underlying,
                    lot_size=row.get('lot_size', 100)
                )
                options.append(option_info)

            log.info(f"期权过滤结果: 总数={len(data)}, 通过过滤={filtered_count}, 到期日过滤={expire_filtered}, 类型过滤={type_filtered}, 最终结果={len(options)}")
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
                # 暂时使用模拟Delta值，因为富途API的希腊字母方法可能不可用
                # TODO: 找到正确的富途API希腊字母获取方法

                # 根据期权类型和行权价估算Delta值
                if option.option_type == OptionType.CALL:
                    # 看涨期权Delta通常在0到1之间
                    # 简单估算：平值期权Delta约0.5，实值期权更高，虚值期权更低
                    estimated_delta = 0.5  # 简化为固定值
                else:
                    # 看跌期权Delta通常在-1到0之间
                    estimated_delta = -0.4  # 简化为固定值

                delta_diff = abs(estimated_delta - target_delta)

                if delta_diff < min_delta_diff:
                    min_delta_diff = delta_diff
                    best_option = option
                    best_option.delta = estimated_delta

                log.info(f"期权 {option.code}: 估算Delta={estimated_delta}, 目标Delta={target_delta}, 差值={delta_diff}")

            except Exception as e:
                log.warning(f"处理期权 {option.code} 失败: {e}")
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

    def get_option_expiry_dates(self, underlying: str, market: TradingMarket = TradingMarket.US) -> List[str]:
        """获取期权到期日列表"""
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

            # 获取期权到期日
            ret, data = self.quote_ctx.get_option_expiration_date(stock_code)
            if ret != RET_OK:
                log.error(f"获取期权到期日失败: {data}")
                return []

            # 修复字段名 - 应该是 'strike_time' 而不是 'expiry_date'
            expiry_dates = data['strike_time'].tolist() if not data.empty else []
            log.info(f"获取到 {len(expiry_dates)} 个到期日")
            return expiry_dates

        except Exception as e:
            log.error(f"获取期权到期日异常: {e}")
            return []

    def get_trading_account_list(self) -> List[Dict[str, Any]]:
        """获取交易业务账户列表"""
        if not self.is_connected():
            log.error("富途API未连接")
            return []

        try:
            # 获取交易账户列表
            ret, data = self.trade_ctx.get_acc_list()
            if ret != RET_OK:
                log.error(f"获取交易账户列表失败: {data}")
                return []

            accounts = []
            for _, row in data.iterrows():
                # 转换交易环境
                trd_env_str = "实盘" if row['trd_env'] == 'REAL' else "模拟"

                # 转换账户类型
                acc_type_map = {
                    'CASH': '现金账户',
                    'MARGIN': '保证金账户'
                }
                acc_type_str = acc_type_map.get(row['acc_type'], row['acc_type'])

                # 转换券商
                security_firm_map = {
                    'FUTUSECURITIES': '富途证券',
                    'FUTUINC': '富途牛牛',
                    'FUTUHK': '富途香港'
                }
                security_firm_str = security_firm_map.get(str(row.get('security_firm', '')), str(row.get('security_firm', 'N/A')))

                # 转换模拟账户类型
                sim_acc_type_str = 'N/A'
                if row['trd_env'] == 'SIMULATE' and 'sim_acc_type' in row and row['sim_acc_type'] is not None:
                    sim_acc_type_map = {
                        'STOCK': '股票模拟',
                        'OPTION': '期权模拟'
                    }
                    sim_acc_type_str = sim_acc_type_map.get(str(row['sim_acc_type']), str(row['sim_acc_type']))

                # 转换交易市场权限
                market_auth_list = []
                if 'trdmarket_auth' in row and row['trdmarket_auth'] is not None:
                    market_map = {
                        'HK': '港股',
                        'US': '美股',
                        'HKCC': '港股通',
                        'SG': '新加坡',
                        'JP': '日股',
                        'HKFUND': '港股基金',
                        'USFUND': '美股基金'
                    }
                    for market in row['trdmarket_auth']:
                        market_auth_list.append(market_map.get(market, market))

                account = {
                    "acc_id": str(row['acc_id']),
                    "trd_env": trd_env_str,
                    "trd_env_raw": row['trd_env'],
                    "acc_type": acc_type_str,
                    "acc_type_raw": row['acc_type'],
                    "uni_card_num": str(row.get('uni_card_num', 'N/A')),
                    "card_num": str(row.get('card_num', 'N/A')),
                    "security_firm": security_firm_str,
                    "security_firm_raw": str(row.get('security_firm', 'N/A')),
                    "sim_acc_type": sim_acc_type_str,
                    "sim_acc_type_raw": str(row.get('sim_acc_type', 'N/A')),
                    "trdmarket_auth": market_auth_list,
                    "trdmarket_auth_raw": row.get('trdmarket_auth', []),
                    "acc_status": str(row.get('acc_status', 'UNKNOWN')),
                    "display_name": f"{trd_env_str} - {acc_type_str} ({str(row['acc_id'])})"
                }
                accounts.append(account)

            log.info(f"获取到 {len(accounts)} 个交易账户")
            return accounts

        except Exception as e:
            log.error(f"获取交易账户列表异常: {e}")
            return []

    def get_delta_overview(self, account) -> Dict[str, Any]:
        """获取账户Delta概览"""
        if not self.is_connected():
            log.error("富途API未连接")
            return {}

        try:
            # 获取持仓信息
            positions = self.get_positions(account)

            total_delta = 0.0
            net_delta_exposure = 0.0
            delta_by_underlying = {}

            for position in positions:
                # 检查是否是期权持仓（期权代码通常包含特定格式）
                if self._is_option_code(position.code):
                    # 解析期权信息
                    option_info = self._parse_option_code(position.code)
                    if option_info:
                        # 获取期权的Delta值（这里需要调用期权数据API）
                        delta = self._get_option_delta(position.code)
                        quantity = position.qty
                        underlying = option_info.get('underlying', '')
                        market_value = position.market_val

                        position_delta = delta * quantity
                        total_delta += position_delta
                        net_delta_exposure += position_delta * (market_value / quantity if quantity != 0 else 0)

                        if underlying:
                            if underlying not in delta_by_underlying:
                                delta_by_underlying[underlying] = 0.0
                            delta_by_underlying[underlying] += position_delta

            # 计算风险指标
            max_delta_exposure = 50000.0  # 配置的最大Delta暴露
            delta_utilization = abs(net_delta_exposure) / max_delta_exposure if max_delta_exposure > 0 else 0
            delta_var = abs(net_delta_exposure) * 0.05  # 简单的VaR计算

            return {
                "totalDelta": total_delta,
                "netDeltaExposure": net_delta_exposure,
                "deltaByUnderlying": delta_by_underlying,
                "riskMetrics": {
                    "deltaVaR": delta_var,
                    "maxDeltaExposure": max_delta_exposure,
                    "deltaUtilization": delta_utilization
                }
            }

        except Exception as e:
            log.error(f"获取Delta概览异常: {e}")
            return {}

    def get_delta_positions(self, account) -> List[Dict[str, Any]]:
        """获取账户Delta持仓详情"""
        if not self.is_connected():
            log.error("富途API未连接")
            return []

        try:
            # 获取持仓信息
            positions = self.get_positions(account)

            delta_positions = []
            for position in positions:
                # 检查是否是期权持仓
                if self._is_option_code(position.code):
                    # 解析期权信息
                    option_info = self._parse_option_code(position.code)
                    if option_info:
                        # 获取期权的Delta值
                        delta = self._get_option_delta(position.code)

                        delta_position = {
                            "underlying": option_info.get('underlying', ''),
                            "optionType": option_info.get('option_type', ''),
                            "strike": option_info.get('strike_price', 0.0),
                            "expiry": option_info.get('expiry_date', ''),
                            "quantity": position.qty,
                            "delta": delta,
                            "totalDelta": delta * position.qty,
                            "currentPrice": position.nominal_price,
                            "marketValue": position.market_val
                        }
                        delta_positions.append(delta_position)

            return delta_positions

        except Exception as e:
            log.error(f"获取Delta持仓异常: {e}")
            return []

    def get_delta_hedge_suggestions(self, account) -> List[Dict[str, Any]]:
        """获取Delta对冲建议"""
        if not self.is_connected():
            log.error("富途API未连接")
            return []

        try:
            # 获取Delta概览
            delta_overview = self.get_delta_overview(account)
            delta_by_underlying = delta_overview.get('deltaByUnderlying', {})

            hedge_suggestions = []

            for underlying, current_delta in delta_by_underlying.items():
                if abs(current_delta) > 0.1:  # 只对显著的Delta暴露提供建议
                    # 获取标的当前价格（模拟）
                    current_price = 150.0  # 这里应该调用实际的价格API

                    hedge_action = "SELL" if current_delta > 0 else "BUY"
                    hedge_quantity = int(abs(current_delta) * 100)  # 转换为股票数量
                    estimated_cost = hedge_quantity * current_price

                    recommendation = f"{'卖出' if hedge_action == 'SELL' else '买入'}{hedge_quantity}股{underlying}{'股票' if hedge_action == 'SELL' else ''}以实现Delta中性"

                    hedge_suggestion = {
                        "underlying": underlying,
                        "currentDelta": current_delta,
                        "targetDelta": 0.0,
                        "hedgeAction": hedge_action,
                        "hedgeQuantity": hedge_quantity,
                        "hedgeInstrument": "STOCK",
                        "estimatedCost": estimated_cost,
                        "recommendation": recommendation
                    }
                    hedge_suggestions.append(hedge_suggestion)

            return hedge_suggestions

        except Exception as e:
            log.error(f"获取Delta对冲建议异常: {e}")
            return []

    def _is_option_code(self, code: str) -> bool:
        """检查是否是期权代码"""
        try:
            # 富途期权代码格式通常是: US.AAPL240119C00150000
            # 包含市场.标的+到期日+C/P+行权价
            if '.' in code and len(code) > 15:
                parts = code.split('.')
                if len(parts) == 2:
                    symbol_part = parts[1]
                    # 检查是否包含C或P（看涨或看跌）
                    return 'C' in symbol_part or 'P' in symbol_part
            return False
        except Exception:
            return False

    def _parse_option_code(self, code: str) -> Dict[str, Any]:
        """解析期权代码"""
        try:
            # 示例: US.AAPL240119C00150000
            if '.' not in code:
                return {}

            market, symbol_part = code.split('.', 1)

            # 查找C或P的位置
            call_pos = symbol_part.find('C')
            put_pos = symbol_part.find('P')

            if call_pos == -1 and put_pos == -1:
                return {}

            # 确定期权类型和分割位置
            if call_pos != -1 and (put_pos == -1 or call_pos < put_pos):
                option_type = 'CALL'
                split_pos = call_pos
            else:
                option_type = 'PUT'
                split_pos = put_pos

            # 提取标的和日期部分
            underlying_date_part = symbol_part[:split_pos]
            strike_part = symbol_part[split_pos + 1:]

            # 提取标的（假设日期是6位数字）
            underlying = underlying_date_part[:-6] if len(underlying_date_part) >= 6 else underlying_date_part
            date_part = underlying_date_part[-6:] if len(underlying_date_part) >= 6 else ''

            # 解析到期日 (YYMMDD -> YYYY-MM-DD)
            expiry_date = ''
            if len(date_part) == 6:
                year = '20' + date_part[:2]
                month = date_part[2:4]
                day = date_part[4:6]
                expiry_date = f"{year}-{month}-{day}"

            # 解析行权价 (通常是8位数字，需要除以1000)
            strike_price = 0.0
            if strike_part.isdigit() and len(strike_part) == 8:
                strike_price = float(strike_part) / 1000.0

            return {
                'underlying': underlying,
                'option_type': option_type,
                'expiry_date': expiry_date,
                'strike_price': strike_price,
                'market': market
            }

        except Exception as e:
            log.error(f"解析期权代码失败 {code}: {e}")
            return {}

    def _get_option_delta(self, code: str) -> float:
        """获取期权Delta值"""
        try:
            # 这里应该调用富途API获取期权的希腊字母
            # 目前返回模拟数据
            option_info = self._parse_option_code(code)
            if option_info:
                # 简单的Delta模拟：看涨期权0.3-0.7，看跌期权-0.7到-0.3
                if option_info.get('option_type') == 'CALL':
                    return 0.5  # 模拟Delta值
                else:
                    return -0.4  # 模拟Delta值
            return 0.0
        except Exception as e:
            log.error(f"获取期权Delta失败 {code}: {e}")
            return 0.0

    def get_all_option_contracts(self, underlying: str, market: TradingMarket = TradingMarket.US,
                                expiry_date: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取所有期权合约"""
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

            # 获取期权链 - 修复参数问题
            if expiry_date:
                # 如果指定了到期日，使用该日期作为开始和结束日期
                ret, data = self.quote_ctx.get_option_chain(stock_code, start=expiry_date, end=expiry_date)
            else:
                # 如果没有指定到期日，获取未来30天的期权
                from datetime import datetime, timedelta
                start_date = datetime.now().strftime('%Y-%m-%d')
                end_date = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
                ret, data = self.quote_ctx.get_option_chain(stock_code, start=start_date, end=end_date)

            if ret != RET_OK:
                log.error(f"获取期权链失败: {data}")
                return []

            contracts = []
            for _, row in data.iterrows():
                contract = {
                    "code": row['code'],
                    "name": row['name'],
                    "underlying": underlying,
                    "option_type": row['option_type'],
                    "strike_price": row['strike_price'],
                    "expiry_date": row['strike_time'],  # 修复字段名
                    "lot_size": row.get('lot_size', 100),
                    "last_price": 0,  # 静态数据不包含价格，需要单独获取
                    "bid_price": 0,
                    "ask_price": 0,
                    "volume": 0,
                    "open_interest": 0,
                    "implied_volatility": 0,
                    "delta": 0,
                    "gamma": 0,
                    "theta": 0,
                    "vega": 0
                }
                contracts.append(contract)

            log.info(f"获取到 {len(contracts)} 个期权合约")
            return contracts

        except Exception as e:
            log.error(f"获取期权合约异常: {e}")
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
            # 导入富途API的订单类型
            from futu import OrderType as FutuOrderType

            # 映射我们的订单类型到富途API的订单类型
            futu_order_type = FutuOrderType.NORMAL if order_type == OrderType.LIMIT else FutuOrderType.MARKET

            ret, data = self.trade_ctx.place_order(
                price=price,
                qty=quantity,
                code=code,
                trd_side=trd_side,
                order_type=futu_order_type,
                trd_env=trd_env
            )
            
            if ret == RET_OK:
                order_id = data.iloc[0]['order_id']
                log.info(f"下单成功: 账户ID={account.futu_config.account_id}, 代码={code}, 方向={direction.value}, 数量={quantity}, 价格={price}, 订单ID={order_id}")
                return True, order_id, "下单成功"
            else:
                log.error(f"下单失败: 账户ID={account.futu_config.account_id}, 账户名={account.name}, 代码={code}, 错误={data}")
                return False, None, str(data)
                
        except Exception as e:
            log.error(f"下单异常: 账户ID={account.futu_config.account_id}, 账户名={account.name}, 代码={code}, 异常={e}")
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
