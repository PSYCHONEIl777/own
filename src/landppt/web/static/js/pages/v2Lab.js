import { apiClient } from '../modules/apiClient.js';

const dom = {
    topic: document.getElementById('v2-topic'),
    scenario: document.getElementById('v2-scenario'),
    language: document.getElementById('v2-language'),
    maxSlides: document.getElementById('v2-max-slides'),
    requirements: document.getElementById('v2-requirements'),
    useTemplate: document.getElementById('v2-use-template'),
    runBtn: document.getElementById('v2-run'),
    clearBtn: document.getElementById('v2-clear'),
    status: document.getElementById('v2-status'),
    result: document.getElementById('v2-result'),
    empty: document.getElementById('v2-empty'),
    metrics: document.getElementById('v2-metrics'),
    outline: document.getElementById('v2-outline'),
    warnings: document.getElementById('v2-warnings'),
    preview: document.getElementById('v2-preview'),
    raw: document.getElementById('v2-raw'),
    progressContainer: document.getElementById('v2-progress'),
    progressBar: document.getElementById('v2-progress-bar'),
    progressText: document.getElementById('v2-progress-text'),
};

// WebSocket progress tracking
let ws = null;
let progressTaskId = null;

function getWsUrl(taskId) {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    return `${protocol}//${host}/ws/progress/${taskId}`;
}

function connectProgressWebSocket(taskId) {
    // Close existing connection
    if (ws) {
        ws.close();
        ws = null;
    }

    progressTaskId = taskId;
    const wsUrl = getWsUrl(taskId);
    console.log('Connecting to WebSocket:', wsUrl);

    try {
        ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            console.log('WebSocket connected for task:', taskId);
        };

        ws.onmessage = (event) => {
            try {
                const progress = JSON.parse(event.data);
                updateProgressDisplay(progress);
            } catch (e) {
                console.error('Error parsing progress:', e);
            }
        };

        ws.onclose = () => {
            console.log('WebSocket disconnected for task:', taskId);
        };

        ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    } catch (e) {
        console.error('Failed to connect WebSocket:', e);
    }
}

function updateProgressDisplay(progress) {
    if (!progress) return;

    const percentage = progress.progress_percentage?.toFixed(0) || 0;
    const message = progress.message || '';
    const currentSlide = progress.current_slide;
    const totalSlides = progress.total_slides;
    const status = progress.status;

    let statusText = '';
    if (status === 'completed') {
        statusText = `✅ ${message || '完成'}`;
    } else if (status === 'failed') {
        statusText = `❌ ${message || '失败'}`;
    } else {
        statusText = `⏳ ${message} (${percentage}%)`;
    }

    setStatus(statusText);

    // Update progress bar UI
    if (dom.progressContainer && dom.progressBar && dom.progressText) {
        if (status === 'completed' || status === 'failed') {
            dom.progressContainer.classList.remove('active');
        } else {
            dom.progressContainer.classList.add('active');
            dom.progressBar.style.width = `${percentage}%`;
            let detailText = message;
            if (currentSlide && totalSlides) {
                detailText = `第 ${currentSlide}/${totalSlides} 页 - ${message}`;
            }
            dom.progressText.innerHTML = `<span class="percentage">${percentage}%</span> - ${detailText}`;
        }
    }

    // Optional: Show slide progress in status title
    if (currentSlide && totalSlides) {
        dom.status.title = `第 ${currentSlide}/${totalSlides} 页`;
    }
}

function disconnectProgressWebSocket() {
    if (ws) {
        ws.close();
        ws = null;
    }
    progressTaskId = null;
}

// Generate unique task ID
function generateTaskId() {
    return 'v2-' + Date.now().toString(36) + '-' + Math.random().toString(36).substr(2, 9);
}

function setStatus(message, isError = false) {
    if (!dom.status) return;
    dom.status.textContent = message;
    dom.status.style.color = isError ? '#b91c1c' : 'var(--text-secondary)';
}

function setRunning(running) {
    if (dom.runBtn) dom.runBtn.disabled = running;
    if (dom.clearBtn) dom.clearBtn.disabled = running;
}

