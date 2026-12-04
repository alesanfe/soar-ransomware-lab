// Integrations surface (wave-8b): the lab's external SOAR services were
// API-only — TheHive cases, MISP events, Cortex analyzers/jobs, Shuffle
// workflows and the TAXII feed had no console presence. Read-oriented
// views with ctx-panel drill-down; mutations stay in the native UIs.

import {apiFetch, escapeHtml, fmtTs, showMessage} from '../util.js';
import {markUpdated, openCtx} from '../ux.js';

const INTS = ['thehive', 'misp', 'cortex', 'shuffle', 'elasticsearch'];

// /soar/status aggregates all five checks in one call — cheaper than five
// parallel requests and it also surfaces elasticsearch, which has no
// dedicated health route of its own shape.
export async function loadIntHealth() {
    const box = document.getElementById('intHealth');
    if (!box) return;
    try {
        const r = await apiFetch('/soar/status');
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        box.innerHTML = INTS.map((s) => {
            const ok = !!d[s]?.reachable;
            return `<span class="int-chip ${ok ? 'status-ok' : 'status-err'}" ` +
                `title="${s} ${ok ? 'reachable' : 'unreachable'}">${ok ? '●' : '○'} ${s}</span>`;
        }).join('');
        markUpdated('intHealthCard');
    } catch { box.innerHTML = '<span class="muted">status unavailable</span>'; }
}

// ---- TheHive ----------------------------------------------------------------

export async function loadHive() {
    const box = document.getElementById('hiveList');
    if (!box) return;
    try {
        const r = await apiFetch('/soar/thehive/cases');
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const cases = d.cases || d || [];
        box.innerHTML = cases.length ? cases.slice(0, 15).map((c) =>
            `<div class="decision-row decision-link" data-action="hiveCase" data-id="${escapeHtml(c._id || c.caseId || c.id || '')}" role="button" tabindex="0">` +
            `<strong>#${escapeHtml(String(c.number ?? c.caseId ?? ''))}</strong> ${escapeHtml(c.title || '—')}` +
            `<div class="muted">${escapeHtml(c.severity != null ? `sev ${c.severity}` : '')} · ${escapeHtml(c.status || '')} · ${escapeHtml(fmtTs(c.createdAt || c._createdAt))}</div></div>`
        ).join('') : '<span class="muted">No cases in TheHive</span>';
        markUpdated('hiveCard');
    } catch { box.innerHTML = '<span class="muted">TheHive unavailable</span>'; }
}

export async function hiveCase(id) {
    if (!id) return;
    openCtx(`TheHive case ${id.slice(0, 12)}`, '<div class="skeleton" aria-busy="true"></div>');
    const body = document.getElementById('ctxBody');
    try {
        const [c, obs, tasks] = await Promise.all([
            apiFetch(`/soar/thehive/cases/${encodeURIComponent(id)}`),
            apiFetch(`/soar/thehive/cases/${encodeURIComponent(id)}/observables`),
            apiFetch(`/soar/thehive/cases/${encodeURIComponent(id)}/tasks`),
        ]);
        if (!c.ok) { body.innerHTML = `<span class="muted">HTTP ${c.status}</span>`; return; }
        const d = await c.json();
        // Single parse each — the previous clone() fallback could hand back a
        // non-array and render "Observables (undefined)".
        const obsData = obs.ok ? await obs.json() : null;
        const observables = Array.isArray(obsData?.observables) ? obsData.observables : [];
        const taskData = tasks.ok ? await tasks.json() : null;
        const taskList = Array.isArray(taskData?.tasks) ? taskData.tasks : [];
        body.innerHTML =
            `<h4>${escapeHtml(d.title || 'case')}</h4>` +
            `<div class="exec-kv"><span>status</span><span>${escapeHtml(d.status || '—')}</span></div>` +
            `<div class="exec-kv"><span>severity</span><span>${escapeHtml(String(d.severity ?? '—'))}</span></div>` +
            `<div class="exec-kv"><span>created</span><span>${escapeHtml(fmtTs(d.createdAt || d._createdAt))}</span></div>` +
            `<p>${escapeHtml((d.description || '').slice(0, 600))}</p>` +
            `<h4>Observables (${observables.length})</h4>` +
            (observables.slice(0, 20).map((o) =>
                `<div class="agg-row"><span class="agg-key">${escapeHtml(o.dataType || '')}</span>` +
                `<span class="agg-n">${escapeHtml(String(o.data ?? o.value ?? ''))}</span></div>`).join('') || '<span class="muted">—</span>') +
            `<h4>Tasks (${taskList.length})</h4>` +
            (taskList.slice(0, 15).map((t) =>
                `<div class="agg-row"><span class="agg-key">${escapeHtml(t.title || '')}</span>` +
                `<span class="agg-n">${escapeHtml(t.status || '')}</span></div>`).join('') || '<span class="muted">—</span>');
    } catch { body.innerHTML = 'unavailable (network)'; }
}

