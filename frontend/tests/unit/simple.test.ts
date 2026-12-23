import type { Inputs, Lists, ResultView } from '@/api'
import type { SimpleOrder } from '@/lib/simple'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createApp, h, nextTick } from 'vue'
import { createI18n } from 'vue-i18n'
import { api, ApiError } from '@/api'
import { fillKept, kept, ownLastInputs } from '@/lib/calcState'
import { blankInputs, runBody, SAMPLE, sampleInputs } from '@/lib/embroidery'
import { blankOrder, dayAfter, DUE_DAYS, editField, isRealDay, isSample, LEFT_OUT, pickedDue, readOrder, SAMPLE_DUE_DAYS, sampleOrder, settingsUsed, simpleAnswer, simpleBody, simpleJob, simpleReady, simpleSteps } from '@/lib/simple'
import en from '@/locales/en.json'
import es from '@/locales/es.json'
import SimpleScreen from '@/screens/SimpleScreen.vue'
import { store } from '@/store'
import { useUndoNote } from '@/composables/useUndoNote'
import { SIMPLE_STEPS as SIMPLE_KEYS } from '@/lib/simple'

// The quick answer (SPEC S12, AC22) sends the backend the very body the Calculate tab sends for the same order, so
// every figure it shows is the Calculate tab's own. These tests build the Calculate tab's body the way that tab builds
// it (runBody, from the job a person would hold there after typing the same order) and compare.

const seed = JSON.parse(readFileSync(resolve(process.cwd(), '../backend/app/seed/settings.json'), 'utf8'))
const LISTS: Lists = seed.lists
const ABOUT = { en: { product: en.sample.product, description: en.sample.description }, es: { product: es.sample.product, description: es.sample.description } }

// A small seeded generator, so the 300 orders are the same on every run.
function generator(seedValue: number) {
  let a = seedValue >>> 0
  return () => {
    a = (a + 0x6D2B79F5) >>> 0
    let r = Math.imul(a ^ (a >>> 15), 1 | a)
    r = (r + Math.imul(r ^ (r >>> 7), 61 | r)) ^ r
    return ((r ^ (r >>> 14)) >>> 0) / 4294967296
  }
}
const random = generator(20261223)
const pick = <T>(items: readonly T[]) => items[Math.floor(random() * items.length)]!
const between = (low: number, high: number) => low + Math.floor(random() * (high - low + 1))
// Numbers as a person types them: small, large, at the limits, past them, blank and not numbers at all.
function typed(): string {
  return pick([
    () => String(between(1, 9)),
    () => String(between(10, 99_999)),
    () => String(between(100_000, 100_000_000)),
    () => pick(['1', '100000000', '100000001', '0', '-3', '']),
    () => pick([' 2100 ', '7,340', '12.5', 'abc', '1e3']),
  ])()
}
// Heads as a line leader types them: any count the backend takes (1 to 24), and blank, zero, part heads and past 24.
function typedHeads(): string {
  return random() < 0.7 ? String(between(1, 24)) : pick(['', '0', '25', '2.5', '-1', 'abc', ' 12 ', '100'])
}

/** The Calculate tab's job after a person types this order there: the sample (a first visit) or Start my own order
 * (a blank job), the three numbers typed, the heads typed into "Heads compared, up to" (the sample's 21 for the
 * untouched sample), and the due date picked in its date field. */
function typedOnCalculate(order: SimpleOrder, today: Date, about: { product: string, description: string }): Inputs {
  const job = order.base === 'sample' ? sampleInputs(LISTS, order.edited && order.about ? order.about : about) : blankInputs()
  job.compare_heads = String(SAMPLE.heads)
  if (order.edited)
    Object.assign(job, { stitches: order.stitches, colors: order.colors, quantity: order.quantity, compare_heads: order.heads })
  job.due_date = 'days' in order.due ? dayAfter(today, order.due.days) : order.due.date
  return job
}
const calculateBody = (job: Inputs, canOverride: boolean) =>
  runBody({ name: '', job, colorRows: [], designFile: null, picture: null, pictureEstimate: null, oneRun: {}, canOverride })

