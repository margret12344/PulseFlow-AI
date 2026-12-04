import { defineConfig } from '@playwright/test';

const baseURL = 'http://127.0.0.1:15173';
const target = process.env.PULSEFLOW_E2E_API_TARGET;
if (!target || !process.env.PULSEFLOW_E2E_ADMIN_EMAIL || !process.env.PULSEFLOW_E2E_ADMIN_PASSWORD) {
  throw new Error('Set PULSEFLOW_E2E_API_TARGET, PULSEFLOW_E2E_ADMIN_EMAIL, and PULSEFLOW_E2E_ADMIN_PASSWORD for a disposable FastAPI database. This suite creates records.');
}

export default defineConfig({
  testDir: './e2e',
  timeout: 300_000,
  expect: { timeout: 18_000 },
  use: { baseURL, trace: 'off', video: 'off', screenshot: 'off' },
  webServer: {
    // Pass only the proxy setting to Vite; do not expose test credentials to the app.
    command: 'env -u PULSEFLOW_E2E_ADMIN_EMAIL -u PULSEFLOW_E2E_ADMIN_PASSWORD npm run preview -- --port 15173',
    env: { PULSEFLOW_API_PROXY_TARGET: target },
    url: `${baseURL}/api/health/db`,
    reuseExistingServer: false,
  },
});
