const {themes} = require('prism-react-renderer');
const lightCodeTheme = themes.github;
const darkCodeTheme = themes.dracula;

/** @type {import('@docusaurus/types').Config} */
const config = {
    title: 'SOAR Ransomware Lab',
    tagline: 'Security Orchestration, Automation and Response Laboratory',
    favicon: 'img/favicon.ico',

    // GitHub Pages deployment
    url: 'https://alesanfe.github.io',
    baseUrl: '/soar-ransomware-lab/',
    organizationName: 'alesanfe',
    projectName: 'soar-ransomware-lab',
    trailingSlash: false,

    onBrokenLinks: 'throw',
    // 'warn' not 'throw': the generated reports/e2e/e2e_report.md (copied in at
    // build time) has a hardcoded TOC whose section anchors depend on which data
    // sources were populated — an empty section (e.g. 0 workflow notifications)
    // legitimately drops its heading and would otherwise fail the whole build.
    onBrokenAnchors: 'warn',

    i18n: {
        defaultLocale: 'en',
        locales: ['en'],
    },

    presets: [
        [
            'classic',
            /** @type {import('@docusaurus/preset-classic').Options} */
            ({
                docs: {
                    sidebarPath: require.resolve('./sidebars.js'),
                    sidebarCollapsed: false,
                    editUrl: 'https://github.com/alesanfe/soar-ransomware-lab/tree/main/docs/',
                },
                blog: false,
                theme: {
                    customCss: require.resolve('./src/css/custom.css'),
                },
            }),
        ],
    ],
    markdown: {
        format: 'md',
        hooks: {
            onBrokenMarkdownLinks: 'throw',
            // 'warn' like onBrokenAnchors: generated e2e reports embed chart
            // refs that depend on which data sources were populated — a
            // baseline report can reference a chart the current campaign
            // never emitted. Warn, don't fail the whole site build.
            onBrokenMarkdownImages: 'warn',
        },
    },

    themeConfig:
        /** @type {import('@docusaurus/preset-classic').ThemeConfig} */
        ({
            navbar: {
                title: 'SOAR Lab',
                logo: {
                    alt: 'SOAR Lab Logo',
                    src: 'img/logo.svg',
                },
                items: [
                    {
                        type: 'docSidebar',
                        sidebarId: 'tutorialSidebar',
                        position: 'left',
                        label: 'Documentation',
                    },
                    {
                        type: 'docSidebar',
                        sidebarId: 'reportsSidebar',
                        position: 'left',
                        label: 'Reports',
                    },
                    {
                        to: '/docs/demo',
                        label: 'Demo',
                        position: 'left',
                    },
                    {
                        href: 'https://github.com/alesanfe/soar-ransomware-lab',
                        label: 'GitHub',
                        position: 'right',
                    },
                ],
            },
            footer: {
                style: 'dark',
                links: [
                    {
                        title: 'Documentation',
                        items: [
                            {
                                label: 'Getting Started',
                                to: '/docs/getting-started',
                            },
                            {
                                label: 'Architecture',
                                to: '/docs/architecture',
                            },
                        ],
                    },
                    {
                        title: 'Reports',
                        items: [
                            {
                                label: 'Quality',
                                to: '/docs/reports/quality/quality-summary',
                            },
                            {
                                label: 'Test Review',
                                to: '/docs/reports/test-review/test_review_report',
                            },
                            {
                                label: 'Holistic Review',
                                to: '/docs/reports/holistic/holistic_review_report',
                            },
                        ],
                    },
                    {
                        title: 'Community',
                        items: [
                            {
                                label: 'GitHub',
                                href: 'https://github.com/alesanfe/soar-ransomware-lab',
                            },
                        ],
                    },
                ],
                copyright: `Copyright © ${new Date().getFullYear()} SOAR Ransomware Lab. Built with Docusaurus.`,
            },
            prism: {
                theme: lightCodeTheme,
                darkTheme: darkCodeTheme,
            },
        }),
};

module.exports = config;
