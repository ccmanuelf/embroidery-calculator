import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { defineConfig } from '@playwright/test'
import { readPorts } from './ports.js'

const backend = `http://127.0.0.1:${readPorts().backend}`
// A second backend runs as the public demo (EMBROIDERY_DEMO=1) on a port of its own, for demo.spec.ts alone, which
// reads it from the environment the workers inherit.
process.env.EMBROIDERY_DEMO_PORT ||= String(readPorts().backend + 1000)
const DEMO_PORT = process.env.EMBROIDERY_DEMO_PORT
// Each run starts on an empty database of its own, so a saved result from your own use never meets a test. Playwright
// loads this file again in each worker: the folder is made once, by the first process, which removes it as it exits.
if (!process.env.EMBROIDERY_E2E_DIR) {
  const folder = mkdtempSync(join(tmpdir(), 'embroidery-e2e-'))
  process.env.EMBROIDERY_E2E_DIR = folder
  process.on('exit', () => rmSync(folder, { recursive: true, force: true }))
}
const database = join(process.env.EMBROIDERY_E2E_DIR, 'test.sqlite')
const demoDatabase = join(process.env.EMBROIDERY_E2E_DIR, 'demo.sqlite')

export default defineConfig({
  testDir: 'tests/e2e',
  reporter: 'list',
  use: {
    baseURL: backend,
    viewport: { width: 1280, height: 800 },
  },
  webServer: [
    {
      // The real backend serving the real build, started the way the README starts it. It needs backend/.venv: see
      // the README. A shell with the demo's switch exported does not make it the demo.
      command: 'npm run build && npm run backend',
      url: `${backend}/api/health`,
      env: { EMBROIDERY_DB: database, EMBROIDERY_DEMO: '' },
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      // The same build served as the public demo, on its own database. Playwright starts the servers in order, so the
      // build above is done before this one starts.
      command: 'npm run backend',
      url: `http://127.0.0.1:${DEMO_PORT}/api/health`,
      env: { EMBROIDERY_DB: demoDatabase, EMBROIDERY_DEMO: '1', BACKEND_PORT: DEMO_PORT },
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
})
