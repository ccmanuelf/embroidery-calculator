import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig } from '@playwright/test'
import { readPorts } from './ports.js'

const backend = `http://127.0.0.1:${readPorts().backend}`
// Each run starts on an empty database of its own, so a saved result from your own use never meets a test. Playwright
// loads this file again in each worker: the folder is made once, by the first process, which removes it as it exits.
if (!process.env.EMBROIDERY_E2E_DIR) {
  const folder = mkdtempSync(join(tmpdir(), 'embroidery-e2e-'))
  process.env.EMBROIDERY_E2E_DIR = folder
  process.on('exit', () => rmSync(folder, { recursive: true, force: true }))
}
const database = join(process.env.EMBROIDERY_E2E_DIR, 'test.sqlite')

export default defineConfig({
  testDir: 'tests/e2e',
  reporter: 'list',
  use: {
    baseURL: backend,
    viewport: { width: 1280, height: 800 },
  },
  webServer: {
    // The real backend serving the real build, started the way the README starts it. It needs backend/.venv: see the
    // README.
    command: 'npm run build && npm run backend',
    url: `${backend}/api/health`,
    env: { EMBROIDERY_DB: database },
    reuseExistingServer: false,
    timeout: 120_000,
  },
})
