// DLQ operations center (EPIC-C): list dead-lettered alerts, inspect the
// payload + failure reason, redrive single entries or drain the queue,
// and purge with an explicit confirmation — the API primitives
// (/api/v1/queue/dlq[...]) already existed; this is the operator UI.

import {apiFetch, escapeHtml, showMessage, slowWatch} from '../util.js';
import {markUpdated, recordSystemEvent, restoreCollapses} from '../ux.js';
import {emit, CHANNELS} from '../events.js';

// P8: MITRE cell click correlates search+pipeline without navigating away.
document.addEventListener('click', (e) => {
    const cell = e.target.closest('.heat-cell[data-mitre]');
    if (!cell) return;
    const q = document.getElementById('alertSearchQ');
    if (q) {
        q.value = cell.dataset.mitre;
        document.querySelector('[data-action="searchAlerts"]')?.click();
        emit(CHANNELS.FILTER, {kind: 'mitre', value: cell.dataset.mitre});
        recordSystemEvent(`Correlated ${cell.dataset.mitre} across panels`);
    }
});
document.addEventListener('keydown', (e) => {
    const cell = e.target.closest?.('.heat-cell[data-mitre]');
    if (cell && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); cell.click(); }
});
// P8: top-host bar click → filtered alert search (same correlate path).
document.addEventListener('click', (e) => {
    const row = e.target.closest('.agg-row[data-host]');
    if (!row) return;
    const h = document.getElementById('alertSearchHost');
    if (h) {
        h.value = row.dataset.host;
        document.querySelector('[data-action="searchAlerts"]')?.click();
        emit(CHANNELS.FILTER, {kind: 'host', value: row.dataset.host});
        recordSystemEvent(`Correlated host ${row.dataset.host}`);
    }
});
document.addEventListener('keydown', (e) => {
    const row = e.target.closest?.('.agg-row[data-host]');
    if (row && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); row.click(); }
});

let entries = [];

export async function diagnoseDlq() {
    const detail = document.getElementById('dlqDetail');
    const payload = document.getElementById('dlqPayload');
    const meta = document.getElementById('dlqDetailMeta');
    if (!detail || !payload || !meta) return;
    detail.style.display = 'block';
    meta.innerHTML = '<strong>DLQ diagnosis</strong>';
    payload.textContent = 'Diagnosing…';
    try {
        const r = await apiFetch('/v1/queue/dlq/diagnose');
        if (!r.ok) { payload.textContent = `Diagnose failed (HTTP ${r.status})`; return; }
        const d = await r.json();
        payload.textContent = (d.groups || []).map(g =>
            `[${g.count}x] ${g.reason}\n    → ${g.suggestion}\n    examples: ${(g.examples || []).join(', ') || '—'}`
        ).join('\n\n') || 'DLQ is empty — nothing to diagnose';
    } catch {
        payload.textContent = 'Diagnose failed (network)';
    }
}

