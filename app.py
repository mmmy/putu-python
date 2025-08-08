"""
富途牛牛期权交易系统主应用
"""
import os
from flask import Flask, request, jsonify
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
        .account-selector { margin-bottom: 20px; }
        .account-selector select { padding: 10px; border: 1px solid #ddd; border-radius: 4px; font-size: 16px; }
        .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; margin-bottom: 20px; }
        .card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .card h3 { color: #333; margin-bottom: 15px; border-bottom: 2px solid #007bff; padding-bottom: 5px; }
        .info-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }
        .info-item { padding: 10px; background: #f8f9fa; border-radius: 4px; }
        .info-label { font-size: 12px; color: #666; margin-bottom: 5px; }
        .info-value { font-size: 16px; font-weight: bold; color: #333; }
        .positive { color: #28a745; }
        .negative { color: #dc3545; }
        .table-container { background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #eee; }
        th { background: #f8f9fa; font-weight: 600; color: #333; }
        .status-badge { padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }
        .status-filled { background: #d4edda; color: #155724; }
        .status-pending { background: #fff3cd; color: #856404; }
        .status-cancelled { background: #f8d7da; color: #721c24; }
        .loading { text-align: center; padding: 40px; color: #666; }
        .error { background: #f8d7da; color: #721c24; padding: 15px; border-radius: 4px; margin: 10px 0; }
        .refresh-btn { background: #007bff; color: white; border: none; padding: 10px 20px; border-radius: 4px; cursor: pointer; margin-left: 10px; }
        .refresh-btn:hover { background: #0056b3; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏦 富途牛牛期权交易系统</h1>
            <p>账户信息管理面板</p>
            <div class="account-selector">
                <select id="accountSelect">
                    <option value="">选择账户...</option>
                </select>
                <button class="refresh-btn" onclick="refreshData()">🔄 刷新</button>
            </div>
        </div>

        <div id="accountInfo" style="display: none;">
            <!-- 账户资金信息 -->
            <div class="cards">
                <div class="card">
                    <h3>💰 账户资金</h3>
                    <div class="info-grid" id="accountFunds">
                        <div class="loading">加载中...</div>
                    </div>
                </div>
                <div class="card">
                    <h3>📊 盈亏统计</h3>
                    <div class="info-grid" id="profitLoss">
                        <div class="loading">加载中...</div>
                    </div>
                </div>
            </div>

            <!-- 持仓信息 -->
            <div class="table-container" style="margin-bottom: 20px;">
                <h3 style="padding: 20px; margin: 0; background: #f8f9fa; border-bottom: 1px solid #eee;">📈 当前持仓</h3>
                <div id="positionsTable">
                    <div class="loading">加载中...</div>
                </div>
            </div>

            <!-- 订单历史 -->
            <div class="table-container">
                <h3 style="padding: 20px; margin: 0; background: #f8f9fa; border-bottom: 1px solid #eee;">📋 订单历史</h3>
                <div id="ordersTable">
                    <div class="loading">加载中...</div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let currentAccount = '';

        // 页面加载时获取账户列表
        document.addEventListener('DOMContentLoaded', function() {
            loadAccounts();
        });

        // 加载账户列表
        async function loadAccounts() {
            try {
                const response = await fetch('/api/accounts');
                const data = await response.json();

                const select = document.getElementById('accountSelect');
                select.innerHTML = '<option value="">选择账户...</option>';

                if (data.success && data.data) {
                    data.data.forEach(account => {
                        const option = document.createElement('option');
                        option.value = account.name;
                        option.textContent = `${account.name} (${account.description})`;
                        select.appendChild(option);
                    });
                }
            } catch (error) {
                console.error('加载账户列表失败:', error);
            }
        }

        // 账户选择变化
        document.getElementById('accountSelect').addEventListener('change', function() {
            currentAccount = this.value;
            if (currentAccount) {
                document.getElementById('accountInfo').style.display = 'block';
                loadAccountData();
            } else {
                document.getElementById('accountInfo').style.display = 'none';
            }
        });

        // 加载账户数据
        async function loadAccountData() {
            if (!currentAccount) return;

            // 重置加载状态
            document.getElementById('accountFunds').innerHTML = '<div class="loading">加载中...</div>';
            document.getElementById('profitLoss').innerHTML = '<div class="loading">加载中...</div>';
            document.getElementById('positionsTable').innerHTML = '<div class="loading">加载中...</div>';
            document.getElementById('ordersTable').innerHTML = '<div class="loading">加载中...</div>';

            // 并行加载数据
            await Promise.all([
                loadAccountInfo(),
                loadPositions(),
                loadOrders()
            ]);
        }

        // 加载账户信息
        async function loadAccountInfo() {
            try {
                const response = await fetch(`/api/account/${currentAccount}/info`);
                const data = await response.json();

                if (data.success && data.data) {
                    const info = data.data;

                    // 资金信息
                    document.getElementById('accountFunds').innerHTML = `
                        <div class="info-item">
                            <div class="info-label">总资产</div>
                            <div class="info-value">${formatCurrency(info.total_assets)}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">现金</div>
                            <div class="info-value">${formatCurrency(info.cash)}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">市值</div>
                            <div class="info-value">${formatCurrency(info.market_val)}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">冻结资金</div>
                            <div class="info-value">${formatCurrency(info.frozen_cash)}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">可提现金</div>
                            <div class="info-value">${formatCurrency(info.avl_withdrawal_cash)}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">币种</div>
                            <div class="info-value">${info.currency}</div>
                        </div>
                    `;

                    // 盈亏信息
                    document.getElementById('profitLoss').innerHTML = `
                        <div class="info-item">
                            <div class="info-label">未实现盈亏</div>
                            <div class="info-value ${info.unrealized_pl >= 0 ? 'positive' : 'negative'}">
                                ${formatCurrency(info.unrealized_pl)}
                            </div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">已实现盈亏</div>
                            <div class="info-value ${info.realized_pl >= 0 ? 'positive' : 'negative'}">
                                ${formatCurrency(info.realized_pl)}
                            </div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">今日盈亏</div>
                            <div class="info-value ${info.today_pl >= 0 ? 'positive' : 'negative'}">
                                ${formatCurrency(info.today_pl)}
                            </div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">最大做空力</div>
                            <div class="info-value">${formatCurrency(info.max_power_short)}</div>
                        </div>
                        <div class="info-item">
                            <div class="info-label">最大做多力</div>
                            <div class="info-value">${formatCurrency(info.max_power_long)}</div>
                        </div>
                    `;
                } else {
                    document.getElementById('accountFunds').innerHTML = `<div class="error">加载账户信息失败: ${data.error}</div>`;
                    document.getElementById('profitLoss').innerHTML = `<div class="error">加载盈亏信息失败: ${data.error}</div>`;
                }
            } catch (error) {
                console.error('加载账户信息失败:', error);
                document.getElementById('accountFunds').innerHTML = '<div class="error">网络错误</div>';
                document.getElementById('profitLoss').innerHTML = '<div class="error">网络错误</div>';
            }
        }

        // 加载持仓信息
        async function loadPositions() {
            try {
                const response = await fetch(`/api/account/${currentAccount}/positions`);
                const data = await response.json();

                if (data.success && data.data) {
                    const positions = data.data;

                    if (positions.length === 0) {
                        document.getElementById('positionsTable').innerHTML = '<div style="padding: 20px; text-align: center; color: #666;">暂无持仓</div>';
                        return;
                    }

                    let tableHTML = `
                        <table>
                            <thead>
                                <tr>
                                    <th>代码</th>
                                    <th>方向</th>
                                    <th>数量</th>
                                    <th>可卖数量</th>
                                    <th>成本价</th>
                                    <th>现价</th>
                                    <th>市值</th>
                                    <th>未实现盈亏</th>
                                    <th>已实现盈亏</th>
                                </tr>
                            </thead>
                            <tbody>
                    `;

                    positions.forEach(pos => {
                        tableHTML += `
                            <tr>
                                <td>${pos.code}</td>
                                <td>${pos.position_side}</td>
                                <td>${pos.qty}</td>
                                <td>${pos.can_sell_qty}</td>
                                <td>${pos.cost_price_valid ? formatCurrency(pos.cost_price) : 'N/A'}</td>
                                <td>${formatCurrency(pos.nominal_price)}</td>
                                <td>${formatCurrency(pos.market_val)}</td>
                                <td class="${pos.unrealized_pl >= 0 ? 'positive' : 'negative'}">
                                    ${formatCurrency(pos.unrealized_pl)}
                                </td>
                                <td class="${pos.realized_pl >= 0 ? 'positive' : 'negative'}">
                                    ${formatCurrency(pos.realized_pl)}
                                </td>
                            </tr>
                        `;
                    });

                    tableHTML += '</tbody></table>';
                    document.getElementById('positionsTable').innerHTML = tableHTML;
                } else {
                    document.getElementById('positionsTable').innerHTML = `<div class="error">加载持仓失败: ${data.error}</div>`;
                }
            } catch (error) {
                console.error('加载持仓失败:', error);
                document.getElementById('positionsTable').innerHTML = '<div class="error">网络错误</div>';
            }
        }

        // 加载订单历史
        async function loadOrders() {
            try {
                const response = await fetch(`/api/account/${currentAccount}/orders`);
                const data = await response.json();

                if (data.success && data.data) {
                    const orders = data.data;

                    if (orders.length === 0) {
                        document.getElementById('ordersTable').innerHTML = '<div style="padding: 20px; text-align: center; color: #666;">暂无订单</div>';
                        return;
                    }

                    let tableHTML = `
                        <table>
                            <thead>
                                <tr>
                                    <th>订单号</th>
                                    <th>代码</th>
                                    <th>名称</th>
                                    <th>方向</th>
                                    <th>类型</th>
                                    <th>状态</th>
                                    <th>数量</th>
                                    <th>价格</th>
                                    <th>成交数量</th>
                                    <th>成交均价</th>
                                    <th>创建时间</th>
                                </tr>
                            </thead>
                            <tbody>
                    `;

                    orders.forEach(order => {
                        tableHTML += `
                            <tr>
                                <td>${order.order_id}</td>
                                <td>${order.code}</td>
                                <td>${order.stock_name}</td>
                                <td>${order.trd_side}</td>
                                <td>${order.order_type}</td>
                                <td><span class="status-badge ${getStatusClass(order.order_status)}">${order.order_status}</span></td>
                                <td>${order.qty}</td>
                                <td>${formatCurrency(order.price)}</td>
                                <td>${order.dealt_qty}</td>
                                <td>${order.dealt_avg_price > 0 ? formatCurrency(order.dealt_avg_price) : '-'}</td>
                                <td>${formatDateTime(order.create_time)}</td>
                            </tr>
                        `;
                    });

                    tableHTML += '</tbody></table>';
                    document.getElementById('ordersTable').innerHTML = tableHTML;
                } else {
                    document.getElementById('ordersTable').innerHTML = `<div class="error">加载订单失败: ${data.error}</div>`;
                }
            } catch (error) {
                console.error('加载订单失败:', error);
                document.getElementById('ordersTable').innerHTML = '<div class="error">网络错误</div>';
            }
        }

        // 刷新数据
        function refreshData() {
            if (currentAccount) {
                loadAccountData();
            }
        }

        // 格式化货币
        function formatCurrency(value) {
            if (value === null || value === undefined) return '-';
            return new Intl.NumberFormat('zh-CN', {
                style: 'currency',
                currency: 'USD',
                minimumFractionDigits: 2
            }).format(value);
        }

        // 格式化日期时间
        function formatDateTime(dateStr) {
            if (!dateStr) return '-';
            return new Date(dateStr).toLocaleString('zh-CN');
        }

        // 获取状态样式类
        function getStatusClass(status) {
            switch (status) {
                case 'FILLED_ALL': return 'status-filled';
                case 'SUBMITTED': case 'FILLED_PART': return 'status-pending';
                case 'CANCELLED_ALL': case 'CANCELLED_PART': return 'status-cancelled';
                default: return 'status-pending';
            }
        }
    </script>
</body>
</html>
    '''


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
                    "trade_env": account.futu_config.trade_env.value,
                    "trade_market": account.futu_config.trade_market.value,
                    "enabled": account.enabled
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
