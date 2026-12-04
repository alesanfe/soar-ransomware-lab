// SOAR pipeline panels: admission queue + decisions feed.

import {openExecModal} from '../exec.js';
import {apiFetch, escapeHtml, fmtTs, showMessage} from '../util.js';
import {distBars, scoreBreakdown, scoreHistogram} from '../charts.js';
import {heartbeat, markUpdated, recordSystemEvent, restoreCollapses} from '../ux.js';
import {emit, CHANNELS} from '../events.js';

// P1: Basic shows filters+feed; Advanced adds analytics/histograms.
const MODE_KEY = 'soar:pipe-mode';
export function setPipeMode(mode) {
    const card = document.getElementById('pipelineCard');
    if (!card) return;
    const adv = mode === 'advanced';
    card.classList.toggle('adv-mode', adv);
    document.getElementById('decisionAnalytics')?.toggleAttribute('hidden', !adv);
    card.querySelectorAll('.mode-btn').forEach(b => {
        const sel = b.dataset.mode === mode;
        b.classList.toggle('sel', sel);
        b.setAttribute('aria-selected', String(sel));
    });
    localStorage.setItem(MODE_KEY, mode);
}
export function initPipeMode() {
    setPipeMode(localStorage.getItem(MODE_KEY) || 'basic');
}

// P8: clicking a verdict/technique correlates filters across panels.
export function correlate(kind, value) {
    if (kind === 'verdict') {
        const sel = document.getElementById('decFilterVerdict');
        if (sel) { sel.value = value; filterDecisions(); }
    }
    emit(CHANNELS.FILTER, {kind, value});
}

let allExecs = [];
let shown = 10;

export function updatePipeline() {
    updateQueue();
    loadDecisions();
}

// P17: client-side filters over the fetched decision set.
function applyFilters(execs) {
    const v = document.getElementById('decFilterVerdict')?.value || '';
    const a = document.getElementById('decFilterAction')?.value || '';
    const q = (document.getElementById('decFilterQ')?.value || '').toLowerCase();
    return execs.filter(e => {
        const d = e.decision || {};
        if (v && (d.verdict || '') !== v) return false;
        if (a && (d.decision || '') !== a) return false;
        if (q && !JSON.stringify(e).toLowerCase().includes(q)) return false;
        return true;
    });
}

export function filterDecisions() {
    shown = 10;
    renderDecisions(document.getElementById('decisionsList'), applyFilters(allExecs));
}

export function loadMoreDecisions() {
    shown += 20;
    renderDecisions(document.getElementById('decisionsList'), applyFilters(allExecs));
}

