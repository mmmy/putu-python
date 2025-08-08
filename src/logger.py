"""
富途牛牛期权交易系统日志管理
"""
import os
import sys
from pathlib import Path
from loguru import logger
from typing import Optional

from .config import config_manager


class LoggerManager:
    """日志管理器"""
    
    _initialized = False
    
    @classmethod
    def setup_logger(cls, config_file: Optional[str] = None) -> None:
        """设置日志配置"""
        if cls._initialized:
            return
        
        try:
            # 加载配置
            config_manager.load_config(config_file)
            logging_config = config_manager.get_logging_config()
            
            # 移除默认处理器
            logger.remove()
            
            # 创建日志目录
            log_file_path = Path(logging_config.file_path)
            log_file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 控制台输出
            logger.add(
                sys.stdout,
                level=logging_config.level,
                format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                       "<level>{level: <8}</level> | "
                       "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                       "<level>{message}</level>",
                colorize=True
            )
            
            # 文件输出
            logger.add(
                logging_config.file_path,
                level=logging_config.level,
                format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
                rotation=f"{logging_config.max_file_size} MB",
                retention=logging_config.backup_count,
                compression="zip",
                encoding="utf-8"
            )
            
            # 错误日志单独文件
            error_log_path = log_file_path.parent / f"error_{log_file_path.name}"
            logger.add(
                str(error_log_path),
                level="ERROR",
                format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
                rotation=f"{logging_config.max_file_size} MB",
                retention=logging_config.backup_count,
                compression="zip",
                encoding="utf-8"
            )
            
            cls._initialized = True
            logger.info("日志系统初始化完成")
            
        except Exception as e:
            # 如果配置失败，使用默认配置
            logger.remove()
            logger.add(
                sys.stdout,
                level="INFO",
                format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                       "<level>{level: <8}</level> | "
                       "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                       "<level>{message}</level>",
                colorize=True
            )
            logger.error(f"日志配置失败，使用默认配置: {e}")
            cls._initialized = True
    
    @classmethod
    def get_logger(cls, name: str = "futu_options"):
        """获取日志记录器"""
        if not cls._initialized:
            cls.setup_logger()
        return logger.bind(name=name)


# 便捷函数
def setup_logger(config_file: Optional[str] = None) -> None:
    """设置日志配置"""
    LoggerManager.setup_logger(config_file)


def get_logger(name: str = "futu_options"):
    """获取日志记录器"""
    return LoggerManager.get_logger(name)


# 全局日志记录器
log = get_logger()
