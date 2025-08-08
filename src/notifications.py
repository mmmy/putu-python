"""
富途牛牛期权交易系统通知模块
"""
import json
import requests
from typing import Optional, Dict, Any
from datetime import datetime

from .config import config_manager
from .logger import get_logger
from .types import AccountConfig, OptionTradingParams, OptionTradingResult, OptionTradingAction

log = get_logger("notifications")


class WeChatNotificationService:
    """企业微信通知服务"""
    
    def __init__(self):
        self.timeout = 10
        self.retry_count = 3
        self.retry_delay = 1000
    
    def send_notification(self, webhook_url: str, content: str, 
                         is_markdown: bool = True) -> bool:
        """发送企业微信通知"""
        if not webhook_url:
            log.warning("企业微信webhook URL为空，跳过通知")
            return False
        
        try:
            # 构造消息体
            if is_markdown:
                message = {
                    "msgtype": "markdown",
                    "markdown": {
                        "content": content
                    }
                }
            else:
                message = {
                    "msgtype": "text",
                    "text": {
                        "content": content
                    }
                }
            
            # 发送请求
            response = requests.post(
                webhook_url,
                json=message,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('errcode') == 0:
                    log.info("企业微信通知发送成功")
                    return True
                else:
                    log.error(f"企业微信通知发送失败: {result}")
                    return False
            else:
                log.error(f"企业微信通知请求失败: {response.status_code}")
                return False
                
        except Exception as e:
            log.error(f"发送企业微信通知异常: {e}")
            return False
    
    def send_trading_notification(self, account: AccountConfig, 
                                params: OptionTradingParams,
                                result: OptionTradingResult) -> bool:
        """发送交易通知"""
        if not account.wechat_bot or not account.wechat_bot.enabled:
            return False
        
        try:
            # 构造通知内容
            content = self._build_trading_notification_content(account, params, result)
            
            # 发送通知
            return self.send_notification(
                webhook_url=account.wechat_bot.webhook_url,
                content=content,
                is_markdown=True
            )
            
        except Exception as e:
            log.error(f"发送交易通知异常: {e}")
            return False
    
    def _build_trading_notification_content(self, account: AccountConfig,
                                          params: OptionTradingParams,
                                          result: OptionTradingResult) -> str:
        """构造交易通知内容"""
        # 状态图标
        status_emoji = "✅" if result.success else "❌"
        
        # 交易动作中文描述
        action_text = {
            OptionTradingAction.OPEN_LONG: "开多仓",
            OptionTradingAction.OPEN_SHORT: "开空仓",
            OptionTradingAction.CLOSE_LONG: "平多仓",
            OptionTradingAction.CLOSE_SHORT: "平空仓",
            OptionTradingAction.REDUCE_LONG: "减多仓",
            OptionTradingAction.REDUCE_SHORT: "减空仓",
            OptionTradingAction.STOP_LONG: "止损多仓",
            OptionTradingAction.STOP_SHORT: "止损空仓"
        }.get(params.action, params.action.value)
        
        # 方向图标
        direction_emoji = "📈" if params.direction.value == "BUY" else "📉"
        
        # 构造基础内容
        content = f"""{status_emoji} **富途期权交易通知**

{direction_emoji} **操作**: {action_text}
📊 **标的**: {params.symbol}
📦 **数量**: {params.quantity}
👤 **账户**: {account.name}
🏢 **环境**: {account.futu_config.trade_env.value}
🌍 **市场**: {account.futu_config.trade_market.value}
⏰ **时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
        
        # 添加期权合约信息
        if params.instrument_name:
            content += f"\n🎯 **合约**: {params.instrument_name}"
        
        # 添加价格信息
        if params.price:
            content += f"\n💰 **价格**: {params.price}"
        
        # 添加Delta信息
        if params.delta1:
            content += f"\n📈 **Delta**: {params.delta1}"
        
        # 添加TV信号ID
        if params.tv_id:
            content += f"\n🔢 **信号ID**: {params.tv_id}"
        
        # 添加结果信息
        if result.success:
            content += f"\n📋 **状态**: 交易成功"
            if result.order_id:
                content += f"\n🆔 **订单号**: {result.order_id}"
            if result.executed_quantity:
                content += f"\n✅ **成交数量**: {result.executed_quantity}"
            if result.executed_price:
                content += f"\n💵 **成交价格**: {result.executed_price}"
        else:
            content += f"\n📋 **状态**: 交易失败"
            if result.error:
                content += f"\n❗ **错误**: {result.error}"
        
        content += f"\n💬 **详情**: {result.message}"
        
        return content
    
    def send_system_notification(self, title: str, message: str, 
                               level: str = "INFO") -> bool:
        """发送系统通知"""
        try:
            # 获取第一个启用的账户的微信配置
            enabled_accounts = config_manager.get_enabled_accounts()
            if not enabled_accounts:
                return False
            
            account = enabled_accounts[0]
            if not account.wechat_bot or not account.wechat_bot.enabled:
                return False
            
            # 级别图标
            level_emoji = {
                "INFO": "ℹ️",
                "WARNING": "⚠️",
                "ERROR": "❌",
                "SUCCESS": "✅"
            }.get(level, "ℹ️")
            
            content = f"""{level_emoji} **{title}**

📝 **消息**: {message}
⏰ **时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🤖 **来源**: 富途期权交易系统"""
            
            return self.send_notification(
                webhook_url=account.wechat_bot.webhook_url,
                content=content,
                is_markdown=True
            )
            
        except Exception as e:
            log.error(f"发送系统通知异常: {e}")
            return False


# 全局通知服务实例
wechat_service = WeChatNotificationService()


def send_wechat_notification(account: AccountConfig, params: OptionTradingParams,
                           result: OptionTradingResult) -> bool:
    """发送企业微信交易通知"""
    return wechat_service.send_trading_notification(account, params, result)


def send_system_notification(title: str, message: str, level: str = "INFO") -> bool:
    """发送系统通知"""
    return wechat_service.send_system_notification(title, message, level)


def send_startup_notification() -> bool:
    """发送启动通知"""
    return send_system_notification(
        title="系统启动",
        message="富途期权交易系统已成功启动",
        level="SUCCESS"
    )


def send_shutdown_notification() -> bool:
    """发送关闭通知"""
    return send_system_notification(
        title="系统关闭",
        message="富途期权交易系统已关闭",
        level="INFO"
    )


def send_error_notification(error_message: str) -> bool:
    """发送错误通知"""
    return send_system_notification(
        title="系统错误",
        message=error_message,
        level="ERROR"
    )