function generatedOrder(): SimpleOrder {
  const base = pick(['sample', 'blank'] as const)
  const due = random() < 0.8
    ? { days: pick(DUE_DAYS) }
    : { date: dayAfter(new Date(2026, 11, 23), between(-3, 4000)) }
  if (base === 'sample' && random() < 0.3)
    return sampleOrder(due)
  return {
    ...blankOrder(due),
    base,
    about: base === 'sample' ? pick([ABOUT.en, ABOUT.es]) : null,
    stitches: typed(),
    colors: typed(),
    quantity: typed(),
    heads: typedHeads(),
  }
}

/** The body the Calculate tab sends once "Open the full planner" has filled it with this job. */
function filledBody(job: Inputs, sample: boolean, canOverride: boolean) {
  fillKept('solo:', job, sample)
  return runBody({ name: kept.name.value, job: kept.job, colorRows: kept.colorRows.value, designFile: kept.designFile.value, picture: kept.picture.value, pictureEstimate: kept.pictureEstimate.value, oneRun: kept.oneRun, canOverride })
}

describe('the quick answer sends the Calculate tab\'s own body', () => {
  it('for 300 generated orders, small, large and at the edges, in both languages and roles', () => {
    let compared = 0
    const heads = new Set<string>()
    for (let n = 0; n < 300; n++) {
      const order = generatedOrder()
      const today = new Date(2026, between(0, 11), between(1, 28))
      const lang = pick(['en', 'es'] as const)
      const canOverride = random() < 0.5
      const quick = simpleBody(order, LISTS, ABOUT[lang], today, canOverride)
      const calculate = calculateBody(typedOnCalculate(order, today, ABOUT[lang]), canOverride)
      expect(quick, JSON.stringify(order)).toEqual(calculate)
      // and the Calculate tab, once "Open the full planner" fills it with this order, sends that body too
      expect(filledBody(simpleJob(order, LISTS, ABOUT[lang], today), isSample(order), canOverride), JSON.stringify(order)).toEqual(quick)
      heads.add(String(quick.inputs.compare_heads))
      compared++
    }
    expect(compared).toBe(300)
    // The heads vary: every count from 1 to 24 is sent, and so are the counts the backend refuses
    for (let n = 1; n <= 24; n++)
      expect(heads.has(String(n)), `${n} heads`).toBe(true)
    expect(['0', '25', '2.5', 'undefined'].every(h => heads.has(h))).toBe(true)
  })

  it('for the sample: its numbers, its 21-head machine, its made-up product and the due date, nothing else', () => {
    const today = new Date(2026, 11, 23)
    const body = simpleBody(sampleOrder(), LISTS, ABOUT.en, today, false)
    expect(body).toEqual({
      name: '',
      inputs: {
        product: en.sample.product,
        description: en.sample.description,
        stitches: String(SAMPLE.stitches),
        colors: String(SAMPLE.colors),
        quantity: String(SAMPLE.quantity),
        machine_id: 'machine-4',
        compare_heads: '21',
        due_date: '2026-12-30',
      },
      one_run: {},
    })
    expect(SAMPLE_DUE_DAYS).toBe(7)
    expect(SAMPLE.heads).toBe(21)
  })

  it('carries the heads typed as "Heads compared, up to", and waits for them before it runs', () => {
    const today = new Date(2026, 11, 23)
    const order = { ...blankOrder({ days: 3 }), stitches: '2000', colors: '3', quantity: '1000', heads: '12' }
    expect(simpleBody(order, LISTS, ABOUT.en, today, false).inputs.compare_heads).toBe('12')
    expect(simpleReady(simpleJob(order, LISTS, ABOUT.en, today))).toBe(true)
    // Blank heads: no run, as with any of the three needed numbers blank
    expect(simpleReady(simpleJob({ ...order, heads: '' }, LISTS, ABOUT.en, today))).toBe(false)
    expect(simpleReady(simpleJob({ ...order, heads: '  ' }, LISTS, ABOUT.en, today))).toBe(false)
    expect(simpleReady(simpleJob({ ...order, quantity: '' }, LISTS, ABOUT.en, today))).toBe(false)
    // The untouched sample runs on the sample's own 21 heads
    expect(simpleReady(simpleJob(sampleOrder(), LISTS, ABOUT.en, today))).toBe(true)
  })

  it('and "Open the full planner" fills the Calculate tab with that very order', () => {
    const today = new Date()
    for (const order of [sampleOrder({ days: 14 }), { ...blankOrder({ days: 3 }), stitches: '2000', colors: '3', quantity: '1000' }]) {
      fillKept('solo:', simpleJob(order, LISTS, ABOUT.en, today), isSample(order))
      expect(kept.owner.value).toBe('solo:')
      expect(kept.sample.value).toBe(isSample(order))
      const filled = runBody({ name: kept.name.value, job: kept.job, colorRows: kept.colorRows.value, designFile: kept.designFile.value, picture: kept.picture.value, pictureEstimate: kept.pictureEstimate.value, oneRun: kept.oneRun, canOverride: true })
      expect(filled).toEqual(simpleBody(order, LISTS, ABOUT.en, today, true))
    }
  })

  it('and Undo puts back an order of the person\'s own that the fill replaced', () => {
    fillKept('solo:', { ...blankInputs(), stitches: '5000', colors: '2', quantity: '300' }, false)
    kept.name.value = 'Mine'
    const filled = fillKept('solo:', simpleJob(sampleOrder(), LISTS, ABOUT.en, new Date()), true)
    expect(filled.replacedOwn).toBe(true)
    expect(kept.job.stitches).toBe('7340')
    filled.undo()
    expect([kept.job.stitches, kept.job.quantity, kept.name.value, kept.sample.value]).toEqual(['5000', '300', 'Mine', false])
    // Over the sample, or over another person's order, nothing of the person's own is replaced, so no Undo is offered
    fillKept('solo:', simpleJob(sampleOrder(), LISTS, ABOUT.en, new Date()), true)
    expect(fillKept('solo:', simpleJob(sampleOrder({ days: 3 }), LISTS, ABOUT.en, new Date()), true).replacedOwn).toBe(false)
    fillKept('team:pat', { ...blankInputs(), stitches: '5000', colors: '2', quantity: '300' }, false)
    expect(fillKept('team:sam', simpleJob(sampleOrder(), LISTS, ABOUT.en, new Date()), true).replacedOwn).toBe(false)
  })

  it('and, before the Calculate tab has opened, Undo puts back the person\'s last inputs the backend keeps', () => {
    const mine = { ...blankInputs(), stitches: 5000, colors: 2, quantity: 300, topping: true, stitches_per_color: [{ stitches: 3000, thread_item_id: '' }, { stitches: 2000, thread_item_id: '' }] } as any
    kept.owner.value = null
    const last = ownLastInputs(mine, LISTS, [ABOUT.en, ABOUT.es])
    expect(last).toBe(mine)
    const filled = fillKept('team:pat', simpleJob(sampleOrder(), LISTS, ABOUT.en, new Date()), true, last)
    expect(filled.replacedOwn).toBe(true)
    expect(kept.job.stitches).toBe('7340')
    filled.undo()
    expect([kept.owner.value, kept.job.stitches, kept.job.quantity, kept.job.topping, kept.sample.value]).toEqual(['team:pat', '5000', '300', true, false])
    expect(kept.colorRows.value.map(row => row.stitches)).toEqual(['3000', '2000'])
    // No last inputs, or the sample saved as last inputs (in either language, any due date): nothing of the person's own
    expect(ownLastInputs(null, LISTS, [ABOUT.en, ABOUT.es])).toBeNull()
    expect(ownLastInputs({ ...sampleInputs(LISTS, ABOUT.es), due_date: '2027-01-15' }, LISTS, [ABOUT.en, ABOUT.es])).toBeNull()
    expect(ownLastInputs({ ...sampleInputs(LISTS, ABOUT.en), quantity: '500' }, LISTS, [ABOUT.en, ABOUT.es])).not.toBeNull()
    expect(ownLastInputs({ ...sampleInputs(LISTS, ABOUT.en), product: 'Polo' }, LISTS, [ABOUT.en, ABOUT.es])).not.toBeNull()
    kept.owner.value = null
    expect(fillKept('team:pat', simpleJob(sampleOrder(), LISTS, ABOUT.en, new Date()), true, null).replacedOwn).toBe(false)
  })
})

