/**
 * Minimal mutation testing (JS-MUT-001): mutate util.js source, re-import
 * the mutant, run the unit assertion — report kill rate ≥75%.
 */
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, writeFileSync, unlinkSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname, join} from 'node:path';

const JS = join(dirname(fileURLToPath(import.meta.url)), '..', 'js');
const UTIL = join(JS, 'util.js');
const MUT = join(JS, 'util_mutant.mjs');
const EXPECTED = '&lt;a href=&quot;x&quot;&gt;&amp;&#x27;';

const MUTANTS = [['&lt;', '&gt;'], ['&gt;', '&lt;'], ['&amp;', '&quot;'],
    ['String(value)', 'value']];

test('mutation score on escapeHtml >= 75%', async () => {
    const src = readFileSync(UTIL, 'utf8');
    let killed = 0;
    for (const [a, b] of MUTANTS) {
        if (!src.includes(a)) continue;
        writeFileSync(MUT, src.replace(a, b));
        try {
            const m = await import(`${MUT}?v=${a}`);
            if (m.escapeHtml('<a href="x">&\'') !== EXPECTED) killed++;
        } catch { killed++; }
        try { unlinkSync(MUT); } catch { /* best-effort */ }
    }
    const score = killed / MUTANTS.length;
    assert.ok(score >= 0.75, `mutation score ${score} < 0.75`);
});
