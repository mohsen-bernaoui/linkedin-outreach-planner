import { defineConfig } from '@playwright/test';

/** Runs against a copy of the app filled with tests/sample_data.py, never against yours. See README. */
export default defineConfig({
  testDir: 'e2e',
  workers: 1,
  reporter: 'line',
  timeout: 60_000,
  use: {
    baseURL: process.env.APP_URL ?? 'http://localhost:8001',
    channel: process.env.CI ? undefined : 'msedge',
    viewport: { width: 1280, height: 800 },
  },
});
