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
    // one radius (brief section 4): every named size is 4 px; `full` stays for dots and round markers only
    borderRadius: { none: '0', sm: '4px', DEFAULT: '4px', md: '4px', lg: '4px', xl: '4px', '2xl': '4px', full: '9999px', road: '4px' },
    fontFamily: {
      // Overpass for everything, Overpass Mono for measured values and code (brief section 4); the old names map here
      sans: ['Overpass', 'system-ui', 'sans-serif'],
      serif: ['Overpass', 'system-ui', 'sans-serif'],
      mono: ['"Overpass Mono"', 'ui-monospace', 'monospace'],
      road: ['Overpass', 'system-ui', 'sans-serif'],
      'road-mono': ['"Overpass Mono"', 'ui-monospace', 'monospace'],
    },
    extend: {
      boxShadow: {
        hair: 'none', // no shadows (brief section 4)
        lift: 'none',
      },
      colors: {
        // the redesign ("the road", docs/redesign/BRIEF.md section 4); WCAG AA checked in road.test.ts
        road: { page: '#F3F4F4', ink: '#1B1D1F', ink2: '#565B60', line: '#D5D8DA', asphalt: '#2C2F32', yellow: '#F5B800', a: '#2563C9', b: '#BF3F19' },
        // two colourblind-safe vehicle colours (blue / vermillion), apart from the teal accent; always shown with A or B
        driverA: '#2563C9', // the road palette's car colours (passes AA as text; lib/roadColors.test.ts)
        driverB: '#BF3F19',
        topbar: { DEFAULT: '#ffffff', ink: '#101828' },
        graphite: { DEFAULT: '#2C2F32', 800: '#25282B', 700: '#3A3E42', ink: '#F3F4F4', muted: '#B7BCC0' }, // asphalt
        paper: '#F3F4F4',
        slate: {
          // the road palette: 950 page, 900 surface, 800 hairline, 500 secondary text (AA), 100 text
          50: '#111315', 100: '#1B1D1F', 200: '#26292C', 300: '#3F4448', 400: '#4D5257', 500: '#565B60',
          600: '#8A9096', 700: '#C4C8CB', 800: '#D5D8DA', 900: '#FFFFFF', 950: '#F3F4F4',
        },
        amber: {
          100: '#4f3400', 200: '#6e4800', 300: '#1B1D1F', 400: '#1B1D1F', 500: '#1B1D1F', 600: '#000000',
          700: '#e3c58a', 900: '#f3dfb5', 950: '#fbf1dd',
        },
        warn: { DEFAULT: '#8a5a00', ink: '#6e4800', soft: '#fbf1dd', line: '#e3c58a' },
        // the old teal accent is retired: links and outlines are ink; the one accent is lane yellow (bright, focus ring)
        accent: { DEFAULT: '#1B1D1F', hover: '#000000', soft: '#E9EBEC', line: '#C4C8CB', bright: '#F5B800' },
        red: {
          200: '#7f1f16', 300: '#a3281d', 500: '#a3281d', 700: '#e3a59e', 800: '#efc6c1', 900: '#f6e3e1', 950: '#fbf0ef',
        },
        emerald: {
          // no green tags: green is only for a traffic light's state (brief section 4); these read as neutral
          100: '#1B1D1F', 200: '#26292C', 300: '#3F4448', 400: '#3F4448', 500: '#565B60', 700: '#C4C8CB',
          800: '#D5D8DA', 950: '#E9EBEC',
        },
      },
    },
  },
  plugins: [],
}
