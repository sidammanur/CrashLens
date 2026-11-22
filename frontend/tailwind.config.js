/** @type {import('tailwindcss').Config} */
// Evidence-report look: warm paper, ink text, one ochre accent; square corners, no shadows or gradients.
// The `slate` scale is inverted (950 = paper, 100 = ink) so every component flips from dark to light in one place.
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    borderRadius: { none: '0', sm: '0', DEFAULT: '2px', md: '2px', lg: '2px', full: '9999px' },
    fontFamily: {
      sans: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
      serif: ['"IBM Plex Serif"', 'Georgia', 'serif'],
      mono: ['"IBM Plex Mono"', 'ui-monospace', 'monospace'],
    },
    extend: {
      colors: {
        driverA: '#2f5fb3',
        driverB: '#b3332b',
        slate: {
          50: '#0f0e0c', 100: '#1d1b17', 200: '#2b2924', 300: '#3b3832', 400: '#57534a', 500: '#6f6a5f',
          600: '#8d877b', 700: '#b9b2a2', 800: '#d8d2c4', 900: '#ece8de', 950: '#f6f3ec',
        },
        amber: {
          100: '#4a2a05', 200: '#6b3a06', 300: '#8a4b08', 400: '#a35a0c', 500: '#8a4b08', 600: '#6b3a06',
          700: '#c9a77a', 950: '#f6ecdc',
        },
        red: {
          200: '#6e1d18', 300: '#9b2a22', 500: '#a8382f', 700: '#c9938d', 800: '#dcb2ad', 900: '#f1dcd9', 950: '#f8ecea',
        },
        emerald: {
          100: '#1f3d27', 200: '#25482e', 300: '#2f6b3f', 400: '#2f6b3f', 500: '#3d7a4d', 700: '#9fbfa8',
          800: '#bcd3c2', 950: '#e9f1eb',
        },
      },
    },
  },
  plugins: [],
}
