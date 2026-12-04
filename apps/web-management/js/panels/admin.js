// Admin & auxiliary surfaces (coverage gap): RBAC temporal grants,
// IOC verdict cache, SLO panel, ATT&CK coverage, sigma matches and the
// per-alert incident report — endpoints that were API-only.

import {apiFetch, escapeHtml, fmtTs, showMessage} from '../util.js';
import {markUpdated, openCtx, recordSystemEvent} from '../ux.js';
import {currentRole} from '../rbac.js';

// ---- RBAC grants ------------------------------------------------------------

export async function loadGrants() {
    // /api/v1/auth/grants is admin-only server-side (_ADMIN_PREFIXES):
    // skip the poll for lower roles instead of farming 403s.
    if (currentRole() !== 'admin') return;
    const sub = document.getElementById('grantSub')?.value.trim() || 'admin';
    const box = document.getElementById('grantsList');
    if (!box) return;
    try {
        const r = await apiFetch(`/v1/auth/grants?sub=${encodeURIComponent(sub)}`);
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const grants = d.grants || [];
        box.innerHTML = grants.length
            ? grants.map((g) => `<div class="agg-row"><span class="agg-key">` +
                `${escapeHtml(g.permission || '')} · ${escapeHtml(g.environment || '*')}</span>` +
                `<span class="agg-n">${escapeHtml(String(g.grant_id || g.id || '')).slice(0, 10)} ` +
                `<button class="btn-mini" data-action="revokeGrant" data-sub="${escapeHtml(sub)}" ` +
                `data-gid="${escapeHtml(g.grant_id || g.id || '')}">✕</button></span></div>`).join('')
            : '<span class="muted">No active grants for this subject</span>';
        markUpdated('grantsCard');
    } catch {
        box.innerHTML = '<span class="muted">Grants unavailable (network)</span>';
    }
}

export async function createGrant() {
    const sub = document.getElementById('grantSub')?.value.trim();
    const perm = document.getElementById('grantPerm')?.value.trim();
    const ttl = Number(document.getElementById('grantTtl')?.value || 3600);
    if (!sub || !perm) { showMessage('subject and permission required', 'error'); return; }
    try {
        const r = await apiFetch('/v1/auth/grants', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({sub, permission: perm, ttl_seconds: ttl}),
        });
        if (r.ok) {
            showMessage(`Grant ${perm} → ${sub}`, 'success');
            recordSystemEvent(`RBAC grant ${perm} to ${sub}`);
            loadGrants();
        } else {
            showMessage(`Grant failed: ${(await r.text()).slice(0, 100) || r.status}`, 'error');
        }
    } catch { showMessage('Grant failed (network)', 'error'); }
}

export async function revokeGrant(sub, gid) {
    if (!sub || !gid) return;
    try {
        const r = await apiFetch(`/v1/auth/grants/${encodeURIComponent(sub)}/${encodeURIComponent(gid)}`,
            {method: 'DELETE'});
        if (r.ok || r.status === 204) {
            showMessage('Grant revoked', 'success');
            recordSystemEvent(`RBAC grant revoked for ${sub}`);
            loadGrants();
        } else {
            showMessage(`Revoke failed: ${r.status}`, 'error');
        }
    } catch { showMessage('Revoke failed (network)', 'error'); }
}

// ---- IOC cache --------------------------------------------------------------

export async function cacheIoc() {
    const key = document.getElementById('iocKey')?.value.trim();
    const value = document.getElementById('iocValue')?.value.trim();
    const ttl = Number(document.getElementById('iocTtl')?.value || 3600);
    const out = document.getElementById('iocResult');
    if (!key || !value) { showMessage('IOC key and value required', 'error'); return; }
    try {
        const r = await apiFetch('/v1/cache/ioc', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({key, value, ttl_seconds: ttl}),
        });
        const t = await r.text();
        if (out) out.textContent = r.ok ? (t || 'cached') : `HTTP ${r.status}: ${t.slice(0, 120)}`;
        if (r.ok) recordSystemEvent(`IOC cached: ${key}`);
    } catch { if (out) out.textContent = 'unavailable (network)'; }
}

// ---- Analytics extras ---------------------------------------------------------

// SLO breach counter consumed by updateSoarHealth (metrics.js) — the global
// score must degrade when objectives fail, not stay green on services alone.
// `loaded` distinguishes "SLO endpoint answered" from "no data yet" so badges
// never render a fabricated pass-rate.
const sloState = {loaded: false, fail: 0, total: 0};
export function sloStats() { return sloState; }

