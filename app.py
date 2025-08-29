"""
富途牛牛期权交易系统主应用
"""
import os
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from datetime import datetime
import traceback

from src.logger import setup_logger, get_logger
from src.config import config_manager
from src.types import WebhookSignalPayload, WebhookResponse
from src.futu_client import FutuClient
from src.option_trading import OptionTradingService
from src.utils import generate_request_id, validate_webhook_payload
from src.notifications import send_startup_notification, send_shutdown_notification


# 初始化日志
setup_logger()
log = get_logger("app")

# 创建Flask应用
app = Flask(__name__)
CORS(app)

# 全局服务实例
futu_client = None
option_trading_service = None


def init_services():
    """初始化服务"""
    global futu_client, option_trading_service

    try:
        # 加载配置
        config_manager.load_config()
        log.info("配置加载成功")

        # 尝试初始化富途客户端
        try:
            futu_client = FutuClient()
            log.info("富途客户端初始化成功")

            # 初始化期权交易服务
            option_trading_service = OptionTradingService(futu_client)
            log.info("期权交易服务初始化成功")
        except Exception as futu_error:
            log.warning(f"富途客户端初始化失败: {futu_error}")
            log.warning("系统将在无富途连接模式下启动")
            futu_client = None
            option_trading_service = None

    except Exception as e:
        log.error(f"服务初始化失败: {e}")
        log.error(traceback.format_exc())
        raise


@app.route('/simple', methods=['GET'])
def simple_page():
    """简单测试页面"""
    return '''
<!DOCTYPE html>
<html>
<head>
    <title>富途期权交易系统 - 简单测试</title>
</head>
<body>
    <h1>富途期权交易系统</h1>
    <p>系统正在运行！</p>
    <p>当前时间: ''' + datetime.now().strftime('%Y-%m-%d %H:%M:%S') + '''</p>
    <a href="/">查看完整账户页面</a>
</body>
</html>
    '''


@app.route('/options', methods=['GET'])
def options_page():
    """期权品种列表页面"""
    # 检查富途连接状态
    futu_connected = futu_client and futu_client.is_connected()

    return render_template('options.html', futu_connected=futu_connected)


@app.route('/delta-manager', methods=['GET'])
def delta_manager_page():
    """Delta管理页面"""
    # 检查富途连接状态
    futu_connected = futu_client and futu_client.is_connected()

    return render_template('delta-manager.html', futu_connected=futu_connected)


@app.route('/', methods=['GET'])
def index():
    """主页 - 账户信息页面"""
    # 检查富途连接状态
    futu_connected = futu_client and futu_client.is_connected()

    return render_template('account.html', futu_connected=futu_connected)




