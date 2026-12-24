// CrashLens design tokens live in one file, src/theme/tokens.json (the dark mockup in docs/redesign/kit/mockup).
// Tailwind gets them here as color, font and radius names; nothing else defines a color.
import tokens from './src/theme/tokens.json' with { type: 'json' }

const c = tokens.color

/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    // 6 px on buttons, inputs and code; 0 on pictures (rounded-none); full only for dots
    borderRadius: { none: '0', DEFAULT: tokens.radius.control, sm: tokens.radius.control, md: tokens.radius.control, lg: tokens.radius.control, full: '9999px' },
    fontFamily: {
      serif: [tokens.font.serif],
      sans: [tokens.font.sans],
      mono: [tokens.font.mono],
    },
    colors: {
      transparent: 'transparent',
      current: 'currentColor',
      black: '#000000',
      white: '#FFFFFF',
      page: c.page,
      panel: c.panel,
      ink: c.ink,
      ink2: c.ink2,
      ink3: c.ink3,
      line: c.line,
      line2: c.line2,
      line3: c.line3,
      accent: c.accent,
      'accent-text': c.accentText,
      'car-a': c.carA,
      'car-b': c.carB,
      bad: c.bad,
      'lane-dash': c.laneDash,
    },
    extend: {},
  },
  plugins: [],
}
