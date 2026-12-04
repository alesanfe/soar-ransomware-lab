/**
 * UX polish module (Ola 6): freshness badges, heartbeat, WS status dot,
 * user chip, build version, command palette, keyboard shortcuts, guided
 * tour, focus trap, wallboard mode, favorites and shareable views.
 */

import {escapeHtml} from './util.js';
import {CHANNELS, emit, on} from './events.js';

// ---- P5/P6/P7 freshness -------------------------------------------------

const lastUpdate = new Map();  // panelId -> ts

/** Mark a panel as freshly updated; renders its "Updated Xs ago" tag. */
export function markUpdated(panelId) {
    lastUpdate.set(panelId, Date.now());
    emit(CHANNELS.TELEMETRY, {kind: 'freshness', panel: panelId});
    renderFreshness();
}

/** Every 5s re-render age tags + the global freshness badge. */
export function startFreshnessClock() {
    setInterval(renderFreshness, 5000);
    renderFreshness();
}

function ageClass(ms) {
    if (ms > 180000) return 'dead';
    if (ms > 45000) return 'stale';
    return '';
}

function renderFreshness() {
    if (!lastUpdate.size) return;
    let worst = 0;
    for (const [id, ts] of lastUpdate) {
        const age = Date.now() - ts;
        if (age > worst) worst = age;
        const el = document.getElementById(id);
        if (!el) continue;
        let tag = el.querySelector(':scope > h3 .updated-tag, :scope .updated-tag');
        const head = el.querySelector('h3, h2');
        if (!tag && head) {
            tag = document.createElement('span');
            tag.className = 'updated-tag';
            head.appendChild(tag);
        }
        if (tag) {
            tag.textContent = ` · ${Math.max(1, Math.round(age / 1000))}s ago`;
            tag.className = `updated-tag ${ageClass(age)}`.trim();
        }
    }
    const badge = document.getElementById('freshBadge');
    if (badge && worst) {
        const s = Math.round(worst / 1000);
        badge.textContent = s <= 45 ? 'LIVE' : `${s}s old`;
        badge.className = `fresh-badge ${ageClass(worst)}`.trim();
    }
}

// ---- P8/P9 WS status + heartbeat ---------------------------------------

/** Update the header WS dot + heartbeat timestamp. */
export function wsStatus(state) {  // 'on' | 'off' | 'warn'
    const dot = document.getElementById('wsDot');
    if (dot) {
        dot.className = `ws-dot ${state === 'on' ? '' : state}`;
        dot.title = `WebSocket ${state === 'on' ? 'connected' : state === 'warn' ? 'reconnecting' : 'disconnected'}`;
    }
}
export function heartbeat() {
    const hb = document.getElementById('hbBadge');
    if (hb) hb.textContent = `last event ${new Date().toTimeString().slice(0, 8)}`;
}

// ---- P4 user chip -------------------------------------------------------

export function renderUserChip() {
    const chip = document.getElementById('userChip');
    const token = sessionStorage.getItem('auth_token');
    if (!chip || !token) return;
    try {
        const p = JSON.parse(atob(token.split('.')[1]));
        chip.textContent = `${p.sub || 'user'} · ${p.role || 'viewer'}`;
        chip.style.display = 'inline-block';
    } catch { /* malformed token → hide */ }
}

// ---- P56/P57 version ----------------------------------------------------

export function renderVersion() {
    const v = document.getElementById('verBadge');
    if (v) v.textContent = `v1.6.0 · ${new Date(document.lastModified).toISOString().slice(0, 7)}`;
}

// ---- P59 command palette ------------------------------------------------