@app.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    try:
        # 检查配置
        enabled_accounts = config_manager.get_enabled_accounts()

        # 检查富途连接
        connection_status = "disconnected"
        if futu_client:
            connection_status = "connected" if futu_client.is_connected() else "disconnected"

        return jsonify({
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "1.0.0",
            "services": {
                "config": "loaded",
                "futu_client": connection_status,
                "option_trading": "ready" if option_trading_service else "not_ready"
            },
            "accounts": {
                "total": len(config_manager.load_config().accounts),
                "enabled": len(enabled_accounts)
            }
        })
    except Exception as e:
        log.error(f"健康检查失败: {e}")
        return jsonify({
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/webhook/signal', methods=['POST'])
def webhook_signal():
    """处理TradingView webhook信号"""
    request_id = generate_request_id()
    
    try:
        log.info(f"[{request_id}] 收到webhook信号")
        
        # 验证请求体
        if not request.is_json:
            return jsonify(WebhookResponse(
                success=False,
                message="请求体必须是JSON格式",
                error="Invalid content type",
                timestamp=datetime.now().isoformat(),
                request_id=request_id
            ).__dict__), 400
        
        payload_data = request.get_json()
        log.info(f"[{request_id}] 接收到的数据: {payload_data}")
        
        # 验证必需字段
        validation_result = validate_webhook_payload(payload_data)
        if not validation_result.success:
            return jsonify(WebhookResponse(
                success=False,
                message=validation_result.message,
                error="Validation failed",
                timestamp=datetime.now().isoformat(),
                request_id=request_id
            ).__dict__), 400
        
        # 创建信号载荷对象
        try:
            payload = WebhookSignalPayload(**payload_data)
        except Exception as e:
            log.error(f"[{request_id}] 创建信号载荷失败: {e}")
            return jsonify(WebhookResponse(
                success=False,
                message="信号载荷格式错误",
                error=str(e),
                timestamp=datetime.now().isoformat(),
                request_id=request_id
            ).__dict__), 400
        
        # 验证账户
        account = config_manager.get_account_by_name(payload.accountName)
        if not account:
            log.error(f"[{request_id}] 账户不存在: {payload.accountName}")
            return jsonify(WebhookResponse(
                success=False,
                message=f"账户不存在: {payload.accountName}",
                error="Account not found",
                timestamp=datetime.now().isoformat(),
                request_id=request_id
            ).__dict__), 404
        
        if not account.enabled:
            log.error(f"[{request_id}] 账户未启用: {payload.accountName}")
            return jsonify(WebhookResponse(
                success=False,
                message=f"账户未启用: {payload.accountName}",
                error="Account disabled",
                timestamp=datetime.now().isoformat(),
                request_id=request_id
            ).__dict__), 403
        
        # 处理交易信号
        log.info(f"[{request_id}] 开始处理交易信号，账户: {payload.accountName}")
        result = option_trading_service.process_webhook_signal(payload, request_id)
        
        if result.success:
            log.info(f"[{request_id}] 交易信号处理成功: {result.message}")
            return jsonify(WebhookResponse(
                success=True,
                message=result.message,
                data={
                    "order_id": result.order_id,
                    "instrument_name": result.instrument_name,
                    "executed_quantity": result.executed_quantity,
                    "executed_price": result.executed_price
                },
                timestamp=datetime.now().isoformat(),
                request_id=request_id
            ).__dict__)
        else:
            log.error(f"[{request_id}] 交易信号处理失败: {result.message}")
            return jsonify(WebhookResponse(
                success=False,
                message=result.message,
                error=result.error,
                timestamp=datetime.now().isoformat(),
                request_id=request_id
            ).__dict__), 500
            
    except Exception as e:
        log.error(f"[{request_id}] webhook处理异常: {e}")
        log.error(traceback.format_exc())
        return jsonify(WebhookResponse(
            success=False,
            message="服务器内部错误",
            error=str(e),
            timestamp=datetime.now().isoformat(),
            request_id=request_id
        ).__dict__), 500


@app.route('/api/accounts', methods=['GET'])
def get_accounts():
    """获取账户列表"""
    try:
        accounts = config_manager.get_enabled_accounts()
        return jsonify({
            "success": True,
            "data": [
                {
                    "name": account.name,
                    "description": account.description,
                    "enabled": account.enabled,
                    "futu_config": {
                        "account_id": account.futu_config.account_id,
                        "trade_env": account.futu_config.trade_env.value,
                        "trade_market": account.futu_config.trade_market.value,
                        "trade_pwd_md5": account.futu_config.trade_pwd_md5 if account.futu_config.trade_pwd_md5 else ""
                    } if account.futu_config else None
                }
                for account in accounts
            ],
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        log.error(f"获取账户列表失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/trading-accounts', methods=['GET'])
def get_trading_accounts():
    """获取富途交易业务账户列表"""
    if not futu_client or not futu_client.is_connected():
        return jsonify({
            "success": False,
            "error": "富途OpenD未连接",
            "timestamp": datetime.now().isoformat()
        }), 503

    try:
        accounts = futu_client.get_trading_account_list()
        return jsonify({
            "success": True,
            "data": accounts,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        log.error(f"获取交易账户列表失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/trading/status', methods=['GET'])
def get_trading_status():
    """获取交易状态"""
    try:
        if not option_trading_service:
            return jsonify({
                "success": False,
                "error": "交易服务未初始化",
                "timestamp": datetime.now().isoformat()
            }), 500

        status = option_trading_service.get_trading_status()
        return jsonify({
            "success": True,
            "data": status,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        log.error(f"获取交易状态失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/account/<account_name>/info', methods=['GET'])
def get_account_info(account_name):
    """获取账户详细信息"""
    try:
        # 验证账户
        account = config_manager.get_account_by_name(account_name)
        if not account:
            return jsonify({
                "success": False,
                "error": f"账户不存在: {account_name}",
                "timestamp": datetime.now().isoformat()
            }), 404

        if not account.enabled:
            return jsonify({
                "success": False,
                "error": f"账户未启用: {account_name}",
                "timestamp": datetime.now().isoformat()
            }), 403

        # 检查富途连接
        if not futu_client or not futu_client.is_connected():
            return jsonify({
                "success": False,
                "error": "富途OpenD未连接，请确保富途OpenD正在运行并连接到127.0.0.1:11111",
                "timestamp": datetime.now().isoformat()
            }), 503

        # 获取真实账户信息
        account_info = futu_client.get_account_info(account)

        return jsonify({
            "success": True,
            "data": account_info,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        log.error(f"获取账户信息失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/account/<account_name>/positions', methods=['GET'])
def get_account_positions(account_name):
    """获取账户持仓"""
    try:
        # 验证账户
        account = config_manager.get_account_by_name(account_name)
        if not account:
            return jsonify({
                "success": False,
                "error": f"账户不存在: {account_name}",
                "timestamp": datetime.now().isoformat()
            }), 404

        # 检查富途连接
        if not futu_client or not futu_client.is_connected():
            return jsonify({
                "success": False,
                "error": "富途OpenD未连接，请确保富途OpenD正在运行并连接到127.0.0.1:11111",
                "timestamp": datetime.now().isoformat()
            }), 503

        # 获取真实持仓
        positions = futu_client.get_positions(account)

        # 转换为字典格式
        positions_data = []
        for pos in positions:
            positions_data.append({
                "code": pos.code,
                "position_side": pos.position_side,
                "qty": pos.qty,
                "can_sell_qty": pos.can_sell_qty,
                "cost_price": pos.cost_price,
                "cost_price_valid": pos.cost_price_valid,
                "market_val": pos.market_val,
                "nominal_price": pos.nominal_price,
                "unrealized_pl": pos.unrealized_pl,
                "realized_pl": pos.realized_pl,
                "today_buy_qty": pos.today_buy_qty,
                "today_sell_qty": pos.today_sell_qty
            })

        return jsonify({
            "success": True,
            "data": positions_data,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        log.error(f"获取账户持仓失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/account/<account_name>/orders', methods=['GET'])
def get_account_orders(account_name):
    """获取账户订单历史"""
    try:
        # 验证账户
        account = config_manager.get_account_by_name(account_name)
        if not account:
            return jsonify({
                "success": False,
                "error": f"账户不存在: {account_name}",
                "timestamp": datetime.now().isoformat()
            }), 404

        # 检查富途连接
        if not futu_client or not futu_client.is_connected():
            return jsonify({
                "success": False,
                "error": "富途OpenD未连接，请确保富途OpenD正在运行并连接到127.0.0.1:11111",
                "timestamp": datetime.now().isoformat()
            }), 503

        # 获取真实订单历史
        orders = futu_client.get_order_history(account)

        return jsonify({
            "success": True,
            "data": orders,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        log.error(f"获取订单历史失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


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


@app.route('/api/options/<underlying>/expiry-dates', methods=['GET'])
def get_option_expiry_dates(underlying):
    """获取期权到期日列表"""
    try:
        # 检查富途连接
        if not futu_client or not futu_client.is_connected():
            return jsonify({
                "success": False,
                "error": "富途OpenD未连接，请确保富途OpenD正在运行并连接到127.0.0.1:11111",
                "timestamp": datetime.now().isoformat()
            }), 503

        # 获取市场参数
        market_param = request.args.get('market', 'US').upper()
        from src.types import TradingMarket
        market = TradingMarket.US if market_param == 'US' else TradingMarket.HK

        # 获取期权到期日
        expiry_dates = futu_client.get_option_expiry_dates(underlying, market)

        return jsonify({
            "success": True,
            "data": expiry_dates,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        log.error(f"获取期权到期日失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/options/<underlying>/contracts', methods=['GET'])
def get_option_contracts(underlying):
    """获取期权合约列表"""
    try:
        # 检查富途连接
        if not futu_client or not futu_client.is_connected():
            return jsonify({
                "success": False,
                "error": "富途OpenD未连接，请确保富途OpenD正在运行并连接到127.0.0.1:11111",
                "timestamp": datetime.now().isoformat()
            }), 503

        # 获取参数
        market_param = request.args.get('market', 'US').upper()
        expiry_date = request.args.get('expiry_date')

        from src.types import TradingMarket
        market = TradingMarket.US if market_param == 'US' else TradingMarket.HK

        # 获取期权合约
        contracts = futu_client.get_all_option_contracts(underlying, market, expiry_date)

        return jsonify({
            "success": True,
            "data": contracts,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        log.error(f"获取期权合约失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/account/<account_name>/delta-overview', methods=['GET'])
def get_account_delta_overview(account_name):
    """获取账户Delta概览"""
    try:
        # 验证账户
        account = config_manager.get_account_by_name(account_name)
        if not account:
            return jsonify({
                "success": False,
                "error": f"账户不存在: {account_name}",
                "timestamp": datetime.now().isoformat()
            }), 404

        # 检查富途连接
        if not futu_client or not futu_client.is_connected():
            return jsonify({
                "success": False,
                "error": "富途OpenD未连接，请确保富途OpenD正在运行并连接到127.0.0.1:11111",
                "timestamp": datetime.now().isoformat()
            }), 503

        # 获取Delta概览数据
        delta_overview = futu_client.get_delta_overview(account)

        return jsonify({
            "success": True,
            "data": delta_overview,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        log.error(f"获取Delta概览失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/account/<account_name>/delta-positions', methods=['GET'])
def get_account_delta_positions(account_name):
    """获取账户Delta持仓"""
    try:
        # 验证账户
        account = config_manager.get_account_by_name(account_name)
        if not account:
            return jsonify({
                "success": False,
                "error": f"账户不存在: {account_name}",
                "timestamp": datetime.now().isoformat()
            }), 404

        # 检查富途连接
        if not futu_client or not futu_client.is_connected():
            return jsonify({
                "success": False,
                "error": "富途OpenD未连接，请确保富途OpenD正在运行并连接到127.0.0.1:11111",
                "timestamp": datetime.now().isoformat()
            }), 503

        # 获取Delta持仓数据
        delta_positions = futu_client.get_delta_positions(account)

        return jsonify({
            "success": True,
            "data": delta_positions,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        log.error(f"获取Delta持仓失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.route('/api/account/<account_name>/delta-hedge', methods=['GET'])
def get_account_delta_hedge(account_name):
    """获取账户Delta对冲建议"""
    try:
        # 验证账户
        account = config_manager.get_account_by_name(account_name)
        if not account:
            return jsonify({
                "success": False,
                "error": f"账户不存在: {account_name}",
                "timestamp": datetime.now().isoformat()
            }), 404

        # 检查富途连接
        if not futu_client or not futu_client.is_connected():
            return jsonify({
                "success": False,
                "error": "富途OpenD未连接，请确保富途OpenD正在运行并连接到127.0.0.1:11111",
                "timestamp": datetime.now().isoformat()
            }), 503

        # 获取Delta对冲建议
        delta_hedge = futu_client.get_delta_hedge_suggestions(account)

        return jsonify({
            "success": True,
            "data": delta_hedge,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        log.error(f"获取Delta对冲建议失败: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500


@app.errorhandler(404)
def not_found(error):
    """404错误处理"""
    return jsonify({
        "success": False,
        "error": "接口不存在",
        "timestamp": datetime.now().isoformat()
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    log.error(f"服务器内部错误: {error}")
    return jsonify({
        "success": False,
        "error": "服务器内部错误",
        "timestamp": datetime.now().isoformat()
    }), 500


if __name__ == '__main__':
    try:
        # 初始化服务
        init_services()
        
        # 发送启动通知
        send_startup_notification()

        # 启动应用
        host = os.getenv('HOST', '127.0.0.1')
        port = int(os.getenv('PORT', '5000'))
        debug = os.getenv('DEBUG', 'false').lower() == 'true'

        log.info(f"启动富途牛牛期权交易系统，地址: http://{host}:{port}")
        app.run(host=host, port=port, debug=debug)
        
    except Exception as e:
        log.error(f"应用启动失败: {e}")
        log.error(traceback.format_exc())
        exit(1)
