import type { Me, ResultRow, ResultView, Settings } from '@/api'
import type { App as VueApp, Component } from 'vue'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { api } from '@/api'
import App from '@/App.vue'
import DemoLine from '@/components/shared/DemoLine.vue'
import { i18n } from '@/i18n'
import en from '@/locales/en.json'
import es from '@/locales/es.json'
import ResultPanel from '@/screens/ResultPanel.vue'
import ResultsScreen from '@/screens/ResultsScreen.vue'
import SettingsScreen from '@/screens/SettingsScreen.vue'
import { showsAccounts, store } from '@/store'

// The parts a saved result shows below its line are the same on the demo; stubbed so the line is read alone.
vi.mock('@/components/calc/CalcLayout.vue', () => ({ default: { render: () => null } }))

// The public demo (EMBROIDERY_DEMO=1): the lines at the top of every screen say nothing is kept and that what a visitor
// types goes to the demo's server, in the page's language, only while the backend's /api/me says demo; the Accounts
// tab, which holds the solo/team switch, is hidden.

const mounted: VueApp[] = []

afterEach(() => {
  for (const app of mounted.splice(0))
    app.unmount()
  document.body.innerHTML = ''
  i18n.global.locale.value = 'en'
  store.me = null
})

function render() {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(DemoLine) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  return host
}

const line = (host: HTMLElement) => host.querySelector('[data-testid="demo-line"]')?.textContent?.trim() ?? null
const sent = (host: HTMLElement) => host.querySelector('[data-testid="demo-sent"]')?.textContent?.trim() ?? null

describe('the public demo', () => {
  it('shows its two lines in English and in Spanish only when the backend says demo', async () => {
    store.me = { mode: 'solo', signed_in: true, username: 'solo', role: 'poweruser', demo: true }
    const host = render()
    expect(line(host)).toBe('Public demo: nothing is kept. Run and export as many times as you like.')
    expect(sent(host)).toBe('What you type goes to this demo\'s server; other visitors don\'t see it.')
    i18n.global.locale.value = 'es'
    await nextTick()
    expect(line(host)).toBe('Demostración pública: no se guarda nada. Calcule y exporte cuantas veces quiera.')
    expect(sent(host)).toBe('Lo que escriba se envía al servidor de esta demostración; otros visitantes no lo ven.')
  })

  it('shows neither line when the demo is off', () => {
    store.me = { mode: 'solo', signed_in: true, username: 'solo', role: 'admin' }
    const solo = render()
    expect(line(solo)).toBeNull()
    expect(sent(solo)).toBeNull()
    store.me = { mode: 'solo', signed_in: true, username: 'solo', role: 'poweruser', demo: false }
    const off = render()
    expect(line(off)).toBeNull()
    expect(sent(off)).toBeNull()
  })

  it('hides the Accounts tab and its mode switch on the demo, even for an Admin', () => {
    store.me = { mode: 'solo', signed_in: true, username: 'solo', role: 'admin', demo: true }
    expect(showsAccounts()).toBe(false)
    store.me = { mode: 'solo', signed_in: true, username: 'solo', role: 'poweruser', demo: true }
    expect(showsAccounts()).toBe(false)
    // With the demo off, solo use is Admin and has the tab, as today.
    store.me = { mode: 'solo', signed_in: true, username: 'solo', role: 'admin' }
    expect(showsAccounts()).toBe(true)
  })
})

// The page's own parts on the demo, mounted with the backend's answers: the bar's words and no Accounts tab (App.vue),
// the Settings screen's read-only line, the saved results' line and "Run by" column, and a result's line under its name.
// The backend is the real one in the browser test (e2e demo.spec.ts); here its answers are stubbed.
const seed = JSON.parse(readFileSync(resolve(process.cwd(), '../backend/app/seed/settings.json'), 'utf8'))
const ME_DEMO: Me = { mode: 'solo', signed_in: true, username: 'solo', role: 'poweruser', demo: true }
const ME_SOLO: Me = { mode: 'solo', signed_in: true, username: 'solo', role: 'admin' }
const words = { lists: {}, settings: {}, words: {}, warnings: {}, sources: {}, units: {}, notes: {}, choices: {} }
const SETTINGS = {
  version: 1, saved_by: 'app', saved_by_code: 'seed', note: '', note_code: 'seed', saved_at: '2026-12-24T10:00:00+00:00',
  settings: {}, lists: seed.lists, read_only: true, shows_costs: true, source_tags: [], legal_max_hours: 48,
  labels: { en: words, es: words },
} as unknown as Settings
const ROW: ResultRow = { id: 1, name: '', run_by: 'solo', run_at: '2026-12-24T10:00:00+00:00', settings_version: 1, quantity: 1500, stitches: 10000, one_run: false } as ResultRow

function stubBackend(me: Me) {
  vi.spyOn(api, 'me').mockResolvedValue(me)
  vi.spyOn(api, 'settings').mockResolvedValue({ ...SETTINGS, read_only: me.demo === true })
  vi.spyOn(api, 'versions').mockResolvedValue([])
  vi.spyOn(api, 'results').mockResolvedValue([ROW])
  vi.spyOn(api, 'lastInputs').mockResolvedValue({ inputs: null, picture_outdated: false })
  vi.spyOn(api, 'preview').mockReturnValue(new Promise(() => {}))
}

async function mountScreen(component: Component, lang: 'en' | 'es' = 'en') {
  i18n.global.locale.value = lang
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(component) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  await flushPromises()
  return host
}

