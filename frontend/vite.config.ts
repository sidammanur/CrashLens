/// <reference types="vitest/config" />
import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// API runs on :8000 (uvicorn) unless CRASHLENS_API_PORT says otherwise. The app calls /api/*; the proxy strips the
// prefix.
export default defineConfig(({ mode }) => {
  const apiPort = loadEnv(mode, '.', 'CRASHLENS_').CRASHLENS_API_PORT || '8000'
  const proxy = {
    '/api': {
      target: `http://127.0.0.1:${apiPort}`,
      changeOrigin: true,
      rewrite: (p: string) => p.replace(/^\/api/, ''),
    },
  }
  return {
  plugins: [react()],
  server: { port: 5173, proxy },
  preview: { proxy }, // the production build served locally (Lighthouse) talks to the same API
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test-setup.ts'],
    exclude: ['e2e/**', 'node_modules/**', 'dist/**'],  // Playwright runs e2e/ (npx playwright test)
  },
}
})