describe('the quick answer\'s order', () => {
  it('keeps the sample\'s other numbers and product at the first edit, as the Calculate tab does', () => {
    const edited = editField(sampleOrder(), 'quantity', '500', LISTS, ABOUT.es)
    expect(edited).toEqual({ base: 'sample', edited: true, about: ABOUT.es, stitches: '7340', colors: '1', quantity: '500', heads: '21', due: { days: 7 } })
    expect(editField(sampleOrder(), 'heads', '12', LISTS, ABOUT.en)).toMatchObject({ edited: true, quantity: '2100', heads: '12' })
    expect(isSample(edited)).toBe(false)
    // A new due date keeps the sample the sample
    expect(isSample({ ...sampleOrder(), due: { days: 28 } })).toBe(true)
    expect(simpleJob(edited, LISTS, ABOUT.en, new Date()).product).toBe(es.sample.product)
  })

  it('reads back only an order it kept itself', () => {
    expect(readOrder(sampleOrder())).toEqual(sampleOrder())
    expect(readOrder({ ...sampleOrder(), due: { days: 5 } })).toBeNull()
    expect(readOrder({ ...sampleOrder(), base: 'other' })).toBeNull()
    expect(readOrder({ ...sampleOrder(), stitches: 7 })).toBeNull()
    // An order kept before the heads were asked for is not read: the screen opens on the sample instead
    const { heads: _heads, ...before } = sampleOrder()
    expect(readOrder(before)).toBeNull()
    expect(readOrder('text')).toBeNull()
    expect(readOrder({ ...blankOrder({ date: '2027-01-15' }), stitches: '9' })).toEqual({ ...blankOrder({ date: '2027-01-15' }), stitches: '9' })
  })

  it('goes back to the pressed button\'s date, or one week, when the date field is cleared or holds no whole day', () => {
    expect(pickedDue({ days: 3 }, '')).toEqual({ days: 3 })
    expect(pickedDue({ date: '2027-01-15' }, '')).toEqual({ days: SAMPLE_DUE_DAYS })
    expect(pickedDue({ days: 14 }, '2027-02-31')).toEqual({ days: 14 })
    expect(pickedDue({ days: 3 }, '2027-01-15')).toEqual({ date: '2027-01-15' })
    expect([isRealDay('2028-02-29'), isRealDay('2027-02-29'), isRealDay('2027-1-5'), isRealDay('')]).toEqual([true, false, false, false])
  })

  it('offers the due-date buttons the words name, in both languages', () => {
    expect(Object.keys(en.simple.dueIn).map(Number)).toEqual([...DUE_DAYS])
    expect(Object.keys(es.simple.dueIn).map(Number)).toEqual([...DUE_DAYS])
  })
})