export async function loadSlo() {
    const box = document.getElementById('sloList');
    if (!box) return;
    try {
        const r = await apiFetch('/analytics/slo?hours=24');
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const slos = d.slos || [];
        sloState.loaded = true;
        sloState.fail = slos.filter((s) => !s.met).length;
        sloState.total = slos.length;
        box.innerHTML = slos.length ? slos.map((s) =>
            `<div class="agg-row"><span class="agg-key" title="${escapeHtml(s.description || '')}">` +
            `${escapeHtml(s.name)}</span><span class="agg-n ${s.met ? 'status-ok' : 'status-err'}">` +
            `${s.met ? '✓' : '✗'} ${escapeHtml(String(s.actual))} / ${s.comparator || ''} ${escapeHtml(String(s.target))}</span></div>`
        ).join('') : '<span class="muted">No SLOs defined</span>';
        markUpdated('sloCard');
    } catch { box.innerHTML = '<span class="muted">SLOs unavailable</span>'; }
}

export async function loadAttackCoverage() {
    const box = document.getElementById('attackCov');
    if (!box) return;
    try {
        const r = await apiFetch('/analytics/attack-coverage?limit=200');
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        box.innerHTML =
            `<div class="agg-row"><span class="agg-key">Coverage</span>` +
            `<span class="agg-n">${d.coverage_percent ?? 0}% (${d.alerts_with_techniques ?? 0}/${d.total_alerts ?? 0})</span></div>` +
            `<div class="agg-row"><span class="agg-key">Unique techniques</span>` +
            `<span class="agg-n">${d.unique_techniques ?? 0}</span></div>`;
        markUpdated('attackCovCard');
    } catch { box.innerHTML = '<span class="muted">Coverage unavailable</span>'; }
}

export async function loadSigma() {
    const box = document.getElementById('sigmaList');
    if (!box) return;
    try {
        const r = await apiFetch('/analytics/sigma/matches?limit=20');
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const rules = (d.results || []).slice(0, 12);
        box.innerHTML = `<div class="agg-row"><span class="agg-key">${d.rules_loaded ?? 0} rules · ` +
            `${d.alerts_scanned ?? 0} alerts scanned</span></div>` + (rules.length
            ? rules.map((x) => `<div class="agg-row"><span class="agg-key" title="${escapeHtml(x.file || '')}">` +
                `${escapeHtml(x.rule)}</span><span class="agg-n">${x.matches} (${Math.round((x.match_rate || 0) * 100)}%)</span></div>`).join('')
            : '');
        markUpdated('sigmaCard');
    } catch { box.innerHTML = '<span class="muted">Sigma unavailable</span>'; }
}

export async function incidentReport() {
    const id = document.getElementById('incidentId')?.value.trim();
    if (!id) { showMessage('alert_id required', 'error'); return; }
    openCtx(`Incident report: ${id.slice(0, 16)}`, '<div class="skeleton" aria-busy="true"></div>');
    try {
        // Report + alert timeline in parallel — the timeline endpoint carries
        // the stage-by-stage journey (detected/received/processed…).
        const [r, tl] = await Promise.all([
            apiFetch(`/analytics/incident-report/${encodeURIComponent(id)}?format=json`),
            apiFetch(`/v1/alerts/${encodeURIComponent(id)}/timeline`),
        ]);
        const body = document.getElementById('ctxBody');
        // The timeline store is broader than the report repository — render
        // whichever data exists instead of failing wholesale on report 404.
        let timeline = '';
        if (tl.ok) {
            const t = await tl.json();
            const stages = t.stages || [];
            if (stages.length) {
                timeline = '<h4>Alert timeline</h4><ol class="eval-timeline">' +
                    stages.map((s) =>
                        `<li class="done"><span class="et-label">${escapeHtml(s.stage || '')}${s.source ? ` (${escapeHtml(s.source)})` : ''}` +
                        `${s.value ? ` → ${escapeHtml(String(s.value))}` : ''}</span>` +
                        `<span class="et-ts">${s.ts ? escapeHtml(fmtTs(s.ts)) : '—'}</span></li>`).join('') +
                    '</ol>';
            }
        }
        if (!r.ok) {
            body.innerHTML = `<span class="muted">Report HTTP ${r.status}</span>${timeline}`;
            return;
        }
        const d = await r.json();
        body.innerHTML = renderIncident(d, id).replace('</details>', `</details>${timeline}`);
    } catch {
        document.getElementById('ctxBody').innerHTML = 'unavailable (network)';
    }
}