function renderMetrics(metrics = {}) {
    if (!dom.metrics) return;
    const entries = [
        ['总耗时(s)', metrics.total_seconds ?? '-'],
        ['大纲(s)', metrics.outline_seconds ?? '-'],
        ['模板(s)', metrics.template_seconds ?? '-'],
        ['页面(s)', metrics.slides_seconds ?? '-'],
        ['合并(s)', metrics.combine_seconds ?? '-'],
    ];

    dom.metrics.innerHTML = entries.map(([label, value]) => (
        `<div class="v2-stat"><div class="label">${label}</div><div class="value">${value}</div></div>`
    )).join('');
}

function renderOutline(slides = []) {
    if (!dom.outline) return;
    dom.outline.innerHTML = slides.map((slide, idx) => {
        const title = slide.title || `第${idx + 1}页`;
        const type = slide.type || slide.slide_type || 'content';
        return `<li>${title} <span style="color:#64748b;">(${type})</span></li>`;
    }).join('');
}

function renderWarnings(warnings = []) {
    if (!dom.warnings) return;
    const list = Array.isArray(warnings) ? warnings : [];
    if (!list.length) {
        dom.warnings.innerHTML = '<li>无</li>';
        return;
    }
    dom.warnings.innerHTML = list.map((w) => `<li>${w}</li>`).join('');
}

function renderPreview(html) {
    if (!dom.preview) return;
    const safeHtml = html || '<!DOCTYPE html><html><body><div style="padding:24px;">No output</div></body></html>';
    const blob = new Blob([safeHtml], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    dom.preview.src = url;
    dom.preview.onload = () => {
        setTimeout(() => URL.revokeObjectURL(url), 1500);
    };
}

function resetResult() {
    if (dom.result) dom.result.classList.add('v2-hidden');
    if (dom.empty) dom.empty.style.display = 'block';
    if (dom.metrics) dom.metrics.innerHTML = '';
    if (dom.outline) dom.outline.innerHTML = '';
    if (dom.warnings) dom.warnings.innerHTML = '';
    if (dom.raw) dom.raw.textContent = '';
    if (dom.preview) dom.preview.src = 'about:blank';
    if (dom.progressContainer) dom.progressContainer.classList.remove('active');
    if (dom.progressBar) dom.progressBar.style.width = '0%';
    setStatus('等待运行...');
}

async function runV2Pipeline() {
    const topic = (dom.topic?.value || '').trim();
    if (!topic) {
        setStatus('请先输入主题', true);
        if (dom.topic) dom.topic.focus();
        return;
    }

    // Generate unique task ID for WebSocket progress tracking
    const taskId = generateTaskId();

    const payload = {
        topic,
        scenario: dom.scenario?.value || 'general',
        language: dom.language?.value || 'zh',
        max_slides: Number(dom.maxSlides?.value || 3),
        requirements: (dom.requirements?.value || '').trim() || null,
        use_ai_template: !!dom.useTemplate?.checked,
        task_id: taskId,
    };

    try {
        setRunning(true);

        // Connect to WebSocket for progress updates
        connectProgressWebSocket(taskId);

        setStatus('⏳ 正在连接...');

        const result = await apiClient.post('/api/v2/pipeline/run', payload);

        // WebSocket will receive final progress update

        renderMetrics(result.metrics || {});
        renderOutline(result.outline?.slides || []);
        renderWarnings(result.warnings || []);
        renderPreview(result.final_html || '');
        if (dom.raw) dom.raw.textContent = JSON.stringify(result, null, 2);

        if (dom.result) dom.result.classList.remove('v2-hidden');
        if (dom.empty) dom.empty.style.display = 'none';

        setStatus('✅ V2 运行完成');
    } catch (error) {
        console.error('V2 pipeline error:', error);
        setStatus(`❌ V2 执行失败: ${error.message}`, true);
    } finally {
        setRunning(false);
        // Disconnect WebSocket after a short delay to ensure final message is received
        setTimeout(() => {
            disconnectProgressWebSocket();
        }, 1000);
    }
}

if (dom.runBtn) dom.runBtn.addEventListener('click', runV2Pipeline);
if (dom.clearBtn) dom.clearBtn.addEventListener('click', resetResult);

resetResult();
