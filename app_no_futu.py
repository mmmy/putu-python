#!/usr/bin/env python3
"""
富途牛牛期权交易系统 - 无富途连接模式
用于演示和测试，不需要富途OpenD连接
"""
import os
from datetime import datetime
from flask import Flask, request, jsonify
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
    return '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>富途牛牛期权交易系统 - 账户信息</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .header { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .header h1 { color: #333; margin-bottom: 10px; }
        .warning { background: #fff3cd; color: #856404; padding: 15px; border-radius: 4px; margin: 20px 0; border: 1px solid #ffeaa7; }
        .info { background: #d1ecf1; color: #0c5460; padding: 15px; border-radius: 4px; margin: 20px 0; border: 1px solid #bee5eb; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏦 富途牛牛期权交易系统</h1>
            <p>账户信息管理面板 - 演示模式</p>
        </div>

        <div class="warning">
            <h3>⚠️ 富途OpenD未连接</h3>
            <p>系统当前在演示模式下运行。要获取真实数据，请：</p>
            <ol>
                <li>下载并安装富途牛牛客户端</li>
                <li>启动富途OpenD程序</li>
                <li>确保OpenD在127.0.0.1:11111端口运行</li>
                <li>重新启动本系统</li>
            </ol>
        </div>

        <div class="info">
            <h3>📋 API端点说明</h3>
            <p>以下API端点已实现，但需要富途OpenD连接才能返回真实数据：</p>
            <ul>
                <li><strong>GET /health</strong> - 系统健康检查</li>
                <li><strong>GET /api/accounts</strong> - 获取账户列表</li>
                <li><strong>GET /api/account/{name}/info</strong> - 获取账户资金信息</li>
                <li><strong>GET /api/account/{name}/positions</strong> - 获取账户持仓</li>
                <li><strong>GET /api/account/{name}/orders</strong> - 获取订单历史</li>
            </ul>
        </div>

        <div class="info">
            <h3>🔗 富途API文档参考</h3>
            <p>本系统实现了以下富途API调用：</p>
            <ul>
                <li><a href="https://openapi.futunn.com/futu-api-doc/trade/get-acc-info.html" target="_blank">获取账户资金</a> - accinfo_query</li>
                <li><a href="https://openapi.futunn.com/futu-api-doc/trade/get-position-list.html" target="_blank">获取持仓列表</a> - position_list_query</li>
                <li><a href="https://openapi.futunn.com/futu-api-doc/trade/get-order-list.html" target="_blank">获取订单列表</a> - order_list_query</li>
            </ul>
        </div>
    </div>
</body>
</html>
    '''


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
                "trade_env": account.futu_config.trade_env.value,
                "trade_market": account.futu_config.trade_market.value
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


@app.route('/api/account/<account_name>/info', methods=['GET'])
@app.route('/api/account/<account_name>/positions', methods=['GET'])
@app.route('/api/account/<account_name>/orders', methods=['GET'])
def futu_api_not_available(account_name):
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