// The answer's figures are read from the result, never worked out here: the sample due tomorrow, as the backend answers
// it, its heads table running from 1 head to the sample's 21.
const ROWS = Array.from({ length: 21 }, (_, i) => ({ heads: i + 1, hours_per_order: 350 / (i + 1), pieces_per_week: 276 * (i + 1) }))
ROWS[20] = { heads: 21, hours_per_order: 16.666666666666668, pieces_per_week: 5796 }
const VIEW = {
  output: {
    due: { due_date: '2026-12-30', fits: false, heads_needed: 54, people_needed: 14, hours_available: 6.571428571428571, hours_spare: -10.095238095238097 },
    machine: { hours_per_order: 16.666666666666668, name: 'Machine 4', heads: 21, speed_spm: 800 },
    capacity: { machine_hours_per_week: 46 },
    rate: { shift_hours: 8, per_head_shift: 48, per_job_shift: 1008 },
    head_comparison: ROWS,
  },
  settings: [{ name: 'needle_mm_per_stitch' }, { name: 'operator_model_on' }, { name: 'heads_per_operator' }, { name: 'shift_hours' }],
  shown: { settings: [['Needle thread per stitch', '6', 'mm'], ['Operator model', 'yes', ''], ['Heads per operator', '4', 'heads'], ['Shift length', '8', 'h']] },
  math: [
    ['needle', ['needle_m_piece']],
    ['due', ['hours_available', 'hours_spare', 'heads_due', 'people_due']],
    ['machine', ['cycle_min', 'head_min', 'min_piece', 'min_order', 'hours_order']],
    ['heads', ['row_min_piece', 'row_pieces_week', 'row_operators']],
    ['rate', ['head_pieces_hour', 'head_pieces_shift', 'op_pieces_shift', 'job_pieces_shift', 'shifts_order']],
  ].map(([key, codes]) => ({
    key,
    title: key,
    result: `${key} result`,
    formulas: (codes as string[]).map((code, i) => ({ code, formula: [], values: [{ type: 'text', text: '= ' }, { type: 'number', text: `${i + 1}.5` }], unit: 'h', value: i + 1.5 })),
  })),
} as unknown as ResultView

