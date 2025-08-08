"""
富途牛牛期权交易系统数据库管理
"""
import sqlite3
import os
from typing import List, Dict, Optional, Any
from datetime import datetime
from pathlib import Path
import json

from .types import OptionTradingParams, OptionTradingResult


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = os.getenv('DATABASE_PATH', 'data/futu_options.db')
        
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # 创建交易记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trading_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_name TEXT NOT NULL,
                    tv_id INTEGER,
                    symbol TEXT NOT NULL,
                    instrument_name TEXT,
                    action TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    price REAL,
                    order_id TEXT,
                    order_type TEXT,
                    executed_quantity REAL,
                    executed_price REAL,
                    success BOOLEAN NOT NULL,
                    message TEXT,
                    error_msg TEXT,
                    delta1 REAL,
                    delta2 REAL,
                    min_expire_days INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建仓位记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS position_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_name TEXT NOT NULL,
                    tv_id INTEGER,
                    instrument_name TEXT NOT NULL,
                    position_side TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    cost_price REAL,
                    market_price REAL,
                    unrealized_pnl REAL,
                    delta REAL,
                    gamma REAL,
                    theta REAL,
                    vega REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(account_name, instrument_name)
                )
            ''')
            
            # 创建订单状态表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS order_status (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id TEXT NOT NULL UNIQUE,
                    account_name TEXT NOT NULL,
                    instrument_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    filled_qty REAL DEFAULT 0,
                    avg_price REAL DEFAULT 0,
                    last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    details TEXT
                )
            ''')
            
            # 创建风控记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS risk_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_name TEXT NOT NULL,
                    check_type TEXT NOT NULL,
                    check_result TEXT NOT NULL,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
    
    def save_trading_record(self, params: OptionTradingParams, result: OptionTradingResult) -> int:
        """保存交易记录"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO trading_records (
                    account_name, tv_id, symbol, instrument_name, action, direction,
                    quantity, price, order_id, order_type, executed_quantity, executed_price,
                    success, message, error_msg, delta1, delta2, min_expire_days
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                params.account_name,
                params.tv_id,
                params.symbol,
                params.instrument_name,
                params.action.value,
                params.direction.value,
                params.quantity,
                params.price,
                result.order_id,
                params.order_type.value,
                result.executed_quantity,
                result.executed_price,
                result.success,
                result.message,
                result.error,
                params.delta1,
                params.delta2,
                params.n
            ))
            
            record_id = cursor.lastrowid
            conn.commit()
            return record_id
    
    def update_position_record(self, account_name: str, instrument_name: str, 
                             position_data: Dict[str, Any]) -> None:
        """更新仓位记录"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO position_records (
                    account_name, instrument_name, position_side, quantity,
                    cost_price, market_price, unrealized_pnl, delta, gamma, theta, vega,
                    updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (
                account_name,
                instrument_name,
                position_data.get('position_side', ''),
                position_data.get('quantity', 0),
                position_data.get('cost_price', 0),
                position_data.get('market_price', 0),
                position_data.get('unrealized_pnl', 0),
                position_data.get('delta', 0),
                position_data.get('gamma', 0),
                position_data.get('theta', 0),
                position_data.get('vega', 0)
            ))
            
            conn.commit()
    
    def save_order_status(self, order_id: str, account_name: str, instrument_name: str,
                         status: str, filled_qty: float = 0, avg_price: float = 0,
                         details: Optional[Dict] = None) -> None:
        """保存订单状态"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            details_json = json.dumps(details) if details else None
            
            cursor.execute('''
                INSERT OR REPLACE INTO order_status (
                    order_id, account_name, instrument_name, status,
                    filled_qty, avg_price, last_update, details
                ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
            ''', (
                order_id, account_name, instrument_name, status,
                filled_qty, avg_price, details_json
            ))
            
            conn.commit()
    
    def get_trading_records(self, account_name: Optional[str] = None,
                          tv_id: Optional[int] = None,
                          limit: int = 100) -> List[Dict[str, Any]]:
        """获取交易记录"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = "SELECT * FROM trading_records WHERE 1=1"
            params = []
            
            if account_name:
                query += " AND account_name = ?"
                params.append(account_name)
            
            if tv_id:
                query += " AND tv_id = ?"
                params.append(tv_id)
            
            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_position_records(self, account_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取仓位记录"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = "SELECT * FROM position_records WHERE quantity != 0"
            params = []
            
            if account_name:
                query += " AND account_name = ?"
                params.append(account_name)
            
            query += " ORDER BY updated_at DESC"
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_records_by_tv_id(self, account_name: str, tv_id: int) -> List[Dict[str, Any]]:
        """根据TV信号ID获取相关记录"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM trading_records 
                WHERE account_name = ? AND tv_id = ?
                ORDER BY created_at DESC
            ''', (account_name, tv_id))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def save_risk_record(self, account_name: str, check_type: str, 
                        check_result: str, details: Optional[Dict] = None) -> None:
        """保存风控记录"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            details_json = json.dumps(details) if details else None
            
            cursor.execute('''
                INSERT INTO risk_records (account_name, check_type, check_result, details)
                VALUES (?, ?, ?, ?)
            ''', (account_name, check_type, check_result, details_json))
            
            conn.commit()
    
    def get_daily_trade_count(self, account_name: str, date: Optional[str] = None) -> int:
        """获取指定日期的交易次数"""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT COUNT(*) FROM trading_records 
                WHERE account_name = ? AND DATE(created_at) = ?
            ''', (account_name, date))
            
            return cursor.fetchone()[0]
    
    def cleanup_old_records(self, days: int = 30) -> None:
        """清理旧记录"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # 清理旧的交易记录
            cursor.execute('''
                DELETE FROM trading_records 
                WHERE created_at < datetime('now', '-{} days')
            '''.format(days))
            
            # 清理旧的风控记录
            cursor.execute('''
                DELETE FROM risk_records 
                WHERE created_at < datetime('now', '-{} days')
            '''.format(days))
            
            conn.commit()


# 全局数据库管理器实例
db_manager = DatabaseManager()
