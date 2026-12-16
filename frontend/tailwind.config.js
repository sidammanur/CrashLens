/** @type {import('tailwindcss').Config} */
// Design B, "Instrument" (docs/ui-audit/redesign/mockups/README.md): cool neutral greys on white, one deep teal accent
// for primary actions and the current step, a graphite top bar; Public Sans for all text, JetBrains Mono for measured
// numbers; 6 px corners on controls, 8 px on cards, one hairline shadow.
//
// The `slate` scale is inverted (950 = canvas, 900 = card surface, 100 = ink) so every component themes in one place.
// `amber` is split by meaning, as the components already use it: 300-600 are the teal accent (buttons, links, focus,
// current step); 100/200 and the soft 700-950 tints are the warning brown (notes, caveats). `warn` names the warning
// colours directly for new code. Every text colour here is at or above WCAG AA (4.5:1) on both canvas and surface.
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    borderRadius: { none: '0', sm: '4px', DEFAULT: '6px', md: '6px', lg: '8px', xl: '8px', full: '9999px' },
    fontFamily: {
      sans: ['"Public Sans"', 'system-ui', 'sans-serif'],
      // one family for all text in design B; `font-serif` stays as an alias so no heading falls back to a system serif
      serif: ['"Public Sans"', 'system-ui', 'sans-serif'],
      mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
    },
    extend: {
      boxShadow: {
        hair: '0 1px 2px rgba(18,24,32,.06), 0 1px 1px rgba(18,24,32,.04)',
      },
      colors: {
        // Okabe-Ito blue and vermillion, darkened for AA text contrast; always shown with the letter A or B
        driverA: '#0a64a4',
        driverB: '#b34700',
        topbar: { DEFAULT: '#121820', ink: '#f3f5f7' },
        slate: {
          50: '#0b0f14', 100: '#121820', 200: '#252c35', 300: '#3d4652', 400: '#4a535e', 500: '#5b6470',
          600: '#a9b1bb', 700: '#c3cad3', 800: '#dde2e8', 900: '#ffffff', 950: '#f3f5f7',
        },
        amber: {
          100: '#4f3400', 200: '#6e4800', 300: '#095853', 400: '#0b6560', 500: '#0b6560', 600: '#074944',
          700: '#e3c58a', 900: '#f3dfb5', 950: '#fbf1dd',
        },
        warn: { DEFAULT: '#8a5a00', ink: '#6e4800', soft: '#fbf1dd', line: '#e3c58a' },
        accent: { DEFAULT: '#0b6560', hover: '#095853', soft: '#e2f1ef', line: '#9ccfca' },
        red: {
          200: '#7f1f16', 300: '#a3281d', 500: '#a3281d', 700: '#e3a59e', 800: '#efc6c1', 900: '#f6e3e1', 950: '#fbf0ef',
        },
        emerald: {
          100: '#123f22', 200: '#17552e', 300: '#1f6b3a', 400: '#1f6b3a', 500: '#2c7a48', 700: '#a7cdb3',
          800: '#c9e0d0', 950: '#e6f0e9',
        },
      },
    },
  },
  plugins: [],
}
