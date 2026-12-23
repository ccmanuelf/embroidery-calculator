// What the embroidery screens share: the sample order, how numbers are written, and the answer read from a result.
import type { ColorRow, DesignFile, Inputs, Lists, Picture, PictureEstimate, ResultView, RunBody, Units } from '@/api'

/** The fields only the person can know. Every other input falls back to a default, which the result names. */
export const requiredFields = ['stitches', 'colors', 'quantity'] as const
export type RequiredField = typeof requiredFields[number]

/**
 * The sample order (visual standard rule 15). Its stitch count and the 21-head machine come from a published textile
 * study of fabric embroidered on a 21-head machine (one thread per sample, so one color); the order quantity is made
 * up, as 100 hoopings of 21 pieces. Everything else is left to the defaults, so the result marks them. The study's
 * name is kept privately, not in this repository.
 */
export const SAMPLE = { stitches: 7340, colors: 1, quantity: 2100, heads: 21 }

export function blankInputs(): Inputs {
  return {
    product: '',
    description: '',
    stitches: '',
    colors: '',
    trims: '',
    logos: '',
    pieces_per_hoop: '',
    quantity: '',
    hoop_id: '',
    layers: '',
    topping: false,
    thread_item_id: '',
    machine_id: '',
    bobbin_id: '',
    compare_heads: '',
    bobbin_stitches: '',
    heads_per_operator: '',
    due_date: '',
  }
}

/**
 * The sample's inputs, with the sample machine picked by its heads from the machines this install has, and its own
 * made-up product in the words the page gives (its language), so the answer and the reports say what the numbers are
 * for.
 */
export function sampleInputs(lists: Lists, about: { product: string, description: string } = { product: '', description: '' }): Inputs {
  const machine = lists.machines.find(row => Number(row.heads) === SAMPLE.heads)
  return {
    ...blankInputs(),
    product: about.product,
    description: about.description,
    stitches: String(SAMPLE.stitches),
    colors: String(SAMPLE.colors),
    quantity: String(SAMPLE.quantity),
    machine_id: machine ? machine.id : '',
  }
}

/**
 * The machine the sample runs on when the machine list has no 21-head machine: the first one, which a run takes by
 * default; null when the list has one (or is empty). The sample note then says so: a machine is never added to the
 * person's list.
 */
export function sampleStandIn(lists: Lists) {
  if (lists.machines.some(row => Number(row.heads) === SAMPLE.heads))
    return null
  return lists.machines[0] ?? null
}

/** What goes to the backend: an empty optional field is left out, so the backend fills its default and names it. */
export function payload(inputs: Inputs): Partial<Inputs> {
  const out: Record<string, unknown> = {}
  for (const [key, value] of Object.entries(inputs)) {
    if (key === 'stitches_per_color')
      continue
    if (key === 'topping') {
      if (value)
        out.topping = true
      continue
    }
    if (value !== '' && value != null)
      out[key] = value
  }
  return out as Partial<Inputs>
}

/** What the job screen holds for one run: the job, its color rows, the logo's file or picture, and the one-run
 * settings. */
export interface JobState {
  name: string
  job: Inputs
  colorRows: ColorRow[]
  designFile: DesignFile | null
  picture: Picture | null
  pictureEstimate: PictureEstimate | null
  oneRun: Record<string, string | boolean>
  /** PowerUser and Admin: their one-run settings go with the run. */
  canOverride: boolean
}

/**
 * The body the job screen sends to the backend for a run, built in one place so the quick answer screen sends the
 * same body for the same order (lib/simple.ts). Only the color rows with stitches and a thread item go; the design
 * file goes when one was read, and the picture once its stitches are estimated, so the result compares the numbers it
 * filled.
 */
export function runBody(state: JobState): RunBody {
  const inputs: Partial<Inputs> = payload(state.job)
  const rows = state.colorRows
    .filter(row => String(row.stitches).trim() !== '' && row.thread_item_id !== '')
    .map(({ stitches, thread_item_id }) => ({ stitches, thread_item_id }))
  if (rows.length)
    inputs.stitches_per_color = rows
  if (state.designFile)
    inputs.design_file = state.designFile
  if (state.picture && state.pictureEstimate)
    inputs.picture = state.picture
  return { name: state.name, inputs, one_run: state.canOverride ? { ...state.oneRun } : {} }
}

export function hasRequired(inputs: Inputs) {
  return requiredFields.every(key => String(inputs[key]).trim() !== '')
}

/**
 * A result's name as it reads in the page's language: a result saved unnamed comes with no name (an older one with
 * "Order <its own number>") and reads "Order 10" or "Orden 10"; a name someone typed stays as typed, also one that reads
 * like another result's default name. The backend's
 * exports read it the same way.
 */
export function shownName(name: string, id: number | null | undefined, defaultName: (n: string) => string): string {
  if (id == null)
    return name
  // The answer comes back with the name already read in its language, so either language's default reads again.
  return name === '' || name === `Order ${id}` || name === `Orden ${id}` ? defaultName(String(id)) : name
}

/**
 * Numbers as written in the United States and in Mexico: a decimal point, a comma between thousands. Rounded by the
 * one rule every shown number follows (the backend's mathview.rounded): the value read to 15 significant digits, as a
 * spreadsheet reads it, then half up, so 55 ÷ 8 computed as 6.874999999999999 shows 6.88, as the reports show it.
 */
