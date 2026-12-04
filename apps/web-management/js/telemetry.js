// Frontend observability (OPS-TELEM-001): capture JS exceptions, API
// latency, WS reconnects and slow renders, batch them to
// POST /api/frontend/telemetry which forwards into the structured log
// pipeline (Loki) — so browser-side failures are searchable next to
// backend logs instead of dying in the console.

import {API_BASE, state} from './state.js';
import {getAuthHeaders} from './util.js';

const queue = [];
const CAP = 50;         // never buffer more than 50 events client-side
const FLUSH_MS = 15000; // periodic flush; errors flush immediately
let armed = false;

export function telemetry(kind, message, detail = {}) {
    queue.push({kind, message: String(message).slice(0, 300), detail, ts: Date.now()});
    if (queue.length > CAP) queue.shift();
    if (kind === 'error') flush(); // don't lose crash evidence to a later unload
}

async function flush() {
    if (!queue.length || !state.isAuthenticated) return;
    const batch = queue.splice(0, CAP);
    try {
        await fetch(`${API_BASE}/frontend/telemetry`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json', ...getAuthHeaders()},
            body: JSON.stringify({events: batch}),
            keepalive: true, // survive pagehide
        });
    } catch { /* telemetry must never break the app */ }
}

export function startTelemetry() {
    if (armed) return;
    armed = true;

    window.addEventListener('error', (e) => {
        telemetry('error', e.message, {file: e.filename, line: e.lineno});
    });
    window.addEventListener('unhandledrejection', (e) => {
        telemetry('error', `unhandled rejection: ${e.reason}`);
    });
    // Slow renders: longtask observer where supported (Chrome/Edge).
    if ('PerformanceObserver' in window) {
        try {
            new PerformanceObserver((list) => {
                for (const t of list.getEntries()) {
                    telemetry('slow_render', `long task ${Math.round(t.duration)}ms`,
                        {duration: t.duration});
                }
            }).observe({entryTypes: ['longtask']});
        } catch { /* longtask not supported — skip */ }
        // Resource-loading failures (OPS-TELEM-003).
        try {
            new PerformanceObserver((list) => {
                for (const r of list.getEntries()) {
                    if (r.responseStatus && r.responseStatus >= 400) {
                        telemetry('resource_error', `${r.name} → HTTP ${r.responseStatus}`);
                    }
                }
            }).observe({entryTypes: ['resource']});
        } catch { /* responseStatus not supported — skip */ }
    }
    // CSP violations are reported by the browser to the document —
    // securitypolicyviolation is the observable hook.
    document.addEventListener('securitypolicyviolation', (e) => {
        telemetry('csp_violation', `${e.violatedDirective}: ${e.blockedURI}`,
            {directive: e.violatedDirective});
    });
    setInterval(flush, FLUSH_MS);
    window.addEventListener('pagehide', flush);
}
