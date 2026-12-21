import type { ResultView } from '@/api'
import { afterEach, describe, expect, it } from 'vitest'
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

afterEach(() => {
  document.body.innerHTML = ''
  i18n.global.locale.value = 'en'
})

function render() {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(ResultDetails, { view: VIEW, mathId: 'm' }) }).use(i18n)
  app.mount(host)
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