// Formatted post-incident view — sections beat a raw JSON dump for handoff.
function renderIncident(d, id) {
    const inc = d.incident || {};
    const mitre = d.mitre || {};
    const resp = d.response || {};
    const kv = (k, v) => `<div class="exec-kv"><span>${escapeHtml(k)}</span><span>${escapeHtml(String(v ?? '—'))}</span></div>`;
    const chips = (arr) => (arr || []).length
        ? arr.map((t) => `<span class="tag">${escapeHtml(String(t))}</span>`).join(' ')
        : '<span class="muted">—</span>';
    const cases = (resp.cases || []).map((c) =>
        `<div class="agg-row"><span class="agg-key">${escapeHtml(c.title || c.case_id || '')}</span>` +
        `<span class="agg-n">${escapeHtml(c.severity || '')} · ${escapeHtml(c.status || '')}</span></div>`).join('');
    return `
        <h4>Incident</h4>
        ${kv('alert_id', inc.alert_id || id)}${kv('type', inc.alert_type)}
        ${kv('severity', inc.severity)}${kv('host', inc.hostname)}
        ${kv('status', inc.status)}${kv('responded', inc.responded ? 'yes' : 'no')}
        ${kv('timestamp', inc.timestamp)}
        <h4>MITRE ATT&CK</h4>
        <div class="kv-list"><div>Techniques: ${chips(mitre.techniques)}</div>
        <div>Tactics: ${chips(mitre.tactics)}</div></div>
        <h4>Response (${resp.case_count ?? 0} cases)</h4>
        ${cases || '<span class="muted">No cases created</span>'}
        <details class="coll" id="irRaw"><summary>Raw report</summary>
        <pre class="exec-result" style="max-height:40vh">${escapeHtml(JSON.stringify(d, null, 2).slice(0, 12000))}</pre></details>`;
}

// ---- Permission catalog: populate the grant dropdown (no free-text typos) ---

export async function loadPermCatalog() {
    const sel = document.getElementById('grantPerm');
    if (!sel || sel.dataset.loaded) return;
    try {
        const r = await apiFetch('/v1/auth/permissions-matrix');
        if (!r.ok) return;
        const d = await r.json();
        const perms = [...new Set(Object.values(d.roles || {}).flat())].sort();
        sel.innerHTML = '<option value="">permission…</option>' +
            perms.map((p) => `<option value="${escapeHtml(p)}">${escapeHtml(p)}</option>`).join('');
        sel.dataset.loaded = '1';
    } catch { /* leave manual options */ }
}

// ---- Node timings drill-down (exec modal) -----------------------------------

export async function loadNodeTimings(execId) {
    if (!execId) return null;
    try {
        const r = await apiFetch(`/analytics/node-timings?execution_id=${encodeURIComponent(execId)}`);
        if (!r.ok) return null;
        const d = await r.json();
        const nodes = d.nodes || d.node_timings || (d.executions || [])[0]?.nodes || [];
        if (!nodes.length) return null;
        return '<h4>Node timings</h4>' + nodes.map((n) =>
            `<div class="agg-row"><span class="agg-key">${escapeHtml(n.node || n.name || n.node_id || '?')}</span>` +
            `<span class="agg-n">${n.duration_ms ?? n.ms ?? n.elapsed_ms ?? '—'} ms</span></div>`).join('');
    } catch { return null; }
}

// ---- Experiment A/B compare (/analytics/experiment/compare) ------------------

export async function runExperiment() {
    const a = document.getElementById('expA')?.value.trim() || 'baseline';
    const b = document.getElementById('expB')?.value.trim() || 'current';
    const out = document.getElementById('expResult');
    if (!out) return;
    out.innerHTML = '<div class="skeleton" aria-busy="true"></div>';
    try {
        const r = await apiFetch(
            `/analytics/experiment/compare?variant_a=${encodeURIComponent(a)}&variant_b=${encodeURIComponent(b)}`);
        if (!r.ok) { out.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const row = (k, va, vb) =>
            `<div class="agg-row"><span class="agg-key">${k}</span>` +
            `<span class="agg-n">${escapeHtml(String(va))} vs ${escapeHtml(String(vb))}</span></div>`;
        const sa = d.variant_a?.stats || {}, sb = d.variant_b?.stats || {};
        out.innerHTML =
            `<div class="agg-row"><span class="agg-key"><strong>metric</strong></span>` +
            `<span class="agg-n"><strong>${escapeHtml(a)} / ${escapeHtml(b)}</strong></span></div>` +
            row('executions', sa.total_executions ?? 0, sb.total_executions ?? 0) +
            row('p50 ms', sa.p50 ?? 0, sb.p50 ?? 0) +
            row('p95 ms', sa.p95 ?? 0, sb.p95 ?? 0) +
            row('mttr s', sa.mttr_seconds ?? 0, sb.mttr_seconds ?? 0) +
            row('std dev', sa.std_dev ?? 0, sb.std_dev ?? 0);
    } catch { out.innerHTML = '<span class="muted">unavailable (network)</span>'; }
}
