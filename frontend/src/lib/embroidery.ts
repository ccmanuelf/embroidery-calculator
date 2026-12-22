// What the embroidery screens share: the sample order, how numbers are written, and the answer read from a result.
import type { DesignFile, Inputs, Lists, Picture, ResultView, Units } from '@/api'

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

export function hasRequired(inputs: Inputs) {
  return requiredFields.every(key => String(inputs[key]).trim() !== '')
}

/**
 * A result's name as it reads in the page's language: the name a result takes when saved unnamed ("Order 10", in
 * either language) reads in this one; a name someone typed stays as typed. The backend's exports read it the same way.
 */
export function shownName(name: string, defaultName: (n: string) => string): string {
  const match = /^(?:Order|Orden) ([0-9]+)$/.exec(name)
  return match ? defaultName(match[1]!) : name
}

/** Numbers as written in the United States and in Mexico: a decimal point, a comma between thousands. */
export function numberFormat(locale: string) {
  const intl = locale === 'es' ? 'es-MX' : 'en-US'
  return (value: number, decimals: number) =>
    new Intl.NumberFormat(intl, { minimumFractionDigits: decimals, maximumFractionDigits: decimals }).format(value)
}

/** A blend's share of the wider type as a percent, as the exports write it: up to two decimals, no trailing zeros. */
export function sharePercent(share: number, locale: string) {
  const intl = locale === 'es' ? 'es-MX' : 'en-US'
  return new Intl.NumberFormat(intl, { maximumFractionDigits: 2 }).format(Math.round(share * 10000) / 100)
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
    shift_hours: number
    per_head_hour: number
    per_head_shift: number
    per_operator_hour: number | null
    per_operator_shift: number | null
    per_job_hour: number
    per_job_shift: number
    shifts_for_order: number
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
      head_wait_min: number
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
