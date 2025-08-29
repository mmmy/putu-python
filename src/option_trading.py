"""
富途牛牛期权交易服务
"""
from typing import Optional, Dict, Any
from datetime import datetime
import traceback

from .config import config_manager
from .database import db_manager
from .logger import get_logger
from .futu_client import FutuClient
from .types import (
    WebhookSignalPayload, OptionTradingParams, OptionTradingResult,
    OptionTradingAction, TradingDirection, OrderType, OptionType,
    TradingMarket, AccountConfig
)
from .utils import parse_symbol_for_options, determine_trading_action
from .notifications import send_wechat_notification

log = get_logger("option_trading")


class OptionTradingService:
    """期权交易服务"""
    
    def __init__(self, futu_client: FutuClient):
        self.futu_client = futu_client
        self.trading_config = config_manager.get_trading_config()
        self.risk_config = config_manager.get_risk_config()
    
    def process_webhook_signal(self, payload: WebhookSignalPayload, request_id: str) -> OptionTradingResult:
        """处理TradingView webhook信号"""
        try:
            log.info(f"[{request_id}] 开始处理webhook信号: {payload.accountName}")
            
            # 1. 获取账户配置
            account = config_manager.get_account_by_name(payload.accountName)
            if not account:
                return OptionTradingResult(
                    success=False,
                    message=f"账户不存在: {payload.accountName}",
                    error="Account not found"
                )
            
            # 2. 解析交易参数
            trading_params = self._parse_signal_to_trading_params(payload)
            log.info(f"[{request_id}] 解析交易参数: {trading_params}")
            
            # 3. 风控检查
            if self.risk_config.enable_risk_check:
                risk_result = self._check_risk_control(account, trading_params)
                if not risk_result.success:
                    return risk_result
            
            # 4. 执行期权交易
            result = self._execute_option_trade(account, trading_params, request_id)
            
            # 5. 保存交易记录
            try:
                db_manager.save_trading_record(trading_params, result)
            except Exception as e:
                log.warning(f"[{request_id}] 保存交易记录失败: {e}")
            
            # 6. 发送通知
            if account.wechat_bot and account.wechat_bot.enabled:
                try:
                    send_wechat_notification(account, trading_params, result)
                except Exception as e:
                    log.warning(f"[{request_id}] 发送微信通知失败: {e}")
            
            return result
            
        except Exception as e:
            log.error(f"[{request_id}] 处理webhook信号异常: {e}")
            log.error(traceback.format_exc())
            return OptionTradingResult(
                success=False,
                message="处理交易信号失败",
                error=str(e)
            )
    
    def _parse_signal_to_trading_params(self, payload: WebhookSignalPayload) -> OptionTradingParams:
        """解析信号为交易参数"""
        # 确定交易方向
        direction = TradingDirection.BUY if payload.side.lower() == 'buy' else TradingDirection.SELL
        
        # 确定交易动作
        action = determine_trading_action(
            payload.marketPosition or "flat",
            payload.prevMarketPosition or "flat",
            payload.side,
            payload.comment
        )
        
        # 解析数量
        quantity = float(payload.size) if payload.size else 1.0
        
        # 解析价格
        price = float(payload.price) if payload.price else None
        
        return OptionTradingParams(
            account_name=payload.accountName,
            direction=direction,
            action=action,
            symbol=payload.symbol,
            quantity=quantity,
            price=price,
            order_type=OrderType.LIMIT if price else OrderType.MARKET,
            qty_type=payload.qtyType,
            delta1=payload.delta1,
            delta2=payload.delta2,
            n=payload.n,
            tv_id=payload.tv_id
        )
    
    def _check_risk_control(self, account: AccountConfig, params: OptionTradingParams) -> OptionTradingResult:
        """风控检查"""
        try:
            # 检查单笔订单数量限制
            if params.quantity > self.risk_config.max_order_quantity:
                error_msg = f"订单数量 {params.quantity} 超过限制 {self.risk_config.max_order_quantity}"
                log.warning(error_msg)
                db_manager.save_risk_record(
                    account.name, "order_quantity_limit", "REJECTED",
                    {"quantity": params.quantity, "limit": self.risk_config.max_order_quantity}
                )
                return OptionTradingResult(
                    success=False,
                    message=error_msg,
                    error="Risk control: order quantity limit exceeded"
                )
            
            # 检查每日交易次数限制
            daily_trades = db_manager.get_daily_trade_count(account.name)
            if daily_trades >= self.risk_config.max_daily_trades:
                error_msg = f"今日交易次数 {daily_trades} 已达到限制 {self.risk_config.max_daily_trades}"
                log.warning(error_msg)
                db_manager.save_risk_record(
                    account.name, "daily_trades_limit", "REJECTED",
                    {"daily_trades": daily_trades, "limit": self.risk_config.max_daily_trades}
                )
                return OptionTradingResult(
                    success=False,
                    message=error_msg,
                    error="Risk control: daily trades limit exceeded"
                )
            
            # 风控检查通过
            db_manager.save_risk_record(account.name, "general_check", "PASSED")
            return OptionTradingResult(success=True, message="风控检查通过")
            
        except Exception as e:
            log.error(f"风控检查异常: {e}")
            return OptionTradingResult(
                success=False,
                message="风控检查失败",
                error=str(e)
            )
    
    def _execute_option_trade(self, account: AccountConfig, params: OptionTradingParams, 
                            request_id: str) -> OptionTradingResult:
        """执行期权交易"""
        try:
            log.info(f"[{request_id}] 执行期权交易: {params.action.value}")
            
            # 根据交易动作执行不同逻辑
            if params.action in [OptionTradingAction.OPEN_LONG, OptionTradingAction.OPEN_SHORT]:
                return self._execute_open_position(account, params, request_id)
            elif params.action in [OptionTradingAction.CLOSE_LONG, OptionTradingAction.CLOSE_SHORT]:
                return self._execute_close_position(account, params, request_id)
            elif params.action in [OptionTradingAction.REDUCE_LONG, OptionTradingAction.REDUCE_SHORT]:
                return self._execute_reduce_position(account, params, request_id)
            elif params.action in [OptionTradingAction.STOP_LONG, OptionTradingAction.STOP_SHORT]:
                return self._execute_stop_loss(account, params, request_id)
            else:
                return OptionTradingResult(
                    success=False,
                    message=f"不支持的交易动作: {params.action.value}",
                    error="Unsupported trading action"
                )
                
        except Exception as e:
            log.error(f"[{request_id}] 执行期权交易异常: {e}")
            return OptionTradingResult(
                success=False,
                message="执行期权交易失败",
                error=str(e)
            )
    
    def _execute_open_position(self, account: AccountConfig, params: OptionTradingParams,
                             request_id: str) -> OptionTradingResult:
        """执行开仓操作"""
        try:
            log.info(f"[{request_id}] 执行开仓: {params.action.value}")
            
            # 选择期权合约
            option_info = self._select_option_contract(account, params, request_id)
            if not option_info:
                return OptionTradingResult(
                    success=False,
                    message="未找到合适的期权合约",
                    error="No suitable option contract found"
                )
            
            params.instrument_name = option_info.code
            
            # 下单
            success, order_id, message = self.futu_client.place_order(
                account=account,
                code=option_info.code,
                direction=params.direction,
                quantity=int(params.quantity),
                order_type=params.order_type,
                price=params.price
            )
            
            if success:
                log.info(f"[{request_id}] 开仓下单成功: {order_id}")
                return OptionTradingResult(
                    success=True,
                    order_id=order_id,
                    message=f"开仓下单成功: {option_info.code}",
                    instrument_name=option_info.code,
                    executed_quantity=params.quantity,
                    executed_price=params.price
                )
            else:
                log.error(f"[{request_id}] 开仓下单失败: {message}")
                return OptionTradingResult(
                    success=False,
                    message=f"开仓下单失败: {message}",
                    error=message
                )
                
        except Exception as e:
            log.error(f"[{request_id}] 执行开仓异常: {e}")
            return OptionTradingResult(
                success=False,
                message="执行开仓失败",
                error=str(e)
            )
    
    def _select_option_contract(self, account: AccountConfig, params: OptionTradingParams,
                              request_id: str) -> Optional[Any]:
        """选择期权合约"""
        try:
            # 解析标的符号
            underlying, market = parse_symbol_for_options(params.symbol)
            log.info(f"[{request_id}] 解析标的: {underlying}, 市场: {market.value}")
            
            # 确定期权类型和Delta值
            if params.delta1 is not None:
                # 使用Delta值选择期权
                option_type = OptionType.CALL if params.delta1 > 0 else OptionType.PUT
                target_delta = abs(params.delta1)
                min_expire_days = params.n or self.trading_config.default_min_expire_days
                
                log.info(f"[{request_id}] 使用Delta选择期权: {option_type.value}, Delta={target_delta}, 最小到期天数={min_expire_days}")
                
                return self.futu_client.get_option_by_delta(
                    underlying=underlying,
                    target_delta=target_delta,
                    option_type=option_type,
                    market=market,
                    min_expire_days=min_expire_days
                )
            else:
                # 使用默认策略选择期权
                option_type = self._determine_option_type_by_action(params.action)
                target_delta = self.trading_config.default_delta
                min_expire_days = self.trading_config.default_min_expire_days
                
                log.info(f"[{request_id}] 使用默认策略选择期权: {option_type.value}, Delta={target_delta}")
                
                return self.futu_client.get_option_by_delta(
                    underlying=underlying,
                    target_delta=target_delta,
                    option_type=option_type,
                    market=market,
                    min_expire_days=min_expire_days
                )
                
        except Exception as e:
            log.error(f"[{request_id}] 选择期权合约异常: {e}")
            return None
    
    def _determine_option_type_by_action(self, action: OptionTradingAction) -> OptionType:
        """根据交易动作确定期权类型"""
        if action in [OptionTradingAction.OPEN_LONG, OptionTradingAction.REDUCE_SHORT]:
            return OptionType.CALL
        else:
            return OptionType.PUT

    def _execute_close_position(self, account: AccountConfig, params: OptionTradingParams,
                              request_id: str) -> OptionTradingResult:
        """执行平仓操作"""
        try:
            log.info(f"[{request_id}] 执行平仓: {params.action.value}")

            # 获取当前持仓
            positions = self.futu_client.get_positions(account)
            if not positions:
                return OptionTradingResult(
                    success=False,
                    message="未找到持仓信息",
                    error="No positions found"
                )

            # 查找相关持仓（基于TV信号ID或标的）
            target_positions = self._find_related_positions(positions, params)
            if not target_positions:
                return OptionTradingResult(
                    success=False,
                    message="未找到相关持仓",
                    error="No related positions found"
                )

            # 执行平仓
            close_results = []
            for position in target_positions:
                close_ratio = params.close_ratio or 1.0  # 默认全平
                close_qty = int(position.qty * close_ratio)

                if close_qty <= 0:
                    continue

                # 确定平仓方向（与持仓方向相反）
                close_direction = TradingDirection.SELL if position.position_side == 'LONG' else TradingDirection.BUY

                success, order_id, message = self.futu_client.place_order(
                    account=account,
                    code=position.code,
                    direction=close_direction,
                    quantity=close_qty,
                    order_type=OrderType.MARKET  # 平仓使用市价单
                )

                close_results.append({
                    'code': position.code,
                    'success': success,
                    'order_id': order_id,
                    'message': message,
                    'quantity': close_qty
                })

            # 汇总结果
            successful_closes = [r for r in close_results if r['success']]
            if successful_closes:
                total_qty = sum(r['quantity'] for r in successful_closes)
                return OptionTradingResult(
                    success=True,
                    order_id=successful_closes[0]['order_id'],
                    message=f"平仓成功，共平仓 {len(successful_closes)} 个合约，总数量 {total_qty}",
                    executed_quantity=total_qty
                )
            else:
                return OptionTradingResult(
                    success=False,
                    message="平仓失败",
                    error="All close orders failed"
                )

        except Exception as e:
            log.error(f"[{request_id}] 执行平仓异常: {e}")
            return OptionTradingResult(
                success=False,
                message="执行平仓失败",
                error=str(e)
            )

    def _execute_reduce_position(self, account: AccountConfig, params: OptionTradingParams,
                               request_id: str) -> OptionTradingResult:
        """执行减仓操作"""
        try:
            log.info(f"[{request_id}] 执行减仓: {params.action.value}")

            # 减仓逻辑类似平仓，但只平部分仓位
            params.close_ratio = 0.5  # 减仓50%
            return self._execute_close_position(account, params, request_id)

        except Exception as e:
            log.error(f"[{request_id}] 执行减仓异常: {e}")
            return OptionTradingResult(
                success=False,
                message="执行减仓失败",
                error=str(e)
            )

    def _execute_stop_loss(self, account: AccountConfig, params: OptionTradingParams,
                         request_id: str) -> OptionTradingResult:
        """执行止损操作"""
        try:
            log.info(f"[{request_id}] 执行止损: {params.action.value}")

            # 止损逻辑类似平仓，但只平部分仓位
            params.close_ratio = 0.5  # 止损50%
            return self._execute_close_position(account, params, request_id)

        except Exception as e:
            log.error(f"[{request_id}] 执行止损异常: {e}")
            return OptionTradingResult(
                success=False,
                message="执行止损失败",
                error=str(e)
            )

    def _find_related_positions(self, positions, params: OptionTradingParams):
        """查找相关持仓"""
        # 简化实现：查找包含标的符号的期权持仓
        underlying, _ = parse_symbol_for_options(params.symbol)
        related_positions = []

        for position in positions:
            if position.qty > 0 and underlying.upper() in position.code.upper():
                related_positions.append(position)

        return related_positions

    def get_trading_status(self) -> Dict[str, Any]:
        """获取交易状态"""
        try:
            enabled_accounts = config_manager.get_enabled_accounts()

            return {
                "service": "Futu Options Trading Service",
                "status": "active",
                "futu_connection": "connected" if self.futu_client.is_connected() else "disconnected",
                "enabled_accounts": len(enabled_accounts),
                "accounts": [
                    {
                        "name": account.name,
                        "trade_env": account.futu_config.trade_env.value,
                        "trade_market": account.futu_config.trade_market.value
                    }
                    for account in enabled_accounts
                ],
                "config": {
                    "default_delta": self.trading_config.default_delta,
                    "default_min_expire_days": self.trading_config.default_min_expire_days,
                    "max_order_quantity": self.risk_config.max_order_quantity,
                    "max_daily_trades": self.risk_config.max_daily_trades
                },
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            log.error(f"获取交易状态失败: {e}")
            return {
                "service": "Futu Options Trading Service",
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
