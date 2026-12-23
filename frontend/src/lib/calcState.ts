// What the Calculate tab holds, kept here rather than in the screen so it outlives a tab switch: the job, its live
// answer and a saved result's id (with its export links) are still there when the person comes back. A different
// person or mode starts from their own last inputs again.
import type { ColorRow, DesignFile, Inputs, Lists, Picture, PictureEstimate, ResultView } from '@/api'
import { reactive, ref, toRaw } from 'vue'
import { blankInputs, sampleInputs } from '@/lib/embroidery'

export type KeptRow = ColorRow & { id: number }

export const kept = {
  owner: ref<string | null>(null),
  job: reactive<Inputs>(blankInputs()),
  colorRows: ref<KeptRow[]>([]),
  // The logo's design file, once one is read: its numbers fill the logo fields, and the result says which came from it.
  designFile: ref<DesignFile | null>(null),
  // Or the logo's picture, with its typed size and region types, and the stitch range worked out for them.
  picture: ref<Picture | null>(null),
  pictureEstimate: ref<PictureEstimate | null>(null),
  nextRow: { value: 1 },
  name: ref(''),
  oneRun: reactive<Record<string, string | boolean>>({}),
  sample: ref(false),
  view: ref<ResultView | null>(null),
  problem: ref(''),
  savedId: ref<number | null>(null),
  // The saved result's name as the backend stored it, so the hint can name it in any language after the answer is
  // asked again (a preview carries no saved name). Read only while savedId is set.
  savedName: ref(''),
}

/** Start the Calculate tab over for a new owner (a different signed-in person, or the mode changed). */
export function resetKept(owner: string) {
  kept.owner.value = owner
  Object.assign(kept.job, blankInputs())
  kept.colorRows.value = []
  kept.designFile.value = null
  kept.picture.value = null
  kept.pictureEstimate.value = null
  kept.nextRow.value = 1
  kept.name.value = ''
  for (const key of Object.keys(kept.oneRun))
    delete kept.oneRun[key]
  kept.sample.value = false
  kept.view.value = null
  kept.problem.value = ''
  kept.savedId.value = null
  kept.savedName.value = ''
}

/** What the Calculate tab holds now, to put back with restoreKept. */
function snapshotKept() {
  return {
    owner: kept.owner.value,
    job: { ...kept.job },
    colorRows: kept.colorRows.value.map(row => ({ ...row })),
    designFile: kept.designFile.value,
    picture: kept.picture.value ? structuredClone(toRaw(kept.picture.value)) : null,
    pictureEstimate: kept.pictureEstimate.value,
    name: kept.name.value,
    oneRun: { ...kept.oneRun },
    sample: kept.sample.value,
    view: kept.view.value,
    problem: kept.problem.value,
    savedId: kept.savedId.value,
    savedName: kept.savedName.value,
  }
}

function restoreKept(saved: ReturnType<typeof snapshotKept>) {
  kept.owner.value = saved.owner
  Object.assign(kept.job, saved.job)
  kept.colorRows.value = saved.colorRows
  kept.designFile.value = saved.designFile
  kept.picture.value = saved.picture
  kept.pictureEstimate.value = saved.pictureEstimate
  kept.name.value = saved.name
  for (const key of Object.keys(kept.oneRun))
    delete kept.oneRun[key]
  Object.assign(kept.oneRun, saved.oneRun)
  kept.sample.value = saved.sample
  kept.view.value = saved.view
  kept.problem.value = saved.problem
  kept.savedId.value = saved.savedId
  kept.savedName.value = saved.savedName
}

/** Fill the Calculate tab with the person's last inputs as the backend keeps them, as the tab does when it first opens. */
export function loadLastInputs(inputs: Partial<Inputs>) {
  for (const key of Object.keys(kept.job) as (keyof Inputs)[]) {
    const value = inputs[key]
    if (value !== undefined && value !== null)
      (kept.job as any)[key] = typeof value === 'boolean' ? value : String(value)
  }
  kept.colorRows.value = (inputs.stitches_per_color ?? []).map(row => ({ id: kept.nextRow.value++, stitches: String(row.stitches ?? ''), thread_item_id: row.thread_item_id }))
  kept.designFile.value = inputs.design_file ?? null
  kept.picture.value = inputs.picture ?? null
}

/**
 * The person's last inputs as the backend keeps them, when they are an order of the person's own: null when there are
 * none, or when they are the sample (its numbers and machine, its made-up product in any of the app's languages
 * (`samples`), nothing else), which holds nothing of the person's own.
 */
export function ownLastInputs(inputs: Partial<Inputs> | null | undefined, lists: Lists, samples: { product: string, description: string }[]) {
  if (!inputs)
    return null
  const typed = (key: keyof Inputs) => String(inputs[key] ?? blankInputs()[key])
  const isTheSample = samples.some((about) => {
    const sample = sampleInputs(lists, about)
    return (Object.keys(sample) as (keyof Inputs)[]).every(key => key === 'due_date' || typed(key) === String(sample[key]))
  }) && !inputs.stitches_per_color?.length && !inputs.design_file && !inputs.picture
  return isTheSample ? null : inputs
}

/**
 * Fill the Calculate tab with an order from the quick answer screen, for this owner: the job as given and nothing else
 * (no color rows, no design file or picture, no one-run setting, no name), so the tab sends the same body the quick
 * answer sent. The tab then opens on it as on a return from another tab. Returns whether this replaced an order of the
 * person's own that was not saved, and a function that puts it back: the order the tab held, or, when the tab has not
 * opened yet for this person, their last inputs as the backend keeps them (`last`, from ownLastInputs), which the tab
 * would otherwise have opened on.
 */
export function fillKept(owner: string, job: Inputs, sample: boolean, last: Partial<Inputs> | null = null): { replacedOwn: boolean, undo: () => void } {
  const saved = snapshotKept()
  const blank = blankInputs()
  const loaded = saved.owner === owner
  const own = loaded
    ? !saved.sample && saved.savedId === null
      && (Object.entries(saved.job).some(([key, value]) => value !== blank[key as keyof Inputs])
        || saved.colorRows.length > 0 || saved.designFile !== null || saved.picture !== null)
    : last !== null
  resetKept(owner)
  Object.assign(kept.job, job)
  kept.sample.value = sample
  const undo = loaded || last === null
    ? () => restoreKept(saved)
    : () => {
        resetKept(owner)
        loadLastInputs(last)
      }
  return { replacedOwn: own, undo }
}
