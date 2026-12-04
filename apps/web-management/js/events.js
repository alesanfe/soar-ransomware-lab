/**
 * Typed event bus (EPIC-H): replaces ad-hoc window CustomEvents with a
 * declared channel map — a listener on an undeclared channel throws in
 * dev instead of silently dying. Bus state is module-scoped (no DOM
 * globals) so it is unit-testable.
 */

/** @type {Readonly<Record<string, string>>} */
export const CHANNELS = Object.freeze({
    UNAUTHORIZED: 'soar:unauthorized',
    JOB_UPDATE: 'soar:job-update',
    TELEMETRY: 'soar:telemetry',
    SECTION_CHANGE: 'soar:section-change',
    FILTER: 'soar:filter',          // P8: cross-panel correlation (mitre/host/verdict)
    CONTEXT: 'soar:context',        // P10: right context panel selection
    SYSTEM_EVENT: 'soar:sys-event', // P22: global timeline entries
});

const listeners = new Map();

/**
 * Subscribe to a declared channel.
 * @param {string} channel - key of CHANNELS value
 * @param {(detail: unknown) => void} fn
 * @returns {() => void} unsubscribe handle
 */
export function on(channel, fn) {
    if (!Object.values(CHANNELS).includes(channel)) {
        throw new Error(`undeclared event channel: ${channel}`);
    }
    const set = listeners.get(channel) || new Set();
    set.add(fn);
    listeners.set(channel, set);
    return () => set.delete(fn);
}

/**
 * Emit on a declared channel. Listeners are invoked synchronously;
 * a throwing listener is isolated so the bus never breaks emitters.
 * In a browser context the channel is also bridged to a window
 * CustomEvent so DOM-era listeners keep working during migration.
 * @param {string} channel
 * @param {unknown} [detail]
 */
export function emit(channel, detail) {
    if (!Object.values(CHANNELS).includes(channel)) {
        throw new Error(`undeclared event channel: ${channel}`);
    }
    for (const fn of listeners.get(channel) || []) {
        try {
            fn(detail);
        } catch { /* listener isolation */ }
    }
    if (typeof window !== 'undefined' && window.dispatchEvent) {
        window.dispatchEvent(new CustomEvent(channel, {detail}));
    }
}
