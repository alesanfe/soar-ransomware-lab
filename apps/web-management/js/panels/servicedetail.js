// Service detail panel (EPIC-D): per-container status, uptime, restarts,
// health state and image from GET /services/detail (docker socket proxy,
// read-only) — the cards gain an operations view beyond the status dot.

import {apiFetch, escapeHtml, showMessage} from '../util.js';

function fmtUptime(s) {
    if (s == null) return '—';
    if (s < 60) return `${s}s`;
    if (s < 3600) return `${Math.floor(s / 60)}m`;
    if (s < 86400) return `${Math.floor(s / 3600)}h ${Math.floor((s % 3600) / 60)}m`;
    return `${Math.floor(s / 86400)}d ${Math.floor((s % 86400) / 3600)}h`;
}

export async function loadServiceDetail() {
    const grid = document.getElementById('serviceDetailGrid');
    if (!grid) return;
    try {
        const response = await apiFetch('/services/detail');
        if (!response.ok) {
            grid.innerHTML = `<span class="muted">Service detail unavailable (HTTP ${response.status})</span>`;
            return;
        }
        const data = await response.json();
        render(grid, data.services || []);
    } catch {
        grid.innerHTML = '<span class="muted">Service detail unavailable (network)</span>';
    }
}

function render(grid, services) {
    if (!services.length) {
        grid.innerHTML = '<span class="muted">No containers found</span>';
        return;
    }
    services.sort((a, b) => a.name.localeCompare(b.name));
    grid.innerHTML = services.map((s) => {
        const dot = s.running ? (s.health === 'unhealthy' ? 'warn' : 'ok') : 'err';
        const restarts = s.restarts > 0 ? ` · ${s.restarts} restarts` : '';
        const oom = s.oom_killed ? ' · OOM-killed' : '';
        return `<div class="svc-detail-card ${dot}">
            <div class="svc-detail-head">
                <strong>${escapeHtml(s.name)}</strong>
                <span class="job-status ${dot === 'ok' ? 'status-ok' : dot === 'warn' ? 'status-err' : 'status-err'}">${escapeHtml(s.status)}</span>
            </div>
            <div class="svc-detail-rows">
                <div><span>Health</span><span>${escapeHtml(s.health)}</span></div>
                <div><span>Uptime</span><span>${fmtUptime(s.uptime_s)}${escapeHtml(restarts)}${escapeHtml(oom)}</span></div>
                <div><span>Image</span><span title="${escapeHtml(s.image)}">${escapeHtml(s.image.slice(0, 40))}</span></div>
                <div><span></span><span>
                    <button class="btn-mini" data-action="serviceLogs" data-svc="${escapeHtml(s.name)}" title="Last 200 log lines">≡ Logs</button>
                    <button class="btn-mini" data-action="inspectService" data-svc="${escapeHtml(s.name)}" title="Inspect (context panel)">⌕</button>
                    <button class="btn-mini" data-min-role="admin" data-action="restartService" data-svc="${escapeHtml(s.name)}" title="Restart container">↻ Restart</button>
                </span></div>
            </div>
        </div>`;
    }).join('');
    const count = document.getElementById('svcDetailCount');
    if (count) count.textContent = `${services.length} containers`;
    // Re-hide admin controls on freshly-rendered rows (EPIC-G).
    import('../rbac.js').then((m) => m.applyRbac()).catch(() => {});
}

export async function refreshServiceDetail() {
    showMessage('Refreshing service detail…', 'success');
    await loadServiceDetail();
}

export async function serviceLogs(name) {
    if (!name) return;
    let box = document.getElementById('svcLogBox');
    if (!box) {
        box = document.createElement('pre');
        box.id = 'svcLogBox';
        box.className = 'exec-result';
        box.style.maxHeight = '320px';
        document.getElementById('serviceDetailGrid')?.after(box);
    }
    box.textContent = `Loading logs for ${name}…`;
    try {
        const r = await apiFetch(`/v1/services/${encodeURIComponent(name)}/logs?tail=200`);
        if (!r.ok) { box.textContent = `Logs unavailable (HTTP ${r.status})`; return; }
        const d = await r.json();
        box.textContent = (d.lines || []).join('\n') || '(no output)';
    } catch {
        box.textContent = 'Logs unavailable (network)';
    }
}

export async function restartService(name) {
    if (!name) return;
    // O1.4: restarts require an auditable justification server-side.
    const reason = prompt(`Restart container ${name}?\nReason (required, audit-logged):`);
    if (!reason || reason.trim().length < 5) {
        if (reason !== null) showMessage('Restart cancelled: reason required (min 5 chars)', 'error');
        return;
    }
    try {
        const response = await apiFetch(
            `/v1/services/${encodeURIComponent(name)}/restart?reason=${encodeURIComponent(reason.trim())}`,
            {method: 'POST'},
        );
        if (response.ok) {
            showMessage(`${name} restarting`, 'success');
            import('../ux.js').then(m => m.recordSystemEvent(`${name} restarted`)).catch(() => {});
            setTimeout(loadServiceDetail, 8000);
        } else {
            const text = await response.text();
            showMessage(`Restart failed: ${text.slice(0, 120) || response.status}`, 'error');
        }
    } catch {
        showMessage('Restart failed (network)', 'error');
    }
}

// P13/P10: Inspect opens the right context panel instead of a modal.
export async function inspectService(name) {
    const {openCtx} = await import('../ux.js');
    openCtx(`Service: ${name}`, '<span class="muted">Loading…</span>');
    try {
        const r = await apiFetch('/services/detail');
        if (!r.ok) { document.getElementById('ctxBody').innerHTML = `HTTP ${r.status}`; return; }
        const d = await r.json();
        const s = (d.services || []).find(x => x.name === name);
        if (!s) { document.getElementById('ctxBody').innerHTML = 'not found'; return; }
        document.getElementById('ctxBody').innerHTML =
            `<ul class="kv-list"><li><b>Status</b> ${escapeHtml(s.status)}</li>` +
            `<li><b>Health</b> ${escapeHtml(s.health)}</li>` +
            `<li><b>Uptime</b> ${fmtUptime(s.uptime_s)}</li>` +
            `<li><b>Restarts</b> ${s.restarts ?? 0}</li>` +
            `<li><b>Image</b> ${escapeHtml(s.image)}</li></ul>` +
            `<button class="btn-mini" data-action="serviceLogs" data-svc="${escapeHtml(s.name)}">≡ Logs</button> ` +
            `<button class="btn-mini" data-min-role="admin" data-action="restartService" data-svc="${escapeHtml(s.name)}">↻ Restart</button>`;
    } catch {
        document.getElementById('ctxBody').innerHTML = 'unavailable';
    }
}