const CMDS = [
    ['Go to Overview', 'g o', () => go('sec-overview')],
    ['Go to Pipeline', 'g p', () => go('sec-pipeline')],
    ['Go to Services', 'g s', () => go('sec-services')],
    ['Go to Tests / Jobs', 'g t', () => go('sec-tests')],
    ['Go to Ops Center', 'g o p', () => go('sec-ops')],
    ['Go to Logs', 'g l', () => go('sec-logs')],
    ['Go to Backups', 'g b', () => go('sec-backups')],
    ['Refresh all panels', 'r', () => emit(CHANNELS.SECTION_CHANGE, {refresh: true})],
    ['Search alerts', '/', () => { go('sec-ops'); document.getElementById('alertSearchQ')?.focus(); }],
    ['Run smoke tests', 't s', () => import('./panels/jobs.js').then(m => m.runTests('smoke'))],
    ['Backup now', 'b n', () => import('./panels/backups.js').then(m => m.createBackup())],
    ['Toggle wallboard', 'w', () => toggleWallboard()],
    ['Toggle theme', 't t', () => document.getElementById('themeToggle')?.click()],
    ['Export decisions', 'e d', () => import('./panels/pipeline.js').then(m => m.exportDecision())],
    ['Diagnose DLQ', 'd d', () => import('./panels/dlq.js').then(m => m.diagnoseDlq())],
    ['Activity log', 'a l', () => showActivityLog()],
    ['Load SLOs', 's l', () => { go('sec-ops'); import('./panels/admin.js').then(m => m.loadSlo()); }],
];

function go(id) {
    document.getElementById(id)?.scrollIntoView({behavior: 'smooth'});
}

export function initCmdk() {
    const box = document.getElementById('cmdk');
    const input = document.getElementById('cmdkInput');
    const list = document.getElementById('cmdkList');
    if (!box || !input || !list) return;
    let sel = 0;
    const render = (q = '') => {
        const items = CMDS.filter(([n]) => n.toLowerCase().includes(q.toLowerCase()));
        list.innerHTML = items.map(([n, h], i) =>
            `<div class="cmdk-item ${i === sel ? 'sel' : ''}" role="option" data-i="${i}">
                <span>${escapeHtml(n)}</span><span class="ck-hint">${escapeHtml(h)}</span></div>`
        ).join('');
        return items;
    };
    let items = [];
    const open = () => { box.hidden = false; sel = 0; items = render(); input.value = ''; input.focus(); };
    const close = () => { box.hidden = true; };
    input.addEventListener('input', () => { sel = 0; items = render(input.value); });
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') close();
        if (e.key === 'ArrowDown') { sel = Math.min(sel + 1, items.length - 1); render(input.value); }
        if (e.key === 'ArrowUp') { sel = Math.max(sel - 1, 0); render(input.value); }
        if (e.key === 'Enter' && items[sel]) { items[sel][2](); close(); }
    });
    list.addEventListener('click', (e) => {
        const it = e.target.closest('.cmdk-item');
        if (it) { items[Number(it.dataset.i)][2](); close(); }
    });
    return {open, close};
}

// ---- P64 keyboard shortcuts ----------------------------------------------

export function initShortcuts(cmdk) {
    let pending = false;
    const SEQ = {o: 'sec-overview', p: 'sec-pipeline', s: 'sec-services',
                 t: 'sec-tests', l: 'sec-logs', b: 'sec-backups'};
    document.addEventListener('keydown', (e) => {
        if (e.target.matches('input, textarea, select')) return;
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') { e.preventDefault(); cmdk.open(); return; }
        if (e.key === 'g') { pending = true; setTimeout(() => pending = false, 800); return; }
        if (pending && SEQ[e.key]) { go(SEQ[e.key]); pending = false; return; }
        pending = false;
        // P12: global one-key shortcuts.
        if (e.key === '/') {
            e.preventDefault();
            go('sec-ops');
            document.getElementById('alertSearchQ')?.focus();
        } else if (e.key === 'r') {
            emit(CHANNELS.SECTION_CHANGE, {refresh: true});
        } else if (e.key === 'w') {
            toggleWallboard();
        } else if (e.key === 'j' || e.key === 'k') {
            triageMove(e.key === 'j' ? 1 : -1);
        } else if (e.key === 'Enter') {
            document.querySelector('.decision-row.triage-focus')?.click();
        } else if (e.key === 'a' || e.key === 'r') {
            triageDecide(e.key);
        } else if (e.key === '?') {
            openCtx('Keyboard shortcuts',
                '<ul class="kv-list"><li><b>g o/p/s/t/l/b</b> sections</li>' +
                '<li><b>/</b> search alerts</li><li><b>r</b> refresh</li>' +
                '<li><b>w</b> wallboard</li><li><b>j/k</b> navigate rows</li>' +
                '<li><b>Enter</b> open row · <b>a/r</b> approve/reject</li>' +
                '<li><b>Ctrl+K</b> command palette</li>' +
                '<li><b>Esc</b> close modal/panel</li></ul>');
        }
    });
    // 'r' refresh reuses the existing poll functions via a bus hook:
    on(CHANNELS.SECTION_CHANGE, (d) => {
        if (d?.refresh) {
            import('./lifecycle.js').then(m => m.startPeriodicUpdates?.());
        }
    });
}

