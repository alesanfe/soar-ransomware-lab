// Execution detail drawer (WEB-DETAIL-001) + explainability (P22-P26).

import {state} from './state.js';
import {apiFetch, escapeHtml, fmtTs, showMessage} from './util.js';
import {scoreBreakdown} from './charts.js';
import {focusTrap} from './ux.js';

let releaseTrap = null;

function shuffleBase() {
    const link = state.serviceLinks && state.serviceLinks['shuffle-frontend'];
    if (link) return `${link.scheme}://${window.location.hostname}:${link.port}`;
    return `${window.location.protocol}//${window.location.hostname}:8079`;
}

export async function openExecModal(execId) {
    if (!execId) return;
    state.currentExecId = execId;
    const modal = document.getElementById('execModal');
    const body = document.getElementById('execModalBody');
    const title = document.getElementById('execModalTitle');
    const link = document.getElementById('execShuffleLink');
    title.textContent = `Execution ${execId.slice(0, 8)}…`;
    link.href = `${shuffleBase()}/workflows?execution_id=${encodeURIComponent(execId)}`;
    body.innerHTML = '<div class="skeleton" aria-busy="true"></div>';
    modal.style.display = 'flex';
    history.replaceState(null, '', `#exec=${encodeURIComponent(execId)}`);
    releaseTrap = focusTrap(modal);  // P43

    try {
        const response = await apiFetch(
            `/soar/shuffle/executions/${encodeURIComponent(execId)}/decision`
        );
        if (!response.ok) {
            body.innerHTML = `<span class="muted decision-error">Detail unavailable (HTTP ${response.status})</span>`;
            return;
        }
        const rec = await response.json();
        body.innerHTML = renderExecDetail(rec);
        // Node-timings drill-down: which workflow node ate the latency.
        import('./panels/admin.js').then((m) => m.loadNodeTimings(execId)).then((html) => {
            if (html && state.currentExecId === execId) body.insertAdjacentHTML('beforeend', html);
        }).catch(() => {});
    } catch (e) {
        body.innerHTML = '<span class="muted decision-error">Detail unavailable (network)</span>';
    }
}

function parseFactor(f) {
    // "(+60)", "(60)" and " +10" formats all appear in factor strings.
    const m = String(f).match(/^(.*?)(?:\(([+-]?\d+)\)|([+-]\d+))\s*$/);
    return m ? {factor: m[1].trim(), points: Number(m[2] ?? m[3])} : {factor: String(f), points: 0};
}

// P24 — evaluation timeline reconstructed from the record fields.
function evalTimeline(rec, d) {
    const steps = [
        ['Alert received', rec.started_at],
        ['Rules matched', d.factors?.length ? rec.started_at : null],
        ['Risk calculated', d.score !== undefined ? rec.started_at : null],
        ['Action selected', d.decision ? rec.started_at : null],
        ['Execution started', rec.started_at],
        ['Execution ended', rec.completed_at],
    ];
    return `<ol class="eval-timeline">` + steps.map(([label, ts]) =>
        `<li class="${ts ? 'done' : 'skip'}"><span class="et-label">${label}</span>` +
        `<span class="et-ts">${ts ? escapeHtml(fmtTs(ts)) : '—'}</span></li>`
    ).join('') + '</ol>';
}

// P25 — confidence derived from score distance to the 50 decision boundary.
function confidence(d) {
    if (typeof d.score !== 'number') return null;
    return Math.min(99, Math.round(50 + Math.abs(d.score - 50)));
}

// P26 — why the verdict wasn't harsher.
function whyNot(d) {
    if (d.verdict === 'malicious') return '';
    const reasons = [];
    const factors = (d.factors || []).join(' ').toLowerCase();
    if (!factors.includes('reputation') && !factors.includes('known')) {
        reasons.push('source reputation unknown');
    }
    if (typeof d.score === 'number' && d.score < 80) {
        reasons.push(`score ${d.score} below malicious threshold (80)`);
    }
    if (!factors.includes('critical')) reasons.push('no critical-severity factor matched');
    if (!reasons.length) reasons.push('insufficient corroborating evidence');
    return `<div class="why-not"><strong>Not marked malicious because:</strong><ul>` +
        reasons.map(r => `<li>${escapeHtml(r)}</li>`).join('') + '</ul></div>';
}

function renderExecDetail(rec) {
    const d = rec.decision || {};
    const kv = (k, v) => `<div class="exec-kv"><span>${escapeHtml(k)}</span><span>${escapeHtml(String(v ?? '—'))}</span></div>`;
    const factors = Array.isArray(d.factors) && d.factors.length
        ? scoreBreakdown(d.factors.map(parseFactor))  // P22 bars, not bullets
        : '<span class="muted">—</span>';
    const conf = confidence(d);
    const result = rec.result ? escapeHtml(JSON.stringify(rec.result, null, 2)) : null;
    return `
        ${kv('execution_id', rec.execution_id)}
        ${kv('workflow', rec.workflow_name || rec.workflow_id)}
        ${kv('status', rec.status)}
        ${kv('verdict', d.verdict)}
        ${kv('score', d.score)}
        ${conf ? `<div class="exec-kv"><span>confidence</span><span>${conf}%</span></div>` : ''}
        ${kv('decision', d.decision)}
        <h4>Evaluation timeline</h4>${evalTimeline(rec, d)}
        <h4>Score explanation</h4>${factors}
        ${whyNot(d)}
        ${result ? `<h4>Result</h4><pre class="exec-result">${result}</pre>` : ''}`;
}

export function closeExecModal() {
    const modal = document.getElementById('execModal');
    if (!modal || modal.style.display === 'none') return;
    modal.style.display = 'none';
    state.currentExecId = null;
    // Drop only the exec hash — keep pathname AND any query string.
    history.replaceState(null, '', window.location.pathname + window.location.search);
    if (releaseTrap) { releaseTrap(); releaseTrap = null; }
}

// Modal keyboard support: Escape closes (WEB-A11Y-001).
document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeExecModal();
});

export function copyExecId() {
    if (!state.currentExecId) return;
    navigator.clipboard.writeText(state.currentExecId).then(
        () => showMessage('Execution ID copied', 'success'),
        () => showMessage('Copy failed', 'error')
    );
}
