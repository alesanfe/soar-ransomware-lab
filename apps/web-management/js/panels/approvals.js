// Containment approvals (EPIC workflow gap): pending contain/isolate
// decisions that require an operator decision — GET /v1/contain/approvals,
// POST /v1/contain/{id}/approve|reject. Without this panel the approval
// workflow was API-only and the console could not complete it.

import {apiFetch, escapeHtml, fmtTs, showMessage} from '../util.js';
import {markUpdated, recordSystemEvent, updateApprovalBadge} from '../ux.js';

export async function loadApprovals() {
    const box = document.getElementById('approvalsList');
    if (!box) return;
    try {
        const r = await apiFetch('/v1/contain/approvals');
        if (!r.ok) { box.innerHTML = `<span class="muted">HTTP ${r.status}</span>`; return; }
        const d = await r.json();
        const items = d.pending || d.approvals || [];
        render(box, items);
        updateApprovalBadge(items.length);
        markUpdated('approvalsCard');
    } catch {
        box.innerHTML = '<span class="muted">Approvals unavailable (network)</span>';
    }
}

function render(box, items) {
    if (!items.length) {
        box.innerHTML = '<div class="empty-state"><span class="es-icon">✅</span>' +
            '<div>No pending approvals<div class="muted">All containment actions are decided</div></div></div>';
        return;
    }
    box.innerHTML = items.map((a) => {
        const id = a.id || a.approval_id || '';
        const action = a.action || a.containment_action || 'contain';
        const target = a.host || a.hostname || a.target || a.alert_id || '—';
        const why = a.reason || a.verdict || '';
        return `<div class="decision-row appr-row">
            <div class="appr-info">
                <strong>${escapeHtml(action)}</strong> → ${escapeHtml(String(target))}
                <div class="muted">${escapeHtml(String(why))} · ${escapeHtml(fmtTs(a.created_at || a.requested_at))}</div>
            </div>
            <div class="appr-btns">
                <button class="btn-mini btn-ok" data-action="approveContain" data-appr="${escapeHtml(id)}">✓ Approve</button>
                <button class="btn-mini btn-warn" data-action="rejectContain" data-appr="${escapeHtml(id)}">✕ Reject</button>
            </div>
        </div>`;
    }).join('');
}

async function decide(id, verdict) {
    if (!id) return;
    // C1.7: every containment decision carries a mandatory justification —
    // the API rejects reason-less calls, and the audit trail records it.
    const reason = prompt(`Justification for ${verdict} (required, recorded in audit):`);
    if (reason === null) return;
    if (reason.trim().length < 4) {
        showMessage('Justification required (min 4 characters)', 'error');
        return;
    }
    try {
        const r = await apiFetch(
            `/v1/contain/${encodeURIComponent(id)}/${verdict}?reason=${encodeURIComponent(reason.trim())}`,
            {method: 'POST'});
        if (r.ok) {
            showMessage(`Containment ${verdict}d`, 'success');
            recordSystemEvent(`Containment ${verdict}d (${id.slice(0, 8)})`);
            loadApprovals();
        } else {
            const t = await r.text();
            showMessage(`${verdict} failed: ${t.slice(0, 100) || r.status}`, 'error');
        }
    } catch {
        showMessage(`${verdict} failed (network)`, 'error');
    }
}

export function approveContain(id) { decide(id, 'approve'); }
export function rejectContain(id) { decide(id, 'reject'); }
