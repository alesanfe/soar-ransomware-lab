// Service link hydration (WEB-LINKS-001): hrefs and port labels are
// composed from /config/service-links + the page's own hostname so they
// track .env changes and work for non-localhost operators.

import {state} from '../state.js';
import {apiFetch} from '../util.js';

export function buildServiceUrl(link) {
    return `${link.scheme}://${window.location.hostname}:${link.port}${link.path}`;
}

export async function loadServiceLinks() {
    try {
        const response = await apiFetch('/config/service-links');
        if (!response.ok) return;
        const links = await response.json();
        state.serviceLinks = links;

        document.querySelectorAll('[data-service-link]').forEach(el => {
            const link = links[el.dataset.serviceLink];
            if (link) el.href = buildServiceUrl(link);
        });
        document.querySelectorAll('[data-service-port]').forEach(el => {
            const link = links[el.dataset.servicePort];
            if (link) {
                const viaProxy = link.path && link.path !== '/';
                el.textContent = `:${link.port}${viaProxy ? ` ${link.path}` : ` (${link.scheme.toUpperCase()})`}`;
            }
        });
    } catch (e) {
        // Links stay on their fallback hrefs — degradable, not fatal.
        console.error('Failed to load service links:', e);
    }
}
