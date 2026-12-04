// Test job engine panel (JOBS-001): replaces the old synchronous run
// call that the 60 s proxy timeout killed. Now: enqueue a job, poll its
// state + incremental output, cancel mid-run, browse history — the HTTP
// request is never held open.

import {telemetry} from '../telemetry.js';
import {apiFetch, escapeHtml, fmtTs, showMessage} from '../util.js';

const TERMINAL = new Set(['COMPLETED', 'FAILED', 'CANCELLED', 'TIMEOUT', 'INTERRUPTED']);
let pollTimer = null;
let activeJobId = null;

export async function runTests(suite) {
    if (!suite) {
        showMessage('No test suite selected', 'error');
        return;
    }
    try {
        const response = await apiFetch('/v1/tests/jobs', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({suite}),
        });
        if (response.ok) {
            const job = await response.json();
            showMessage(`Job ${job.id} queued (${suite})`, 'success');
            activeJobId = job.id;
            renderJobDetail(job);
            armPoll();
            loadJobHistory();
        } else if (response.status === 429) {
            showMessage('Rate-limited — retry in a few seconds', 'error');
        } else if (response.status !== 401) {
            const text = await response.text();
            throw new Error(text.slice(0, 200) || `HTTP ${response.status}`);
        }
    } catch (error) {
        showMessage('Failed to enqueue test job: ' + error.message, 'error');
    }
}

export async function cancelJob() {
    if (!activeJobId) return;
    try {
        const response = await apiFetch(`/v1/tests/jobs/${activeJobId}/cancel`, {method: 'POST'});
        if (response.ok) {
            showMessage(`Job ${activeJobId} cancelled`, 'success');
            refreshJob();
        } else {
            showMessage(`Cancel failed (HTTP ${response.status})`, 'error');
        }
    } catch {
        showMessage('Cancel failed (network)', 'error');
    }
}

export async function retryJob() {
    if (!activeJobId) return;
    try {
        const response = await apiFetch(`/v1/tests/jobs/${activeJobId}/retry`, {method: 'POST'});
        if (response.ok) {
            const job = await response.json();
            showMessage(`Retry queued as ${job.id}`, 'success');
            activeJobId = job.id;
            renderJobDetail(job);
            armPoll();
        } else {
            showMessage(`Retry failed (HTTP ${response.status})`, 'error');
        }
    } catch {
        showMessage('Retry failed (network)', 'error');
    }
}

export function downloadJunit() {
    if (!activeJobId) return;
    window.open(`/api/v1/tests/jobs/${activeJobId}/junit`, '_blank');
}

export function exportJob() {
    if (!activeJobId) return;
    window.open(`/api/v1/tests/jobs/${activeJobId}/export?fmt=json`, '_blank');
}

export async function loadTestAlerts() {
    const box = document.getElementById('testAlerts');
    if (!box) return;
    try {
        const r = await apiFetch('/v1/tests/alerts');
        if (!r.ok) { box.textContent = `Alerts unavailable (HTTP ${r.status})`; return; }
        const d = await r.json();
        const alerts = d.alerts || [];
        box.innerHTML = alerts.length
            ? alerts.map(a => `<div class="decision-row"><span class="job-status status-err">${escapeHtml(a.kind)}</span><span>${escapeHtml(a.suite)}</span><span class="muted">${escapeHtml(a.detail)}</span></div>`).join('')
            : '<span class="muted">No coverage/regression alerts</span>';
    } catch {
        box.textContent = 'Alerts unavailable (network)';
    }
}

export async function rerunFailed() {
    if (!activeJobId) return;
    try {
        const response = await apiFetch(`/v1/tests/jobs/${activeJobId}/rerun-failed`, {method: 'POST'});
        if (response.ok) {
            const job = await response.json();
            showMessage(`Rerunning ${job.failed_nodeids?.length || ''} failed tests as ${job.id}`, 'success');
            activeJobId = job.id;
            renderJobDetail(job);
            armPoll();
        } else if (response.status === 404) {
            showMessage('No failed tests recorded for this job', 'error');
        } else {
            showMessage(`Rerun failed (HTTP ${response.status})`, 'error');
        }
    } catch {
        showMessage('Rerun failed (network)', 'error');
    }
}

function armPoll() {
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(refreshJob, 3000);
}

export function stopJobPoll() {
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
}

async function refreshJob() {
    if (!activeJobId) { stopJobPoll(); return; }
    try {
        const [jobRes, outRes] = await Promise.all([
            apiFetch(`/v1/tests/jobs/${activeJobId}`),
            apiFetch(`/v1/tests/jobs/${activeJobId}/output?tail=300`),
        ]);
        if (!jobRes.ok) return;
        const job = await jobRes.json();
        if (outRes.ok) {
            const out = await outRes.json();
            job.output = out.output;
        }
        renderJobDetail(job);
        if (TERMINAL.has(job.status)) {
            stopJobPoll();
            updateCoverageCard(job);
            loadJobHistory();
            telemetry('job_finished', `job ${job.id} → ${job.status}`,
                {suite: job.suite, duration: job.duration, executed: job.executed});
        }
    } catch { /* transient — next tick retries */ }
}

