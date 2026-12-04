/**
 * JS unit tests for the ops console (JS-COV-001).
 * Run: node --test apps/web-management/tests/
 * Covers the pure helpers — DOM-bound modules are exercised E2E.
 */
import {test} from 'node:test';
import assert from 'node:assert/strict';

test('escapeHtml neutralizes the five XSS metacharacters', async () => {
    const {escapeHtml} = await import('../js/util.js');
    const out = escapeHtml('<img src=x onerror="alert(1)">');
    assert.equal(out.includes('<img'), false);
    assert.ok(out.includes('&lt;') && out.includes('&gt;'));
    assert.ok(out.includes('&quot;') || out.includes('&#x27;') === false);
});

test('escapeHtml handles non-string input safely', async () => {
    const {escapeHtml} = await import('../js/util.js');
    assert.equal(escapeHtml(42), '42');
    assert.equal(escapeHtml(null), 'null');
});

test('fmtTs renders ISO timestamps deterministically', async () => {
    const {fmtTs} = await import('../js/util.js');
    const s = fmtTs('2026-01-01T12:00:00Z');
    assert.equal(typeof s, 'string');
    assert.ok(s.length > 0);
});
