// UI helpers + auth headers + shared fetch wrapper.

import {API_BASE, state} from './state.js';

export function escapeHtml(value) {
    return String(value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

export function fmtTs(value) {
    if (!value) return '—';
    const n = Number(value);
    // Epoch seconds/ms (nonzero) — or fall back to Date parsing for ISO
    // strings (e.g. /alerts/{id}/timeline returns "2026-11-16T15:33:32Z").
    if (!isNaN(n)) {
        if (!n) return '—';  // epoch 0 == "unset" in this API
        const de = new Date(n > 1e12 ? n : n * 1000);
        return isNaN(de) ? '—' : de.toLocaleString();
    }
    const d = new Date(value);
    return isNaN(d) ? '—' : d.toLocaleString();
}

export function getAuthHeaders() {
    const token = sessionStorage.getItem('auth_token');
    return token ? {'Authorization': `Bearer ${token}`} : {};
}

// Shared authenticated fetch. On a 401 the session is dead — fire the
// soar:unauthorized event (handled in auth.js) once instead of letting
// every poller fail silently on stale data forever (WEB-SESSION-001).
// Every call carries an X-Request-ID correlation id (OPS-TELEM-002) so a
// browser action can be traced through the API logs, and slow calls are
// reported into frontend telemetry.
export async function apiFetch(path, options = {}) {
    const requestId = `ui-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
    const t0 = performance.now();
    const response = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers: {
            ...getAuthHeaders(),
            'X-Request-ID': requestId,
            ...(options.headers || {}),
        },
    });
    const ms = performance.now() - t0;
    // P54/P55: feed the console-health widget (fire-and-forget, never throws).
    import('./ux.js').then((m) => m.recordApiCall(ms, response.ok)).catch(() => {});
    if (ms > 3000) {
        // Lazy import avoids a util→telemetry→util cycle.
        import('./telemetry.js').then((m) =>
            m.telemetry('api_slow', `${options.method || 'GET'} ${path} ${response.status} ${Math.round(ms)}ms`,
                {path, status: response.status, ms: Math.round(ms), request_id: requestId})
        ).catch(() => {});
    }
    if (response.status === 401 && state.isAuthenticated) {
        // Typed bus (bridges to the legacy window CustomEvent).
        import('./events.js').then((m) => m.emit(m.CHANNELS.UNAUTHORIZED)).catch(() => {});
    }
    return response;
}

/** P35: if `el` still shows a skeleton after `ms`, append a slow-load note. */
export function slowWatch(el, ms = 6000) {
    const t = setTimeout(() => {
        if (el.isConnected && el.querySelector('.skeleton')) {
            const n = document.createElement('div');
            n.className = 'slow-note';
            n.textContent = 'Loading taking longer than expected';
            el.appendChild(n);
        }
    }, ms);
    return () => clearTimeout(t);
}

export function showLoading(show) {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) overlay.style.display = show ? 'flex' : 'none';
}

export function showMessage(message, type) {
    // Feed the persistent activity log (ux.js owns the history buffer).
    import('./ux.js').then((m) => m.recordToast(message, type)).catch(() => {});
    // Create a temporary message element — role=status/alert so screen
    // readers announce it (WCAG 4.1.3, WEB-A11Y-001).
    const messageElement = document.createElement('div');
    messageElement.className = `text-${type}`;
    messageElement.setAttribute('role', type === 'error' ? 'alert' : 'status');
    messageElement.setAttribute('aria-live', type === 'error' ? 'assertive' : 'polite');
    messageElement.textContent = message;
    messageElement.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 1rem;
        background: white;
        border-radius: 0.375rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        z-index: 1001;
        max-width: 300px;
    `;

    document.body.appendChild(messageElement);

    // Remove after 3 seconds — guard: the node may already be detached.
    setTimeout(() => {
        if (messageElement.isConnected) messageElement.remove();
    }, 3000);
}
