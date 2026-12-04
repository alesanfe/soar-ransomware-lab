// SOAR Lab Management UI — entry point (ES module, CSP script-src 'self').

import {checkAuthStatus, login, logout} from './auth.js';
import {closeExecModal, copyExecId} from './exec.js';
import {startPeriodicUpdates, stopPeriodicUpdates} from './lifecycle.js';
import {createBackup, listBackups, restoreBackup} from './panels/backups.js';
import {diagnoseDlq, exportDlq, forwardEntry, groupDlq, importDlq, loadAggregations, loadDlq, purgeDlq, redriveAll, redriveEntry, redriveScheduled, viewDlqEntry} from './panels/dlq.js';
import {cancelJob, downloadJunit, exportJob, loadJobHistory, loadTestAlerts, rerunFailed, retryJob, runTests, viewJob} from './panels/jobs.js';
import {clearLogs, toggleLogs} from './panels/logs.js';
import {exportDecision, filterDecisions, initPipeMode, loadDecisions, loadMoreDecisions, setPipeMode, simulateAlert} from './panels/pipeline.js';
import {alertTimeline, applySearchFav, clearAlertSearch, compareDecisions, exportAudit, loadAudit, renderSearchFavs, saveSearchFav, searchAlerts} from './panels/search.js';
import {approveContain, loadApprovals, rejectContain} from './panels/approvals.js';
import {cacheIoc, createGrant, incidentReport, loadAttackCoverage, loadGrants, loadSigma, loadSlo, revokeGrant} from './panels/admin.js';
import {hiveCase, loadCortex, loadHive, loadIntHealth, loadMisp, loadShuffleWf, loadTaxii, mispEvent, shuffleExec, shuffleWf, stixBundle, stixPreview, taxiiObjects} from './panels/integrations.js';
import {runExperiment} from './panels/admin.js';
import {inspectService, refreshServiceDetail, restartService, serviceLogs} from './panels/servicedetail.js';
import {toggleKpiDetails, toggleQueueDetails} from './panels/metrics.js';
import {startTelemetry} from './telemetry.js';
import {routeHash} from './router.js';
import {state} from './state.js';
import {toggleTheme, loadTheme} from './theme.js';
import {closeChangelog, closeCtx, initChecklist, initCmdk, initCollapsibles, initContrast, initDensity, initRefreshSelector, initShortcuts, initThemeMode, openChangelog, renderSysTimeline, shareView} from './ux.js';
import {showMessage} from './util.js';

function initializeApp() {
    // Load saved theme
    loadTheme();

    // Frontend observability — capture errors/latency before any UI work.
    startTelemetry();

    // Check authentication status
    checkAuthStatus();

    // Setup event listeners
    setupEventListeners();

    // Start periodic updates if authenticated
    if (state.isAuthenticated) {
        startPeriodicUpdates();
    }
}

