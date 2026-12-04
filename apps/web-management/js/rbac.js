// RBAC UI-hiding (EPIC-G): decode the JWT role claim and hide elements
// marked data-min-role above the caller's privilege. Server-side RBAC
// (auth.py _enforce_role) is the real gate — this is UX, not security.

const RANK = {viewer: 0, readonly: 0, analyst: 1, operator: 2, admin: 3};

export function currentRole() {
    const token = sessionStorage.getItem('auth_token');
    if (!token) return 'viewer';
    try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        return payload.role || 'viewer';
    } catch {
        return 'viewer';
    }
}

export function applyRbac() {
    const rank = RANK[currentRole()] ?? 0;
    document.querySelectorAll('[data-min-role]').forEach((el) => {
        const need = RANK[el.dataset.minRole] ?? 0;
        el.style.display = rank >= need ? '' : 'none';
    });
}