export async function loadAggregations() {
    const box = document.getElementById('alertAggs');
    if (!box) return;
    const range = Number(document.getElementById('aggRange')?.value || 24);
    const cancelSlow = slowWatch(box);  // P35
    try {
        const r = await apiFetch(`/v1/alerts/aggregations?hours=${range}`);
        if (!r.ok) {
            box.textContent = `Aggregations unavailable (HTTP ${r.status})`;
            return;
        }
        const d = await r.json();
        cancelSlow();
        const {distBars, mitreHeatmap, sparkline} = await import('../charts.js');
        const bar = (items, label) => `<div class="agg-group"><strong>${label}</strong>${distBars((items || []).slice(0, 8))}</div>`;
        // P8/P9: top-host bars are drill-down links into alert search.
        const hostBar = (items, label) => `<div class="agg-group"><strong>${label}</strong>` +
            (items || []).slice(0, 8).map(i =>
                `<div class="agg-row dist-row" role="button" tabindex="0" data-host="${escapeHtml(String(i.key))}">` +
                `<span class="agg-key">${escapeHtml(String(i.key))}</span>` +
                `<span class="agg-n">${i.count}</span></div>`).join('') + `</div>`;
        const hours = (d.per_hour || []).slice(-48);
        const maxH = Math.max(1, ...hours.map(h => h.count));
        // P29 — today vs yesterday comparison (only meaningful ≥48h window).
        let compare = '';
        if (d.hours >= 48 && hours.length > 24) {
            const half = Math.floor(hours.length / 2);
            const prev = hours.slice(0, half).reduce((a, h) => a + h.count, 0);
            const cur = hours.slice(half).reduce((a, h) => a + h.count, 0);
            const delta = prev ? Math.round(100 * (cur - prev) / prev) : 0;
            const arrow = delta >= 0 ? '↑' : '↓';
            compare = `<div class="agg-row"><span class="agg-key">vs previous period</span>` +
                `<span class="agg-n">${arrow} ${Math.abs(delta)}% (${cur} vs ${prev})</span></div>`;
        }
        // P33 — burst detection: hours >2× the window mean.
        const mean = hours.reduce((a, h) => a + h.count, 0) / Math.max(hours.length, 1);
        const bursts = hours.filter(h => h.count > 2 * mean && h.count > 2);
        const burstNote = bursts.length
            ? `<div class="agg-row"><span class="agg-key">⚡ bursts</span>` +
              `<span class="agg-n">${bursts.map(b => `${b.count} @ ${escapeHtml(String(b.ts).slice(11, 16))}`).join(', ')}</span></div>`
            : '';
        box.innerHTML =
            bar(d.by_type, 'By type') +
            `<details class="coll" id="collMitre" open><summary>MITRE ATT&CK heatmap</summary>${mitreHeatmap(d.by_technique)}</details>` +
            hostBar(d.by_host, 'Top hosts') + compare + burstNote +
            `<div class="agg-group"><strong>Volume (${d.interval || '1h'} buckets, ${d.hours}h window)</strong><div class="heatmap-row">` +
            hours.map(h => {
                const op = (0.15 + 0.85 * h.count / maxH).toFixed(2);
                // background-alpha shading (see mitreHeatmap): element
                // opacity would fade the count text below WCAG AA.
                return `<span class="heat-cell" style="background:rgba(21,101,192,${op})" title="${escapeHtml(String(h.ts))}: ${h.count}">${h.count}</span>`;
            }).join('') + `</div><div class="agg-row">${sparkline(hours.map(h => h.count))}</div></div>`;
        restoreCollapses(box);
        markUpdated('alertAggs');
        // Anomaly detection + saturation forecast (EPIC-B.19/B.20).
        try {
            const [an, sat] = await Promise.all([
                apiFetch('/v1/analytics/anomalies'),
                apiFetch('/v1/analytics/saturation'),
            ]);
            if (an.ok) {
                const a = await an.json();
                const items = (a.anomalies || []).map(x =>
                    `<div class="agg-row"><span class="job-status status-err">${escapeHtml(x.kind)}</span>` +
                    `<span class="agg-key">z=${x.z_score} (hoy ${x.current_hour} vs media ${x.baseline_mean})</span></div>`
                ).join('') || '<div class="agg-row"><span class="agg-key">No volume anomalies (z-score <2σ)</span></div>';
                box.innerHTML += `<div class="agg-group"><strong>Anomaly detection</strong>${items}</div>`;
            }
            if (sat.ok) {
                const s = await sat.json();
                const eta = s.eta_to_full_s != null ? `${Math.round(s.eta_to_full_s / 60)}min to full` : '—';
                box.innerHTML += `<div class="agg-group"><strong>Saturation forecast</strong>` +
                    `<div class="agg-row"><span class="agg-key">depth ${s.current_depth}/${s.maxlen} (${s.fill_pct}%)</span>` +
                    `<span class="agg-n">${escapeHtml(s.verdict)} · ETA ${eta}</span></div></div>`;
            }
        } catch { /* analytics degrade silently — aggs already rendered */ }
    } catch {
        box.textContent = 'Aggregations unavailable (network)';
    }
}

export async function loadDlq() {
    const list = document.getElementById('dlqList');
    const countEl = document.getElementById('dlqCount');
    if (!list) return;
    try {
        const response = await apiFetch('/v1/queue/dlq?limit=50');
        if (!response.ok) {
            list.innerHTML = `<span class="muted">DLQ unavailable (HTTP ${response.status})</span>`;
            return;
        }
        const data = await response.json();
        entries = data.entries || data.items || [];
        if (countEl) countEl.textContent = String(entries.length);
        renderDlq();
    } catch {
        list.innerHTML = '<span class="muted">DLQ unavailable (network)</span>';
    }
}

