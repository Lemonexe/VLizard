import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { defineConfig } from '@playwright/test';

const appDir = process.env.VLIZARD_E2E_APP_DIR;
if (!appDir) throw new Error('Run npm run test:e2e to start the backend with isolated storage.');

const frontend = 'http://127.0.0.1:4173';
const backend = 'http://127.0.0.1:37138';

export default defineConfig({
    testDir: './e2e',
    testMatch: '**/*.e2e.ts',
    workers: 1,
    retries: 0,
    timeout: 60_000,
    use: {
        baseURL: frontend,
        browserName: 'chromium',
        locale: 'en-US',
        viewport: { width: 1280, height: 1024 },
        trace: 'retain-on-failure',
        screenshot: 'only-on-failure',
    },
    webServer: [
        {
            name: 'Flask',
            command: 'uv run --locked python serve_dev.py port=37138',
            cwd: fileURLToPath(new URL('../appPy/', import.meta.url)),
            url: `${backend}/is_it_up`,
            reuseExistingServer: false,
            env: { VLIZARD_APP_DIR: appDir, MPLCONFIGDIR: join(appDir, 'matplotlib') },
        },
        {
            name: 'Vite',
            command: 'npm run dev:renderer -- --host 127.0.0.1 --port 4173 --strictPort',
            url: frontend,
            reuseExistingServer: false,
            env: { VITE_API_BASE_URL: '/api', VLIZARD_API_PROXY_TARGET: backend },
        },
    ],
});