function setupEventListeners() {
    // Theme toggle
    document.getElementById('themeToggle').addEventListener('click', toggleTheme);

    // Authentication — the login form submits on Enter in ANY field and on
    // the Login button (type=submit); previously Enter only worked while
    // focused on the password input.
    document.getElementById('authSection').addEventListener('submit', function (e) {
        e.preventDefault();
        login();
    });
    document.getElementById('logoutBtn').addEventListener('click', logout);

    // Delegated actions — no inline onclick handlers (CSP script-src 'self')
    const actions = {
        loadDecisions,
        toggleLogs,
        clearLogs,
        createBackup,
        listBackups,
        restoreBackup,
        closeExec: closeExecModal,
        copyExecId: copyExecId,
        cancelJob,
        retryJob,
        downloadJunit,
        loadJobHistory,
        loadDlq,
        purgeDlq,
        redriveAll,
        exportDlq,
        importDlq,
        forwardEntry,
        redriveScheduled,
        rerunFailed,
        loadAggregations,
        diagnoseDlq,
        exportJob,
        loadTestAlerts,
        compareDecisions,
        groupDlq,
        restartService,
        searchAlerts,
        clearAlertSearch,
        loadAudit,
        exportAudit,
        refreshServiceDetail,
        filterDecisions,
        loadMoreDecisions,
        exportDecision,
        shareView,
        openChangelog,
        closeChangelog,
        saveSearchFav,
        applySearchFav,
        queueDetails: toggleQueueDetails,
        kpiDetails: toggleKpiDetails,
        loadApprovals,
        closeCtx,
        loadSlo,
        loadAttackCoverage,
        loadSigma,
        loadGrants,
        createGrant,
        cacheIoc,
        incidentReport,
        loadIntHealth,
        loadHive,
        loadMisp,
        loadCortex,
        loadShuffleWf,
        loadTaxii,
        stixBundle,
        stixPreview,
        runExperiment,
    };
    document.addEventListener('click', function (e) {
        const el = e.target.closest('[data-action]');
        if (!el) return;
        if (el.dataset.action === 'runTests') {
            runTests(el.dataset.category);
        } else if (el.dataset.action === 'simulateAlert') {
            simulateAlert(el.dataset.alertType);
        } else if (el.dataset.action === 'viewJob') {
            viewJob(el.dataset.jobId);
        } else if (el.dataset.action === 'viewDlqEntry') {
            viewDlqEntry(el.dataset.dlqIdx);
        } else if (el.dataset.action === 'redriveDlqEntry') {
            e.stopPropagation();
            redriveEntry(el.dataset.dlqId);
        } else if (el.dataset.action === 'restartService') {
            restartService(el.dataset.svc);
        } else if (el.dataset.action === 'serviceLogs') {
            serviceLogs(el.dataset.svc);
        } else if (el.dataset.action === 'alertTimeline') {
            alertTimeline(el);
        } else if (el.dataset.action === 'pipeMode') {
            setPipeMode(el.dataset.mode);
        } else if (el.dataset.action === 'inspectService') {
            inspectService(el.dataset.svc);
        } else if (el.dataset.action === 'approveContain') {
            approveContain(el.dataset.appr);
        } else if (el.dataset.action === 'rejectContain') {
            rejectContain(el.dataset.appr);
        } else if (el.dataset.action === 'revokeGrant') {
            revokeGrant(el.dataset.sub, el.dataset.gid);
        } else if (el.dataset.action === 'hiveCase') {
            hiveCase(el.dataset.id);
        } else if (el.dataset.action === 'mispEvent') {
            mispEvent(el.dataset.id);
        } else if (el.dataset.action === 'shuffleWf') {
            shuffleWf(el.dataset.id);
        } else if (el.dataset.action === 'shuffleExec') {
            shuffleExec(el.dataset.wf, el.dataset.id);
        } else if (el.dataset.action === 'taxiiObjects') {
            taxiiObjects(el.dataset.id);
        } else {
            const action = actions[el.dataset.action];
            if (action) action();
        }
    });

    // Selects/inputs with data-action fire on 'change', not just click (P17).
    document.addEventListener('change', function (e) {
        const el = e.target.closest('[data-action]');
        if (el && actions[el.dataset.action]) actions[el.dataset.action]();
    });
    document.addEventListener('input', function (e) {
        const el = e.target.closest('input[data-action]');
        if (el && actions[el.dataset.action]) actions[el.dataset.action]();
    });

    // P59/P64: command palette + keyboard shortcuts (inert pre-auth —
    // initShortcuts ignores events inside inputs and Ctrl+K just opens
    // an empty palette on the login screen, which is harmless).
    const cmdk = initCmdk();
    if (cmdk) initShortcuts(cmdk);
    renderSearchFavs();  // P61 favorites dropdown
    // Wave-7 inits — all idempotent and persisted.
    initPipeMode();
    initDensity();
    initContrast();
    initThemeMode();
    initChecklist();
    renderSysTimeline();
    initCollapsibles();
    initRefreshSelector();

    // Deep-link routing (WEB-DEEPLINK-001)
    window.addEventListener('hashchange', routeHash);
}

// Initialize the application
document.addEventListener('DOMContentLoaded', function () {
    initializeApp();
});

// Handle page visibility changes
document.addEventListener('visibilitychange', function () {
    if (document.hidden) {
        stopPeriodicUpdates();
    } else if (state.isAuthenticated) {
        startPeriodicUpdates();
    }
});

// Handle connection errors
window.addEventListener('online', function () {
    if (state.isAuthenticated) {
        startPeriodicUpdates();
    }
});

window.addEventListener('offline', function () {
    stopPeriodicUpdates();
    showMessage('Connection lost', 'error');
});