describe('the quick answer\'s figures', () => {
  it('are the result\'s own', () => {
    expect(simpleAnswer(VIEW)).toEqual({
      due: '2026-12-30',
      heads: 21,
      fits: false,
      hoursSpare: 6.571428571428571 - 16.666666666666668,
      hoursPerOrder: 16.666666666666668,
      piecesPerWeek: 5796,
      headsNeeded: 54,
      peopleNeeded: 14,
      hoursAvailable: 6.571428571428571,
      hoursPerWeek: 46,
      machine: 'Machine 4',
      machineHeads: 21,
      speed: 800,
      shiftHours: 8,
      perHeadShift: 48,
    })
    // On the machine's own heads, the yes or no and the hours are the backend's own for the due date, to the last digit
    expect([simpleAnswer(VIEW)!.fits, simpleAnswer(VIEW)!.hoursSpare]).toEqual([VIEW.output.due.fits, VIEW.output.due.hours_spare])
    expect(simpleAnswer(null)).toBeNull()
    // A result with no heads table answers nothing, rather than a figure for other heads
    expect(simpleAnswer({ ...VIEW, output: { ...VIEW.output, head_comparison: [] } } as ResultView)).toBeNull()
  })

  it('for the heads typed, are the last row of the heads table, against the hours to the due date', () => {
    const twelve = { ...VIEW, output: { ...VIEW.output, due: { ...VIEW.output.due, hours_available: 46 }, head_comparison: ROWS.slice(0, 11).concat({ heads: 12, hours_per_order: 29.166666666666668, pieces_per_week: 3312 }) } } as ResultView
    const x = simpleAnswer(twelve)!
    expect([x.heads, x.hoursPerOrder, x.piecesPerWeek, x.hoursSpare, x.fits]).toEqual([12, 29.166666666666668, 3312, 46 - 29.166666666666668, true])
    // The heads and people to make the date stay the backend's own, whatever heads were typed
    expect([x.headsNeeded, x.peopleNeeded]).toEqual([54, 14])
    // Exactly the hours to the date: it makes it, with none to spare
    const exact = { ...twelve, output: { ...twelve.output, due: { ...twelve.output.due, hours_available: 29.166666666666668 } } } as ResultView
    expect([simpleAnswer(exact)!.fits, simpleAnswer(exact)!.hoursSpare]).toEqual([true, 0])
  })

  it('name the settings used as the result\'s own table does, and show the machine, rate and due date steps', () => {
    expect(settingsUsed(VIEW)).toEqual([
      { key: 'operator_model_on', name: 'Operator model', value: 'yes', unit: '' },
      { key: 'heads_per_operator', name: 'Heads per operator', value: '4', unit: 'heads' },
      { key: 'shift_hours', name: 'Shift length', value: '8', unit: 'h' },
    ])
    const steps = simpleSteps(VIEW)
    expect(steps.map(step => step.key)).toEqual(['machine', 'heads', 'rate', 'due'])
    // The formulas of the listed machine's own heads are left out; each step left short ends on its last formula left in
    expect(steps.map(step => step.formulas.map(f => f.code))).toEqual([
      ['cycle_min', 'head_min'],
      ['row_min_piece', 'row_pieces_week', 'row_operators'],
      ['head_pieces_hour', 'head_pieces_shift'],
      ['hours_available', 'heads_due', 'people_due'],
    ])
    expect(steps.map(step => step.result)).toEqual(['2.5 h', 'heads result', '2.5 h', '4.5 h'])
    expect(Object.keys(LEFT_OUT).every(key => (SIMPLE_KEYS as readonly string[]).includes(key))).toBe(true)
  })
})