// ---- MISP -------------------------------------------------------------------

export async function loadMisp() {
    const box = document.getElementById('mispList');
    if (!box) return;
    try {
        const r = await apiFetch('/soar/misp/events');
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const events = d.events || [];
        box.innerHTML = events.length ? events.slice(0, 15).map((e) =>
            `<div class="decision-row decision-link" data-action="mispEvent" data-id="${escapeHtml(e.id || '')}" role="button" tabindex="0">` +
            `<strong>#${escapeHtml(String(e.id))}</strong> ${escapeHtml((e.info || '').slice(0, 60))}` +
            `<div class="muted">${escapeHtml(e.date || '')} · ${e.attribute_count ?? '?'} attrs` +
            `${e.published ? ' · published' : ''}</div></div>`
        ).join('') : '<span class="muted">No MISP events</span>';
        markUpdated('mispCard');
    } catch { box.innerHTML = '<span class="muted">MISP unavailable</span>'; }
}

export async function mispEvent(id) {
    if (!id) return;
    openCtx(`MISP event ${id}`, '<div class="skeleton" aria-busy="true"></div>');
    const body = document.getElementById('ctxBody');
    try {
        const r = await apiFetch(`/soar/misp/events/${encodeURIComponent(id)}`);
        if (!r.ok) { body.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const ev = d.event || d;
        const attrs = ev.attributes || ev.Attribute || [];
        body.innerHTML =
            `<h4>${escapeHtml(ev.info || `Event ${id}`)}</h4>` +
            `<div class="exec-kv"><span>date</span><span>${escapeHtml(ev.date || '—')}</span></div>` +
            `<div class="exec-kv"><span>threat level</span><span>${escapeHtml(String(ev.threat_level_id ?? '—'))}</span></div>` +
            `<h4>Attributes (${attrs.length})</h4>` +
            (attrs.slice(0, 25).map((a) =>
                `<div class="agg-row"><span class="agg-key">${escapeHtml(a.type || '')} · ${escapeHtml(a.category || '')}</span>` +
                `<span class="agg-n">${escapeHtml(String(a.value ?? '').slice(0, 40))}</span></div>`).join('') ||
                '<span class="muted">—</span>');
    } catch { body.innerHTML = 'unavailable (network)'; }
}

// ---- Cortex -----------------------------------------------------------------

export async function loadCortex() {
    const box = document.getElementById('cortexList');
    if (!box) return;
    try {
        const [az, js] = await Promise.all([
            apiFetch('/soar/cortex/analyzers'),
            apiFetch('/soar/cortex/jobs/summary'),
        ]);
        let html = '';
        if (az.ok) {
            const d = await az.json();
            html += `<div class="agg-row"><span class="agg-key">Analyzers registered</span>` +
                `<span class="agg-n">${(d.analyzers || []).length}</span></div>`;
        }
        if (js.ok) {
            const s = await js.json();
            // Backend categories: success / expected_no_data / analyzer_error /
            // infrastructure_failure. Only failure categories are red — painting
            // every nonzero count red showed "success: 50" as an error, and
            // matching only 'error' missed infrastructure_failure entirely.
            const isFailCat = (k) => /error|fail/i.test(k);
            html += `<div class="agg-row"><span class="agg-key">Jobs total</span><span class="agg-n">${s.total ?? 0}</span></div>`;
            for (const [cat, n] of Object.entries(s.by_category || {})) {
                html += `<div class="agg-row"><span class="agg-key">${escapeHtml(cat)}</span>` +
                    `<span class="agg-n ${isFailCat(cat) && n ? 'status-err' : 'status-ok'}">${n}</span></div>`;
            }
            const top = Object.entries(s.by_analyzer || {}).slice(0, 8);
            html += top.map(([a, cats]) => {
                const errs = Object.entries(cats)
                    .filter(([k]) => isFailCat(k))
                    .reduce((sum, [, v]) => sum + v, 0);
                return `<div class="agg-row"><span class="agg-key">${escapeHtml(a)}</span>` +
                    `<span class="agg-n ${errs ? 'status-err' : 'status-ok'}">${errs ? errs + ' err' : 'ok'}</span></div>`;
            }).join('');
        }
        box.innerHTML = html || '<span class="muted">No data</span>';
        markUpdated('cortexCard');
    } catch { box.innerHTML = '<span class="muted">Cortex unavailable</span>'; }
}

// ---- Shuffle workflows -------------------------------------------------------

export async function loadShuffleWf() {
    const box = document.getElementById('shuffleWfList');
    if (!box) return;
    try {
        const r = await apiFetch('/soar/shuffle/workflows');
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const wfs = d.workflows || [];
        box.innerHTML = wfs.length ? wfs.slice(0, 10).map((w) =>
            `<div class="decision-row decision-link" data-action="shuffleWf" data-id="${escapeHtml(w.id || '')}" role="button" tabindex="0">` +
            `<strong>${escapeHtml(w.name || 'workflow')}</strong>` +
            `<div class="muted">${(w.actions || []).length} actions · edited ${escapeHtml(fmtTs(w.edited))}</div></div>`
        ).join('') : '<span class="muted">No workflows</span>';
        markUpdated('shuffleWfCard');
    } catch { box.innerHTML = '<span class="muted">Shuffle unavailable</span>'; }
}

export async function shuffleWf(id) {
    if (!id) return;
    openCtx(`Workflow executions`, '<div class="skeleton" aria-busy="true"></div>');
    const body = document.getElementById('ctxBody');
    try {
        const r = await apiFetch(`/soar/shuffle/workflows/${encodeURIComponent(id)}/executions`);
        if (!r.ok) { body.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const execs = d.executions || [];
        body.innerHTML = execs.length ? execs.slice(0, 20).map((e) =>
            `<div class="agg-row decision-link" role="button" tabindex="0" ` +
            `data-action="shuffleExec" data-wf="${escapeHtml(id)}" data-id="${escapeHtml(e.execution_id || '')}">` +
            `<span class="agg-key">${escapeHtml((e.execution_id || '').slice(0, 12))}</span>` +
            `<span class="agg-n">${escapeHtml(e.status || '')} · ${escapeHtml(fmtTs(e.started_at || e.started))}</span></div>`
        ).join('') : '<span class="muted">No executions</span>';
    } catch { body.innerHTML = 'unavailable (network)'; }
}

// ---- TAXII / STIX ------------------------------------------------------------

export async function loadTaxii() {
    const box = document.getElementById('taxiiList');
    if (!box) return;
    try {
        const r = await apiFetch('/v1/taxii2/api/collections/');
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const cols = d.collections || [];
        box.innerHTML = cols.length ? cols.map((c) =>
            `<div class="decision-row decision-link" data-action="taxiiObjects" data-id="${escapeHtml(c.id || '')}" role="button" tabindex="0">` +
            `<strong>${escapeHtml(c.title || c.id)}</strong>` +
            `<div class="muted">${escapeHtml(c.description || '').slice(0, 60)} · ${c.can_read ? 'readable' : 'restricted'}</div></div>`).join('')
            : '<span class="muted">No collections</span>';
        markUpdated('taxiiCard');
    } catch { box.innerHTML = '<span class="muted">TAXII unavailable</span>'; }
}

// Browse a TAXII collection's STIX objects — the read feed becomes an
// inspectable threat-int surface instead of a black box.
export async function taxiiObjects(collectionId) {
    if (!collectionId) return;
    openCtx('TAXII objects', '<div class="skeleton" aria-busy="true"></div>');
    const body = document.getElementById('ctxBody');
    try {
        const r = await apiFetch(
            `/v1/taxii2/api/collections/${encodeURIComponent(collectionId)}/objects/?limit=40`);
        if (!r.ok) { body.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const objs = d.objects || [];
        body.innerHTML = (objs.length ? objs.map((o) =>
            `<div class="agg-row"><span class="agg-key">${escapeHtml(o.type || '?')}</span>` +
            `<span class="agg-n">${escapeHtml(String(o.name || o.pattern || o.id || '').slice(0, 60))}</span></div>`
        ).join('') : '<span class="muted">Empty collection</span>') +
            (d.more ? '<div class="muted">…more objects (limit 40)</div>' : '');
    } catch { body.innerHTML = 'unavailable (network)'; }
}

// Shuffle execution drill: workflows → executions → per-node results.
export async function shuffleExec(workflowId, execId) {
    if (!workflowId || !execId) return;
    openCtx(`Execution ${execId.slice(0, 8)}`, '<div class="skeleton" aria-busy="true"></div>');
    const body = document.getElementById('ctxBody');
    try {
        const r = await apiFetch(
            `/soar/shuffle/workflows/${encodeURIComponent(workflowId)}/executions/${encodeURIComponent(execId)}`);
        if (!r.ok) { body.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const results = d.results || [];
        body.innerHTML =
            `<div class="exec-kv"><span>execution</span><span>${escapeHtml(d.execution_id || execId)}</span></div>` +
            `<div class="exec-kv"><span>status</span><span>${escapeHtml(d.status || '—')}</span></div>` +
            `<div class="exec-kv"><span>started</span><span>${escapeHtml(fmtTs(d.started_at))}</span></div>` +
            `<div class="exec-kv"><span>completed</span><span>${escapeHtml(fmtTs(d.completed_at))}</span></div>` +
            `<h4>Node results (${results.length})</h4>` +
            (results.slice(0, 15).map((n) =>
                `<div class="agg-row"><span class="agg-key">${escapeHtml((n.action?.name || n.name || n.authorization || '?').slice(0, 30))}</span>` +
                `<span class="agg-n">${escapeHtml(n.status || 'done')}</span></div>`).join('') ||
                '<span class="muted">—</span>');
    } catch { body.innerHTML = 'unavailable (network)'; }
}

// STIX bundle preview — object-type census before the operator downloads it.
export async function stixPreview() {
    openCtx('STIX bundle', '<div class="skeleton" aria-busy="true"></div>');
    const body = document.getElementById('ctxBody');
    try {
        const r = await apiFetch('/v1/stix/bundle');
        if (!r.ok) { body.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const objs = d.objects || [];
        const byType = {};
        objs.forEach((o) => { byType[o.type || '?'] = (byType[o.type || '?'] || 0) + 1; });
        body.innerHTML =
            `<div class="agg-row"><span class="agg-key">Total objects</span><span class="agg-n">${objs.length}</span></div>` +
            Object.entries(byType).sort((a, b) => b[1] - a[1]).map(([t, n]) =>
                `<div class="agg-row"><span class="agg-key">${escapeHtml(t)}</span><span class="agg-n">${n}</span></div>`).join('') +
            `<p><button class="btn-mini" data-action="stixBundle">⤓ Download bundle</button></p>`;
    } catch { body.innerHTML = 'unavailable (network)'; }
}

export async function stixBundle() {
    try {
        const r = await apiFetch('/v1/stix/bundle');
        if (!r.ok) { showMessage(`STIX bundle failed: ${r.status}`, 'error'); return; }
        const blob = await r.blob();
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = `soar-stix-bundle-${new Date().toISOString().slice(0, 10)}.json`;
        a.click();
        URL.revokeObjectURL(a.href);
        showMessage('STIX bundle downloaded', 'success');
    } catch { showMessage('STIX bundle failed (network)', 'error'); }
}
