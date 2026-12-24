import { afterEach, describe, expect, it } from 'vitest'
import type { App } from 'vue'
import { createApp, h, nextTick } from 'vue'
import DemoLine from '@/components/shared/DemoLine.vue'
import { i18n } from '@/i18n'
import { showsAccounts, store } from '@/store'

// The public demo (EMBROIDERY_DEMO=1): the line at the top of every screen says nothing is kept, in the page's
// language, only while the backend's /api/me says demo; the Accounts tab, which holds the solo/team switch, is hidden.

const mounted: App[] = []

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

describe('the public demo', () => {
  it('shows its line in English and in Spanish only when the backend says demo', async () => {
    store.me = { mode: 'solo', signed_in: true, username: 'solo', role: 'poweruser', demo: true }
    const host = render()
    expect(line(host)).toBe('Public demo: nothing is kept. Run and export as many times as you like.')
    i18n.global.locale.value = 'es'
    await nextTick()
    expect(line(host)).toBe('Demostración pública: no se guarda nada. Calcule y exporte cuantas veces quiera.')
  })

  it('shows no line when the demo is off', () => {
    store.me = { mode: 'solo', signed_in: true, username: 'solo', role: 'admin' }
    expect(line(render())).toBeNull()
    store.me = { mode: 'solo', signed_in: true, username: 'solo', role: 'poweruser', demo: false }
    expect(line(render())).toBeNull()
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
