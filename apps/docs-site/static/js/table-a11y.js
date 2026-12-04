/* WCAG 2.1 AA — scrollable-region-focusable (axe).
 *
 * Wide markdown tables scroll horizontally on narrow viewports, but a
 * plain <table> is not keyboard-focusable, so keyboard users cannot
 * scroll them. Give every actually-scrollable table tabindex="0" plus a
 * region role/label.
 *
 * Timing matters: at DOMContentLoaded webfonts may not have loaded yet,
 * so a table that will overflow can still measure as fitting. Re-scan on
 * window load, after document.fonts.ready, on a short retry interval,
 * and whenever nodes are added by client-side navigation.
 */
(function () {
    "use strict";

    function fixTables(root) {
        var scope = root && root.querySelectorAll ? root : document;
        var tables = scope.tagName === "TABLE"
            ? [scope]
            : scope.querySelectorAll("table");
        for (var i = 0; i < tables.length; i++) {
            var t = tables[i];
            if (t.scrollWidth > t.clientWidth + 1 && !t.hasAttribute("tabindex")) {
                t.setAttribute("tabindex", "0");
                t.setAttribute("role", "region");
                t.setAttribute("aria-label", "Scrollable table");
            }
        }
    }

    function scan() {
        fixTables(document);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", scan);
    } else {
        scan();
    }
    window.addEventListener("load", scan);
    window.addEventListener("resize", scan);
    if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(scan);
    }
    // Layout settles a few beats after load on slower machines — a few
    // cheap retries cover late font swaps and lazy hydration.
    [500, 1500, 4000].forEach(function (ms) {
        setTimeout(scan, ms);
    });

    var main = document.querySelector("main") || document.body;
    new MutationObserver(function (mutations) {
        for (var i = 0; i < mutations.length; i++) {
            var added = mutations[i].addedNodes;
            for (var j = 0; j < added.length; j++) {
                var node = added[j];
                if (node.nodeType === 1) {
                    fixTables(node);
                }
            }
        }
    }).observe(main, { childList: true, subtree: true });
})();
