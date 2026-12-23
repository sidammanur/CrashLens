/** @type {import('tailwindcss').Config} */
// CrashLens design language (docs/ui-audit/redesign/checklist.md): a calm editorial-technical look. Newsreader serif for
// display headlines (with an italic accent line), Manrope for UI and body, IBM Plex Mono for eyebrows, numbers, indices
// and measurements; white and off-white pages, white cards with a 1 px light border, a graphite for dark panels and the
// footer, and one teal accent for links, primary actions and the italic accents. All three fonts are OFL and bundled.
//
// The `slate` scale is inverted (950 = page, 900 = card, 100 = ink) so every component themes in one place. `amber`
// keeps its split by meaning: 300-600 = the accent; 100/200 and the soft 700-950 tints = the warning brown.
//
// Radius scale (one, documented): sm 6 px chips and badges · DEFAULT/md 10 px buttons and fields · lg 12 px cards ·
// xl 16 px large cards and media · 2xl 24 px hero panels and the dark CTA · full pills.
// Spacing: Tailwind's 4 px base used on an 8-point rhythm (2, 4, 6, 8, 12, 16, 24, 32 units); landing sections 96-128 px.
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    borderRadius: { none: '0', sm: '6px', DEFAULT: '10px', md: '10px', lg: '12px', xl: '16px', '2xl': '24px', full: '9999px', road: '4px' },
    fontFamily: {
      sans: ['Manrope', '"Avenir Next"', 'system-ui', 'sans-serif'],
      serif: ['Newsreader', 'Georgia', 'serif'],
      mono: ['"IBM Plex Mono"', 'ui-monospace', 'monospace'],
      road: ['Overpass', 'system-ui', 'sans-serif'],
      'road-mono': ['"Overpass Mono"', 'ui-monospace', 'monospace'],
    },
    extend: {
      boxShadow: {
        hair: '0 1px 2px rgba(16,24,40,.04)',
        lift: '0 12px 32px -12px rgba(16,24,40,.18)',
      },
      colors: {
        // the redesign ("the road", docs/redesign/BRIEF.md section 4); WCAG AA checked in road.test.ts
        road: { page: '#F3F4F4', ink: '#1B1D1F', ink2: '#565B60', line: '#D5D8DA', asphalt: '#2C2F32', yellow: '#F5B800', a: '#2563C9', b: '#BF3F19' },
        // two colourblind-safe vehicle colours (blue / vermillion), apart from the teal accent; always shown with A or B
        driverA: '#2a52be',
        driverB: '#b34700',
        topbar: { DEFAULT: '#ffffff', ink: '#101828' },
        graphite: { DEFAULT: '#111318', 800: '#1b1e25', 700: '#2a2e37', ink: '#f2f3f5', muted: '#a3a9b5' },
        paper: '#fcfbf8',
        slate: {
          50: '#0b111c', 100: '#101828', 200: '#1d2939', 300: '#3a4356', 400: '#4a5365', 500: '#5f687a',
          600: '#98a2b3', 700: '#d0d5dd', 800: '#e5e7eb', 900: '#ffffff', 950: '#fcfbf8',
        },
        amber: {
          100: '#4f3400', 200: '#6e4800', 300: '#095853', 400: '#0b6560', 500: '#0b6560', 600: '#074944',
          700: '#e3c58a', 900: '#f3dfb5', 950: '#fbf1dd',
        },
        warn: { DEFAULT: '#8a5a00', ink: '#6e4800', soft: '#fbf1dd', line: '#e3c58a' },
        accent: { DEFAULT: '#0b6560', hover: '#095853', soft: '#e8f3f1', line: '#9ccfca', bright: '#5fc4b8' },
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
