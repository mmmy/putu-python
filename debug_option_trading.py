#!/usr/bin/env python3
"""
期权交易逻辑调试脚本
用于调试期权交易的核心逻辑
"""
import os
import sys
from pathlib import Path
from datetime import datetime

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.logger import setup_logger, get_logger
from src.config import config_manager
from src.futu_client import FutuClient
from src.option_trading import OptionTradingService
from src.types import (
    WebhookSignalPayload, OptionTradingParams, TradingDirection, 
    OptionTradingAction, OrderType
)

# 设置调试日志
setup_logger()
log = get_logger("debug_trading")


def create_test_webhook_payload():
    """创建测试用的webhook载荷"""
    return WebhookSignalPayload(
        accountName="account_1",
        side="buy",
        exchange="NASDAQ",
        period="5",
        marketPosition="long",
        prevMarketPosition="flat",
        symbol="AAPL",
        price="150.50",
        timestamp=str(int(datetime.now().timestamp() * 1000)),
        size="1",
        positionSize="1",
        id="debug_order_123",
        tv_id=99999,
        alertMessage="Debug AAPL Long Signal",
        comment="调试信号",
        qtyType="fixed",
        delta1=0.3,
        n=7
    )


def test_signal_parsing():
    """测试信号解析"""
    log.info("=" * 60)
    log.info("开始测试信号解析")
    log.info("=" * 60)
    
    try:
        # 初始化服务
        futu_client = FutuClient()
        trading_service = OptionTradingService(futu_client)
        
        # 创建测试载荷
        payload = create_test_webhook_payload()
        log.info(f"测试载荷: {payload}")
        
        # 解析交易参数
        trading_params = trading_service._parse_signal_to_trading_params(payload)
        log.info(f"解析的交易参数:")
        log.info(f"  账户: {trading_params.account_name}")
        log.info(f"  方向: {trading_params.direction.value}")
        log.info(f"  动作: {trading_params.action.value}")
        log.info(f"  标的: {trading_params.symbol}")
        log.info(f"  数量: {trading_params.quantity}")
        log.info(f"  价格: {trading_params.price}")
        log.info(f"  Delta: {trading_params.delta1}")
        log.info(f"  最小到期天数: {trading_params.n}")
        
        futu_client.close()
        return trading_params
        
    except Exception as e:
        log.error(f"❌ 信号解析测试失败: {e}")
        import traceback
        log.error(traceback.format_exc())
        return None


def test_option_selection():
    """测试期权选择逻辑"""
    log.info("=" * 60)
    log.info("开始测试期权选择逻辑")
    log.info("=" * 60)
    
    try:
        # 初始化服务
        futu_client = FutuClient()
        trading_service = OptionTradingService(futu_client)
        
        # 获取账户配置
        account = config_manager.get_account_by_name("account_1")
        if not account:
            log.error("未找到测试账户")
            return None
        
        # 创建测试参数
        trading_params = OptionTradingParams(
            account_name="account_1",
            direction=TradingDirection.BUY,
            action=OptionTradingAction.OPEN_LONG,
            symbol="AAPL",
            quantity=1.0,
            price=150.50,
            order_type=OrderType.LIMIT,
            delta1=0.3,
            n=7
        )
        
        # 测试期权选择
        log.info("选择期权合约...")
        option_info = trading_service._select_option_contract(account, trading_params, "debug_001")
        
        if option_info:
            log.info(f"✅ 选择的期权:")
            log.info(f"  代码: {option_info.code}")
            log.info(f"  名称: {option_info.name}")
            log.info(f"  类型: {option_info.option_type.value}")
            log.info(f"  行权价: {option_info.strike_price}")
            log.info(f"  到期日: {option_info.expiry_date}")
            log.info(f"  Delta: {option_info.delta}")
        else:
            log.warning("❌ 未找到合适的期权合约")
        
        futu_client.close()
        return option_info
        
    except Exception as e:
        log.error(f"❌ 期权选择测试失败: {e}")
        import traceback
        log.error(traceback.format_exc())
        return None