// ---- P43 focus trap -------------------------------------------------------

/** Trap focus inside `el` until release() is called (P43). */
export function focusTrap(el) {
    const FOCUSABLE = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])';
    const prev = document.activeElement;
    const handler = (e) => {
        if (e.key !== 'Tab') return;
        const items = [...el.querySelectorAll(FOCUSABLE)].filter(i => !i.disabled);
        if (!items.length) return;
        const first = items[0], last = items[items.length - 1];
        if (e.shiftKey && document.activeElement === first) { last.focus(); e.preventDefault(); }
        else if (!e.shiftKey && document.activeElement === last) { first.focus(); e.preventDefault(); }
    };
    el.addEventListener('keydown', handler);
    el.querySelector(FOCUSABLE)?.focus();
    return () => { el.removeEventListener('keydown', handler); prev?.focus?.(); };
}

// ---- P63 wallboard ---------------------------------------------------------

export function toggleWallboard() {
    document.body.classList.toggle('wallboard');
}

// ---- P65 tour ---------------------------------------------------------------

export function initTour() {
    if (localStorage.getItem('tour_done')) return;
    const ov = document.getElementById('tourOverlay');
    if (!ov) return;
    ov.hidden = false;
    const release = focusTrap(ov);
    document.querySelector('[data-action="dismissTour"]')?.addEventListener('click', () => {
        ov.hidden = true;
        localStorage.setItem('tour_done', '1');
        release();
    }, {once: true});
}

// ---- P61 favorites / P62 share -----------------------------------------------

const FAV_KEY = 'soar:favorites';

/** Persist a named query/state to localStorage; returns the full set. */
export function saveFavorite(name, payload) {
    const favs = JSON.parse(localStorage.getItem(FAV_KEY) || '{}');
    favs[name] = payload;
    localStorage.setItem(FAV_KEY, JSON.stringify(favs));
    return favs;
}

export function listFavorites() {
    return JSON.parse(localStorage.getItem(FAV_KEY) || '{}');
}

/** Copy a shareable URL (deep-link) for the current view (P62). */
export async function shareView(fragment = location.hash.slice(1) || 'sec-overview') {
    const url = `${location.origin}${location.pathname}#${fragment}`;
    try {
        await navigator.clipboard.writeText(url);
    } catch {
        prompt('Share this view:', url);  // clipboard API unavailable fallback
    }
}

// ---- P47 screen-reader summary -------------------------------------------

/** One-line a11y digest: "4 services healthy, 1 warning, 0 critical". */
export function updateSrSummary(text) {
    const el = document.getElementById('srSummary');
    if (el) el.textContent = text;
}

// ---- P54/P55 console self-observability -----------------------------------

const apiLatencies = [];
let apiErrors = 0;
let apiCalls = 0;

/** Called by apiFetch instrumentation (see util.js patch). */
export function recordApiCall(ms, ok) {
    apiCalls += 1;
    if (!ok) apiErrors += 1;
    apiLatencies.push(ms);
    if (apiLatencies.length > 60) apiLatencies.shift();
    renderUiHealth();
}

export function renderUiHealth() {
    const el = document.getElementById('uiHealth');
    if (!el) return;
    const sorted = [...apiLatencies].sort((a, b) => a - b);
    const p50 = sorted.length ? Math.round(sorted[Math.floor(sorted.length / 2)]) : null;
    const errRate = apiCalls ? (100 * apiErrors / apiCalls) : 0;
    el.innerHTML =
        `<span>API p50 <strong>${p50 !== null ? p50 + 'ms' : '—'}</strong></span>` +
        `<span>error rate <strong>${errRate.toFixed(2)}%</strong></span>` +
        `<span>calls <strong>${apiCalls}</strong></span>`;
}

