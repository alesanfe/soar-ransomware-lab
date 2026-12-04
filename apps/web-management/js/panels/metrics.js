// Dashboard panels: host metrics, services status, KPIs.

import {apiFetch} from '../util.js';

// Percentages are server-reported but clamped — a malformed or >100
// value must not produce a broken/misleading progress bar.
function pct(value) {
    const n = Number(value);
    if (!isFinite(n)) return 0;
    return Math.min(100, Math.max(0, n));
}

export async function updateMetrics() {
    try {
        const response = await apiFetch('/analytics/metrics');

        if (response.ok) {
            const data = await response.json();

            const cpu = pct(data.cpu);
            const mem = pct(data.memory);
            const disk = pct(data.disk);

            document.getElementById('cpuUsage').style.width = `${cpu}%`;
            document.getElementById('cpuPercent').textContent = `${cpu}%`;

            document.getElementById('ramUsage').style.width = `${mem}%`;
            document.getElementById('ramPercent').textContent = `${mem}%`;

            document.getElementById('diskUsage').style.width = `${disk}%`;
            document.getElementById('diskPercent').textContent = `${disk}%`;
        }
    } catch (error) {
        console.error('Failed to update metrics:', error);
    }
}

export async function updateServicesStatus() {
    const updatedEl = document.getElementById('servicesUpdated');
    try {
        const response = await apiFetch('/services/status');

        if (response.ok) {
            const data = await response.json();

            // The API now returns services in a "services" field
            const services = data.services || {};
            if (updatedEl) updatedEl.textContent = `Updated ${new Date().toLocaleTimeString()}`;

            // Update service status indicators
            Object.keys(services).forEach(service => {
                const statusElement = document.querySelector(`[data-service="${service}"]`);
                if (statusElement) {
                    statusElement.className = `status ${services[service] ? 'online' : 'offline'}`;
                }
            });

            // Update overall services status
            const onlineCount = Object.values(services).filter(status => status).length;
            const offlineCount = Object.values(services).filter(status => !status).length;
            const totalCount = Object.keys(services).length;
            const servicesStatus = document.getElementById('servicesStatus');

            // Update summary
            document.getElementById('totalServices').textContent = totalCount;
            document.getElementById('onlineServices').textContent = onlineCount;
            document.getElementById('offlineServices').textContent = offlineCount;
            document.getElementById('servicesSummary').style.display = 'flex';

            if (onlineCount === totalCount) {
                servicesStatus.innerHTML = '<span class="status-dot online"></span><span>All services online</span>';
            } else {
                servicesStatus.innerHTML = `<span class="status-dot offline"></span><span>${onlineCount}/${totalCount} services online</span>`;
            }
            // P47: keep the screen-reader digest in sync with the visual one.
            import('../ux.js').then((m) => m.updateSrSummary(
                `${onlineCount} services healthy, ${offlineCount} warning or offline, ` +
                `${totalCount - onlineCount - offlineCount > 0 ? totalCount - onlineCount - offlineCount : 0} unknown`
            )).catch(() => {});
        } else if (updatedEl) {
            updatedEl.textContent = `Degraded — HTTP ${response.status} (last data ${new Date().toLocaleTimeString()})`;
        }
    } catch (error) {
        console.error('Failed to update services status:', error);
        // Mark the card degraded — silently leaving stale values looking
        // current was the pre-WEB-FRESH-001 behavior.
        if (updatedEl) {
            updatedEl.textContent = `API unreachable — showing stale data (last try ${new Date().toLocaleTimeString()})`;
        }
    }
}

const _kpiHistory = {mttr: [], alerts: []};

function renderHealthBadges(verdicts, totalAlerts, detectionRate) {
    import('../charts.js').then(({healthRing}) => {
        const box = document.getElementById('healthBadges');
        if (!box) return;
        const malicious = verdicts.malicious || 0;
        const total = Object.values(verdicts).reduce((a, b) => a + b, 0);
        // Risk: share of malicious+suspicious decisions × 100 — real verdicts.
        const risk = total
            ? Math.round(100 * ((malicious + (verdicts.suspicious || 0) * 0.5) / total))
            : 0;
        const ring = (v, label, title) => v === undefined
            ? `<div class="badge-slot" title="${title}"><span class="muted">—</span><span>${label}</span></div>`
            : `<div class="badge-slot" title="${title}">${healthRing(v, label.toLowerCase())}<span>${label}</span></div>`;
        // Detection ring is the raw pipeline rate; SLO ring is the real share
        // of objectives met — no synthetic SLA/health formulas (no-fake-data
        // rule: a badge must render a measured number or an honest dash).
        import('./admin.js').then(({sloStats}) => {
            const slo = sloStats();
            const sloPct = slo.loaded && slo.total
                ? Math.round(100 * (slo.total - slo.fail) / slo.total)
                : undefined;
            box.innerHTML =
                ring(detectionRate === undefined ? undefined : Math.round(detectionRate),
                    'Detection', 'Alerts reaching a decision (measured)') +
                ring(risk, 'Risk', 'Malicious + suspicious share of verdicts') +
                ring(sloPct, 'SLO', `${slo.total - slo.fail}/${slo.total} objectives met (24h)`);
        }).catch(() => {});
    }).catch(() => {});
}

