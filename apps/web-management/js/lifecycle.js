// Periodic refresh lifecycle (WEB-LIFECYCLE-001: interval handles are
// cleared before re-arming so repeated starts never stack timers).

import {loadKPIs, updateMetrics, updateServicesStatus, updateSoarHealth} from './panels/metrics.js';
import {loadAggregations, loadDlq} from './panels/dlq.js';
import {loadJobHistory} from './panels/jobs.js';
import {updatePipeline} from './panels/pipeline.js';
import {loadServiceLinks} from './panels/links.js';
import {stopLogs} from './panels/logs.js';
import {loadServiceDetail} from './panels/servicedetail.js';
import {routeHash} from './router.js';
import {state} from './state.js';
import {heartbeat, markUpdated, startFreshnessClock} from './ux.js';

// WEB-LIFECYCLE-001: clear EVERY handle before re-arming — metrics and
// services were previously assigned without clearing, so each call
// (login, visibilitychange, window online) stacked two extra pollers.
// Operator-controlled poll cadence (auto-refresh selector): when set, the
// chosen period overrides every panel's built-in cadence; 0 pauses polling.
let refreshOverride = null;  // null = built-in cadence, 0 = off, N = ms

export function setRefreshMs(ms) {
    refreshOverride = ms;
    if (state.isAuthenticated) startPeriodicUpdates();
}

function arm(key, fn, ms) {
    if (state[key] !== null) clearInterval(state[key]);
    const period = refreshOverride === null ? ms : refreshOverride;
    if (period <= 0) { state[key] = null; return; }
    state[key] = setInterval(fn, period);
}

export function startPeriodicUpdates() {
    startFreshnessClock();
    arm('metricsInterval', async () => {
        await updateMetrics(); heartbeat(); markUpdated('resCard'); markUpdated('covCard');
    }, 5000);
    arm('servicesInterval', async () => { await updateServicesStatus(); markUpdated('svcCard'); }, 10000);
    arm('kpiInterval', async () => { await loadKPIs(); updateSoarHealth(); markUpdated('kpiCard'); markUpdated('soarHealthCard'); }, 30000);
    arm('pipelineInterval', async () => { await updatePipeline(); markUpdated('queueCard'); markUpdated('pipelineCard'); }, 15000);
    arm('apprInterval', async () => {
        const m = await import('./panels/approvals.js');
        await m.loadApprovals();
    }, 20000);
    arm('intInterval', async () => {
        const m = await import('./panels/integrations.js');
        await m.loadIntHealth();
    }, 30000);

    // Initial updates
    updateMetrics();
    updateServicesStatus();
    loadKPIs();
    updateSoarHealth();
    updatePipeline();
    import('./panels/approvals.js').then(m => m.loadApprovals()).catch(() => {});
    import('./panels/admin.js').then((m) => Promise.all([
        m.loadSlo(), m.loadAttackCoverage(), m.loadSigma(), m.loadGrants(),
        m.loadPermCatalog(),
    ])).catch(() => {});
    import('./panels/integrations.js').then((m) => Promise.all([
        m.loadIntHealth(), m.loadHive(), m.loadMisp(), m.loadCortex(),
        m.loadShuffleWf(), m.loadTaxii(),
    ])).catch(() => {});
    loadServiceLinks();
    loadJobHistory();
    loadServiceDetail();
    loadDlq();
    loadAggregations();
    routeHash();
}

export function stopPeriodicUpdates() {
    if (state.metricsInterval) { clearInterval(state.metricsInterval); state.metricsInterval = null; }
    if (state.servicesInterval) { clearInterval(state.servicesInterval); state.servicesInterval = null; }
    if (state.logsInterval) { clearInterval(state.logsInterval); state.logsInterval = null; }
    if (state.kpiInterval) { clearInterval(state.kpiInterval); state.kpiInterval = null; }
    if (state.pipelineInterval) { clearInterval(state.pipelineInterval); state.pipelineInterval = null; }
    if (state.apprInterval) { clearInterval(state.apprInterval); state.apprInterval = null; }
    if (state.intInterval) { clearInterval(state.intInterval); state.intInterval = null; }

    // stopLogs also clears logsWanted so onclose doesn't auto-reconnect.
    stopLogs();
}
