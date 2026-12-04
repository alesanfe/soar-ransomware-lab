// Alert search (EPIC-B): query the soar-alerts index through
// GET /api/v1/alerts/search — alert_id, verdict or free-text — and the
// audit trail (EPIC-F) in the same ops section.

import {apiFetch, escapeHtml, showMessage} from '../util.js';

export async function searchAlerts() {
    const q = document.getElementById('alertSearchQ')?.value.trim() || '';
    const alertId = document.getElementById('alertSearchId')?.value.trim() || '';
    const status = document.getElementById('alertSearchVerdict')?.value || '';
    const hostname = document.getElementById('alertSearchHost')?.value.trim() || '';
    const list = document.getElementById('alertSearchResults');
    if (!list) return;

    const params = new URLSearchParams({limit: '50'});
    if (q) params.set('q', q);
    if (alertId) params.set('alert_id', alertId);
    if (status) params.set('status', status);
    if (hostname) params.set('hostname', hostname);

    list.innerHTML = '<span class="muted">Searching…</span>';
    try {
        const response = await apiFetch(`/v1/alerts/search?${params}`);
        if (!response.ok) {
            list.innerHTML = `<span class="muted">Search failed (HTTP ${response.status})</span>`;
            return;
        }
        const data = await response.json();
        renderResults(list, data.alerts || []);
    } catch {
        list.innerHTML = '<span class="muted">Search failed (network)</span>';
    }
}

function renderResults(list, alerts) {
    if (!alerts.length) {
        list.innerHTML = '<span class="muted">No alerts match</span>';
        return;
    }
    list.innerHTML = alerts.map((a) => {
        const id = a.alert_id || a._id || '—';
        const status = a.status || '—';
        const cls = /ransomware|malicious/i.test(a.alert_type || '') ? 'status-err'
            : /processed|ok/i.test(status) ? 'status-ok' : 'status-muted';
        const ts = a['@timestamp'] || a.timestamp || a.created_at;
        const host = a.hostname || '';
        const sev = a.severity != null ? `sev${a.severity}` : '';
        return `<div class="decision-row dlq-row" role="button" tabindex="0"
            data-action="alertTimeline" data-alert="${escapeHtml(id)}">
            <span class="decision-id" title="${escapeHtml(id)}">${escapeHtml(String(id).slice(0, 24))}</span>
            <span class="job-status ${cls}">${escapeHtml(status)}</span>
            <span class="muted">${escapeHtml(a.alert_type || '')} ${escapeHtml(sev)}</span>
            <span class="muted">${escapeHtml(host)}</span>
            <span class="muted">${ts ? escapeHtml(String(ts).slice(0, 19)) : '—'}</span>
        </div>`;
    }).join('');
}

export async function alertTimeline(el) {
    const alertId = el && el.dataset ? el.dataset.alert : '';
    const box = document.getElementById('alertTimeline');
    if (!alertId || !box) return;
    box.textContent = 'Loading timeline…';
    try {
        const r = await apiFetch(`/v1/alerts/${encodeURIComponent(alertId)}/timeline`);
        if (!r.ok) {
            box.textContent = `Timeline unavailable (HTTP ${r.status})`;
            return;
        }
        const data = await r.json();
        box.innerHTML = `<strong>Alert ${escapeHtml(alertId)}</strong>` +
            (data.stages || []).map(s =>
                `<div class="timeline-stage"><span class="tl-label">${escapeHtml(s.stage)}</span>` +
                `<span class="muted">${escapeHtml(String(s.ts ?? s.value ?? ''))}</span></div>`
            ).join('');
    } catch {
        box.textContent = 'Timeline unavailable (network)';
    }
}

export async function compareDecisions() {
    const box = document.getElementById('alertTimeline');
    if (!box) return;
    const raw = prompt('Alert ids to compare (comma-separated, 2-4):');
    if (!raw) return;
    box.textContent = 'Comparing…';
    try {
        const r = await apiFetch(`/v1/decisions/compare?ids=${encodeURIComponent(raw)}`);
        if (!r.ok) { box.textContent = `Compare failed (HTTP ${r.status})`; return; }
        const d = await r.json();
        const keys = Object.keys(d.diff || {});
        if (!keys.length) { box.textContent = 'No field differences between the selected alerts'; return; }
        box.innerHTML = keys.slice(0, 30).map(k =>
            `<div class="timeline-stage"><span class="tl-label">${escapeHtml(k)}</span>` +
            `<span class="muted">${escapeHtml(Object.values(d.diff[k]).map(v => JSON.stringify(v)).join(' | ').slice(0, 120))}</span></div>`
        ).join('');
    } catch {
        box.textContent = 'Compare failed (network)';
    }
}

