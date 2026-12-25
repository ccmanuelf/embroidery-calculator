// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs'
import { dirname, normalize } from 'node:path'
import { afterAll, expect, it, vi } from 'vitest'
import playwrightConfig from '../../playwright.config'
import { readPorts } from '../../ports.js'
import viteConfig from '../../vite.config'

// Loading the Playwright config makes its database folder unless one is already named, and removes it only when the
// process that loaded it exits normally, which a Vitest worker does not. Naming one here, before the imports run,
// keeps a unit run from leaving a folder behind; nothing in this repository creates the folder named.
const named = vi.hoisted(() => {
  const before = process.env.EMBROIDERY_E2E_DIR
  process.env.EMBROIDERY_E2E_DIR = `${process.cwd()}/.no-such-folder-embroidery-unit`
  return { before, folder: process.env.EMBROIDERY_E2E_DIR }
})
afterAll(() => {
  if (named.before === undefined)
    delete process.env.EMBROIDERY_E2E_DIR
  else
    process.env.EMBROIDERY_E2E_DIR = named.before
})

const ports = readPorts()
// The browser tests start two backends from the same build: the app as it runs on main, then the public demo.
type Server = { url: string, command: string, reuseExistingServer: boolean, env: Record<string, string> }
const [main, demo] = playwrightConfig.webServer as Server[]

it('the dev proxy and the browser tests reach the backend on BACKEND_PORT, started the way the README starts it', () => {
  const { url, command, reuseExistingServer } = main!
  const addresses = {
    proxy: new URL((viteConfig.server?.proxy?.['/api'] as { target: string }).target),
    waitedOn: new URL(url),
    baseURL: new URL(playwrightConfig.use?.baseURL as string),
  }

  expect(command).toBe('npm run build && npm run backend')
  // A backend already on the port would serve an old build to the tests: the run must stop instead (README › Test).
  expect(reuseExistingServer).toBe(false)
  for (const [name, address] of Object.entries(addresses))
    expect(`${address.hostname}:${address.port}`, name).toBe(`127.0.0.1:${ports.backend}`)
})

it('the public demo\'s browser tests reach a second backend, the demo, on its own port and database', () => {
  expect(demo!.command).toBe('npm run backend')
  expect(demo!.reuseExistingServer).toBe(false)
  expect(demo!.env.EMBROIDERY_DEMO).toBe('1')
  expect(main!.env.EMBROIDERY_DEMO).toBe('')
  const address = new URL(demo!.url)
  expect(address.hostname).toBe('127.0.0.1')
  expect(Number(address.port)).not.toBe(ports.backend)
  expect(Number(address.port)).not.toBe(ports.frontend)
  expect(demo!.env.BACKEND_PORT).toBe(address.port)
  expect(demo!.env.EMBROIDERY_DB).not.toBe(main!.env.EMBROIDERY_DB)
  expect(dirname(demo!.env.EMBROIDERY_DB!)).toBe(normalize(named.folder))
})

it('npm run dev serves the page on FRONTEND_PORT, and stops rather than move to another port', () => {
  expect(viteConfig.server?.port).toBe(ports.frontend)
  expect(viteConfig.server?.strictPort).toBe(true)
})

it('npm run dev listens on the IPv4 loopback the README names and passes the page\'s own host to the backend', () => {
  // On an IPv6-only listen, http://127.0.0.1:FRONTEND_PORT is refused; with the host rewritten to the backend's, its
  // same-site check sees another site and answers 403.
  expect(viteConfig.server?.host).toBe('127.0.0.1')
  expect((viteConfig.server?.proxy?.['/api'] as { changeOrigin?: boolean }).changeOrigin).toBe(false)
})

it('neither config writes a port number: both take it from ports.js', () => {
  for (const config of ['vite.config.ts', 'playwright.config.ts']) {
    const text = readFileSync(new URL(`../../${config}`, import.meta.url), 'utf8')
    expect(text, config).not.toMatch(/(127\.0\.0\.1|localhost):\d|--port\s+\d|\bport:\s*\d|\b(8000|5173)\b/)
  }
})

it('loading the browser tests\' config here makes no folder', () => {
  const database = main!.env.EMBROIDERY_DB!
  expect(dirname(database)).toBe(normalize(named.folder))
  expect(existsSync(named.folder)).toBe(false)
})
