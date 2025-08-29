#!/usr/bin/env python3
"""
富途牛牛期权交易系统 - 无富途连接模式
用于演示和测试，不需要富途OpenD连接
"""
import os
from datetime import datetime
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

# 设置环境变量
os.environ['DEBUG'] = 'false'

# 导入模块
from src.logger import setup_logger, get_logger
from src.config import config_manager

# 初始化日志
setup_logger()
log = get_logger("app")

# 创建Flask应用
app = Flask(__name__)
CORS(app)

# 全局变量
futu_client = None
option_trading_service = None


def init_services():
    """初始化服务（无富途连接）"""
    global futu_client, option_trading_service
    
    try:
        # 加载配置
        config_manager.load_config()
        log.info("配置加载成功")
        
        # 不初始化富途客户端
        futu_client = None
        option_trading_service = None
        log.info("系统在无富途连接模式下启动")
        
    except Exception as e:
        log.error(f"服务初始化失败: {e}")
        raise


@app.route('/', methods=['GET'])
def index():
    """主页 - 账户信息页面"""
    # 无富途连接模式
    futu_connected = False

    return render_template('account.html', futu_connected=futu_connected)



@app.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    try:
        # 检查配置
        enabled_accounts = config_manager.get_enabled_accounts()
        
        return jsonify({
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0",
            "services": {
                "config": "loaded",
                "futu_client": "disconnected",
                "option_trading": "not_ready"
            },
            "accounts": {
                "total": len(config_manager.load_config().accounts),
                "enabled": len(enabled_accounts)
            },
            "message": "系统在无富途连接模式下运行"
        })
    except Exception as e:
        log.error(f"健康检查失败: {e}")
        return jsonify({
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/accounts', methods=['GET'])
def get_accounts():
    """获取账户列表"""
    try:
        accounts = config_manager.get_enabled_accounts()
        
        accounts_data = []
        for account in accounts:
            accounts_data.append({
                "name": account.name,
                "description": account.description,
                "enabled": account.enabled,
                "futu_config": {
                    "account_id": account.futu_config.account_id,
                    "trade_env": account.futu_config.trade_env.value,
                    "trade_market": account.futu_config.trade_market.value,
                    "trade_pwd_md5": account.futu_config.trade_pwd_md5 if account.futu_config.trade_pwd_md5 else ""
                } if account.futu_config else None
            })
        
        return jsonify({
            "success": True,
            "data": accounts_data,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        log.error(f"获取账户列表失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/options', methods=['GET'])
def options_page():
    """期权品种列表页面"""
    # 无富途连接模式
    futu_connected = False

    return render_template('options.html', futu_connected=futu_connected)


@app.route('/delta-manager', methods=['GET'])
def delta_manager_page():
    """Delta管理页面"""
    # 无富途连接模式
    futu_connected = False

    return render_template('delta-manager.html', futu_connected=futu_connected)


@app.route('/api/trading-accounts', methods=['GET'])
def get_trading_accounts():
    """获取富途交易业务账户列表（无富途连接版本）"""
    return jsonify({
        "success": False,
        "error": "富途OpenD未连接，无法获取交易账户列表",
        "message": "请启动富途OpenD并重新运行完整版本的应用程序",
        "timestamp": datetime.now().isoformat()
    }), 503


@app.route('/api/options/underlyings', methods=['GET'])
def get_option_underlyings():
    """获取期权标的列表"""
    try:
        # 常见的期权标的股票
        underlyings = [
            {"symbol": "AAPL", "name": "苹果公司", "market": "US"},
            {"symbol": "TSLA", "name": "特斯拉", "market": "US"},
            {"symbol": "MSFT", "name": "微软", "market": "US"},
            {"symbol": "GOOGL", "name": "谷歌", "market": "US"},
            {"symbol": "AMZN", "name": "亚马逊", "market": "US"},
            {"symbol": "META", "name": "Meta", "market": "US"},
            {"symbol": "NVDA", "name": "英伟达", "market": "US"},
            {"symbol": "SPY", "name": "SPDR标普500ETF", "market": "US"},
            {"symbol": "QQQ", "name": "纳斯达克100ETF", "market": "US"},
            {"symbol": "IWM", "name": "罗素2000ETF", "market": "US"},
            {"symbol": "00700", "name": "腾讯控股", "market": "HK"},
            {"symbol": "09988", "name": "阿里巴巴", "market": "HK"},
            {"symbol": "03690", "name": "美团", "market": "HK"}
        ]

        return jsonify({
            "success": True,
            "data": underlyings,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        log.error(f"获取期权标的列表失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/account/<account_name>/info', methods=['GET'])
@app.route('/api/account/<account_name>/positions', methods=['GET'])
@app.route('/api/account/<account_name>/orders', methods=['GET'])
@app.route('/api/options/<underlying>/expiry-dates', methods=['GET'])
@app.route('/api/options/<underlying>/contracts', methods=['GET'])
def futu_api_not_available(account_name=None, underlying=None):
    """富途API不可用"""
    return jsonify({
        "success": False,
        "error": "富途OpenD未连接，请确保富途OpenD正在运行并连接到127.0.0.1:11111",
        "message": "要获取真实数据，请启动富途OpenD并重新启动系统",
        "timestamp": datetime.now().isoformat()
    }), 503


@app.errorhandler(404)
def not_found(error):
    """404错误处理"""
    return jsonify({
        "success": False,
        "error": "API端点不存在",
        "timestamp": datetime.now().isoformat()
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    return jsonify({
        "success": False,
        "error": "服务器内部错误",
        "timestamp": datetime.now().isoformat()
    }), 500


@app.route('/api/account/<account_name>/delta-overview', methods=['GET'])
def get_account_delta_overview(account_name):
    """获取账户Delta概览（无富途连接版本）"""
    return jsonify({
        "success": False,
        "error": "富途OpenD未连接，无法获取Delta概览",
        "message": "请启动富途OpenD并重新运行完整版本的应用程序",
        "timestamp": datetime.now().isoformat()
    }), 503


@app.route('/api/account/<account_name>/delta-positions', methods=['GET'])
def get_account_delta_positions(account_name):
    """获取账户Delta持仓（无富途连接版本）"""
    return jsonify({
        "success": False,
        "error": "富途OpenD未连接，无法获取Delta持仓",
        "message": "请启动富途OpenD并重新运行完整版本的应用程序",
        "timestamp": datetime.now().isoformat()
    }), 503


@app.route('/api/account/<account_name>/delta-hedge', methods=['GET'])
def get_account_delta_hedge(account_name):
    """获取账户Delta对冲建议（无富途连接版本）"""
    return jsonify({
        "success": False,
        "error": "富途OpenD未连接，无法获取Delta对冲建议",
        "message": "请启动富途OpenD并重新运行完整版本的应用程序",
        "timestamp": datetime.now().isoformat()
    }), 503


if __name__ == "__main__":
    try:
        # 初始化服务
        init_services()
        
        # 启动Flask应用
        host = os.getenv('HOST', '127.0.0.1')
        port = int(os.getenv('PORT', 3006))
        debug = os.getenv('DEBUG', 'false').lower() == 'true'
        
        log.info(f"启动富途牛牛期权交易系统（无富途连接模式），地址: http://{host}:{port}")
        app.run(host=host, port=port, debug=debug)
        
    except Exception as e:
        log.error(f"应用启动失败: {e}")
        raise
