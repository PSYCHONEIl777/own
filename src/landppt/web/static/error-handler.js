/**
 * LandPPT 统一错误处理和通知系统
 * 提供友好的错误提示和通知功能
 */

// ==================== 错误处理核心函数 ====================

/**
 * 统一处理错误
 * @param {Object|Error|String} error - 错误对象
 * @param {String} context - 错误上下文（用于调试）
 * @param {Boolean} showNotification - 是否显示通知
 */
function handleError(error, context = '', showNotification = true) {
    console.error(`[${context}] Error:`, error);

    let userMessage = '发生了一个错误';
    let details = '';
    let errorId = '';
    let errorCode = '';

    // 解析错误对象
    if (error && error.error) {
        // 统一格式的错误响应
        userMessage = error.error.user_message || error.error.message || userMessage;
        details = error.error.details ? JSON.stringify(error.error.details, null, 2) : '';
        errorId = error.error.error_id || '';
        errorCode = error.error.code || '';

        // 记录错误ID用于调试
        if (errorId) {
            console.error(`Error ID: ${errorId}`);
        }
    } else if (error && error.message) { // 标准 Error 对象
        userMessage = error.message;
    } else if (typeof error === 'string') {
        userMessage = error;
    }

    // 显示通知
    if (showNotification) {
        showErrorNotification(userMessage, {
            details: details,
            errorId: errorId,
            errorCode: errorCode,
            context: context
        });
    }

    return {
        message: userMessage,
        details: details,
        errorId: errorId,
        errorCode: errorCode
    };
}

/**
 * 处理流式响应中的错误
 * @param {Object} errorData - SSE 错误数据
 */
function handleStreamingError(errorData) {
    console.error('[Streaming] Error:', errorData);

    if (errorData && errorData.error) {
        showErrorNotification(errorData.error.message, {
            errorId: errorData.error.error_id,
            errorCode: errorData.error.code,
            details: errorData.error.details
        });
    }
}

// ==================== 通知系统 ====================

/**
 * 显示通知
 * @param {String} message - 主要消息
 * @param {String} type - 通知类型：success, error, warning, info
 * @param {Object} options - 额外选项
 */
function showNotification(message, type = 'info', options = {}) {
    const {
        details = '',
        duration = 5000,
        errorId = '',
        errorCode = '',
        context = ''
    } = options;

    // 创建通知容器（如果不存在）
    let container = document.getElementById('notification-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'notification-container';
        container.className = 'notification-container';
        document.body.appendChild(container);
    }

    // 创建通知元素
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;

    const iconMap = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ'
    };

    const colorMap = {
        success: '#4caf50',
        error: '#f44336',
        warning: '#ff9800',
        info: '#2196f3'
    };

    notification.innerHTML = `
        <div class="notification-icon" style="background-color: ${colorMap[type]}">
            ${iconMap[type]}
        </div>
        <div class="notification-content">
            <div class="notification-message">${message}</div>
            ${details ? `
                <div class="notification-details-toggle" onclick="toggleNotificationDetails(this)">
                    <span>查看详情 ▼</span>
                </div>
                <div class="notification-details" style="display: none;">
                    <pre>${details}</pre>
                </div>
            ` : ''}
            ${errorId ? `<div class="notification-error-id">错误ID: ${errorId}</div>` : ''}
        </div>
        <button class="notification-close" onclick="closeNotification(this)">×</button>
    `;

    // 添加到容器
    container.appendChild(notification);

    // 入场动画
    setTimeout(() => {
        notification.classList.add('notification-show');
    }, 10);

    // 自动关闭
    if (duration > 0) {
        setTimeout(() => {
            closeNotificationElement(notification);
        }, duration);
    }

    return notification;
}

/**
 * 显示错误通知（快捷方法）
 */
function showErrorNotification(message, options = {}) {
    return showNotification(message, 'error', options);
}

/**
 * 显示成功通知（快捷方法）
 */
function showSuccessNotification(message, options = {}) {
    return showNotification(message, 'success', options);
}

/**
 * 显示警告通知（快捷方法）
 */
function showWarningNotification(message, options = {}) {
    return showNotification(message, 'warning', options);
}

/**
 * 显示信息通知（快捷方法）
 */
function showInfoNotification(message, options = {}) {
    return showNotification(message, 'info', options);
}

