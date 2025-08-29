// Delta管理页面JavaScript逻辑

let currentAccount = null;

// 页面加载时获取账户列表
document.addEventListener('DOMContentLoaded', function() {
    loadAccounts();
    setupEventListeners();
});

// 设置事件监听器
function setupEventListeners() {
    // 账户选择变化
    document.getElementById("accountSelect").addEventListener("change", function () {
        currentAccount = this.value;
        if (currentAccount) {
            document.getElementById("deltaOverview").style.display = "block";
            loadDeltaData();
        } else {
            document.getElementById("deltaOverview").style.display = "none";
        }
    });

    // 筛选器变化
    document.getElementById("underlyingFilter").addEventListener("change", filterDeltaPositions);
    document.getElementById("optionTypeFilter").addEventListener("change", filterDeltaPositions);
    document.getElementById("timeRangeFilter").addEventListener("change", loadDeltaHistory);
}

// 加载账户列表
async function loadAccounts() {
    try {
        const data = await apiRequest('/api/accounts');
        
        if (data.success && data.data) {
            const select = document.getElementById('accountSelect');
            select.innerHTML = '<option value="">选择账户...</option>';
            
            data.data.forEach(account => {
                if (account.enabled) {
                    const option = document.createElement('option');
                    option.value = account.name;
                    option.textContent = `${account.description} (${account.futu_config.trade_env})`;
                    select.appendChild(option);
                }
            });
        } else {
            showError('accountSelect', `加载账户列表失败: ${data.error}`);
        }
    } catch (error) {
        handleApiError(error, 'accountSelect');
    }
}

// 加载Delta数据
async function loadDeltaData() {
    if (!currentAccount) return;
    
    // 重置加载状态
    showLoading("deltaOverviewInfo");
    showLoading("riskMetrics");
    showLoading("deltaPositionsTable");
    showLoading("deltaHedgeTable");
    
    try {
        // 并行加载所有数据
        const [overviewData, positionsData, hedgeData] = await Promise.all([
            loadDeltaOverview(),
            loadDeltaPositions(),
            loadDeltaHedge()
        ]);
        
        // 显示数据
        if (overviewData) displayDeltaOverview(overviewData);
        if (positionsData) displayDeltaPositions(positionsData);
        if (hedgeData) displayDeltaHedge(hedgeData);
        
        // 加载历史数据
        loadDeltaHistory();
        
    } catch (error) {
        console.error('加载Delta数据失败:', error);
        showError('deltaOverviewInfo', '加载Delta数据失败');
    }
}

// 加载Delta概览
async function loadDeltaOverview() {
    try {
        const data = await apiRequest(`/api/account/${currentAccount}/delta-overview`);
        
        if (data.success) {
            return data.data;
        } else {
            showError('deltaOverviewInfo', `加载Delta概览失败: ${data.error}`);
            return null;
        }
    } catch (error) {
        // 模拟数据用于演示
        return {
            totalDelta: 0.25,
            netDeltaExposure: 1250.50,
            deltaByUnderlying: {
                'AAPL': 0.15,
                'SPY': 0.10,
                'QQQ': -0.05
            },
            riskMetrics: {
                deltaVaR: 2500.00,
                maxDeltaExposure: 5000.00,
                deltaUtilization: 0.25
            }
        };
    }
}

// 加载Delta持仓
async function loadDeltaPositions() {
    try {
        const data = await apiRequest(`/api/account/${currentAccount}/delta-positions`);
        
        if (data.success) {
            return data.data;
        } else {
            showError('deltaPositionsTable', `加载Delta持仓失败: ${data.error}`);
            return null;
        }
    } catch (error) {
        // 模拟数据用于演示
        return [
            {
                underlying: 'AAPL',
                optionType: 'CALL',
                strike: 150.0,
                expiry: '2024-01-19',
                quantity: 10,
                delta: 0.65,
                totalDelta: 6.5,
                currentPrice: 5.25,
                marketValue: 5250.00
            },
            {
                underlying: 'AAPL',
                optionType: 'PUT',
                strike: 145.0,
                expiry: '2024-01-19',
                quantity: -5,
                delta: -0.35,
                totalDelta: 1.75,
                currentPrice: 2.80,
                marketValue: -1400.00
            },
            {
                underlying: 'SPY',
                optionType: 'CALL',
                strike: 420.0,
                expiry: '2024-02-16',
                quantity: 20,
                delta: 0.50,
                totalDelta: 10.0,
                currentPrice: 8.50,
                marketValue: 17000.00
            }
        ];
    }
}