const STATUS_CLASS = {
    QUEUED: 'status-queued', STARTING: 'status-queued', RUNNING: 'status-running',
    FINISHING: 'status-running', COMPLETED: 'status-ok', FAILED: 'status-err',
    TIMEOUT: 'status-err', CANCELLED: 'status-muted', INTERRUPTED: 'status-err',
};

function renderJobDetail(job) {
    const box = document.getElementById('testResults');
    if (!box) return;
    box.style.display = 'block';
    const status = document.getElementById('jobStatus');
    if (status) {
        status.textContent = `${job.status} — ${job.suite} (${job.id})`;
        status.className = `job-status ${STATUS_CLASS[job.status] || ''}`;
    }
    const progress = document.getElementById('jobProgress');
    if (progress) {
        progress.textContent = job.status === 'QUEUED'
            ? `queue position ${job.position}`
            : `${job.executed} tests observed`;
    }
    const cancel = document.getElementById('jobCancelBtn');
    if (cancel) cancel.style.display = TERMINAL.has(job.status) ? 'none' : 'inline-block';
    const retry = document.getElementById('jobRetryBtn');
    if (retry) retry.style.display = TERMINAL.has(job.status) ? 'inline-block' : 'none';
    const junit = document.getElementById('jobJunitBtn');
    if (junit) {
        junit.style.display = TERMINAL.has(job.status) && job.junit_path ? 'inline-block' : 'none';
    }
    const ex = document.getElementById('jobExportBtn');
    if (ex) ex.style.display = TERMINAL.has(job.status) ? 'inline-block' : 'none';
    const rerun = document.getElementById('jobRerunBtn');
    if (rerun) {
        rerun.style.display = TERMINAL.has(job.status) && (job.failed_nodeids || []).length
            ? 'inline-block' : 'none';
    }
    const output = document.getElementById('resultsOutput');
    if (output && job.output !== undefined) output.textContent = job.output || '(waiting for output…)';
    if (job.finished_at !== null && TERMINAL.has(job.status)) {
        const dur = job.duration != null ? ` — ${job.duration.toFixed(1)}s` : '';
        const err = job.error ? ` — ${job.error}` : '';
        if (status) status.textContent += ` exit ${job.exit_code}${dur}${err}`;
    }
}

function updateCoverageCard(job) {
    const el = document.getElementById('lastRunTime');
    if (el) el.textContent = fmtTs(job.finished_at);
    const cat = document.getElementById('lastTestCategory');
    if (cat) cat.textContent = job.suite;
    const dur = document.getElementById('lastTestDuration');
    if (dur) dur.textContent = job.duration != null ? `${job.duration.toFixed(1)}s` : '—';
    // Parse pytest summary for passed/failed/skipped + coverage.
    const out = job.output || '';
    const p = out.match(/(\d+) passed/), f = out.match(/(\d+) failed/),
        s = out.match(/(\d+) skipped/), c = out.match(/TOTAL.*?(\d+)%/);
    const set = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
    set('passedCount', p ? p[1] : '0');
    set('failedCount', f ? f[1] : '0');
    set('skippedCount', s ? s[1] : '0');
    if (c) { set('testCoverage', `${c[1]}%`); set('coveragePercent', `${c[1]}%`); }
}

export async function loadJobHistory() {
    const list = document.getElementById('jobHistory');
    if (!list) return;
    try {
        const response = await apiFetch('/v1/tests/jobs?limit=20');
        if (!response.ok) return;
        const data = await response.json();
        const jobs = data.jobs || [];
        if (!jobs.length) {
            list.innerHTML = '<span class="muted">No jobs yet</span>';
            return;
        }
        list.innerHTML = jobs.map((j) => {
            const cls = STATUS_CLASS[j.status] || '';
            const dur = j.duration != null ? `${j.duration.toFixed(0)}s` : '—';
            const retry = j.retried_from ? ` ↻${j.retried_from.slice(0, 6)}` : '';
            return `<div class="decision-row job-row" data-action="viewJob" data-job-id="${escapeHtml(j.id)}" role="button" tabindex="0">
                <span class="decision-id">${escapeHtml(j.id)}${escapeHtml(retry)}</span>
                <span class="job-status ${cls}">${escapeHtml(j.status)}</span>
                <span>${escapeHtml(j.suite)}</span>
                <span class="muted">${j.executed} tests</span>
                <span class="muted">${dur}</span>
                <span class="muted">${fmtTs(j.created_at)}</span>
            </div>`;
        }).join('');
    } catch { /* history is best-effort */ }
}

export async function viewJob(jobId) {
    if (!jobId) return;
    activeJobId = jobId;
    try {
        const [jobRes, outRes] = await Promise.all([
            apiFetch(`/v1/tests/jobs/${jobId}`),
            apiFetch(`/v1/tests/jobs/${jobId}/output?tail=300`),
        ]);
        if (!jobRes.ok) { showMessage('Job not found', 'error'); return; }
        const job = await jobRes.json();
        if (outRes.ok) job.output = (await outRes.json()).output;
        renderJobDetail(job);
        if (!TERMINAL.has(job.status)) armPoll(); else stopJobPoll();
        document.getElementById('testResults')?.scrollIntoView({behavior: 'smooth'});
    } catch {
        showMessage('Failed to load job', 'error');
    }
}
