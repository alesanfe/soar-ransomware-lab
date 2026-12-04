import {test} from 'node:test';
import assert from 'node:assert/strict';
import {CHANNELS, emit, on} from '../js/events.js';

test('bus rejects undeclared channels', () => {
    assert.throws(() => emit('no:such', {}), /undeclared/);
    assert.throws(() => on('no:such', () => {}), /undeclared/);
});

test('on+emit delivers detail and unsubscribe works', () => {
    let got = null;
    const off = on(CHANNELS.TELEMETRY, (d) => { got = d; });
    emit(CHANNELS.TELEMETRY, {kind: 'x'});
    assert.deepEqual(got, {kind: 'x'});
    off();
    emit(CHANNELS.TELEMETRY, {kind: 'y'});
    assert.deepEqual(got, {kind: 'x'}); // not re-delivered
});

test('a throwing listener does not break other listeners', () => {
    let ok = false;
    on(CHANNELS.JOB_UPDATE, () => { throw new Error('boom'); });
    on(CHANNELS.JOB_UPDATE, () => { ok = true; });
    emit(CHANNELS.JOB_UPDATE, {});
    assert.ok(ok);
});
