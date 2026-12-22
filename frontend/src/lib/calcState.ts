// What the Calculate tab holds, kept here rather than in the screen so it outlives a tab switch: the job, its live
// answer and a saved result's id (with its export links) are still there when the person comes back. A different
// person or mode starts from their own last inputs again.
import type { ColorRow, DesignFile, Inputs, Picture, PictureEstimate, ResultView } from '@/api'
import { reactive, ref } from 'vue'
import { blankInputs } from '@/lib/embroidery'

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
