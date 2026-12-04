// Login/logout/session-verify + dedicated pre-auth screen (P1-P4).
// The real login <form> is relocated into the centered login card at
// boot so the nav/console never paints before authentication.

import {startPeriodicUpdates, stopPeriodicUpdates} from './lifecycle.js';
import {loadServiceLinks} from './panels/links.js';
import {API_BASE, state} from './state.js';
import {showMessage} from './util.js';

let attempts = 0;

function setLoginStatus(msg, cls = '') {
    const el = document.getElementById('loginStatus');
    if (el) { el.textContent = msg; el.className = `login-status ${cls}`.trim(); }
}

/** P1: probe stack health for the login card's status line. */
async function probeHealth() {
    const el = document.getElementById('loginHealth');
    if (!el) return;
    try {
        const r = await fetch(`${API_BASE.replace('/api', '')}/health`, {cache: 'no-store'});
        el.textContent = r.ok ? 'API online — sign in to operate' : `API degraded (HTTP ${r.status})`;
    } catch {
        el.textContent = 'API unreachable — check the stack is up';
    }
}

export async function login() {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    if (!username || !password) {
        setLoginStatus('Enter username and password', 'err');
        return;
    }
    setLoginStatus('Verifying credentials…', 'busy');  // P2
    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });
        if (response.ok) {
            const data = await response.json();
            attempts = 0;
            state.isAuthenticated = true;
            // sessionStorage, not localStorage: the JWT dies with the tab,
            // so a stolen token can't be replayed from a later session.
            sessionStorage.setItem('auth_token', data.token);
            setLoginStatus('Access granted', '');
            showMainContent();
            startPeriodicUpdates();
            loadServiceLinks();
            return;
        }
        // P3: precise error copy instead of a bare "Unauthorized".
        attempts += 1;
        if (response.status === 401 || response.status === 403) {
            setLoginStatus(`Incorrect username or password (attempt ${attempts})`, 'err');
        } else if (response.status === 429) {
            setLoginStatus('Too many attempts — rate-limited, wait a few seconds', 'err');
        } else {
            setLoginStatus(`API error (HTTP ${response.status}) — retry shortly`, 'err');
        }
    } catch (error) {
        setLoginStatus('Cannot reach the API — connectivity, not credentials', 'err');
        console.error('login fetch failed:', error);
    }
}

function endSession() {
    state.isAuthenticated = false;
    sessionStorage.removeItem('auth_token');
    hideMainContent();
    stopPeriodicUpdates();
}

export function logout() {
    endSession();
    setLoginStatus('Signed out', '');
    showMessage('Logged out successfully', 'success');
}

export function checkAuthStatus() {
    document.body.classList.add('pre-auth');
    // Move the login form into the dedicated card exactly once.
    const card = document.querySelector('.login-card');
    const form = document.getElementById('authSection');
    const status = document.getElementById('loginStatus');
    if (card && form && status && !card.contains(form)) {
        card.insertBefore(form, status.nextSibling);
        form.style.display = 'flex';
    }
    probeHealth();
    const token = sessionStorage.getItem('auth_token');
    if (!token) return;
    fetch(`${API_BASE}/auth/verify`, {
        method: 'POST',
        headers: {'Authorization': `Bearer ${token}`}
    }).then(response => {
        if (response.ok) {
            state.isAuthenticated = true;
            showMainContent();
            startPeriodicUpdates();
            loadServiceLinks();
        } else if (response.status === 401 || response.status === 403) {
            sessionStorage.removeItem('auth_token');
        } else {
            setLoginStatus('API degraded — retry after the stack settles', 'err');
        }
    }).catch(() => {
        setLoginStatus('Cannot reach the API — check the stack is up', 'err');
    });
}

// Any poll/report that gets a 401 ends the session — once.
window.addEventListener('soar:unauthorized', function () {
    if (!state.isAuthenticated) return;
    endSession();
    setLoginStatus('Session expired — sign in again', 'err');
});

export function showMainContent() {
    document.body.classList.remove('pre-auth');
    document.getElementById('loginScreen').hidden = true;
    document.getElementById('authSection').style.display = 'none';
    document.getElementById('logoutBtn').style.display = 'inline-block';
    document.getElementById('mainContent').style.display = 'block';
    import('./ux.js').then((m) => {
        m.renderUserChip();
        m.renderVersion();
        m.initTour();
        m.initReorder();   // P60
        m.renderUiHealth(); // P54
    }).catch(() => {});
    import('./rbac.js').then((m) => m.applyRbac()).catch(() => {});
}

export function hideMainContent() {
    document.body.classList.add('pre-auth');
    document.getElementById('loginScreen').hidden = false;
    document.getElementById('authSection').style.display = 'flex';
    document.getElementById('logoutBtn').style.display = 'none';
    document.getElementById('mainContent').style.display = 'none';
}