export function numberFormat(locale: string) {
  const intl = locale === 'es' ? 'es-MX' : 'en-US'
  return (value: number, decimals: number) =>
    new Intl.NumberFormat(intl, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
      .format(Number.isFinite(value) ? Number(value.toPrecision(15)) : value)
}

/** A blend's share of the wider type as a percent, as the exports write it: up to two decimals, no trailing zeros,
 * by the one rounding rule (numberFormat, above): 0.145% shows 0.15. */
export function sharePercent(share: number, locale: string) {
  const intl = locale === 'es' ? 'es-MX' : 'en-US'
  const percent = share * 100
  return new Intl.NumberFormat(intl, { maximumFractionDigits: 2 })
    .format(Number.isFinite(percent) ? Number(percent.toPrecision(15)) : percent)
}

/** The largest design file the page sends, the backend's own limit (backend/app/designfile.py, MAX_BYTES). */
export const DESIGN_FILE_MAX_BYTES = 1_000_000

/** A design file's width x height, in inches or, with the metric switch, millimetres: the one place the page writes
 * it, rounded as the exports round it (half away from zero). */
export function designSize(file: Pick<DesignFile, 'width_mm' | 'height_mm'>, units: Units, locale: string) {
  const f = numberFormat(locale)
  return units === 'metric'
    ? `${f(file.width_mm, 1)} x ${f(file.height_mm, 1)} mm`
    : `${f(file.width_mm / 25.4, 2)} x ${f(file.height_mm / 25.4, 2)} in`
}

/** The largest picture the page sends, the backend's own limit (backend/app/picture.py, MAX_BYTES). */
export const PICTURE_MAX_BYTES = 8_000_000

/** A length in mm as the page shows it: inches, or with the metric switch, millimetres. */
export function shownLength(mm: number, units: Units, locale: string, inchDecimals = 2) {
  const f = numberFormat(locale)
  return units === 'metric' ? `${f(mm, 1)} mm` : `${f(mm / 25.4, inchDecimals)} in`
}

/** An area in mm² as the page shows it: square inches, or with the metric switch, square centimetres. */
export function shownArea(mm2: number, units: Units, locale: string) {
  const f = numberFormat(locale)
  return units === 'metric' ? `${f(mm2 / 100, 2)} cm²` : `${f(mm2 / 645.16, 2)} in²`
}

/** The picture's size in mm for a number the person typed on one side, in inches or, with the metric switch, mm.
 * Empty or not a number above 0 gives null, and the estimate waits for a size. */
export function typedSizeMm(text: string, units: Units): number | null {
  const value = Number(text.trim())
  if (text.trim() === '' || !Number.isFinite(value) || value <= 0)
    return null
  return units === 'metric' ? value : value * 25.4
}

/** The other side of the picture, in mm, from the typed one and the picture's own proportions. */
export function otherSideMm(picture: Pick<Picture, 'width_px' | 'height_px' | 'size_side' | 'size_mm'>) {
  if (picture.size_mm === null)
    return null
  return picture.size_side === 'width'
    ? picture.size_mm * picture.height_px / picture.width_px
    : picture.size_mm * picture.width_px / picture.height_px
}

/** Whether a new estimate moves a logo field: the first estimate after a picture is read fills it; a later one moves
 * it only while it is empty or still holds the last estimate's number, so a number the person typed stays theirs. */
export function estimateMoves(typed: string, before: number | null, fillFirst: boolean) {
  const now = typed.trim()
  if (before === null)
    return fillFirst
  return now === '' || Number(now) === before
}

/** What the embroidery answer shows, in the floor's order (owner, Dec 20): the rate (per head, per operator, then the
 * whole job; per hour, then per shift), the time to finish, then the people, read from one result. */
export function answerOf(view: ResultView | null) {
  if (!view)
    return null
  const o = view.output
  const rate = o.rate as {
    // null on a result saved before the shift length existed (Dec 20): not recorded.
    shift_hours: number | null
    per_head_hour: number
    per_head_shift: number | null
    per_operator_hour: number | null
    per_operator_shift: number | null
    per_job_hour: number
    per_job_shift: number | null
    shifts_for_order: number | null
  }
  return {
    rate,
    piecesPerWeek: o.capacity.pieces_per_week as number,
    weeks: o.capacity.weeks_for_order as number,
    hours: o.machine.hours_per_order as number,
    hoursPerWeek: o.capacity.machine_hours_per_week as number,
    quantity: o.inputs_used.quantity as number,
    heads: o.machine.heads as number,
    machine: o.machine.name as string,
    operator: (o.operator ?? null) as null | {
      people_needed: number
      operators_exact: number
      heads_per_operator: number
      limited_by: 'operator' | 'machine'
      hooping: 'machine' | 'frames'
      pieces_per_operator_week: number
      head_wait_min: number | null | undefined
    },
    due: (o.due ?? null) as null | {
      due_date: string
      days_left: number
      hours_available: number
      hours_spare: number
      fits: boolean
      heads_needed: number
      people_needed: number | null
    },
  }
}
