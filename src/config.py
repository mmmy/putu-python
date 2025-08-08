"""
富途牛牛期权交易系统配置管理
"""
import os
import yaml
from typing import Optional, List
from pathlib import Path
from dotenv import load_dotenv

from .types import (
    SystemConfig, AccountConfig, FutuAccountConfig, WeChatBotConfig,
    GlobalSettings, OpenDConfig, TradingConfig, RiskControlConfig, LoggingConfig,
    TradingEnvironment, TradingMarket
)


class ConfigManager:
    """配置管理器"""
    
    _instance: Optional['ConfigManager'] = None
    _config: Optional[SystemConfig] = None
    
    def __new__(cls) -> 'ConfigManager':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, '_initialized'):
            load_dotenv()  # 加载环境变量
            self._initialized = True
    
    def load_config(self, config_file: Optional[str] = None) -> SystemConfig:
        """加载配置文件"""
        if self._config is not None:
            return self._config
        
        # 确定配置文件路径
        if config_file is None:
            config_file = os.getenv('ACCOUNTS_CONFIG_FILE', 'config/accounts.yml')
        
        config_path = Path(config_file)
        if not config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            self._config = self._parse_config(config_data)
            return self._config
            
        except Exception as e:
            raise RuntimeError(f"加载配置文件失败: {e}")
    
    def _parse_config(self, config_data: dict) -> SystemConfig:
        """解析配置数据"""
        # 解析账户配置
        accounts = []
        for account_data in config_data.get('accounts', []):
            futu_config_data = account_data.get('futu_config', {})
            futu_config = FutuAccountConfig(
                account_id=futu_config_data.get('account_id', ''),
                trade_env=TradingEnvironment(futu_config_data.get('trade_env', 'SIMULATE')),
                trade_market=TradingMarket(futu_config_data.get('trade_market', 'US')),
                trade_pwd_md5=futu_config_data.get('trade_pwd_md5', '')
            )
            
            # 解析企业微信配置
            wechat_config = None
            wechat_data = account_data.get('wechat_bot')
            if wechat_data and wechat_data.get('enabled', False):
                wechat_config = WeChatBotConfig(
                    webhook_url=wechat_data.get('webhook_url', ''),
                    enabled=wechat_data.get('enabled', True),
                    timeout=wechat_data.get('timeout', 10000),
                    retry_count=wechat_data.get('retry_count', 3),
                    retry_delay=wechat_data.get('retry_delay', 1000)
                )
            
            account = AccountConfig(
                name=account_data.get('name', ''),
                description=account_data.get('description', ''),
                enabled=account_data.get('enabled', False),
                futu_config=futu_config,
                wechat_bot=wechat_config
            )
            accounts.append(account)
        
        # 解析全局设置
        settings_data = config_data.get('settings', {})
        
        # OpenD配置
        opend_data = settings_data.get('opend', {})
        opend_config = OpenDConfig(
            host=opend_data.get('host', os.getenv('FUTU_OPEND_HOST', '127.0.0.1')),
            port=int(opend_data.get('port', os.getenv('FUTU_OPEND_PORT', '11111'))),
            connection_timeout=opend_data.get('connection_timeout', 30),
            max_reconnect_attempts=opend_data.get('max_reconnect_attempts', 3)
        )
        
        # 交易配置
        trading_data = settings_data.get('trading', {})
        trading_config = TradingConfig(
            default_option_strategy=trading_data.get('default_option_strategy', 'delta_based'),
            default_min_expire_days=int(trading_data.get('default_min_expire_days', 
                                                       os.getenv('DEFAULT_MIN_EXPIRE_DAYS', '7'))),
            default_delta=float(trading_data.get('default_delta', 
                                               os.getenv('DEFAULT_DELTA', '0.3'))),
            order_timeout=int(trading_data.get('order_timeout', 
                                             os.getenv('ORDER_TIMEOUT', '30'))),
            enable_progressive_pricing=trading_data.get('enable_progressive_pricing', 
                                                      os.getenv('ENABLE_PROGRESSIVE_PRICING', 'true').lower() == 'true')
        )
        
        # 风控配置
        risk_data = settings_data.get('risk_control', {})
        risk_config = RiskControlConfig(
            max_order_quantity=int(risk_data.get('max_order_quantity', 
                                                os.getenv('MAX_ORDER_QUANTITY', '100'))),
            max_daily_trades=int(risk_data.get('max_daily_trades', 
                                             os.getenv('MAX_DAILY_TRADES', '50'))),
            enable_risk_check=risk_data.get('enable_risk_check', 
                                          os.getenv('ENABLE_RISK_CHECK', 'true').lower() == 'true')
        )
        
        # 日志配置
        logging_data = settings_data.get('logging', {})
        logging_config = LoggingConfig(
            level=logging_data.get('level', os.getenv('LOG_LEVEL', 'INFO')),
            file_path=logging_data.get('file_path', os.getenv('LOG_FILE', 'logs/futu_options.log')),
            max_file_size=logging_data.get('max_file_size', 100),
            backup_count=logging_data.get('backup_count', 5)
        )
        
        settings = GlobalSettings(
            opend=opend_config,
            trading=trading_config,
            risk_control=risk_config,
            logging=logging_config
        )
        
        return SystemConfig(accounts=accounts, settings=settings)
    
    def get_enabled_accounts(self) -> List[AccountConfig]:
        """获取启用的账户列表"""
        config = self.load_config()
        return [account for account in config.accounts if account.enabled]
    
    def get_account_by_name(self, name: str) -> Optional[AccountConfig]:
        """根据名称获取账户配置"""
        config = self.load_config()
        for account in config.accounts:
            if account.name == name:
                return account
        return None
    
    def get_opend_config(self) -> OpenDConfig:
        """获取OpenD连接配置"""
        config = self.load_config()
        return config.settings.opend
    
    def get_trading_config(self) -> TradingConfig:
        """获取交易配置"""
        config = self.load_config()
        return config.settings.trading
    
    def get_risk_config(self) -> RiskControlConfig:
        """获取风控配置"""
        config = self.load_config()
        return config.settings.risk_control
    
    def get_logging_config(self) -> LoggingConfig:
        """获取日志配置"""
        config = self.load_config()
        return config.settings.logging
    
    def is_mock_mode(self) -> bool:
        """是否为模拟模式"""
        return os.getenv('USE_MOCK_MODE', 'false').lower() == 'true'


# 全局配置管理器实例
config_manager = ConfigManager()