// ---- P61 favorites ---------------------------------------------------------

function currentQuery() {
    return {
        q: document.getElementById('alertSearchQ')?.value || '',
        id: document.getElementById('alertSearchId')?.value || '',
        host: document.getElementById('alertSearchHost')?.value || '',
        status: document.getElementById('alertSearchVerdict')?.value || '',
    };
}

export function saveSearchFav() {
    import('../ux.js').then(({saveFavorite}) => {
        const q = currentQuery();
        const name = (q.q || q.id || q.host || 'all').slice(0, 24);
        saveFavorite(`search:${name}`, q);
        renderSearchFavs();
        showMessage(`Saved favorite "${name}"`, 'success');
    });
}

export function applySearchFav() {
    const sel = document.getElementById('searchFavs');
    const key = sel?.value;
    if (!key) return;
    import('../ux.js').then(({listFavorites}) => {
        const q = listFavorites()[key];
        if (!q) return;
        document.getElementById('alertSearchQ').value = q.q || '';
        document.getElementById('alertSearchId').value = q.id || '';
        document.getElementById('alertSearchHost').value = q.host || '';
        document.getElementById('alertSearchVerdict').value = q.status || '';
        searchAlerts();
    });
}

export function renderSearchFavs() {
    const sel = document.getElementById('searchFavs');
    if (!sel) return;
    import('../ux.js').then(({listFavorites}) => {
        const favs = listFavorites();
        const keys = Object.keys(favs).filter(k => k.startsWith('search:'));
        sel.innerHTML = '<option value="">Favorites…</option>' +
            keys.map(k => `<option value="${escapeHtml(k)}">${escapeHtml(k.slice(7))}</option>`).join('');
    });
}

export function clearAlertSearch() {
    for (const id of ['alertSearchQ', 'alertSearchId', 'alertSearchHost']) {
        const el = document.getElementById(id);
        if (el) el.value = '';
    }
    const v = document.getElementById('alertSearchVerdict');
    if (v) v.value = '';
    const list = document.getElementById('alertSearchResults');
    if (list) list.innerHTML = '<span class="muted">Enter a query</span>';
}

// ---- Audit trail (EPIC-F) ----------------------------------------------

export async function loadAudit() {
    const list = document.getElementById('auditList');
    if (!list) return;
    try {
        const response = await apiFetch('/v1/audit?limit=100');
        if (!response.ok) {
            list.innerHTML = `<span class="muted">Audit unavailable (HTTP ${response.status})</span>`;
            return;
        }
        const data = await response.json();
        const rows = data.entries || data.audit || data.events || [];
        if (!rows.length) {
            list.innerHTML = '<span class="muted">No audit entries</span>';
            return;
        }
        list.innerHTML = rows.map((e) => {
            const what = e.action || e.event || e.what || '—';
            const who = e.user || e.actor || e.principal || e.who || '—';
            const when = e.timestamp || e.ts || e.when;
            const result = e.result || e.outcome || '';
            const cls = /fail|denied|error/i.test(result) ? 'status-err' : 'status-muted';
            return `<div class="decision-row">
                <span class="muted">${when ? escapeHtml(String(when).slice(0, 19)) : '—'}</span>
                <span class="decision-id">${escapeHtml(String(who))}</span>
                <span>${escapeHtml(String(what))}</span>
                <span class="job-status ${cls}">${escapeHtml(String(result) || '—')}</span>
            </div>`;
        }).join('');
    } catch {
        list.innerHTML = '<span class="muted">Audit unavailable (network)</span>';
    }
}

export async function exportAudit() {
    try {
        const response = await apiFetch('/v1/audit?limit=1000');
        if (!response.ok) { showMessage('Audit export failed', 'error'); return; }
        const data = await response.json();
        const blob = new Blob([JSON.stringify(data, null, 2)], {type: 'application/json'});
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `soar-audit-${new Date().toISOString().slice(0, 10)}.json`;
        a.click();
        URL.revokeObjectURL(url);
        showMessage('Audit exported', 'success');
    } catch {
        showMessage('Audit export failed (network)', 'error');
    }
}