// ---- P58 changelog ---------------------------------------------------------

let changelogTrap = null;

export function openChangelog() {
    const m = document.getElementById('changelogModal');
    if (!m) return;
    m.hidden = false;
    changelogTrap = focusTrap(m);
}

export function closeChangelog() {
    const m = document.getElementById('changelogModal');
    if (!m) return;
    m.hidden = true;
    if (changelogTrap) { changelogTrap(); changelogTrap = null; }
}

// ---- P60 dashboard reorder --------------------------------------------------

const ORDER_KEY = 'soar:widget-order';

/** Drag-to-reorder cards inside .cards-grid; order persists per browser. */
export function initReorder() {
    const grid = document.querySelector('.cards-grid');
    if (!grid) return;
    const saved = JSON.parse(localStorage.getItem(ORDER_KEY) || '[]');
    if (saved.length) {
        for (const id of saved) {
            const el = grid.querySelector(`#${CSS.escape(id)}`);
            if (el) grid.appendChild(el);
        }
    }
    let dragging = null;
    grid.querySelectorAll('.card[id]').forEach(card => {
        card.draggable = true;
        card.addEventListener('dragstart', () => { dragging = card; });
        card.addEventListener('dragover', (e) => {
            e.preventDefault();
            if (dragging && dragging !== card) {
                const r = card.getBoundingClientRect();
                grid.insertBefore(dragging, e.clientY < r.top + r.height / 2 ? card : card.nextSibling);
            }
        });
        card.addEventListener('dragend', () => {
            dragging = null;
            const order = [...grid.querySelectorAll('.card[id]')].map(c => c.id);
            localStorage.setItem(ORDER_KEY, JSON.stringify(order));
        });
    });
}

// ---- P10 context panel (right drawer) -------------------------------------

let ctxTrap = null;

/** Open the Kibana-style right context panel with arbitrary content. */
export function openCtx(title, html) {
    const p = document.getElementById('ctxPanel');
    if (!p) return;
    document.getElementById('ctxTitle').textContent = title;
    document.getElementById('ctxBody').innerHTML = html;
    p.classList.add('open');
    p.setAttribute('aria-hidden', 'false');
    ctxTrap = focusTrap(p);
    emit(CHANNELS.CONTEXT, {title});
}

export function closeCtx() {
    const p = document.getElementById('ctxPanel');
    if (!p) return;
    p.classList.remove('open');
    p.setAttribute('aria-hidden', 'true');
    if (ctxTrap) { ctxTrap(); ctxTrap = null; }
}

// ---- P5 density modes ------------------------------------------------------

const DENSITY_KEY = 'soar:density';

/** Compact | Comfortable | Wallboard — row height, padding, card gaps. */
export function initDensity() {
    const sel = document.getElementById('densitySel');
    const apply = (v) => {
        document.body.classList.remove('d-compact', 'd-comfort');
        if (v === 'compact') document.body.classList.add('d-compact');
        if (v === 'comfort') document.body.classList.add('d-comfort');
        localStorage.setItem(DENSITY_KEY, v);
    };
    if (sel) {
        sel.value = localStorage.getItem(DENSITY_KEY) || 'comfort';
        sel.addEventListener('change', () => apply(sel.value));
    }
    apply(localStorage.getItem(DENSITY_KEY) || 'comfort');
}

// ---- P15 real high-contrast toggle -----------------------------------------

const HC_KEY = 'soar:high-contrast';

export function initContrast() {
    const btn = document.getElementById('hcToggle');
    const apply = (on) => {
        document.body.classList.toggle('hc', on);
        localStorage.setItem(HC_KEY, on ? '1' : '0');
        if (btn) btn.setAttribute('aria-pressed', String(on));
    };
    if (btn) btn.addEventListener('click', () => apply(!document.body.classList.contains('hc')));
    apply(localStorage.getItem(HC_KEY) === '1');
}

// ---- P23 theme: dark | light | socpro ---------------------------------------

const THEME_KEY = 'soar:theme-mode';

