// Live log streaming over WebSocket (WEB-AUTH-001/002/007, WEB-LOGS-002).

import {state} from '../state.js';
import {wsStatus} from '../ux.js';
import {apiFetch, showMessage} from '../util.js';

const WS_MAX_RECONNECT = 3;
let wsReconnects = 0;
let wsStoppedByUser = false;

function setToggle(text) {
    const el = document.getElementById('logsToggleText');
    if (el) el.textContent = text;
}

export function toggleLogs() {
    if (state.ws || state.logsWanted) {
        stopLogs();
    } else {
        wsStoppedByUser = false;
        wsReconnects = 0;
        state.logsWanted = true;
        setToggle('Stop Live Logs');
        startWebSocketLogs();
    }
}

export function stopLogs() {
    wsStoppedByUser = true;
    state.logsWanted = false;
    if (state.ws) {
        state.ws.close();
        state.ws = null;
    }
    setToggle('Start Live Logs');
}

async function startWebSocketLogs() {
    // WEB-AUTH-001: obtain a single-use, short-lived ticket first.
    // The primary JWT never goes on the WS URL (WEB-AUTH-007).
    let ticket;
    try {
        const resp = await apiFetch('/auth/ws-ticket', {method: 'POST'});
        // The user may have stopped while the ticket request was in flight.
        if (!state.logsWanted) return;
        if (resp.status === 401) {
            return; // soar:unauthorized already logged the session out
        }
        if (resp.status === 403) {
            showMessage('No permission to stream logs', 'error');
            stopLogs();
            return;
        }
        if (!resp.ok) {
            showMessage('Could not start log stream', 'error');
            scheduleReconnect();
            return;
        }
        const data = await resp.json();
        ticket = data.ticket;
    } catch (e) {
        if (!state.logsWanted) return;
        showMessage('Network error starting log stream', 'error');
        scheduleReconnect();
        return;
    }

    if (!state.logsWanted) return;

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/api/ws/logs?ticket=${encodeURIComponent(ticket)}`;

    state.ws = new WebSocket(wsUrl);

    state.ws.onopen = function () {
        wsReconnects = 0;
        wsStatus('on');  // P8
        import('../ux.js').then(m => m.recordSystemEvent('Live logs connected')).catch(() => {});
    };

    state.ws.onmessage = function (event) {
        let logData;
        try {
            logData = JSON.parse(event.data);
        } catch (e) {
            return; // malformed frame — drop it, keep the stream alive
        }
        appendLog(logData);
    };

    state.ws.onerror = function () {
        // onclose fires right after — reconnect logic lives there.
    };

    state.ws.onclose = function (event) {
        state.ws = null;
        wsStatus(state.logsWanted ? 'warn' : 'off');  // P8
        // WEB-AUTH-002: distinguish auth/authorization/limit/internal closes.
        const reasons = {
            4401: 'Log stream rejected: authentication required',
            4403: 'Log stream rejected: insufficient permissions',
            4408: 'Log stream ticket expired — retry',
            4429: 'Too many log streams open',
            4500: 'Log stream internal error',
        };
        const fatal = event.code === 4401 || event.code === 4403;
        if (reasons[event.code] && event.code !== 4408) showMessage(reasons[event.code], 'error');
        if (fatal || wsStoppedByUser || !state.logsWanted) {
            setToggle('Start Live Logs');
            state.logsWanted = false;
            return;
        }
        scheduleReconnect();
    };
}

// WEB-LOGS-002: bounded auto-reconnect — a dropped stream previously sat
// dead until the operator noticed and toggled manually.
function scheduleReconnect() {
    if (!state.logsWanted) return;
    if (wsReconnects >= WS_MAX_RECONNECT) {
        showMessage('Log stream unavailable — giving up', 'error');
        state.logsWanted = false;
        setToggle('Start Live Logs');
        return;
    }
    wsReconnects += 1;
    setToggle('Reconnecting…');
    setTimeout(() => {
        if (state.logsWanted) startWebSocketLogs();
    }, 1000 * wsReconnects);
}

function appendLog(logData) {
    const logsOutput = document.getElementById('logsOutput');
    const logLevel = document.getElementById('logLevel').value;
    const level = typeof logData.level === 'string' && logData.level
        ? logData.level.toUpperCase() : 'INFO';

    // Filter logs by level
    if (logLevel !== 'all') {
        if (logLevel === 'error' && level !== 'ERROR') return;
        if (logLevel === 'warning' && !['ERROR', 'WARNING'].includes(level)) return;
        if (logLevel === 'info' && !['ERROR', 'WARNING', 'INFO'].includes(level)) return;
    }

    const logElement = document.createElement('div');
    logElement.className = `log-${level.toLowerCase()}`;
    const ts = logData.timestamp ? `[${logData.timestamp}] ` : '';
    logElement.textContent = `${ts}${level}: ${logData.message ?? ''}`;

    logsOutput.appendChild(logElement);

    // Auto-scroll to bottom
    logsOutput.scrollTop = logsOutput.scrollHeight;

    // Limit log history
    while (logsOutput.children.length > 1000) {
        logsOutput.removeChild(logsOutput.firstChild);
    }
}

export function clearLogs() {
    document.getElementById('logsOutput').innerHTML = '';
}
