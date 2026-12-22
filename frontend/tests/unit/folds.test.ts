import type { ResultView } from '@/api'
import { afterEach, describe, expect, it } from 'vitest'
import type { App } from 'vue'
import { createApp, h, nextTick } from 'vue'
import ResultDetails from '@/components/embroidery/ResultDetails.vue'
import { i18n } from '@/i18n'
import { reveal } from '@/lib/folds'

// The working detail under the answer starts folded (reviewer feedback, Dec 21): the math, the heads compared, the
// tables and the settings each open with their own button, which says what it does and names its section.

const VIEW = {
  output: { inputs_used: {}, defaults_used: [] },
  math: [{
    key: 'cycle',
    title: 'Cycle',
    result: '72 min',
    formulas: [{ code: 'cycle', formula: [{ type: 'name', text: 'Cycle' }, { type: 'op', text: ' = (A) × (B)' }], values: [{ text: '= (6) × (12) = ' }, { text: '72' }], unit: 'min' }],
  }],
} as unknown as ResultView

// Every app a test mounts is unmounted before the next, and the data grid's queued work (it batches its events into
// one timer) is let run while the page still exists: otherwise the timer can fire after the test file's page is torn
// down, and fails with "window is not defined".
const mounted: App[] = []

afterEach(async () => {
  for (const app of mounted.splice(0))
    app.unmount()
  await new Promise(resolve => setTimeout(resolve, 0))
  document.body.innerHTML = ''
  i18n.global.locale.value = 'en'
})

function render() {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(ResultDetails, { view: VIEW, mathId: 'm' }) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  const math = host.querySelector('[data-testid="math"]') as HTMLElement
  const button = math.querySelector('[data-testid="fold-toggle"]') as HTMLButtonElement
  const body = math.querySelector('[data-testid="math-body"]') as HTMLElement
  return { app, math, button, body }
}

describe('the math under the answer', () => {
  it('starts folded behind a button that says what it opens', () => {
    const { button, body } = render()
    expect(button.getAttribute('aria-expanded')).toBe('false')
    expect(button.getAttribute('aria-controls')).toBe(body.id)
    expect(button.textContent).toContain('Show how this was calculated')
    expect(body.style.display).toBe('none')
    // Folded is not removed: the formulas are on the page, one press away
    expect(body.textContent).toContain('Cycle = (A) × (B)')
  })

  it('opens and closes with its button, and says so', async () => {
    const { button, body } = render()
    button.click()
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('true')
    expect(button.textContent).toContain('Hide how this was calculated')
    expect(body.style.display).toBe('')
    button.click()
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('false')
    expect(body.style.display).toBe('none')
  })

  it('opens from a link that points at it, such as See the math', async () => {
    const { button, body } = render()
    expect(reveal('m')).toBe(true)
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('true')
    expect(body.style.display).toBe('')
    expect(reveal('not-on-the-page')).toBe(false)
  })

  it('is forgotten when the result leaves the page', () => {
    const { app } = render()
    mounted.splice(mounted.indexOf(app), 1)
    app.unmount()
    expect(reveal('m')).toBe(false)
  })

  it('speaks Spanish', async () => {
    i18n.global.locale.value = 'es'
    const { button } = render()
    await nextTick()
    expect(button.textContent).toContain('Ver cómo se calculó')
  })
})

// The settings table carries each setting's flags. It opens by itself when this result changed a setting for this run
// only, so that flag is in view; a setting the shop tuned once (differs from default) leaves it folded.
function withSettings(flags: { differs_from_default: boolean, one_run: boolean, estimated?: boolean }, rows = 1): ResultView {
  return {
    ...VIEW,
    settings: Array.from({ length: rows }, (_, i) => ({ name: `speed_spm_${i}`, estimated: false, ...flags })),
    shown: { columns: [], rows: [], settings_columns: ['Setting', 'Flags'], settings: [['Speed', flags.one_run ? 'Changed for this run only' : '']], warnings: [], head_title: 'Heads compared', head_columns: [], heads: [] },
  } as unknown as ResultView
}

function settingsHost(view: ResultView) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(ResultDetails, { view, mathId: 'm' }) }).use(i18n)
  app.mount(host)
  mounted.push(app)
  return host
}

function settingsButton(view: ResultView) {
  return settingsHost(view).querySelector('[data-testid="settings-used"] [data-testid="fold-toggle"]') as HTMLButtonElement
}

describe('the settings this result used', () => {
  it('start folded when no setting was changed for this run', async () => {
    const button = settingsButton(withSettings({ differs_from_default: false, one_run: false }))
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('false')
  })

  it('open by themselves when a setting was changed for this run only', async () => {
    const button = settingsButton(withSettings({ differs_from_default: false, one_run: true }))
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('true')
  })

  it('count their estimated settings in the heading, so that flag stays in view while folded', async () => {
    const host = settingsHost(withSettings({ differs_from_default: false, one_run: false, estimated: true }))
    await nextTick()
    expect(host.querySelector('[data-testid="settings-used"] [data-testid="fold-toggle"]')!.getAttribute('aria-expanded')).toBe('false')
    const count = host.querySelector('[data-testid="estimate-count"]') as HTMLElement
    expect(count.textContent!.trim()).toBe('1 setting is estimated until verified')
    expect(count.closest('[id$="-body"]')).toBeNull()
    const two = settingsHost(withSettings({ differs_from_default: false, one_run: false, estimated: true }, 2))
    await nextTick()
    expect(two.querySelector('[data-testid="estimate-count"]')!.textContent!.trim()).toBe('2 settings are estimated until verified')
  })

  it('show no count when no setting is estimated', async () => {
    const host = settingsHost(withSettings({ differs_from_default: false, one_run: false, estimated: false }))
    await nextTick()
    expect(host.querySelector('[data-testid="estimate-count"]')).toBeNull()
  })

  it('stay folded when a setting only differs from its default, as a shop\'s tuned settings do on every run', async () => {
    const button = settingsButton(withSettings({ differs_from_default: true, one_run: false }))
    await nextTick()
    expect(button.getAttribute('aria-expanded')).toBe('false')
  })
})
