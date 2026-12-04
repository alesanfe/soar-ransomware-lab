/**
 * Visual regression (WEB-VIS-001): screenshot each ops section against
 * committed baselines. Run: npx playwright test tests/visual.spec.mjs
 * Baselines live in tests/visual-baselines/.
 */
import {test, expect} from '@playwright/test';

const BASE = process.env.WEB_URL || 'http://localhost:8069';

test.beforeEach(async ({page}) => {
    await page.addInitScript((t) => {
        if (t) sessionStorage.setItem('auth_token', t);
        localStorage.setItem('tour_done', '1');  // tour must not leak into baselines
        // P20 onboarding checklist must not leak into baselines either.
        localStorage.setItem('soar:onboarding',
            JSON.stringify({sim: true, decision: true, logs: true}));
    }, process.env.WEB_TOKEN || null);
    // 'load', not 'networkidle' — the console polls every 5s so the
    // network never goes idle; we settle on the post-auth DOM instead.
    await page.goto(BASE, {waitUntil: 'load'});
    // Deterministic viewport; timestamps masked so snapshots are stable.
    await page.setViewportSize({width: 1440, height: 900});
    // Wait for the auth transition: state 'hidden' on #loginScreen itself.
    // The previous form '#loginScreen[hidden]' waits for the element to be
    // VISIBLE — impossible while hidden — so it always timed out silently
    // and snapshots could capture the degraded login screen undetected.
    await page.waitForSelector('#loginScreen', {state: 'hidden', timeout: 15000});
    await page.waitForTimeout(1500);
});

const MASK = ['.muted', 'pre', '.updated-tag', '#hbBadge'];

// One page load per group — each load costs one /auth/verify call and the
// endpoint is limited to 30/min, so five separate tests could push a run
// over the budget after any prior traffic (429 -> stuck on login screen).
test('visual: desktop sections', async ({page}) => {
    for (const section of ['sec-tests', 'sec-ops', 'sec-services']) {
        await page.evaluate((id) => {
            document.getElementById(id)?.scrollIntoView();
        }, section);
        await page.waitForTimeout(400);
        await expect(page).toHaveScreenshot(`${section}.png`, {
            mask: MASK.map(s => page.locator(s)),
            maxDiffPixelRatio: 0.02,
        });
    }
});

// P38/P39: responsive baselines — 320px-class mobile and 768px tablet.
test('visual: responsive overview', async ({page}) => {
    for (const [w, h, name] of [[375, 800, 'mobile-375'], [768, 1024, 'tablet-768']]) {
        await page.setViewportSize({width: w, height: h});
        await page.evaluate(() => window.scrollTo(0, 0));
        await page.waitForTimeout(400);
        await expect(page).toHaveScreenshot(`overview-${name}.png`, {
            mask: MASK.map(s => page.locator(s)),
            maxDiffPixelRatio: 0.02,
        });
    }
});
