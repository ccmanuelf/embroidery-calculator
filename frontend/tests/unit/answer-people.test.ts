import type { ResultView } from '@/api'
import { afterEach, describe, expect, it } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { createI18n } from 'vue-i18n'
import EmbroideryAnswer from '@/components/embroidery/EmbroideryAnswer.vue'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

// The answer in the embroidery floor's order (owner, Dec 20): the rate (per head, per operator, then the whole job;
// an hour, then a shift), the time to finish, then the people. One person and one operator read without a plural,
// the hooping is said in words, a head's wait for its operator is named, and a due date says whether the order fits.
function view(operator: Record<string, unknown> | null, heads: number, extra: Record<string, unknown> = {}): ResultView {
  return {
    output: {
      capacity: { pieces_per_week: 276, weeks_for_order: 3.62, machine_hours_per_week: 46 },
      machine: { hours_per_order: 166.67, heads, name: 'Machine 1' },
      inputs_used: { quantity: 1000 },
      operator,
      rate: { shift_hours: 8, per_head_hour: 6, per_head_shift: 48, per_operator_hour: operator ? 24 : null, per_operator_shift: operator ? 192 : null, per_job_hour: 6 * heads, per_job_shift: 48 * heads, shifts_for_order: 20.83 },
      due: null,
      ...extra,
    },
  } as unknown as ResultView
}

async function render(locale: 'en' | 'es', v: ResultView) {
  const host = document.createElement('div')
  document.body.append(host)
  const app = createApp({ render: () => h(EmbroideryAnswer, { view: v, empty: '' }) })
  app.use(createI18n({ legacy: false, locale, messages: { en, es } }))
  app.mount(host)
  await nextTick()
  const text = (id: string) => host.querySelector(`[data-testid="${id}"]`)?.textContent?.replace(/\s+/g, ' ').trim() ?? ''
  return { host, text }
}

afterEach(() => {
  document.body.innerHTML = ''
})

const ONE = { people_needed: 1, operators_exact: 0.25, heads_per_operator: 4, limited_by: 'operator', pieces_per_operator_week: 1104, hooping: 'machine', head_wait_min: 4.7667 }

describe('the answer, in the floor\'s order', () => {
  it('leads with the rate: per head, per operator, then the whole job, an hour and then a shift', async () => {
    const { host, text } = await render('en', view(ONE, 1))
    expect(text('answer-value')).toBe('6.0')
    expect(text('answer-second')).toBe('48.0 a shift of 8 h')
    const rows = [...host.querySelectorAll('[data-testid="answer-rate"] tbody tr')].map(r => [...r.children].map(c => c.textContent!.trim()).join(' '))
    expect(rows).toEqual(['Per head 6.0 48.0', 'Per operator, 4 heads 24.0 192.0', 'Whole job, 1 head 6.0 48.0'])
    const headers = [...host.querySelectorAll('[data-testid="answer-rate"] thead th')].map(c => c.textContent!.trim())
    expect(headers.slice(1)).toEqual(['An hour', 'A shift (8\u00a0h)'])
    // then the time, then the people, in that order on the card
    const order = ['answer-rate', 'answer-time', 'answer-people'].map(id => host.innerHTML.indexOf(`data-testid="${id}"`))
    expect(order).toEqual([...order].sort((x, y) => x - y))
    expect(text('answer-time')).toContain('166.67 machine hours · 20.83 shifts of 8 h · 3.62 weeks')
  })

  it('puts the people needed up front, names the head\'s wait, and explains one operator shared with other machines', async () => {
    const { text } = await render('en', view(ONE, 1))
    expect(text('answer-people-needed')).toBe('1 person needed')
    const people = text('answer-people')
    expect(people).toContain('0.25 operators for 1 head, 4 heads each')
    expect(people).toContain('Each head waits 4.77 min a piece for its operator, after it sews')
    expect(people).toContain('One operator tends 4 heads: the one here and 3 on other machines, so this machine gets 0.25 of an operator')
    expect(people).not.toMatch(/\b1 (people|heads|operators)\b/)
    const es_ = await render('es', view(ONE, 1))
    expect(es_.text('answer-people-needed')).toBe('1 persona necesaria')
    expect(es_.text('answer-people')).toContain('Cada cabeza espera 4.77 min por pieza a su operador')
    expect(es_.text('answer-people')).not.toMatch(/\b1 (personas|cabezas|operadores)\b/)
  })

  it('says a multi-head machine is hooped on spare frames, and that its heads do not wait when the machine sets the pace', async () => {
    const frames = { ...ONE, people_needed: 2, operators_exact: 1.5, limited_by: 'machine', hooping: 'frames', head_wait_min: 0 }
    const { text } = await render('en', view(frames, 6))
    expect(text('answer-people')).toContain('Hooped on spare frames while the heads sew: the machine stops only for the frame change')
    expect(text('answer-people')).toContain('Heads don\'t wait: the machine sets the pace')
    expect(text('answer-people')).not.toContain('other machines')
    expect((await render('es', view(frames, 6))).text('answer-people')).toContain('Embastado en bastidores de repuesto')
  })

  it('with a due date, says whether the order fits and what would finish it by then', async () => {
    const short = { due_date: '2027-01-18', days_left: 14, hours_available: 92, hours_spare: -74.67, fits: false, heads_needed: 2, people_needed: 1 }
    const { text } = await render('en', view(ONE, 1, { due: short }))
    expect(text('answer-due')).toBe('Due 2027-01-18: 14 days left, 92.00 machine hours. The order is 74.67 h short.')
    expect(text('answer-people')).toContain('To finish by 2027-01-18: 2 heads of this kind and 1 person')
    const fits = { ...short, hours_available: 184, hours_spare: 17.33, fits: true, heads_needed: 1 }
    expect((await render('es', view(ONE, 1, { due: fits }))).text('answer-due')).toBe('Entrega 2027-01-18: quedan 14 días, 184.00 horas de máquina. La orden alcanza, con 17.33 h de sobra.')
  })

  it('keeps a due date whole: it never breaks at its hyphens, and copies as plain text', async () => {
    const short = { due_date: '2027-01-18', days_left: 14, hours_available: 92, hours_spare: -74.67, fits: false, heads_needed: 2, people_needed: 1 }
    const { host } = await render('en', view(ONE, 1, { due: short }))
    for (const id of ['answer-due', 'answer-due-finish', 'answer-week']) {
      const line = host.querySelector(`[data-testid="${id}"]`)!
      expect(line.querySelector('.keep')?.textContent).toBe('2027-01-18')
      expect(line.textContent).not.toMatch(/\u2060/)
    }
  })

  it('measures the time bar against the due date, warns only when the order is short, and says what the bar shows', async () => {
    const ticks = (host: HTMLElement) => [...host.querySelectorAll('[data-testid="tick-bar"] i')].map(i => i.className)
    const short = { due_date: '2027-01-18', days_left: 14, hours_available: 92, hours_spare: -74.67, fits: false, heads_needed: 2, people_needed: 1 }
    const late = await render('en', view(ONE, 1, { due: short }))
    expect(late.text('answer-week')).toBe('The bar: the order\'s 166.67 h against the 92.00 machine hours to 2027-01-18')
    expect(late.text('answer-due-finish')).toBe('To finish by 2027-01-18: 2 heads of this kind and 1 person')
    expect(ticks(late.host).some(c => c.includes('over'))).toBe(true)
    const fits = { ...short, hours_available: 258, hours_spare: 91.33, fits: true, heads_needed: 1 }
    const early = await render('en', view(ONE, 1, { due: fits }))
    expect(ticks(early.host).some(c => c.includes('over'))).toBe(false)
    // With no due date the week is only a yardstick: past it is no warning, and the words say it is one week
    const open = await render('en', view(ONE, 1))
    expect(ticks(open.host).some(c => c.includes('over'))).toBe(false)
    expect(open.text('answer-week')).toBe('The bar: the order\'s 166.67 h against one week, 46.0 machine hours on Machine 1, 1 head')
    expect((await render('es', view(ONE, 1))).text('answer-week')).toContain('contra una semana, 46.0 horas de máquina en Machine 1, 1 cabeza')
  })

  it('with the operator model off, counts heads and has no operator rate', async () => {
    const { host, text } = await render('en', view(null, 6))
    expect(text('answer-people-needed')).toBe('6 heads on the machine')
    expect(text('answer-people')).toContain('The operator model is off: the machine alone sets the pace')
    expect(host.querySelector('[data-testid="rate-operator"]')).toBeNull()
  })
})