export function initThemeMode() {
    const sel = document.getElementById('themeSel');
    const apply = (v) => {
        document.body.classList.toggle('socpro', v === 'socpro');
        localStorage.setItem(THEME_KEY, v);
        // Legacy light theme toggle stays compatible: socpro implies dark.
        if (v === 'socpro') document.body.classList.remove('light-theme');
    };
    if (sel) {
        sel.value = localStorage.getItem(THEME_KEY) || 'dark';
        sel.addEventListener('change', () => apply(sel.value));
    }
    apply(localStorage.getItem(THEME_KEY) || 'dark');
}

// ---- P22 global system timeline ---------------------------------------------

const TL_KEY = 'soar:sys-timeline';
// localStorage (not session): the operator timeline must survive tab reload
// and new tabs — it's an audit trail, not per-tab state.
let sysEvents = JSON.parse(localStorage.getItem(TL_KEY) || '[]');

/** Push a human-readable system event into the overview timeline. */
export function recordSystemEvent(text) {
    sysEvents.unshift({ts: Date.now(), text});
    sysEvents = sysEvents.slice(0, 50);
    localStorage.setItem(TL_KEY, JSON.stringify(sysEvents));
    renderSysTimeline();
    emit(CHANNELS.SYSTEM_EVENT, {text});  // feeds onboarding checklist
}

export function renderSysTimeline() {
    const el = document.getElementById('sysTimeline');
    if (!el) return;
    if (!sysEvents.length) {
        el.innerHTML = '<span class="muted">No system events yet</span>';
        return;
    }
    el.innerHTML = sysEvents.slice(0, 8).map(e =>
        `<div class="sys-event"><span class="sys-ts">${new Date(e.ts).toTimeString().slice(0, 8)}</span>` +
        `<span>${escapeHtml(e.text)}</span></div>`
    ).join('');
}

// ---- Approval badge: pending containments must be visible from anywhere ----

export function updateApprovalBadge(count) {
    const badge = document.getElementById('navOpsBadge');
    if (!badge) return;
    badge.hidden = !count;
    badge.textContent = count > 9 ? '9+' : String(count);
    badge.title = `${count} pending containment approval${count === 1 ? '' : 's'}`;
}

// ---- Toast history: transient showMessage → auditable activity log ----------

const TOAST_KEY = 'soar:toast-hist';
let toastHist = JSON.parse(sessionStorage.getItem(TOAST_KEY) || '[]');

/** Called by util.showMessage — keeps the last 30 toasts for the activity log. */
export function recordToast(message, type) {
    toastHist.unshift({ts: Date.now(), message: String(message), type: type || 'info'});
    toastHist = toastHist.slice(0, 30);
    sessionStorage.setItem(TOAST_KEY, JSON.stringify(toastHist));
}

export function showActivityLog() {
    const rows = toastHist.length ? toastHist.map(t =>
        `<div class="sys-event"><span class="sys-ts">${new Date(t.ts).toTimeString().slice(0, 8)}</span>` +
        `<span class="text-${escapeHtml(t.type)}">${escapeHtml(t.message)}</span></div>`
    ).join('') : '<span class="muted">No activity yet</span>';
    openCtx('Activity log', rows);
}

// ---- Auto-refresh selector -------------------------------------------------

const REFRESH_KEY = 'soar:refresh-ms';

export function initRefreshSelector() {
    const sel = document.getElementById('refreshSel');
    if (!sel) return;
    sel.value = localStorage.getItem(REFRESH_KEY) || '';
    sel.addEventListener('change', () => {
        localStorage.setItem(REFRESH_KEY, sel.value);
        import('./lifecycle.js').then(m => m.setRefreshMs?.(sel.value ? Number(sel.value) : 0));
        recordSystemEvent(`Auto-refresh ${sel.value ? `${sel.value / 1000}s` : 'off'}`);
    });
    // Apply the persisted choice on boot.
    const saved = localStorage.getItem(REFRESH_KEY);
    if (saved !== null) {
        import('./lifecycle.js').then(m => m.setRefreshMs?.(Number(saved)));
    }
}

// ---- P2 collapsible analytics -----------------------------------------------

