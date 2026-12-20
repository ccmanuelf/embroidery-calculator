import type { ResultView } from '@/api'
import { afterEach, describe, expect, it } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { createI18n } from 'vue-i18n'
import EmbroideryAnswer from '@/components/embroidery/EmbroideryAnswer.vue'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

// The people line under the answer: one person and one operator read without a plural, and the hooping is said in
// words for a machine hooped on spare frames as much as for one hooped on the machine.
function view(operator: Record<string, unknown>, heads: number): ResultView {
  return {
    output: {
      capacity: { pieces_per_week: 276, weeks_for_order: 3.62, machine_hours_per_week: 46 },
      machine: { hours_per_order: 166.67, heads, name: 'Machine 1' },
      inputs_used: { quantity: 1000 },
      operator,
    },
  } as unknown as ResultView
}

async function render(locale: 'en' | 'es', operator: Record<string, unknown>, heads = 1) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(EmbroideryAnswer, { view: view(operator, heads), empty: '' }) })
  app.use(createI18n({ legacy: false, locale, messages: { en, es } }))
  app.mount(host)
  await nextTick()
  return host.querySelector('[data-testid="answer-people"]')!.textContent!.replace(/\s+/g, ' ')
}

afterEach(() => {
  document.body.innerHTML = ''
})

const ONE = { people_needed: 1, operators_exact: 1, heads_per_operator: 1, limited_by: 'machine', pieces_per_operator_week: 940.9, hooping: 'machine' }

describe('the people under the answer', () => {
  it('reads in the singular for one person on one head, in English and Spanish', async () => {
    const enText = await render('en', ONE)
    expect(enText).toContain('People needed: 1 · operators on this machine: 1.00 · heads per operator: 1')
    expect(enText).not.toMatch(/\b1 (people|heads|operators)\b/)
    const esText = await render('es', ONE)
    expect(esText).toContain('Personas necesarias: 1 · operadores en esta máquina: 1.00 · cabezas por operador: 1')
    expect(esText).not.toMatch(/\b1 (personas|cabezas|operadores)\b/)
  })

  it('says a multi-head machine is hooped on spare frames while it sews', async () => {
    const text = await render('en', { ...ONE, people_needed: 2, operators_exact: 1.5, heads_per_operator: 4, hooping: 'frames' }, 6)
    expect(text).toContain('Hooped on spare frames while the heads sew: the machine stops only for the frame change')
    expect(await render('es', { ...ONE, hooping: 'frames' }, 6)).toContain('Embastado en bastidores de repuesto')
  })
})
