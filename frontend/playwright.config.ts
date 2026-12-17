import { defineConfig, devices } from '@playwright/test'

/** End-to-end: the real app (Vite) against the real API on a temporary data folder (e2e/serve-backend.sh).
 * Run: npx playwright test (or make e2e). The upload flow runs the real detector on a synthetic sample clip. */
export default defineConfig({
  testDir: './e2e',
  testMatch: '*.spec.ts',
  timeout: 240_000,
  expect: { timeout: 20_000 },
  workers: 1,
  reporter: [['list']],
  use: {
    baseURL: 'http://localhost:5197',
    ...devices['Desktop Chrome'],
    viewport: { width: 1440, height: 900 },
    launchOptions: { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] },
  },
  webServer: [
    { command: './e2e/serve-backend.sh', url: 'http://127.0.0.1:8013/health', reuseExistingServer: false, timeout: 60_000 },
    { command: 'CRASHLENS_API_PORT=8013 npx vite --port 5197 --strictPort', url: 'http://localhost:5197', reuseExistingServer: false, timeout: 60_000 },
  ],
})