// <details class="coll"> are rendered dynamically — persistence uses a single
// delegated capture listener (toggle doesn't bubble but does capture), and
// panels call restoreCollapses() right after each innerHTML render.
let _collInit = false;
export function initCollapsibles() {
    if (_collInit) return;
    _collInit = true;
    document.addEventListener('toggle', (e) => {
        const el = e.target;
        if (el.matches?.('details.coll[id]')) {
            localStorage.setItem(`soar:collapse:${el.id}`, el.open ? '1' : '0');
        }
    }, true);
}

/** Apply persisted open-state to every details.coll inside `root`. */
export function restoreCollapses(root) {
    root.querySelectorAll?.('details.coll[id]').forEach((el) => {
        const saved = localStorage.getItem(`soar:collapse:${el.id}`);
        if (saved !== null) el.open = saved === '1';
    });
}

// ---- P20 onboarding checklist -------------------------------------------------

const CL_KEY = 'soar:onboarding';
const CL_STEPS = [
    ['sim', 'Run first simulation', () => go('sec-pipeline')],
    ['decision', 'Inspect a decision', () => go('sec-pipeline')],
    ['logs', 'Open live logs', () => go('sec-logs')],
];

export function initChecklist() {
    const done = JSON.parse(localStorage.getItem(CL_KEY) || '{}');
    if (CL_STEPS.every(([k]) => done[k])) return;  // finished — never nag again
    const box = document.getElementById('checklist');
    if (!box) return;
    const render = () => {
        const remaining = CL_STEPS.filter(([k]) => !done[k]);
        if (!remaining.length) { box.remove(); return; }
        box.innerHTML = '<h4>Getting started</h4>' + CL_STEPS.map(([k, label]) =>
            `<div class="cl-step ${done[k] ? 'done' : ''}" data-cl="${k}">` +
            `<span class="cl-check">${done[k] ? '✓' : '○'}</span> ${escapeHtml(label)}</div>`
        ).join('');
        box.querySelectorAll('.cl-step:not(.done)').forEach(s =>
            s.addEventListener('click', () => {
                const step = CL_STEPS.find(([k]) => k === s.dataset.cl);
                if (step) step[2]();
            }));
    };
    render();
    // Mark a step when its domain event happens (sim → any simulate, etc).
    on(CHANNELS.SYSTEM_EVENT, (d) => {
        const t = (d?.text || '').toLowerCase();
        for (const [k] of CL_STEPS) {
            if (!done[k] && t.includes(k === 'decision' ? 'decision' : k === 'sim' ? 'admitted' : 'log')) {
                done[k] = true;
            }
        }
        localStorage.setItem(CL_KEY, JSON.stringify(done));
        render();
    });
}

// Escape anywhere closes the context panel (P14 keyboard parity).
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        const p = document.getElementById('ctxPanel');
        if (p?.classList.contains('open')) closeCtx();
    }
});

// P22: feed job-lifecycle transitions into the global timeline.
on(CHANNELS.JOB_UPDATE, (d) => {
    if (d?.status) recordSystemEvent(`Test job ${String(d.status).toLowerCase()} (${d.suite || 'all'})`);
});

// ---- Triage keyboard navigation (j/k/Enter/a/r) ------------------------------
// Analyst speed: move a visible focus across .decision-row items in whatever
// list is on screen (pipeline feed, approvals, audit…), open with Enter and
// decide approvals with a/r without touching the mouse.

function triageRows() {
    // Rows in hidden sections must not steal j/k — offsetParent null == hidden.
    return [...document.querySelectorAll('.decision-row')].filter((r) => r.offsetParent);
}

export function triageMove(delta) {
    const rows = triageRows();
    if (!rows.length) return;
    const cur = rows.findIndex((r) => r.classList.contains('triage-focus'));
    const next = cur === -1 ? 0 : Math.min(rows.length - 1, Math.max(0, cur + delta));
    rows.forEach((r) => r.classList.remove('triage-focus'));
    rows[next].classList.add('triage-focus');
    rows[next].scrollIntoView({block: 'nearest'});
}

export function triageDecide(key) {
    const row = document.querySelector('.appr-row.triage-focus');
    if (!row) return;  // a/r only apply to approval rows
    row.querySelector(key === 'a' ? '[data-action="approveContain"]' : '[data-action="rejectContain"]')?.click();
}
