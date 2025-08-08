// 富途牛牛期权交易系统 - 通用JavaScript函数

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

// 格式化日期
function formatDate(dateStr) {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleDateString('zh-CN');
}

// 格式化数字
function formatNumber(num) {
    if (num === 0) return '0';
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num.toString();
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

// 获取价格样式类
function getPriceClass(price) {
    if (price > 0) return 'price-positive';
    if (price < 0) return 'price-negative';
    return '';
}

// 显示加载状态
function showLoading(elementId, message = '加载中...') {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = `<div class="loading">${message}</div>`;
    }
}

// 显示错误信息
function showError(elementId, message) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = `<div class="error">${message}</div>`;
    }
}

// 显示信息提示
function showInfo(elementId, message) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = `<div class="info">${message}</div>`;
    }
}

// API请求封装
async function apiRequest(url, options = {}) {
    try {
        const response = await fetch(url, {
            timeout: 30000,
            ...options
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('API请求失败:', error);
        throw error;
    }
}

// 通用错误处理
function handleApiError(error, elementId) {
    console.error('API错误:', error);
    
    let message = '网络错误，请检查连接';
    if (error.message.includes('503')) {
        message = '富途OpenD未连接，请确保富途OpenD正在运行';
    } else if (error.message.includes('404')) {
        message = '请求的资源不存在';
    } else if (error.message.includes('timeout')) {
        message = '请求超时，请稍后重试';
    }
    
    showError(elementId, message);
}
