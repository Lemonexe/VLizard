import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const cli = fileURLToPath(import.meta.resolve('@playwright/test/cli'));
// First-run seeding only happens when the backend's directory does not exist.
const appDir = await mkdtemp(join(tmpdir(), 'vlizard-e2e-'));

try {
    const playwright = spawn(process.execPath, [cli, 'test', ...process.argv.slice(2)], {
        env: { ...process.env, VLIZARD_E2E_APP_DIR: appDir },
        stdio: 'inherit',
    });
    const forwardSignal = (signal) => playwright.kill(signal);
    process.once('SIGINT', forwardSignal);
    process.once('SIGTERM', forwardSignal);

    try {
        const [code] = await once(playwright, 'exit');
        process.exitCode = code ?? 1;
    } finally {
        process.off('SIGINT', forwardSignal);
        process.off('SIGTERM', forwardSignal);
    }
} finally {
    await rm(appDir, { recursive: true, force: true });
}