// 加载Delta对冲建议
async function loadDeltaHedge() {
    try {
        const data = await apiRequest(`/api/account/${currentAccount}/delta-hedge`);
        
        if (data.success) {
            return data.data;
        } else {
            showError('deltaHedgeTable', `加载对冲建议失败: ${data.error}`);
            return null;
        }
    } catch (error) {
        // 模拟数据用于演示
        return [
            {
                underlying: 'AAPL',
                currentDelta: 8.25,
                targetDelta: 0.0,
                hedgeAction: 'SELL',
                hedgeQuantity: 825,
                hedgeInstrument: 'STOCK',
                estimatedCost: 123750.00,
                recommendation: '卖出825股AAPL股票以实现Delta中性'
            },
            {
                underlying: 'SPY',
                currentDelta: 10.0,
                targetDelta: 0.0,
                hedgeAction: 'SELL',
                hedgeQuantity: 1000,
                hedgeInstrument: 'STOCK',
                estimatedCost: 420000.00,
                recommendation: '卖出1000股SPY以实现Delta中性'
            }
        ];
    }
}

// 显示Delta概览
function displayDeltaOverview(data) {
    const overviewHTML = `
        <div class="info-item">
            <div class="info-label">总Delta值</div>
            <div class="info-value ${data.totalDelta >= 0 ? 'positive' : 'negative'}">
                ${data.totalDelta.toFixed(3)}
            </div>
        </div>
        <div class="info-item">
            <div class="info-label">净Delta暴露</div>
            <div class="info-value ${data.netDeltaExposure >= 0 ? 'positive' : 'negative'}">
                ${formatCurrency(data.netDeltaExposure)}
            </div>
        </div>
        <div class="info-item">
            <div class="info-label">最大标的Delta</div>
            <div class="info-value">
                ${Object.entries(data.deltaByUnderlying)
                    .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))[0]?.[0] || 'N/A'}
            </div>
        </div>
        <div class="info-item">
            <div class="info-label">Delta分布</div>
            <div class="info-value">
                ${Object.keys(data.deltaByUnderlying).length} 个标的
            </div>
        </div>
    `;
    
    const riskHTML = `
        <div class="info-item">
            <div class="info-label">Delta VaR</div>
            <div class="info-value negative">
                ${formatCurrency(data.riskMetrics.deltaVaR)}
            </div>
        </div>
        <div class="info-item">
            <div class="info-label">最大Delta暴露</div>
            <div class="info-value">
                ${formatCurrency(data.riskMetrics.maxDeltaExposure)}
            </div>
        </div>
        <div class="info-item">
            <div class="info-label">Delta利用率</div>
            <div class="info-value ${data.riskMetrics.deltaUtilization > 0.8 ? 'negative' : 'positive'}">
                ${(data.riskMetrics.deltaUtilization * 100).toFixed(1)}%
            </div>
        </div>
        <div class="info-item">
            <div class="info-label">风险等级</div>
            <div class="info-value ${data.riskMetrics.deltaUtilization > 0.8 ? 'negative' : 
                data.riskMetrics.deltaUtilization > 0.5 ? 'warning' : 'positive'}">
                ${data.riskMetrics.deltaUtilization > 0.8 ? '高风险' : 
                  data.riskMetrics.deltaUtilization > 0.5 ? '中风险' : '低风险'}
            </div>
        </div>
    `;
    
    document.getElementById('deltaOverviewInfo').innerHTML = overviewHTML;
    document.getElementById('riskMetrics').innerHTML = riskHTML;
}