describe('a result that recorded no shift length', () => {
  // Saved before the shift length existed (Dec 20): the shift length and every per-shift figure read "not recorded",
  // never a figure at the seed file's 8 h (owner, D6, Dec 23).
  function old(): ResultView {
    const v = view(ONE, 1)
    Object.assign(v.output.rate, { shift_hours: null, per_head_shift: null, per_operator_shift: null, per_job_shift: null, shifts_for_order: null })
    return v
  }
  const cells = (host: HTMLElement) => [...host.querySelectorAll('[data-testid="answer-rate"] th, [data-testid="answer-rate"] td')]
    .map(cell => cell.textContent!.replace(/\s+/g, ' ').trim())

  it('says "not recorded" for the shift and every per-shift figure, in both languages', async () => {
    const en = await render('en', old())
    expect(cells(en.host)).toEqual(['Level', 'An hour', 'A shift (not recorded)', 'Per head', '6.0', 'not recorded',
      'Per operator, 4 heads', '24.0', 'not recorded', 'Whole job, 1 head', '6.0', 'not recorded'])
    expect(en.text('answer-time')).toContain('166.67 machine hours · shifts: not recorded · 3.62 weeks')
    expect(en.host.textContent).toContain('A shift: not recorded')
    expect(en.host.textContent).not.toMatch(/assume|8 h/)
    document.body.innerHTML = ''
    const es = await render('es', old())
    expect(cells(es.host)).toEqual(['Nivel', 'Por hora', 'Por turno (no registrado)', 'Por cabeza', '6.0', 'no registrado',
      'Por operador, 4 cabezas', '24.0', 'no registrado', 'Todo el trabajo, 1 cabeza', '6.0', 'no registrado'])
    expect(es.text('answer-time')).toContain('166.67 horas de máquina · turnos: no registrado · 3.62 semanas')
    expect(es.host.textContent).toContain('Por turno: no registrado')
    expect(es.host.textContent).not.toMatch(/suponen|8 h/)
  })

  it('a result that recorded its shift keeps its per-shift figures', async () => {
    const { host, text } = await render('en', view(ONE, 1))
    expect(cells(host)).toEqual(['Level', 'An hour', 'A shift (8 h)', 'Per head', '6.0', '48.0',
      'Per operator, 4 heads', '24.0', '192.0', 'Whole job, 1 head', '6.0', '48.0'])
    expect(text('answer-time')).toContain('20.83 shifts of 8 h')
  })
})