export function exportDecision() {
    const blob = new Blob([JSON.stringify(allExecs, null, 2)], {type: 'application/json'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `decisions-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
    showMessage('Decisions exported', 'success');
}

// Drive a synthetic alert through the real admission pipeline — same
// path as POST /api/v1/alerts, so the UI exercises production code.
export async function simulateAlert(alertType) {
    const statusEl = document.getElementById('simulateStatus');
    const kind = alertType === 'benign' ? 'benign' : 'malicious';
    try {
        const response = await apiFetch('/v1/alerts/simulate', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({alert_type: kind}),
        });
        if (response.status === 202) {
            const data = await response.json();
            const adm = data.admission_id || '';
            showMessage(`${kind} alert admitted`, 'success');
            recordSystemEvent(`Alert admitted (${kind})`);
            if (statusEl) {
                statusEl.textContent = `${kind} → admitted ${adm}${adm ? ' — watch Recent Decisions' : ''}`;
            }
            updateQueue();
            // The decision lands asynchronously — refresh the feed twice.
            setTimeout(loadDecisions, 3000);
            setTimeout(loadDecisions, 10000);
        } else {
            const detail = await response.text();
            showMessage(`Simulate failed (HTTP ${response.status})`, 'error');
            if (statusEl) statusEl.textContent = `HTTP ${response.status}: ${detail.slice(0, 200)}`;
        }
    } catch (error) {
        console.error('Simulate alert failed:', error);
        showMessage('Simulate failed (network)', 'error');
        if (statusEl) statusEl.textContent = 'Network error';
    }
}

async function updateQueue() {
    try {
        const response = await apiFetch('/v1/queue/metrics');
        if (!response.ok) return;
        const data = await response.json();

        const mapping = {
            'queueDepth': data.queue_depth,
            'queueStreamLen': data.stream_length,
            'queueLag': data.consumer_lag,
            'queuePending': data.pending,
            'queueDlq': data.dlq_size,
        };
        Object.entries(mapping).forEach(([id, value]) => {
            const el = document.getElementById(id);
            if (el) el.textContent = value !== null && value !== undefined ? value : '—';
        });
        const dlqEl = document.getElementById('queueDlq');
        if (dlqEl) dlqEl.classList.toggle('dlq-alert', (data.dlq_size || 0) > 0);
    } catch (error) {
        console.error('Failed to load queue metrics:', error);
    }
}

export async function loadDecisions() {
    const list = document.getElementById('decisionsList');
    if (!list) return;
    try {
        const response = await apiFetch('/soar/shuffle/decisions?limit=50');
        if (!response.ok) {
            list.innerHTML = `<span class="muted decision-error">Decisions unavailable (HTTP ${response.status})</span>` +
                ` <button class="btn-mini" data-action="loadDecisions">Retry</button>`;  // P36
            return;
        }
        const data = await response.json();
        allExecs = data.executions || [];
        renderAnalytics(allExecs);
        renderDecisions(list, applyFilters(allExecs));
        markUpdated('pipelineCard');
        heartbeat();
    } catch (error) {
        console.error('Failed to load decisions:', error);
        list.innerHTML = '<span class="muted decision-error">Decisions unavailable (network)</span>' +
            ' <button class="btn-mini" data-action="loadDecisions">Retry</button>';  // P36
    }
}

// P15 distribution + P16 score histogram above the feed.
function renderAnalytics(execs) {
    const box = document.getElementById('decisionAnalytics');
    if (!box) return;
    const verdicts = {};
    for (const e of execs) {
        const v = (e.decision || {}).verdict || 'unknown';
        verdicts[v] = (verdicts[v] || 0) + 1;
    }
    const dist = Object.entries(verdicts).map(([key, count]) => ({key, count}));
    const scores = execs.map(e => (e.decision || {}).score).filter(s => typeof s === 'number');
    box.innerHTML =
        // P2: collapsible, persisted analytics sections.
        `<details class="coll" id="collDist" open><summary>Verdict Distribution</summary>` +
        distBars(dist, {malicious: '#ff6b6b', suspicious: '#f7b955',
                        benign: '#3ddc84', unknown: '#8899aa'}) + `</details>` +
        `<details class="coll" id="collHist" open><summary>Score Histogram</summary>` +
        scoreHistogram(scores) + `</details>`;
    restoreCollapses(box);
    // P9: verdict bar click → drill-down into the filtered feed.
    box.querySelectorAll('.dist-row').forEach((row, i) => {
        row.setAttribute('role', 'button');
        row.tabIndex = 0;
        const activate = () => correlate('verdict', dist[i].key);
        row.addEventListener('click', activate);
        row.addEventListener('keydown', (ev) => {
            if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); activate(); }
        });
    });
}

function parseFactor(f) {
    // Payloads mix "webhook.severity=3(+60)", "=3(60)" and "mitre +10";
    // the sign is optional inside parens but required bare (else "T1486"
    // would fake +1486 points).
    const m = String(f).match(/^(.*?)(?:\(([+-]?\d+)\)|([+-]\d+))\s*$/);
    return m ? {factor: m[1].trim(), points: Number(m[2] ?? m[3])}
             : {factor: String(f), points: 0};
}

function renderDecisions(list, executions) {
    if (!executions.length) {
        list.innerHTML = '<div class="empty-state"><span class="es-icon">🛡️</span>' +  // P37
            'No decisions match — all systems operating normally</div>';
        return;
    }
    list.innerHTML = executions.map(exec => {
        const d = exec.decision || {};
        const verdict = d.verdict || 'pending';
        const score = d.score !== undefined ? d.score : '—';
        const action = d.decision || '—';
        const factors = Array.isArray(d.factors) && d.factors.length
            ? `<div class="decision-factors">${scoreBreakdown(d.factors.map(parseFactor))}</div>`
            : '';
        const id8 = (exec.execution_id || '').slice(0, 8);
        const status = (exec.status || 'unknown').toLowerCase();
        const ts = fmtTs(exec.started_at || exec.completed_at);
        return `<div class="decision-row decision-link" data-exec="${escapeHtml(exec.execution_id || '')}" title="${escapeHtml(exec.execution_id || '')}" role="button" tabindex="0">
            <span class="decision-id" title="${escapeHtml(exec.workflow_name || '')}">${escapeHtml(id8)}</span>
            <span class="decision-ts">${escapeHtml(ts)}</span>
            <span class="decision-status status-${escapeHtml(status)}">${escapeHtml(status)}</span>
            <span class="decision-score">${escapeHtml(String(score))}</span>
            <span class="decision-verdict verdict-${escapeHtml(verdict)}">${escapeHtml(verdict)}</span>
            <span class="decision-action">${escapeHtml(action)}</span>
            ${factors}
        </div>`;
    }).join('') + (executions.length >= shown
        ? `<button class="btn-mini" data-action="loadMoreDecisions">Load more (${allExecs.length - shown} remaining)</button>`
        : '');

    // Rows open the execution detail drawer + hash deep-link
    // (keydown + Space: role=button requires both, keypress is deprecated)
    list.querySelectorAll('.decision-link').forEach(row => {
        row.addEventListener('click', () => {
            openExecModal(row.dataset.exec);
            recordSystemEvent('Decision inspected');  // onboarding step
        });
        row.addEventListener('keydown', e => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                openExecModal(row.dataset.exec);
            }
        });
    });
}

// P8 completion: FILTER events from other panels (MITRE/host clicks in Ops)
// also narrow the decision feed — correlate searches+pipeline+timeline.
import('../events.js').then(({on, CHANNELS}) => {
    on(CHANNELS.FILTER, (d) => {
        const q = document.getElementById('decFilterQ');
        if (!q || !d?.value) return;
        if (d.kind === 'mitre' || d.kind === 'host') {
            q.value = d.value;
            filterDecisions();
        }
    });
}).catch(() => {});
