// The quick answer screen (SPEC S12): "Will we make the date?" from what a line leader knows (the stitches and colors
// of the logo, how many pieces, the heads they can run, and when the order is due). Everything else comes from the
// site's settings, as the job screen's defaults do; no machine or other list is picked here (the owner, Dec 23). This module turns those few inputs into the very job, and so the very request body, the
// job screen sends for the same order (runBody), and reads the answer's figures straight from the backend's result:
// no function in this module calculates a figure.
import type { Inputs, Lists, ResultView, RunBody } from '@/api'
import { blankInputs, hasRequired, runBody, SAMPLE, sampleInputs } from '@/lib/embroidery'

/** The due-date buttons, in days from today: the backend counts a due date in days from today, at the machine hours a
 * week set under Settings and lists, so the buttons are days, not shifts. */
export const DUE_DAYS = [1, 3, 7, 14, 28] as const
/** The sample's due date: in one week. */
export const SAMPLE_DUE_DAYS = 7

export type Due = { days: number } | { date: string }

/** What the quick answer screen holds. `base` is where the order started: the sample (its machine and its made-up
 * product carry on, as on the job screen after an edit) or a blank order (every other input takes its default).
 * `heads` is the heads the line leader can run: it goes to the backend as the job screen's "Heads compared, up to"
 * (compare_heads), whose last row of the heads table is then the run on exactly those heads.
 * `about` is the sample's product in the words it had when the order was first edited, so an edited order keeps it, as
 * the job screen does. */
export interface SimpleOrder {
  base: 'sample' | 'blank'
  edited: boolean
  about: { product: string, description: string } | null
  stitches: string
  colors: string
  quantity: string
  heads: string
  due: Due
}

export const SIMPLE_FIELDS = ['stitches', 'colors', 'quantity', 'heads'] as const
export type SimpleField = typeof SIMPLE_FIELDS[number]

export function sampleOrder(due: Due = { days: SAMPLE_DUE_DAYS }): SimpleOrder {
  return { base: 'sample', edited: false, about: null, stitches: '', colors: '', quantity: '', heads: '', due }
}

export function blankOrder(due: Due): SimpleOrder {
  return { base: 'blank', edited: true, about: null, stitches: '', colors: '', quantity: '', heads: '', due }
}

/** The untouched sample: what the sample note speaks for. A new due date keeps it the sample (the date is the
 * screen's own question); a changed stitch count, color count, quantity or heads makes it the person's own. */
export function isSample(order: SimpleOrder) {
  return order.base === 'sample' && !order.edited
}

/** A day as the date field and the backend write it (YYYY-MM-DD), in this computer's own calendar. */
export function isoDay(day: Date) {
  return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
}

/** The day that is `days` days after `today`. */
export function dayAfter(today: Date, days: number) {
  const day = new Date(today.getFullYear(), today.getMonth(), today.getDate())
  day.setDate(day.getDate() + days)
  return isoDay(day)
}

/** Whether the date field holds a whole calendar day (YYYY-MM-DD that names a real day). */
export function isRealDay(text: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text))
    return false
  const [year, month, day] = text.split('-').map(Number) as [number, number, number]
  return isoDay(new Date(year, month - 1, day)) === text
}

/** The due date once the date field is left: the day it holds, or, when it was cleared or holds no whole day, the
 * pressed button's (or the sample's one week when no button was pressed), so the field never sits blank while another
 * date is in use. */
export function pickedDue(current: Due, typed: string): Due {
  if (isRealDay(typed))
    return { date: typed }
  return 'days' in current ? current : { days: SAMPLE_DUE_DAYS }
}

/** The order's due date as the job screen's date field holds it. */
export function dueDate(due: Due, today: Date) {
  return 'days' in due ? dayAfter(today, due.days) : due.date
}

/**
 * The job screen's job for this order: the sample's inputs (or a blank job), with the stitches, colors and quantity as
 * typed, the heads typed into "Heads compared, up to", and the due date. This is exactly what a person would hold on
 * the job screen after typing the same order there.
 */
