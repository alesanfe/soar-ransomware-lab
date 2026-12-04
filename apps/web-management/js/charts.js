/**
 * Dependency-free SVG charts (P11/P15/P16/P27/P30). CSP script-src 'self'
 * forbids CDN chart libs — these render pure SVG, so they work under the
 * strict policy and have zero runtime dependencies.
 */

import {escapeHtml} from './util.js';

/**
 * Sparkline — tiny line/area chart for KPI trends (P11).
 * @param {number[]} values oldest→newest
 * @returns {string} svg markup
 */
export function sparkline(values, opts = {}) {
    const {w = 120, h = 28, color = '#4a9eff'} = opts;
    if (!values.length) return '';
    const min = Math.min(...values), max = Math.max(...values);
    const range = (max - min) || 1;
    const step = w / Math.max(values.length - 1, 1);
    const pts = values.map((v, i) => `${(i * step).toFixed(1)},${(h - 2 - ((v - min) / range) * (h - 4)).toFixed(1)}`);
    return `<svg width="${w}" height="${h}" role="img" aria-label="trend" class="spark">` +
        `<polyline points="${pts.join(' ')}" fill="none" stroke="${color}" stroke-width="1.5"/></svg>`;
}

/**
 * Distribution bars (P15) — label + proportional bar + count.
 */
export function distBars(items, colors = {}) {
    if (!items?.length) return '<div class="empty-state">No data</div>';
    const max = Math.max(...items.map(i => i.count), 1);
    const palette = ['#4a9eff', '#3ddc84', '#f7b955', '#ff6b6b', '#b57bff', '#4ad8d8'];
    return items.map((i, idx) => {
        const w = Math.max(3, Math.round(100 * i.count / max));
        const c = colors[i.key] || palette[idx % palette.length];
        return `<div class="dist-row"><span class="dist-label">${escapeHtml(String(i.key))}</span>` +
            `<span class="dist-bar" style="width:${w}%;background:${c}"></span>` +
            `<span class="dist-n">${i.count}</span></div>`;
    }).join('');
}

/**
 * Score histogram (P16) — bucket counts into 5 ranges.
 */
export function scoreHistogram(scores) {
    const buckets = [0, 0, 0, 0, 0];
    for (const s of scores) {
        const b = Math.min(4, Math.floor((s || 0) / 20));
        buckets[b]++;
    }
    const max = Math.max(...buckets, 1);
    const labels = ['0-20', '20-40', '40-60', '60-80', '80-100'];
    return `<div class="hist">` + buckets.map((c, i) =>
        `<div class="hist-col" style="height:${Math.max(2, 100 * c / max)}%" ` +
        `title="${labels[i]}: ${c} decisions"></div>`
    ).join('') + '</div>' +
    `<div class="agg-row"><span class="agg-key">score distribution</span>` +
    `<span class="agg-n">${labels.join(' · ')}</span></div>`;
}

/**
 * Score breakdown visual (P22) — factors → horizontal bars.
 */
export function scoreBreakdown(factors) {
    if (!factors?.length) return '';
    const max = Math.max(...factors.map(f => Math.abs(f.points)), 1);
    return `<div class="score-bar-wrap">` + factors.map(f =>
        `<div class="score-bar"><span class="sb-label">${escapeHtml(f.factor)}</span>` +
        `<span class="sb-track"><span class="sb-fill" style="width:${Math.round(100 * Math.abs(f.points) / max)}%"></span></span>` +
        `<span class="sb-val">${f.points > 0 ? '+' : ''}${f.points}</span></div>`
    ).join('') + '</div>';
}

/**
 * MITRE heatmap (P30) — technique cells shaded by count.
 */
export function mitreHeatmap(items) {
    if (!items?.length) return '';
    const max = Math.max(...items.map(i => i.count), 1);
    return `<div class="heatmap-row">` + items.slice(0, 30).map(i => {
        const op = (0.15 + 0.85 * i.count / max).toFixed(2);
        // Shade via background alpha, NOT element opacity: opacity also
        // fades the white label text and fails WCAG contrast on light
        // cells. rgba() keeps the text fully opaque.
        return `<span class="heat-cell" data-mitre="${escapeHtml(String(i.key))}" role="button" tabindex="0"` +
            ` style="background:rgba(21,101,192,${op})" title="${escapeHtml(String(i.key))}: ${i.count} alerts — click to correlate">` +
            `${escapeHtml(String(i.key))}<br>${i.count}</span>`;
    }).join('') + '</div>';
}

/** Health ring (P12) — SVG donut showing a percentage. */
export function healthRing(pct, label = '') {
    const p = Math.max(0, Math.min(100, pct));
    const r = 30, circ = 2 * Math.PI * r;
    const dash = (p / 100) * circ;
    const color = p >= 90 ? '#3ddc84' : p >= 70 ? '#f7b955' : '#ff6b6b';
    return `<svg width="76" height="76" viewBox="0 0 76 76" role="img" aria-label="${label} ${p}%">` +
        `<circle cx="38" cy="38" r="${r}" fill="none" stroke="#223" stroke-width="7"/>` +
        `<circle cx="38" cy="38" r="${r}" fill="none" stroke="${color}" stroke-width="7" ` +
        `stroke-dasharray="${dash.toFixed(1)} ${circ.toFixed(1)}" stroke-linecap="round" transform="rotate(-90 38 38)"/>` +
        `<text x="38" y="42" text-anchor="middle" fill="currentColor" font-size="15" font-weight="600">${p}%</text></svg>`;
}
