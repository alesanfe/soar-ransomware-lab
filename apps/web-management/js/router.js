// Hash deep-link routing (WEB-DEEPLINK-001).

import {openExecModal} from './exec.js';

export const SECTION_IDS = [
    'sec-overview', 'sec-pipeline', 'sec-services', 'sec-tests', 'sec-ops', 'sec-logs',
    'sec-backups',
];

export function routeHash() {
    let hash;
    try {
        hash = decodeURIComponent(window.location.hash.slice(1));
    } catch (e) {
        return; // malformed percent-encoding — nothing routable
    }
    if (hash.startsWith('exec=')) {
        openExecModal(hash.slice(5));
        return;
    }
    if (SECTION_IDS.includes(hash)) {
        document.getElementById(hash)?.scrollIntoView({behavior: 'smooth'});
        highlightNav(hash);
    }
}

function highlightNav(activeId) {
    document.querySelectorAll('#sectionNav a').forEach(a => {
        a.classList.toggle('active', a.dataset.nav === activeId);
    });
}