export function simpleJob(order: SimpleOrder, lists: Lists, about: { product: string, description: string }, today: Date): Inputs {
  const start = order.base === 'sample' ? sampleInputs(lists, order.edited && order.about ? order.about : about) : blankInputs()
  // The untouched sample's heads are the sample's own: the 21 heads of the machine in its published study.
  const job: Inputs = { ...start, compare_heads: String(SAMPLE.heads), due_date: dueDate(order.due, today) }
  // The untouched sample keeps the sample's own numbers; an edited order holds what the person typed.
  if (order.edited) {
    job.stitches = order.stitches
    job.colors = order.colors
    job.quantity = order.quantity
    job.compare_heads = order.heads
  }
  return job
}

/** Whether the order can be run: the job screen's three needed fields, and the heads, which this screen answers for. */
export function simpleReady(job: Inputs) {
  return hasRequired(job) && String(job.compare_heads).trim() !== ''
}

/** The fields as the screen shows them: the sample's numbers while it is the sample, else what was typed. */
export function shownFields(order: SimpleOrder, lists: Lists): Record<SimpleField, string> {
  const job = simpleJob(order, lists, { product: '', description: '' }, new Date())
  return { stitches: job.stitches, colors: job.colors, quantity: job.quantity, heads: job.compare_heads }
}

/** The order after the person types `value` into one field. The first edit of the sample keeps the sample's other
 * numbers and its product in the words they read in now, as the job screen does after an edit. */
export function editField(order: SimpleOrder, field: SimpleField, value: string, lists: Lists, about: { product: string, description: string }): SimpleOrder {
  const next: SimpleOrder = { ...order }
  if (!order.edited) {
    Object.assign(next, shownFields(order, lists))
    next.edited = true
    next.about = order.base === 'sample' ? { ...about } : null
  }
  next[field] = value
  return next
}

/** The body the quick answer sends: the job screen's own body for the same job, with nothing else (no name, no color
 * rows, no design file or picture, no one-run setting). */
export function simpleBody(order: SimpleOrder, lists: Lists, about: { product: string, description: string }, today: Date, canOverride: boolean): RunBody {
  return runBody({
    name: '',
    job: simpleJob(order, lists, about, today),
    colorRows: [],
    designFile: null,
    picture: null,
    pictureEstimate: null,
    oneRun: {},
    canOverride,
  })
}

interface HeadRow { heads: number, hours_per_order: number, pieces_per_week: number }

/**
 * The answer's figures, each read from the result as the job screen reads it; null with no due date. The heads the
 * person can run are the last row of the result's heads table (its rows go from 1 head up to "Heads compared, up to"):
 * that row's machine hours for the order and pieces a week are the job screen's own for those heads. Two figures are
 * not on the job screen as such, and each is plain arithmetic on two figures of the result: the hours to spare (or
 * short) are the hours to the due date minus that row's hours, and the order makes the date when they are not below
 * zero, the same test the backend makes for the machine's own heads (its hours for the order against the hours to the
 * date).
 */
export function simpleAnswer(view: ResultView | null) {
  const o = view?.output
  const rows = (o?.head_comparison ?? []) as HeadRow[]
  const row = rows[rows.length - 1]
  if (!o || !o.due || !row)
    return null
  const hoursAvailable = o.due.hours_available as number
  const hoursSpare = hoursAvailable - row.hours_per_order
  return {
    due: o.due.due_date as string,
    heads: row.heads,
    fits: hoursSpare >= 0,
    hoursSpare,
    hoursPerOrder: row.hours_per_order,
    piecesPerWeek: row.pieces_per_week,
    headsNeeded: o.due.heads_needed as number,
    // null with the operator model off
    peopleNeeded: (o.due.people_needed ?? null) as number | null,
    hoursAvailable,
    hoursPerWeek: o.capacity.machine_hours_per_week as number,
    machine: o.machine.name as string,
    machineHeads: o.machine.heads as number,
    speed: o.machine.speed_spm as number,
    shiftHours: (o.rate?.shift_hours ?? null) as number | null,
    perHeadShift: (o.rate?.per_head_shift ?? null) as number | null,
  }
}

