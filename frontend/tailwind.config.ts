import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  darkMode: ['class', '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        navy:  '#14213d',
        'calldesk-red':   '#d62839',
        amber: '#e8920c',
        teal:  '#0f8b8d',
        'calldesk-blue':  '#2f5bd8',
        soft:  '#f3f6fa',
        // dark-mode surface tokens
        'dark-bg':    '#0d1523',
        'dark-panel': '#16213a',
        'dark-ink':   '#e8eefb',
        'dark-mute':  '#9aa9c4',
        'dark-line':  '#27365a',
        'dark-navy':  '#0a1020',
        'dark-soft':  '#1b294a',
      },
      fontFamily: {
        heading: ['"Bricolage Grotesque"', '"Instrument Sans"', 'sans-serif'],
        body:    ['"Instrument Sans"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}

export default config
