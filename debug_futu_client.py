#!/usr/bin/env python3
"""
富途客户端调试脚本
用于调试富途API连接和基本功能
"""
import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.logger import setup_logger, get_logger
from src.config import config_manager
from src.futu_client import FutuClient
from src.types import TradingMarket, OptionType

# 设置调试日志
setup_logger()
log = get_logger("debug_futu")


def test_futu_connection():
    """测试富途连接"""
    log.info("=" * 60)
    log.info("开始测试富途API连接")
    log.info("=" * 60)
    
    try:
        # 初始化富途客户端
        log.info("初始化富途客户端...")
        futu_client = FutuClient()
        
        # 检查连接状态
        if futu_client.is_connected():
            log.info("✅ 富途API连接成功")
        else:
            log.error("❌ 富途API连接失败")
            return False
        
        # 测试获取期权链
        log.info("测试获取期权链...")
        options = futu_client.get_option_chain("AAPL", TradingMarket.US, OptionType.CALL, 7)
        log.info(f"获取到 {len(options)} 个期权合约")
        
        if options:
            # 显示前5个期权
            for i, option in enumerate(options[:5]):
                log.info(f"期权 {i+1}: {option.code} - 行权价: {option.strike_price} - 到期日: {option.expiry_date}")
        
        # 测试根据Delta选择期权
        log.info("测试根据Delta选择期权...")
        target_option = futu_client.get_option_by_delta("AAPL", 0.3, OptionType.CALL, TradingMarket.US, 7)
        if target_option:
            log.info(f"选择的期权: {target_option.code} - Delta: {target_option.delta}")
        else:
            log.warning("未找到合适的期权")
        
        # 测试获取当前价格
        log.info("测试获取当前价格...")
        if target_option:
            price = futu_client.get_current_price(target_option.code)
            if price:
                log.info(f"{target_option.code} 当前价格: {price}")
            else:
                log.warning(f"无法获取 {target_option.code} 价格")
        
        log.info("✅ 富途客户端测试完成")
        return True
        
    except Exception as e:
        log.error(f"❌ 富途客户端测试失败: {e}")
        import traceback
        log.error(traceback.format_exc())
        return False
    finally:
        # 清理资源
        try:
            if 'futu_client' in locals():
                futu_client.close()
        except:
            pass


def test_account_authentication():
    """测试账户认证"""
    log.info("=" * 60)
    log.info("开始测试账户认证")
    log.info("=" * 60)
    
    try:
        # 加载配置
        config_manager.load_config()
        enabled_accounts = config_manager.get_enabled_accounts()
        
        if not enabled_accounts:
            log.warning("没有启用的账户")
            return False
        
        # 初始化富途客户端
        futu_client = FutuClient()
        
        # 测试每个账户的认证
        for account in enabled_accounts:
            log.info(f"测试账户认证: {account.name}")
            
            success = futu_client.authenticate_account(account)
            if success:
                log.info(f"✅ 账户 {account.name} 认证成功")
                
                # 测试获取持仓
                log.info(f"获取账户 {account.name} 持仓...")
                positions = futu_client.get_positions(account)
                log.info(f"获取到 {len(positions)} 个持仓")
                
                for pos in positions[:3]:  # 显示前3个持仓
                    log.info(f"持仓: {pos.code} - 数量: {pos.qty} - 成本价: {pos.cost_price}")
                    
            else:
                log.error(f"❌ 账户 {account.name} 认证失败")
        
        futu_client.close()
        return True
        
    except Exception as e:
        log.error(f"❌ 账户认证测试失败: {e}")
        import traceback
        log.error(traceback.format_exc())
        return False


def main():
    """主函数"""
    log.info("富途客户端调试脚本启动")
    
    # 设置断点 - 在VSCode中可以在这里设置断点
    breakpoint()
    
    # 测试连接
    connection_ok = test_futu_connection()
    
    if connection_ok:
        # 测试账户认证
        test_account_authentication()
    
    log.info("调试脚本执行完成")


if __name__ == "__main__":
    main()