// The guide's worked example for the quick answer (```simple-example): its inputs, entered as the screen takes them,
// make the body backend/tests/test_guide.py runs and checks against the example's answer lines.
describe('the guide\'s quick answer example', () => {
  for (const [lang, words] of [['en', en], ['es', es]] as const) {
    it(`in ${lang}, is the sample with the heads typed and a due-date button, so the screen sends what the guide's test runs`, () => {
      const guide = readFileSync(resolve(process.cwd(), `src/guide/${lang}.md`), 'utf8')
      const block = /```simple-example\n([\s\S]*?)```/.exec(guide)![1]!
      const inputs = Object.fromEntries(block.trim().split('\n').filter(line => !line.startsWith('=> ')).map((line) => {
        const cut = line.lastIndexOf(': ')
        return [line.slice(0, cut), line.slice(cut + 2)]
      }))
      const days = Number(Object.entries(words.simple.dueIn).find(([, label]) => label === inputs[words.simple.dueStep])![0])
      const order = editField(sampleOrder({ days }), 'heads', inputs[words.simple.heads], LISTS, ABOUT[lang])
      const today = new Date()
      const body = simpleBody(order, LISTS, ABOUT[lang], today, false)
      // The sample's machine, named as the shipped list names it on each language's page (test_guide.py maps the name)
      const shipped = { 'machine-4': { en: 'Machine 4', es: 'Máquina 4' } }[String(body.inputs.machine_id)]?.[lang]
      expect({
        stitches: body.inputs.stitches,
        colors: body.inputs.colors,
        quantity: body.inputs.quantity,
        heads: body.inputs.compare_heads,
        machine: shipped,
        due: body.inputs.due_date,
      }).toEqual({
        stitches: inputs[words.job.stitches],
        colors: inputs[words.job.colors],
        quantity: inputs[words.job.quantity],
        heads: inputs[words.simple.heads],
        machine: inputs[words.simple.sampleMachine],
        due: dayAfter(today, 7),
      })
    })
  }
})