function fmtAge(entry) {
    const raw = entry.timestamp || entry.enqueued_at || entry.ts;
    const ts = Number(raw);
    if (!ts) return '—';
    const age = Date.now() - (ts > 1e12 ? ts : ts * 1000);
    if (age < 60_000) return `${Math.round(age / 1000)}s`;
    if (age < 3_600_000) return `${Math.round(age / 60_000)}m`;
    return `${Math.round(age / 3_600_000)}h`;
}

function renderDlq() {
    const list = document.getElementById('dlqList');
    if (!entries.length) {
        list.innerHTML = '<span class="muted">DLQ empty</span>';
        return;
    }
    list.innerHTML = entries.map((e, i) => {
        const id = e.dlq_entry_id || e.id || `#${i}`;
        const reason = e.last_error || e.error || e.reason || 'unknown';
        const retries = e.retry_count ?? e.attempts ?? '—';
        return `<div class="decision-row dlq-row" data-action="viewDlqEntry" data-dlq-idx="${i}" role="button" tabindex="0">
            <span class="decision-id">${escapeHtml(String(id).slice(0, 18))}</span>
            <span class="dlq-reason" title="${escapeHtml(reason)}">${escapeHtml(reason.slice(0, 60))}</span>
            <span class="muted">retries ${retries}</span>
            <span class="muted">${fmtAge(e)}</span>
            <button class="btn-mini" data-min-role="operator" data-action="redriveDlqEntry" data-dlq-id="${escapeHtml(String(id))}" title="Redrive this entry">↻ Redrive</button>
        </div>`;
    }).join('');
    // Re-hide operator controls on freshly-rendered rows (EPIC-G).
    import('../rbac.js').then((m) => m.applyRbac()).catch(() => {});
}

export function viewDlqEntry(idx) {
    const e = entries[Number(idx)];
    const panel = document.getElementById('dlqDetail');
    if (!e || !panel) return;
    const payload = e.payload || e.data || e.message || e;
    let pretty;
    try {
        pretty = JSON.stringify(typeof payload === 'string' ? JSON.parse(payload) : payload, null, 2);
    } catch {
        pretty = String(payload);
    }
    panel.style.display = 'block';
    const meta = document.getElementById('dlqDetailMeta');
    if (meta) {
        meta.innerHTML = [
            ['Entry', e.dlq_entry_id || e.id],
            ['Reason', e.last_error || e.error || '—'],
            ['Retries', e.retry_count ?? '—'],
            ['Age', fmtAge(e)],
            ['Original stream', e.source_stream || e.stream || '—'],
        ].map(([k, v]) => `<div class="exec-kv"><span>${escapeHtml(k)}</span><span>${escapeHtml(String(v ?? '—'))}</span></div>`).join('');
    }
    const pre = document.getElementById('dlqPayload');
    if (pre) pre.textContent = pretty;
    panel.scrollIntoView({behavior: 'smooth'});
}

export async function redriveEntry(dlqEntryId) {
    if (!dlqEntryId) return;
    try {
        const response = await apiFetch('/v1/queue/dlq/redrive', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({dlq_entry_id: dlqEntryId}),
        });
        if (response.ok) {
            showMessage('Entry redriven', 'success');
            setTimeout(loadDlq, 1500);
        } else {
            const text = await response.text();
            showMessage(`Redrive failed: ${text.slice(0, 120) || response.status}`, 'error');
        }
    } catch {
        showMessage('Redrive failed (network)', 'error');
    }
}

