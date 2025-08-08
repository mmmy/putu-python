// 期权页面JavaScript

let currentUnderlying = '';
let currentMarket = 'US';
let allContracts = [];

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', function() {
    loadUnderlyings();
});

// 加载标的股票列表
async function loadUnderlyings() {
    try {
        const data = await apiRequest('/api/options/underlyings');
        
        const select = document.getElementById('underlyingSelect');
        if (!select) return; // 如果没有选择器（无富途连接模式），直接返回
        
        select.innerHTML = '<option value="">选择标的...</option>';
        
        if (data.success && data.data) {
            data.data.forEach(underlying => {
                const option = document.createElement('option');
                option.value = underlying.symbol;
                option.dataset.market = underlying.market;
                option.textContent = `${underlying.symbol} - ${underlying.name}`;
                select.appendChild(option);
            });
        }
    } catch (error) {
        console.error('加载标的列表失败:', error);
    }
}

// 标的股票选择变化
const underlyingSelect = document.getElementById('underlyingSelect');
if (underlyingSelect) {
    underlyingSelect.addEventListener('change', function() {
        const selectedOption = this.options[this.selectedIndex];
        if (selectedOption.value) {
            currentUnderlying = selectedOption.value;
            currentMarket = selectedOption.dataset.market || 'US';
            document.getElementById('marketSelect').value = currentMarket;
            loadExpiryDates();
        } else {
            currentUnderlying = '';
            document.getElementById('expirySelect').innerHTML = '<option value="">所有到期日</option>';
            const optionData = document.getElementById('optionData');
            if (optionData) optionData.style.display = 'none';
        }
    });
}

// 加载到期日列表
async function loadExpiryDates() {
    if (!currentUnderlying) return;
    
    try {
        const data = await apiRequest(`/api/options/${currentUnderlying}/expiry-dates?market=${currentMarket}`);
        
        const select = document.getElementById('expirySelect');
        select.innerHTML = '<option value="">所有到期日</option>';
        
        if (data.success && data.data) {
            data.data.forEach(date => {
                const option = document.createElement('option');
                option.value = date;
                option.textContent = formatDate(date);
                select.appendChild(option);
            });
        } else {
            console.error('加载到期日失败:', data.error);
        }
    } catch (error) {
        console.error('加载到期日失败:', error);
    }
}

// 加载期权合约
async function loadOptionContracts() {
    if (!currentUnderlying) {
        alert('请先选择标的股票');
        return;
    }
    
    // 显示加载状态
    const optionData = document.getElementById('optionData');
    if (optionData) {
        optionData.style.display = 'block';
        showLoading('allOptionsTable');
        showLoading('callOptionsTable');
        showLoading('putOptionsTable');
    }
    
    try {
        const expiryDate = document.getElementById('expirySelect').value;
        let url = `/api/options/${currentUnderlying}/contracts?market=${currentMarket}`;
        if (expiryDate) {
            url += `&expiry_date=${expiryDate}`;
        }
        
        const data = await apiRequest(url);
        
        if (data.success && data.data) {
            allContracts = data.data;
            displayOptionContracts();
            
            // 更新标题
            const title = `${currentUnderlying} 期权合约 (${allContracts.length}个)`;
            const titleElement = document.getElementById('contractTitle');
            if (titleElement) titleElement.textContent = title;
        } else {
            const errorMsg = `加载失败: ${data.error}`;
            showError('allOptionsTable', errorMsg);
            showError('callOptionsTable', errorMsg);
            showError('putOptionsTable', errorMsg);
        }
    } catch (error) {
        handleApiError(error, 'allOptionsTable');
        handleApiError(error, 'callOptionsTable');
        handleApiError(error, 'putOptionsTable');
    }
}

// 显示期权合约
function displayOptionContracts() {
    if (!allContracts.length) {
        const noDataMsg = '<div style="padding: 20px; text-align: center; color: #666;">暂无期权合约数据</div>';
        document.getElementById('allOptionsTable').innerHTML = noDataMsg;
        document.getElementById('callOptionsTable').innerHTML = noDataMsg;
        document.getElementById('putOptionsTable').innerHTML = noDataMsg;
        return;
    }
    
    // 分离看涨和看跌期权
    const callOptions = allContracts.filter(c => c.option_type === 'CALL');
    const putOptions = allContracts.filter(c => c.option_type === 'PUT');
    
    // 显示所有期权
    document.getElementById('allOptionsTable').innerHTML = generateOptionsTable(allContracts);
    
    // 显示看涨期权
    document.getElementById('callOptionsTable').innerHTML = generateOptionsTable(callOptions);
    
    // 显示看跌期权
    document.getElementById('putOptionsTable').innerHTML = generateOptionsTable(putOptions);
}

// 生成期权表格
function generateOptionsTable(contracts) {
    if (!contracts.length) {
        return '<div style="padding: 20px; text-align: center; color: #666;">暂无数据</div>';
    }
    
    let tableHTML = `
        <table>
            <thead>
                <tr>
                    <th>期权代码</th>
                    <th>期权名称</th>
                    <th>类型</th>
                    <th>行权价</th>
                    <th>到期日</th>
                    <th>最新价</th>
                    <th>买价</th>
                    <th>卖价</th>
                    <th>成交量</th>
                    <th>持仓量</th>
                    <th>隐含波动率</th>
                    <th>Delta</th>
                    <th>Gamma</th>
                    <th>Theta</th>
                    <th>Vega</th>
                </tr>
            </thead>
            <tbody>
    `;
    
    contracts.forEach(contract => {
        const rowClass = contract.option_type === 'CALL' ? 'call-option' : 'put-option';
        const volumeClass = contract.volume > 1000 ? 'volume-high' : '';
        
        tableHTML += `
            <tr class="${rowClass} ${volumeClass}">
                <td class="option-code">${contract.code}</td>
                <td>${contract.name}</td>
                <td><strong>${contract.option_type}</strong></td>
                <td class="strike-price">$${contract.strike_price}</td>
                <td class="expiry-date">${formatDate(contract.expiry_date)}</td>
                <td class="${getPriceClass(contract.last_price)}">$${contract.last_price.toFixed(2)}</td>
                <td>$${contract.bid_price.toFixed(2)}</td>
                <td>$${contract.ask_price.toFixed(2)}</td>
                <td>${formatNumber(contract.volume)}</td>
                <td>${formatNumber(contract.open_interest)}</td>
                <td>${(contract.implied_volatility * 100).toFixed(1)}%</td>
                <td class="greeks">${contract.delta.toFixed(3)}</td>
                <td class="greeks">${contract.gamma.toFixed(3)}</td>
                <td class="greeks">${contract.theta.toFixed(3)}</td>
                <td class="greeks">${contract.vega.toFixed(3)}</td>
            </tr>
        `;
    });
    
    tableHTML += '</tbody></table>';
    return tableHTML;
}

// 显示标签页
function showTab(tabName) {
    // 隐藏所有标签页内容
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    
    // 移除所有标签的active类
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // 显示选中的标签页
    const targetTab = document.getElementById(`tab-${tabName}`);
    if (targetTab) targetTab.classList.add('active');
    
    // 设置标签为active
    event.target.classList.add('active');
}

// 刷新数据
function refreshData() {
    if (currentUnderlying) {
        loadOptionContracts();
    }
}