// 显示Delta持仓
function displayDeltaPositions(positions) {
    if (!positions.length) {
        document.getElementById('deltaPositionsTable').innerHTML = 
            '<div style="padding: 20px; text-align: center; color: #666;">暂无Delta持仓数据</div>';
        return;
    }
    
    // 更新标的筛选器
    const underlyings = [...new Set(positions.map(p => p.underlying))];
    const underlyingFilter = document.getElementById('underlyingFilter');
    underlyingFilter.innerHTML = '<option value="">所有标的</option>';
    underlyings.forEach(underlying => {
        const option = document.createElement('option');
        option.value = underlying;
        option.textContent = underlying;
        underlyingFilter.appendChild(option);
    });
    
    let tableHTML = `
        <table>
            <thead>
                <tr>
                    <th>标的</th>
                    <th>类型</th>
                    <th>行权价</th>
                    <th>到期日</th>
                    <th>数量</th>
                    <th>Delta</th>
                    <th>总Delta</th>
                    <th>当前价格</th>
                    <th>市值</th>
                </tr>
            </thead>
            <tbody>
    `;
    
    positions.forEach(position => {
        const deltaClass = position.totalDelta >= 0 ? 'positive' : 'negative';
        const typeClass = position.optionType === 'CALL' ? 'call-option' : 'put-option';
        
        tableHTML += `
            <tr data-underlying="${position.underlying}" data-type="${position.optionType}">
                <td class="option-code">${position.underlying}</td>
                <td class="${typeClass}">${position.optionType === 'CALL' ? '看涨' : '看跌'}</td>
                <td>${formatNumber(position.strike)}</td>
                <td>${formatDate(position.expiry)}</td>
                <td class="${position.quantity >= 0 ? 'positive' : 'negative'}">
                    ${position.quantity >= 0 ? '+' : ''}${position.quantity}
                </td>
                <td class="greeks">${position.delta.toFixed(3)}</td>
                <td class="greeks ${deltaClass}">
                    ${position.totalDelta >= 0 ? '+' : ''}${position.totalDelta.toFixed(2)}
                </td>
                <td>${formatCurrency(position.currentPrice)}</td>
                <td class="${position.marketValue >= 0 ? 'positive' : 'negative'}">
                    ${formatCurrency(position.marketValue)}
                </td>
            </tr>
        `;
    });
    
    tableHTML += '</tbody></table>';
    document.getElementById('deltaPositionsTable').innerHTML = tableHTML;
}

// 显示Delta对冲建议
function displayDeltaHedge(hedgeData) {
    if (!hedgeData.length) {
        document.getElementById('deltaHedgeTable').innerHTML = 
            '<div style="padding: 20px; text-align: center; color: #666;">暂无对冲建议</div>';
        return;
    }
    
    let tableHTML = `
        <table>
            <thead>
                <tr>
                    <th>标的</th>
                    <th>当前Delta</th>
                    <th>目标Delta</th>
                    <th>对冲动作</th>
                    <th>对冲数量</th>
                    <th>对冲工具</th>
                    <th>预估成本</th>
                    <th>建议</th>
                </tr>
            </thead>
            <tbody>
    `;
    
    hedgeData.forEach(hedge => {
        const actionClass = hedge.hedgeAction === 'BUY' ? 'positive' : 'negative';
        const deltaClass = hedge.currentDelta >= 0 ? 'positive' : 'negative';
        
        tableHTML += `
            <tr>
                <td class="option-code">${hedge.underlying}</td>
                <td class="greeks ${deltaClass}">
                    ${hedge.currentDelta >= 0 ? '+' : ''}${hedge.currentDelta.toFixed(2)}
                </td>
                <td class="greeks">${hedge.targetDelta.toFixed(2)}</td>
                <td class="${actionClass}">${hedge.hedgeAction === 'BUY' ? '买入' : '卖出'}</td>
                <td>${hedge.hedgeQuantity}</td>
                <td>${hedge.hedgeInstrument === 'STOCK' ? '股票' : '期权'}</td>
                <td class="negative">${formatCurrency(hedge.estimatedCost)}</td>
                <td class="recommendation">${hedge.recommendation}</td>
            </tr>
        `;
    });
    
    tableHTML += '</tbody></table>';
    document.getElementById('deltaHedgeTable').innerHTML = tableHTML;
}

// 筛选Delta持仓
function filterDeltaPositions() {
    const underlyingFilter = document.getElementById('underlyingFilter').value;
    const typeFilter = document.getElementById('optionTypeFilter').value;
    
    const rows = document.querySelectorAll('#deltaPositionsTable tbody tr');
    
    rows.forEach(row => {
        const underlying = row.getAttribute('data-underlying');
        const type = row.getAttribute('data-type');
        
        const underlyingMatch = !underlyingFilter || underlying === underlyingFilter;
        const typeMatch = !typeFilter || type === typeFilter;
        
        if (underlyingMatch && typeMatch) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
}

// 加载Delta历史
function loadDeltaHistory() {
    const timeRange = document.getElementById('timeRangeFilter').value;
    
    // 这里应该调用API获取历史数据并绘制图表
    // 目前显示占位符
    const chartContainer = document.getElementById('deltaChartContainer');
    chartContainer.innerHTML = `
        <div class="chart-placeholder">
            <p>📊 Delta历史图表 (${timeRange})</p>
            <p>显示账户总Delta值在${timeRange}内的变化趋势</p>
            <p style="color: #666; font-size: 12px;">图表功能开发中...</p>
        </div>
    `;
}

// 刷新数据
function refreshData() {
    if (currentAccount) {
        loadDeltaData();
    }
}