// The screen itself: it sends simpleBody, shows the result's own figures, and a Reader meets the Calculate tab's note.
describe('the quick answer screen', () => {
  let mounted: ReturnType<typeof createApp> | null = null
  afterEach(() => {
    // Unmounted, so a screen from one test sends nothing during the next
    mounted?.unmount()
    mounted = null
    document.body.innerHTML = ''
    vi.restoreAllMocks()
    localStorage.clear()
  })

  async function render(role: 'reader' | 'creator', lang: 'en' | 'es' = 'en') {
    store.me = { mode: 'team', signed_in: true, username: 'pat', role }
    store.settings = { lists: LISTS, labels: { en: { lists: {} }, es: { lists: { 'Machine 4': 'Máquina 4' } } } } as any
    const host = document.createElement('div')
    document.body.append(host)
    const app = createApp({ render: () => h(SimpleScreen) })
    app.use(createI18n({ legacy: false, locale: lang, messages: { en, es } }))
    app.mount(host)
    mounted = app
    await nextTick()
    return host
  }

  it('shows a Reader the Calculate tab\'s reader note, not a form', async () => {
    const preview = vi.spyOn(api, 'preview')
    const host = await render('reader')
    expect(host.querySelector('[data-testid="reader-note"]')!.textContent!.trim()).toBe(en.job.readerNote)
    expect(host.querySelector('[data-testid="simple-form"]')).toBeNull()
    expect(host.querySelector('[data-testid="simple-question"]')!.textContent).toBe(en.simple.question)
    expect(preview).not.toHaveBeenCalled()
  })

  it('sends the sample\'s body and shows the answer the result gives, in Spanish', async () => {
    const preview = vi.spyOn(api, 'preview').mockResolvedValue(VIEW)
    const host = await render('creator', 'es')
    await vi.waitFor(() => expect(host.querySelector('[data-testid="answer-value"]')?.textContent).toBe('54'))
    expect(preview).toHaveBeenCalledWith(simpleBody(sampleOrder(), LISTS, ABOUT.es, new Date(), false), 'es', store.units)
    const text = (id: string) => host.querySelector(`[data-testid="${id}"]`)!.textContent!.replace(/\s+/g, ' ').trim()
    expect(text('answer-second')).toBe('y 14 personas')
    expect(text('simple-head-shift')).toContain('48.0')
    const week = host.querySelector('[data-testid="simple-heads-week"]')!
    expect([week.querySelector('span')!.textContent, week.querySelector('b')!.textContent, week.querySelector('small')!.textContent]).toEqual(['Piezas por semana, sus cabezas', '5,796.0', '21 cabezas, 46.0 horas de máquina'])
    expect(text('simple-verdict')).toBe('Con 21 cabezas, a la orden le faltan 10.10 h. Para llegar a la fecha, programe 54 cabezas y 14 personas, empezando la orden hoy con 46.0 horas de máquina a la semana, o pida una fecha más tarde.')
    const takes = host.querySelector('[data-testid="simple-takes"]')!
    expect([takes.querySelector('span')!.textContent, takes.querySelector('b')!.textContent]).toEqual(['La orden toma, con 21 cabezas', '16.67 horas de máquina'])
    expect(text('simple-available')).toContain('6.57 h')
    // No machine is named in the answer: the heads typed are the line leader's own; the machine the run takes by default
    // is listed only under "See how it's figured", with the other defaults
    const card = host.querySelector('[data-testid="answer-card"]')!.textContent!
    const how = host.querySelector('[data-testid="simple-how"]')!.textContent!
    expect(card.replace(how, '')).not.toContain('Máquina')
    expect(host.querySelector('[data-testid="simple-uses"]')!.textContent).toContain(`${es.simple.sampleMachine}Máquina 4`)
    expect((host.querySelector('[data-testid="simple-heads"]') as HTMLInputElement).value).toBe('21')
    expect(host.querySelector('label[for="simple-heads"]')!.textContent).toBe(es.simple.heads)
    expect(text('sample-note')).toContain(es.simple.sampleSource)
    // The sample loads first, and the week button is pressed
    expect(host.querySelector('[data-testid="due-7"]')!.getAttribute('aria-pressed')).toBe('true')
    expect((host.querySelector('[data-testid="simple-stitches"]') as HTMLInputElement).value).toBe('7340')
  })

  it('shows the date in use again when the date field is cleared', async () => {
    vi.spyOn(api, 'preview').mockResolvedValue(VIEW)
    const host = await render('creator')
    const field = host.querySelector('[data-testid="simple-date"]') as HTMLInputElement
    const leave = async (value: string) => {
      field.value = value
      field.dispatchEvent(new Event('input'))
      field.dispatchEvent(new Event('change'))
      await nextTick()
      await nextTick()
    }
    // A button pressed: the field goes back to its date and the button stays pressed
    ;(host.querySelector('[data-testid="due-3"]') as HTMLButtonElement).click()
    await leave('')
    expect(field.value).toBe(dayAfter(new Date(), 3))
    expect(host.querySelector('[data-testid="due-3"]')!.getAttribute('aria-pressed')).toBe('true')
    // A date picked, then cleared: the sample's one week
    await leave(dayAfter(new Date(), 40))
    expect(host.querySelector('[data-testid="due-3"]')!.getAttribute('aria-pressed')).toBe('false')
    await leave('')
    expect(field.value).toBe(dayAfter(new Date(), SAMPLE_DUE_DAYS))
    expect(host.querySelector(`[data-testid="due-${SAMPLE_DUE_DAYS}"]`)!.getAttribute('aria-pressed')).toBe('true')
  })

  it('writes the heads and people to make the date with the page\'s number format', async () => {
    const big = structuredClone(VIEW) as any
    big.output.due.heads_needed = 1234
    big.output.due.people_needed = 1500
    vi.spyOn(api, 'preview').mockResolvedValue(big)
    const host = await render('creator')
    await vi.waitFor(() => expect(host.querySelector('[data-testid="answer-value"]')?.textContent).toBe('1,234'))
    const text = (id: string) => host.querySelector(`[data-testid="${id}"]`)!.textContent!.replace(/\s+/g, ' ').trim()
    expect(text('answer-second')).toBe('and 1,500 people')
    expect(text('simple-verdict')).toContain('plan 1,234 heads and 1,500 people')
  })

  it('runs on the heads typed, waits while they are blank, and names them in a refusal', async () => {
    const preview = vi.spyOn(api, 'preview').mockResolvedValue(VIEW)
    const host = await render('creator')
    await vi.waitFor(() => expect(host.querySelector('[data-testid="answer-value"]')?.textContent).toBe('54'))
    const heads = host.querySelector('[data-testid="simple-heads"]') as HTMLInputElement
    const type = async (value: string) => {
      heads.value = value
      heads.dispatchEvent(new Event('input'))
      await nextTick()
    }
    // Blank: the answer asks for them, and nothing is sent
    preview.mockClear()
    await type('')
    await vi.waitFor(() => expect(host.querySelector('[data-testid="answer-empty"]')?.textContent?.trim()).toBe(en.simple.empty))
    await new Promise(done => setTimeout(done, 300))
    expect(preview).not.toHaveBeenCalled()
    // Typed: the body carries them as "Heads compared, up to"
    await type('12')
    await vi.waitFor(() => expect(preview).toHaveBeenCalled())
    expect(preview.mock.calls.at(-1)![0].inputs.compare_heads).toBe('12')
    // Past the backend's 24: its own refusal, in the Calculate tab's words, naming this screen's field
    preview.mockRejectedValue(new ApiError(422, { error: 'at_most', field: 'compare_heads', params: { maximum: 24 } }))
    await type('25')
    await vi.waitFor(() => expect(host.querySelector('[data-testid="simple-problem"]')?.textContent).toBe(`${en.simple.heads} must be at most 24.`))
    preview.mockRejectedValue(new ApiError(422, { error: 'whole_number', field: 'compare_heads', params: {} }))
    await type('2.5')
    await vi.waitFor(() => expect(host.querySelector('[data-testid="simple-problem"]')?.textContent).toBe(`${en.simple.heads} must be a whole number.`))
  })

  it('offers Undo for the person\'s last inputs when "Open the full planner" fills a Calculate tab not yet opened', async () => {
    vi.spyOn(api, 'preview').mockResolvedValue(VIEW)
    vi.spyOn(api, 'lastInputs').mockResolvedValue({ inputs: { ...blankInputs(), stitches: '5000', colors: '2', quantity: '300' }, picture_outdated: false })
    kept.owner.value = null
    const host = await render('creator')
    await vi.waitFor(() => expect(host.querySelector('[data-testid="open-planner"]')).not.toBeNull())
    ;(host.querySelector('[data-testid="open-planner"]') as HTMLButtonElement).click()
    const note = useUndoNote()
    await vi.waitFor(() => expect(note.current.value?.text).toBe(en.simple.filled))
    expect(kept.job.stitches).toBe('7340')
    note.undo()
    expect([kept.owner.value, kept.job.stitches, kept.job.quantity]).toEqual(['team:pat', '5000', '300'])
  })
})
