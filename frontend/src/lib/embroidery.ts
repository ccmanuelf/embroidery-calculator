// What the embroidery screens share: the sample order, how numbers are written, and the answer read from a result.
import type { Inputs, Lists, ResultView } from '@/api'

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
  }
}

/** The sample's inputs, with the sample machine picked by its heads from the machines this install has. */
export function sampleInputs(lists: Lists): Inputs {
  const machine = lists.machines.find(row => Number(row.heads) === SAMPLE.heads)
  return {
    ...blankInputs(),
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

/** Numbers as written in the United States and in Mexico: a decimal point, a comma between thousands. */
export function numberFormat(locale: string) {
  const intl = locale === 'es' ? 'es-MX' : 'en-US'
  return (value: number, decimals: number) =>
    new Intl.NumberFormat(intl, { minimumFractionDigits: decimals, maximumFractionDigits: decimals }).format(value)
}

/** The answer a result leads with: capacity in pieces, with the order's weeks and machine hours as the detail. */
export function answerOf(view: ResultView | null) {
  if (!view)
    return null
  const o = view.output
  return {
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
    },
  }
}