/** The settings the quick answer names under "See how it's figured", in this order. */
export const SIMPLE_SETTINGS = ['running_speed_percent', 'setup_min_per_order', 'operator_model_on', 'heads_per_operator', 'handling_min_per_piece', 'shift_hours', 'machine_hours_per_week'] as const

/** Those settings as this run used them, read from the result's own settings table (its rows follow the result's
 * settings list, one row each, then the thread items' rows), so each name, value and unit reads as the job screen
 * shows it. */
export function settingsUsed(view: ResultView | null): { key: string, name: string, value: string, unit: string }[] {
  const list = view?.settings ?? []
  const rows = view?.shown?.settings ?? []
  const out: { key: string, name: string, value: string, unit: string }[] = []
  for (const key of SIMPLE_SETTINGS) {
    const i = list.findIndex(s => s.name === key)
    const row = rows[i]
    if (i >= 0 && row)
      out.push({ key, name: row[0] ?? '', value: row[1] ?? '', unit: row[2] ?? '' })
  }
  return out
}

/** The math steps the quick answer shows: the machine's time (one head's pace), the heads compared (its last row is
 * the heads typed), the rate per head, then the due date. */
export const SIMPLE_STEPS = ['machine', 'heads', 'rate', 'due'] as const

/** The formulas left out of a step, each one a figure of the listed machine's own heads, which this screen does not
 * show: it answers for the heads typed. The job screen still shows them all. */
export const LEFT_OUT: Record<string, readonly string[]> = {
  machine: ['min_piece', 'run_min_order', 'min_order', 'hours_order'],
  rate: ['op_pieces_shift', 'job_pieces_shift', 'shifts_order'],
  due: ['hours_spare'],
}

/** The steps the quick answer shows, each with the backend's own formulas and numbers. A step with a formula left out
 * ends on its last formula left in, written as that formula writes its result. */
export function simpleSteps(view: ResultView | null) {
  const steps = view?.math ?? []
  return SIMPLE_STEPS.map(key => steps.find(step => step.key === key)).filter(step => step !== undefined).map((step) => {
    const out = LEFT_OUT[step.key] ?? []
    const formulas = step.formulas.filter(f => !out.includes(f.code))
    if (formulas.length === step.formulas.length)
      return step
    const last = formulas[formulas.length - 1]
    const result = last ? `${last.values[last.values.length - 1]?.text ?? ''} ${last.unit}`.trim() : step.result
    return { ...step, formulas, result }
  })
}

/** The order as it is kept on this computer, read back: anything that is not such an order gives null. */
export function readOrder(raw: unknown): SimpleOrder | null {
  if (!raw || typeof raw !== 'object')
    return null
  const o = raw as Record<string, unknown>
  const text = (v: unknown) => typeof v === 'string' && v.length <= 40
  const about = o.about
  const aboutOk = about === null || (typeof about === 'object' && about !== null
    && typeof (about as Record<string, unknown>).product === 'string' && typeof (about as Record<string, unknown>).description === 'string')
  const due = o.due as Record<string, unknown> | undefined
  const dueOk = !!due && typeof due === 'object'
    && ((typeof due.days === 'number' && (DUE_DAYS as readonly number[]).includes(due.days))
      || (typeof due.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(due.date)))
  if ((o.base !== 'sample' && o.base !== 'blank') || typeof o.edited !== 'boolean' || !aboutOk || !dueOk
    || !text(o.stitches) || !text(o.colors) || !text(o.quantity) || !text(o.heads))
    return null
  return {
    base: o.base,
    edited: o.edited,
    about: about as SimpleOrder['about'],
    stitches: o.stitches as string,
    colors: o.colors as string,
    quantity: o.quantity as string,
    heads: o.heads as string,
    due: 'days' in due! ? { days: due!.days as number } : { date: due!.date as string },
  }
}
