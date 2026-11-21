/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        driverA: '#3b82f6',
        driverB: '#ef4444',
      },
    },
  },
  plugins: [],
}
