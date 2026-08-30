import { defineConfig } from 'vitepress'

export default defineConfig({
  title: "NOMTP",
  description: "Network-Oriented Media Transfer Protocol",
  cleanUrls: true,
  lastUpdated: true,
  head: [
    ['link', { rel: 'icon', href: '/logo.svg' }],
    ['meta', { name: 'theme-color', content: '#6366f1' }],
    ['meta', { property: 'og:type', content: 'website' }],
    ['meta', { property: 'og:locale', content: 'en' }],
    ['meta', { property: 'og:title', content: 'NOMTP | Network-Oriented Media Transfer Protocol' }],
    ['meta', { property: 'og:site_name', content: 'NOMTP Documentation' }],
    ['meta', { property: 'og:url', content: 'https://nomtp.abdullah.dpdns.org' }],
    ['meta', { property: 'og:description', content: 'A modern, high-throughput binary protocol for file, media, object, and streaming data transfer.' }]
  ],
  themeConfig: {
    logo: { text: '⚡ NOMTP', link: '/' },
    siteTitle: 'NOMTP',
    nav: [
      { text: 'Guide', link: '/getting-started' },
      { text: 'Protocol Spec', link: '/protocol' },
      { text: 'API Reference', link: '/api' },
      {
        text: 'v0.1.1',
        items: [
          { text: 'Changelog', link: '/changelog' },
          { text: 'Roadmap', link: '/roadmap' },
          { text: 'PyPI Package', link: 'https://pypi.org/project/nomtp/' }
        ]
      }
    ],
    sidebar: [
      {
        text: 'Introduction',
        collapsed: false,
        items: [
          { text: 'What is NOMTP?', link: '/index' },
          { text: 'Architecture', link: '/architecture' },
          { text: 'Performance & Benchmarks', link: '/performance' }
        ]
      },
      {
        text: 'Getting Started',
        collapsed: false,
        items: [
          { text: 'Installation', link: '/installation' },
          { text: 'Quick Start', link: '/getting-started' },
          { text: 'Python Client Guide', link: '/client' },
          { text: 'Python Server Guide', link: '/server' },
          { text: 'CLI Reference', link: '/cli' }
        ]
      },
      {
        text: 'Protocol Specification',
        collapsed: false,
        items: [
          { text: 'Wire Format (NOMTP/1)', link: '/protocol' },
          { text: 'Storage Backends', link: '/storage' },
          { text: 'Security & Auth', link: '/security' },
          { text: 'Configuration', link: '/configuration' }
        ]
      },
      {
        text: 'Reference & Community',
        collapsed: false,
        items: [
          { text: 'Python API Reference', link: '/api' },
          { text: 'Roadmap', link: '/roadmap' },
          { text: 'Changelog', link: '/changelog' }
        ]
      }
    ],
    socialLinks: [
      { icon: 'github', link: 'https://github.com/TypeAbdullah/nomtp' }
    ],
    footer: {
      message: 'Released under the Apache-2.0 License.',
      copyright: 'Copyright © 2026 TypeAbdullah & NOMTP Contributors'
    },
    search: {
      provider: 'local'
    },
    editLink: {
      pattern: 'https://github.com/TypeAbdullah/nomtp/edit/main/docs/:path',
      text: 'Edit this page on GitHub'
    }
  }
})