async function flushPromises() {
  for (let i = 0; i < 5; i++) {
    await new Promise(r => setTimeout(r, 0))
    await nextTick()
  }
}

const text = (host: HTMLElement, id: string) => host.querySelector(`[data-testid="${id}"]`)?.textContent?.replace(/\s+/g, ' ').trim() ?? null
const tabs = (host: HTMLElement) => [...host.querySelectorAll('[role="tab"]')].map(tab => tab.textContent!.trim())

describe('the public demo on the page', () => {
  afterEach(() => {
    // Unmounted first, so no screen reads the settings cleared below.
    for (const app of mounted.splice(0))
      app.unmount()
    vi.restoreAllMocks()
    store.settings = null
    localStorage.clear()
  })

  for (const lang of ['en', 'es'] as const) {
    it(`the bar names the demo visitor, the line shows and no Accounts tab, in ${lang}`, async () => {
      stubBackend(ME_DEMO)
      const host = await mountScreen(App, lang)
      const m = lang === 'en' ? en : es
      expect(text(host, 'who')).toBe(m.who.demo)
      expect(text(host, 'demo-line')).toBe(m.demo.line)
      expect(text(host, 'demo-sent')).toBe(m.demo.sent)
      expect(tabs(host)).not.toContain(m.tabs.accounts)
      expect(tabs(host)).toEqual([m.tabs.simple, m.tabs.calculate, m.tabs.results, m.tabs.settings, m.tabs.guide])
    })
  }

  it('with the demo off, the bar says solo Admin, no line, and the Accounts tab is there', async () => {
    stubBackend(ME_SOLO)
    const host = await mountScreen(App)
    expect(text(host, 'who')).toBe(en.who.solo)
    expect(text(host, 'demo-line')).toBeNull()
    expect(text(host, 'demo-sent')).toBeNull()
    expect(tabs(host)).toContain(en.tabs.accounts)
  })

  for (const [me, lang, line] of [[ME_DEMO, 'en', en.settings.demoReadOnly], [ME_DEMO, 'es', es.settings.demoReadOnly]] as const) {
    it(`the Settings screen reads only with the demo's line, and no save, in ${lang}`, async () => {
      stubBackend(me)
      store.me = me
      store.settings = await api.settings()
      const host = await mountScreen(SettingsScreen, lang)
      expect(text(host, 'settings-read-only')).toBe(line)
      const buttons = [...host.querySelectorAll('button')].map(b => b.textContent!.trim())
      expect(buttons).not.toContain((lang === 'en' ? en : es).settings.save)
    })
  }

  it('with the demo off, solo use has no read-only line and has the save', async () => {
    stubBackend(ME_SOLO)
    store.me = ME_SOLO
    store.settings = await api.settings()
    const host = await mountScreen(SettingsScreen)
    expect(text(host, 'settings-read-only')).toBeNull()
    expect([...host.querySelectorAll('button')].map(b => b.textContent!.trim())).toContain(en.settings.save)
  })

  it('with the demo off, a Reader\'s Settings line is the usual one', async () => {
    const reader: Me = { mode: 'team', signed_in: true, username: 'pat', role: 'reader' }
    stubBackend(reader)
    store.me = reader
    store.settings = { ...SETTINGS, read_only: true }
    const host = await mountScreen(SettingsScreen)
    expect(text(host, 'settings-read-only')).toBe(en.settings.readOnly)
  })

  for (const [me, lang, line, by] of [
    [ME_DEMO, 'en', en.results.demoAddOnly, en.settings.by.demo],
    [ME_DEMO, 'es', es.results.demoAddOnly, es.settings.by.demo],
    [ME_SOLO, 'en', en.results.addOnly, en.settings.by.solo],
  ] as const) {
    it(`the saved results say ${by} in Run by, under their own line (${lang}, demo ${me.demo === true})`, async () => {
      stubBackend(me)
      store.me = me
      const host = await mountScreen(ResultsScreen, lang)
      expect(text(host, 'results-add-only')).toBe(line)
      await vi.waitFor(() => expect(host.querySelector('[col-id="run_by"][role="gridcell"]')?.textContent?.trim()).toBe(by))
    })
  }
})

// A result's line under its name: its heavy parts (the answer, the files, the materials, the math) are the same on the
// demo and are left out here; the browser test opens a real one.
describe('a saved result\'s line under its name', () => {
  afterEach(() => vi.restoreAllMocks())
  const VIEW = { id: 1, name: 'Order 1', run_by: 'solo', run_at: '2026-12-24T10:00:00+00:00', settings_version: 1, inputs: {}, output: {}, one_run_changes: {}, shows_costs: true } as unknown as ResultView
  for (const [onDemoRow, lang, start] of [
    [true, 'en', 'Run on the public demo on '],
    [true, 'es', 'Calculado en la demostración pública el '],
    [false, 'en', 'Run on this computer on '],
  ] as const) {
    it(`reads "${start.trim()}" for a run ${onDemoRow ? 'made on' : 'made off'} the demo (${lang})`, async () => {
      vi.spyOn(api, 'result').mockResolvedValue(onDemoRow ? { ...VIEW, on_demo: true } : VIEW)
      i18n.global.locale.value = lang
      const host = document.createElement('div')
      document.body.append(host)
      const app = createApp({ render: () => h(ResultPanel, { id: 1 }) }).use(i18n)
      app.mount(host)
      mounted.push(app)
      await flushPromises()
      expect(text(host, 'result-meta')!.startsWith(start)).toBe(true)
    })
  }
})