def test_risk_control():
    """测试风控逻辑"""
    log.info("=" * 60)
    log.info("开始测试风控逻辑")
    log.info("=" * 60)
    
    try:
        # 初始化服务
        futu_client = FutuClient()
        trading_service = OptionTradingService(futu_client)
        
        # 获取账户配置
        account = config_manager.get_account_by_name("account_1")
        if not account:
            log.error("未找到测试账户")
            return False
        
        # 测试正常订单
        normal_params = OptionTradingParams(
            account_name="account_1",
            direction=TradingDirection.BUY,
            action=OptionTradingAction.OPEN_LONG,
            symbol="AAPL",
            quantity=1.0,  # 正常数量
            price=150.50
        )
        
        log.info("测试正常订单风控...")
        result = trading_service._check_risk_control(account, normal_params)
        log.info(f"正常订单风控结果: {result.success} - {result.message}")
        
        # 测试超量订单
        large_params = OptionTradingParams(
            account_name="account_1",
            direction=TradingDirection.BUY,
            action=OptionTradingAction.OPEN_LONG,
            symbol="AAPL",
            quantity=1000.0,  # 超大数量
            price=150.50
        )
        
        log.info("测试超量订单风控...")
        result = trading_service._check_risk_control(account, large_params)
        log.info(f"超量订单风控结果: {result.success} - {result.message}")
        
        futu_client.close()
        return True
        
    except Exception as e:
        log.error(f"❌ 风控测试失败: {e}")
        import traceback
        log.error(traceback.format_exc())
        return False


def test_full_trading_flow():
    """测试完整交易流程（不实际下单）"""
    log.info("=" * 60)
    log.info("开始测试完整交易流程")
    log.info("=" * 60)
    
    try:
        # 初始化服务
        futu_client = FutuClient()
        trading_service = OptionTradingService(futu_client)
        
        # 创建测试载荷
        payload = create_test_webhook_payload()
        
        # 模拟处理webhook信号（但不实际下单）
        log.info("模拟处理webhook信号...")
        
        # 1. 解析信号
        trading_params = trading_service._parse_signal_to_trading_params(payload)
        log.info(f"✅ 信号解析完成: {trading_params.action.value}")
        
        # 2. 获取账户
        account = config_manager.get_account_by_name(payload.accountName)
        if not account:
            log.error("❌ 账户不存在")
            return False
        log.info(f"✅ 账户验证通过: {account.name}")
        
        # 3. 风控检查
        risk_result = trading_service._check_risk_control(account, trading_params)
        if not risk_result.success:
            log.error(f"❌ 风控检查失败: {risk_result.message}")
            return False
        log.info(f"✅ 风控检查通过")
        
        # 4. 选择期权合约
        option_info = trading_service._select_option_contract(account, trading_params, "debug_full")
        if not option_info:
            log.error("❌ 期权选择失败")
            return False
        log.info(f"✅ 期权选择完成: {option_info.code}")
        
        # 5. 模拟下单（不实际执行）
        log.info("✅ 模拟下单成功（未实际执行）")
        
        log.info("✅ 完整交易流程测试通过")
        
        futu_client.close()
        return True
        
    except Exception as e:
        log.error(f"❌ 完整交易流程测试失败: {e}")
        import traceback
        log.error(traceback.format_exc())
        return False


def main():
    """主函数"""
    log.info("期权交易逻辑调试脚本启动")
    
    # 设置断点 - 在VSCode中可以在这里设置断点
    breakpoint()
    
    # 测试信号解析
    trading_params = test_signal_parsing()
    
    if trading_params:
        # 测试期权选择
        test_option_selection()
        
        # 测试风控逻辑
        test_risk_control()
        
        # 测试完整流程
        test_full_trading_flow()
    
    log.info("调试脚本执行完成")


if __name__ == "__main__":
    main()