export async function loadKPIs() {
    try {
        const response = await apiFetch('/analytics/kpis');

        if (!response.ok) return;
        const data = await response.json();

        // Aggregated KPIs carry the alert-side numbers (Elasticsearch-backed);
        // comprehensive KPIs carry MTTR + last-run coverage.
        let agg = {};
        try {
            const aggResp = await apiFetch('/analytics/kpis/aggregated');
            if (aggResp.ok) agg = await aggResp.json();
        } catch (e) { /* aggregated endpoint optional */ }

        // Verdict counts from the live decision feed.
        let verdicts = {};
        try {
            const decResp = await apiFetch('/soar/shuffle/decisions');
            if (decResp.ok) {
                const dec = await decResp.json();
                (dec.executions || []).forEach((ex) => {
                    const v = (ex.decision && ex.decision.verdict) || 'unknown';
                    verdicts[v] = (verdicts[v] || 0) + 1;
                });
            }
        } catch (e) { /* decisions endpoint optional */ }

        const mttrStats = agg.mttr_statistics || data.mttr || {};
        const perf = data.performance || {};
        const totalAlerts = agg.total_alerts;
        const executed = mttrStats.total_executions || 0;
        const detectionRate = totalAlerts
            ? Math.min(100, (executed / totalAlerts) * 100)
            : undefined;

        const mttrMinutes = mttrStats.mttr_minutes !== undefined
            ? mttrStats.mttr_minutes
            : (mttrStats.mean !== undefined ? mttrStats.mean / 60 : undefined);

        const mapping = {
            'kpiMttr': mttrMinutes !== undefined ? `${Number(mttrMinutes).toFixed(1)} min` : '—',
            'kpiTotalAlerts': totalAlerts !== undefined ? totalAlerts : '—',
            'kpiMalicious': verdicts.malicious !== undefined ? verdicts.malicious
                : (Object.keys(verdicts).length ? 0 : '—'),
            'kpiBenign': verdicts.benign !== undefined ? verdicts.benign
                : (Object.keys(verdicts).length ? 0 : '—'),
            'kpiDetectionRate': detectionRate !== undefined
                ? `${detectionRate.toFixed(1)}%` : '—',
        };

        // P10/P11: KPI trend sparklines (ring buffer per field).
        _kpiHistory.mttr.push(mttrMinutes || 0);
        _kpiHistory.alerts.push(totalAlerts || 0);
        for (const k of Object.keys(_kpiHistory)) {
            _kpiHistory[k] = _kpiHistory[k].slice(-48);
        }
        // P12/P13/P14: computed badges — health, risk, SLA.
        renderHealthBadges(verdicts, totalAlerts, detectionRate);

        Object.entries(mapping).forEach(([id, value]) => {
            const el = document.getElementById(id);
            if (el) el.textContent = value;
        });

        // Hydrate the coverage card from the last recorded run until the
        // operator queues a fresh test job.
        const coverageEl = document.getElementById('coveragePercent');
        if (coverageEl && coverageEl.textContent === '—' &&
                perf.average_coverage !== undefined && perf.average_coverage > 0) {
            coverageEl.textContent = `${perf.average_coverage}%`;
        }
    } catch (error) {
        console.error('Failed to load KPIs:', error);
    }
}

// P21: global SOAR Health score — services ratio + queue + coverage + errors.
export async function updateSoarHealth() {
    const el = document.getElementById('soarHealth');
    if (!el) return;
    try {
        const [svc, q] = await Promise.all([
            apiFetch('/services/status'), apiFetch('/v1/queue/metrics')]);
        const {sloStats} = await import('./admin.js').catch(() => ({sloStats: () => ({loaded: false, fail: 0, total: 0})}));
        const slo = sloStats();
        // Weighted score over the signals that actually answered — previously
        // a 50-point base + phantom +10 rendered "60/100" even when every
        // fetch failed. Now the score only counts real inputs and degrades to
        // 'unavailable' when none responded.
        let score = 0, weight = 0;
        const src = [];
        if (svc.ok) {
            const s = await svc.json();
            const list = Object.values(s.services || {});
            if (list.length) {
                score += 60 * (list.filter(Boolean).length / list.length);
                weight += 60; src.push('services');
            }
        }
        if (q.ok) {
            const m = await q.json();
            const depth = m.depth || 0, dlq = m.dlq_length || 0;
            score += Math.max(0, 30 - Math.min(30, Math.round(depth / 100))) - Math.min(20, dlq * 2);
            weight += 30; src.push('queue');
        }
        if (slo.loaded && slo.total) {
            score += Math.max(0, 10 - slo.fail * 5);
            weight += 10; src.push('slo');
        }
        if (!weight) { el.innerHTML = '<span class="muted">unavailable</span>'; return; }
        score = Math.round(100 * Math.max(0, score) / weight);
        const cls = score >= 80 ? 'ok' : score >= 50 ? 'warn' : 'err';
        el.innerHTML = `<div class="soar-score ${cls}">${score}<span class="soar-of">/100</span></div>` +
            `<div class="muted">${src.join(' · ')}</div>`;
    } catch (e) { el.innerHTML = '<span class="muted">unavailable</span>'; }
}

// P3: progressive disclosure on the Admission Queue.
export function toggleQueueDetails() {
    const btn = document.getElementById('queueDetailsBtn');
    const show = !document.querySelector('#queuePanel .q-detail:not([hidden])');
    document.querySelectorAll('#queuePanel .q-detail').forEach(d => d.hidden = !show);
    if (btn) btn.textContent = show ? 'Hide details' : 'Details';
}

// P3: progressive disclosure on KPI secondary metrics (same pattern as queue).
export function toggleKpiDetails() {
    const btn = document.getElementById('kpiDetailsBtn');
    const show = !document.querySelector('#kpiCard .kpi-detail:not([hidden])');
    document.querySelectorAll('#kpiCard .kpi-detail').forEach(d => d.hidden = !show);
    if (btn) btn.textContent = show ? 'Hide details' : 'Details';
}