export function exportDlq() {
    if (!entries.length) { showMessage('DLQ is empty — nothing to export', 'error'); return; }
    const blob = new Blob([JSON.stringify(entries, null, 2)], {type: 'application/json'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `soar-dlq-${new Date().toISOString().slice(0, 19)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    showMessage(`Exported ${entries.length} entries`, 'success');
}

export function groupDlq() {
    const list = document.getElementById('dlqList');
    if (!list) return;
    if (!entries.length) { showMessage('DLQ is empty', 'error'); return; }
    const groups = {};
    for (const e of entries) {
        const reason = String(e.last_error || e.error || e.reason || 'unknown').slice(0, 80);
        groups[reason] = (groups[reason] || 0) + 1;
    }
    const rows = Object.entries(groups).sort((a, b) => b[1] - a[1]);
    list.innerHTML = rows.map(([reason, n]) =>
        `<div class="decision-row">
            <span class="job-status status-err">${n}×</span>
            <span class="dlq-reason" title="${escapeHtml(reason)}">${escapeHtml(reason)}</span>
        </div>`).join('') +
        '<div class="decision-row"><button class="btn-mini" data-action="loadDlq">← back to list</button></div>';
}

export async function purgeDlq() {
    if (!confirm(`Purge ALL ${entries.length} DLQ entries? This is irreversible.`)) return;
    // C.13: snapshot before purge — a destructive op must leave a
    // recoverable copy. Download happens BEFORE the DELETE.
    if (entries.length) exportDlq();
    try {
        const response = await apiFetch('/v1/queue/dlq', {method: 'DELETE'});
        if (response.ok) {
            const data = await response.json().catch(() => ({}));
            showMessage(`DLQ purged (${data.purged ?? '?'} entries)`, 'success');
            entries = [];
            renderDlq();
            const countEl = document.getElementById('dlqCount');
            if (countEl) countEl.textContent = '0';
        } else {
            showMessage(`Purge failed (HTTP ${response.status})`, 'error');
        }
    } catch {
        showMessage('Purge failed (network)', 'error');
    }
}

export async function forwardEntry() {
    const id = prompt('DLQ entry id to forward:');
    if (!id) return;
    const target = prompt('Target stream (e.g. soar:admissions:reprocess):');
    if (!target || !target.startsWith('soar:')) {
        showMessage('Target stream must start with soar:', 'error');
        return;
    }
    try {
        const r = await apiFetch('/v1/queue/dlq/forward', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({dlq_entry_id: id.trim(), target_stream: target.trim()}),
        });
        showMessage(r.ok ? 'Entry forwarded' : `Forward failed (HTTP ${r.status})`,
            r.ok ? 'success' : 'error');
        if (r.ok) setTimeout(loadDlq, 1000);
    } catch {
        showMessage('Forward failed (network)', 'error');
    }
}

export async function redriveScheduled() {
    const delay = prompt('Delay in seconds before mass redrive (5-86400):', '60');
    if (delay === null) return;
    const n = Number(delay);
    if (!isFinite(n) || n < 5 || n > 86400) {
        showMessage('Delay must be 5-86400 seconds', 'error');
        return;
    }
    try {
        const r = await apiFetch('/v1/queue/dlq/redrive-later', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({delay_s: n, max_entries: 50}),
        });
        showMessage(r.ok ? `Redrive scheduled in ${n}s` : `Schedule failed (HTTP ${r.status})`,
            r.ok ? 'success' : 'error');
    } catch {
        showMessage('Schedule failed (network)', 'error');
    }
}

export function importDlq() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json,application/json';
    input.onchange = async () => {
        const file = input.files[0];
        if (!file) return;
        try {
            const entries = JSON.parse(await file.text());
            if (!Array.isArray(entries)) throw new Error('expected an array');
            const r = await apiFetch('/v1/queue/dlq/import', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({entries, reason: `import:${file.name}`}),
            });
            if (r.ok) {
                const data = await r.json();
                showMessage(`Imported ${data.imported} entries`, 'success');
                setTimeout(loadDlq, 1000);
            } else {
                showMessage(`Import failed (HTTP ${r.status})`, 'error');
            }
        } catch (e) {
            showMessage(`Import failed: ${e.message}`, 'error');
        }
    };
    input.click();
}

export async function redriveAll() {
    if (!entries.length) { showMessage('DLQ is empty', 'error'); return; }
    if (!confirm(`Redrive all ${entries.length} entries back to the admission stream?`)) return;
    let ok = 0, failed = 0;
    for (const e of entries) {
        const id = e.dlq_entry_id || e.id;
        if (!id) { failed++; continue; }
        try {
            const r = await apiFetch('/v1/queue/dlq/redrive', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({dlq_entry_id: id}),
            });
            if (r.ok) ok++; else failed++;
        } catch { failed++; }
    }
    showMessage(`Redrive finished: ${ok} ok, ${failed} failed`, failed ? 'error' : 'success');
    setTimeout(loadDlq, 2000);
}