/**
 * 切换详情显示
 */
function toggleNotificationDetails(element) {
    const details = element.nextElementSibling;
    if (details && details.classList.contains('notification-details')) {
        const isHidden = details.style.display === 'none';
        details.style.display = isHidden ? 'block' : 'none';
        element.querySelector('span').textContent = isHidden ? '隐藏详情 ▲' : '查看详情 ▼';
    }
}

/**
 * 关闭通知
 */
function closeNotification(button) {
    const notification = button.closest('.notification');
    closeNotificationElement(notification);
}

/**
 * 关闭通知元素
 */
function closeNotificationElement(notification) {
    if (notification) {
        notification.classList.remove('notification-show');
        notification.classList.add('notification-hide');

        setTimeout(() => {
            notification.remove();
        }, 300);
    }
}

// ==================== Fetch 请求封装 ====================

/**
 * 封装的 fetch 请求，自动处理错误
 * @param {String} url - 请求 URL
 * @param {Object} options - fetch 选项
 * @param {String} context - 错误上下文
 */
async function fetchWithErrorHandling(url, options = {}, context = 'request') {
    try {
        const response = await fetch(url, options);

        // 解析 JSON
        const data = await response.json();

        // 检查是否是错误响应
        if (!response.ok || (data && data.success === false)) {
            throw data;
        }

        return data;

    } catch (error) {
        // 统一处理错误
        handleError(error, context);
        throw error; // 重新抛出供调用者处理
    }
}

// ==================== 样式注入 ====================

(function injectStyles() {
    const styles = `
        .notification-container {
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 10000;
            max-width: 500px;
        }
        
        .notification {
            display: flex;
            align-items: flex-start;
            min-width: 300px;
            margin-bottom: 12px;
            padding: 16px;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            background: white;
            opacity: 0;
            transform: translateX(400px);
            transition: all 0.3s ease;
        }
        
        .notification-show {
            opacity: 1;
            transform: translateX(0);
        }
        
        .notification-hide {
            opacity: 0;
            transform: translateX(400px);
        }
        
        .notification-icon {
            flex-shrink: 0;
            width: 24px;
            height: 24px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: bold;
            font-size: 14px;
            margin-right: 12px;
        }
        
        .notification-content {
            flex: 1;
            font-size: 14px;
            line-height: 1.5;
        }
        
        .notification-message {
            color: #333;
            margin-bottom: 8px;
        }
        
        .notification-details-toggle {
            color: #666;
            font-size: 12px;
            cursor: pointer;
            margin-bottom: 4px;
        }
        
        .notification-details-toggle:hover {
            color: #333;
        }
        
        .notification-details {
            background: #f5f5f5;
            border-left: 3px solid #ddd;
            padding: 8px;
            border-radius: 4px;
            margin-top: 8px;
        }
        
        .notification-details pre {
            margin: 0;
            font-size: 11px;
            color: #666;
            white-space: pre-wrap;
            word-wrap: break-word;
        }
        
        .notification-error-id {
            font-size: 10px;
            color: #999;
            margin-top: 4px;
            font-family: monospace;
        }
        
        .notification-close {
            flex-shrink: 0;
            width: 24px;
            height: 24px;
            border: none;
            background: transparent;
            color: #999;
            font-size: 24px;
            line-height: 1;
            cursor: pointer;
            padding: 0;
            margin-left: 8px;
        }
        
        .notification-close:hover {
            color: #333;
        }
        
        /* 移动端适配 */
        @media (max-width: 768px) {
            .notification-container {
                right: 10px;
                left: 10px;
                max-width: none;
            }
            
            .notification {
                min-width: auto;
            }
        }
    `;

    const styleElement = document.createElement('style');
    styleElement.textContent = styles;
    document.head.appendChild(styleElement);
})();

// 导出到全局
window.handleError = handleError;
window.handleStreamingError = handleStreamingError;
window.showNotification = showNotification;
window.showErrorNotification = showErrorNotification;
window.showSuccessNotification = showSuccessNotification;
window.showWarningNotification = showWarningNotification;
window.showInfoNotification = showInfoNotification;
window.fetchWithErrorHandling = fetchWithErrorHandling;

console.log('✅ LandPPT Error Handling System loaded');
