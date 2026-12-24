<script setup lang="ts">
import type { DesignFile, Inputs, Lang, Picture, PictureEstimate, RegionType } from '@/api'
import type { RequiredField } from '@/lib/embroidery'
import type { PasteField, PasteProblem } from '@/lib/paste'
import {
  IconBuildingFactory2,
  IconCalendarEvent,
  IconClipboardList,
  IconClipboardText,
  IconDeviceFloppy,
  IconEraser,
  IconFileUpload,
  IconPalette,
  IconPhoto,
  IconPlus,
  IconSettings,
  IconX,
} from '@tabler/icons-vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, toRaw, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import CalcLayout from '@/components/calc/CalcLayout.vue'
import GuideHint from '@/components/calc/GuideHint.vue'
import GuideSwitch from '@/components/calc/GuideSwitch.vue'
import SampleNote from '@/components/calc/SampleNote.vue'
import EmbroideryAnswer from '@/components/embroidery/EmbroideryAnswer.vue'
import ExportLinks from '@/components/embroidery/ExportLinks.vue'
import MaterialsPanel from '@/components/embroidery/MaterialsPanel.vue'
import ResultDetails from '@/components/embroidery/ResultDetails.vue'
import { api, ApiError } from '@/api'
import { useGuide } from '@/composables/useGuide'
import { useUndoNote } from '@/composables/useUndoNote'
import { blankInputs, DESIGN_FILE_MAX_BYTES, designSize, estimateMoves, hasRequired, numberFormat, otherSideMm, PICTURE_MAX_BYTES, requiredFields, runBody, sampleInputs, sharePercent, shownArea, shownLength, shownName, typedSizeMm } from '@/lib/embroidery'
import { kept, loadLastInputs, resetKept } from '@/lib/calcState'
import type { KeptRow } from '@/lib/calcState'
import { isRowPaste, readRows } from '@/lib/paste'
import { sampleSourceLine } from '@/lib/words'
import { atLeast, choiceLabel, errorText, fieldName, settingLabel, store } from '@/store'

// The job screen in the calculator look: the answer leads and updates while the person types (nothing is saved until
// they press Save); the inputs need only stitches, colors and quantity, and every other field falls back to a default
// that the result names. A new person meets the sample order from a published study, with the guide on.
const { t, locale } = useI18n()
const guide = useGuide('embroidery-calculator')
const undoNote = useUndoNote()
const lists = computed(() => store.settings!.lists)

// The job and its answer live in calcState, so they are still here after the person opens another tab and comes back.
const { job, colorRows, designFile, picture, pictureEstimate, name, oneRun, sample, view, problem, savedId, savedName } = kept
type Row = KeptRow
const oneRunPick = ref('')
const pasteProblems = ref<Record<string, PasteProblem>>({})
const saving = ref(false)
const owner = `${store.me?.mode ?? ''}:${store.me?.username ?? ''}`
const returning = kept.owner.value === owner
if (!returning)
  resetKept(owner)

const canRun = computed(() => atLeast('creator'))
const canOverride = computed(() => atLeast('poweruser'))

// The sample's made-up product, in the page's language. While the sample is untouched and not saved, it follows a
// language switch, so a Spanish answer and its exports never name the English sample product.
const sampleAbout = () => ({ product: t('sample.product'), description: t('sample.description') })
function sampleInLanguage() {
  if (sample.value && savedId.value === null)
    Object.assign(job, sampleAbout())
}
watch(locale, sampleInLanguage)

// ----------------------------------------------------------------- opening
// A returning person gets their last inputs; anyone else meets the sample order.
onMounted(async () => {
  if (!canRun.value)
    return
  if (returning) {
    // Back from another tab: the language or the units may have changed meanwhile, so the answer is asked again;
    // a saved result stays saved.
    sampleInLanguage()
    if (hasRequired(job))
      refresh()
    return
  }
  const { inputs, picture_outdated: pictureOutdated } = await api.lastInputs()
  // A picture an earlier version read cannot be estimated again; the page says so instead of failing on it.
  if (pictureOutdated)
    toast.warning(t('job.pictureOutdated'), { duration: 20000 })
  if (inputs) {
    loadLastInputs(inputs)
    syncSides()
  }
  else {
    Object.assign(job, sampleInputs(lists.value, sampleAbout()))
    sample.value = true
  }
})

// ----------------------------------------------------------------- the live answer
// The body is built in lib/embroidery.ts (runBody), so the quick answer screen sends the same body for the same order.
function body() {
  return runBody({
    name: name.value,
    job,
    colorRows: colorRows.value,
    designFile: designFile.value,
    picture: picture.value,
    pictureEstimate: pictureEstimate.value,
    oneRun,
    canOverride: canOverride.value,
  })
}

let timer: ReturnType<typeof setTimeout> | undefined
let asked = 0
// A change to the job makes a new result to save; a change of language or units only redraws the same result, so a
// saved one stays saved and its export links follow the new language and units.
watch([job, colorRows, designFile, picture, oneRun], () => {
  savedId.value = null
}, { deep: true })
watch([job, colorRows, designFile, pictureEstimate, oneRun, locale, () => store.units], () => {
  clearTimeout(timer)
  if (!canRun.value)
    return
  if (!hasRequired(job)) {
    asked++
    view.value = null
    problem.value = ''
    return
  }
  timer = setTimeout(refresh, 250)
}, { deep: true })
onBeforeUnmount(() => clearTimeout(timer))
// A new name makes a new result to save, so Save comes back for it too.
watch(name, () => {
  savedId.value = null
})

async function refresh() {
  const mine = ++asked
  try {
    const answer = await api.preview(body(), locale.value as Lang, store.units)
    if (mine !== asked)
      return
    view.value = answer
    problem.value = ''
  }
  catch (error) {
    if (mine !== asked)
      return
    view.value = null
    problem.value = errorText(error)
  }
}

async function save() {
  if (!hasRequired(job) || savedId.value !== null)
    return
  saving.value = true
  try {
    const result = await api.calculate(body(), locale.value as Lang, store.units)
    asked++
    view.value = result
    savedId.value = result.id
    savedName.value = result.name
    toast.success(t('job.saved', { name: result.name }))
  }
  catch (error) {
    problem.value = errorText(error)
  }
  finally {
    saving.value = false
  }
}

// ----------------------------------------------------------------- the guide (rule 13)
const nextField = computed<RequiredField | null>(() => requiredFields.find(key => String(job[key]).trim() === '') ?? null)
const hint = computed(() => {
  if (sample.value)
    return t('guideHint.sample')
  if (nextField.value)
    return t(`guideHint.${nextField.value}`)
  if (problem.value)
    return t('guideHint.fix')
  return savedId.value !== null
    ? t('guideHint.saved', { name: shownName(savedName.value, savedId.value, n => t('results.defaultName', { n })) })
    : t('guideHint.done')
})
const isNext = (key: string) => guide.isOn.value && !sample.value && nextField.value === key
const describedBy = (key: string) => (isNext(key) ? 'job-guide' : undefined)

// ----------------------------------------------------------------- edits, the sample and clearing (rules 14, 15)
// Any change, one value included, makes the order the person's own.
function edited() {
  sample.value = false
  undoNote.edited()
}
function setField(key: keyof Inputs, value: string | boolean) {
  (job as any)[key] = value
  edited()
}

const snapshot = () => ({
  job: { ...job },
  rows: colorRows.value.map(row => ({ ...row })),
  file: designFile.value,
  picture: picture.value ? structuredClone(toRaw(picture.value)) : null,
  estimate: pictureEstimate.value,
  sample: sample.value,
})
function restore(saved: ReturnType<typeof snapshot>) {
  Object.assign(job, saved.job)
  colorRows.value = saved.rows
  designFile.value = saved.file
  fillOnEstimate = false
  picture.value = saved.picture
  pictureEstimate.value = saved.estimate
  syncSides()
  fileError.value = null
  pictureError.value = null
  sample.value = saved.sample
  pasteProblems.value = {}
}
const isEmpty = computed(() => Object.entries(job).every(([k, v]) => (k === 'topping' ? !v : v === '')) && !colorRows.value.length
  && !designFile.value && !picture.value)
function clearPicture() {
  picture.value = null
  pictureEstimate.value = null
  pictureError.value = null
}

function loadSample() {
  const saved = snapshot()
  const hadOwn = !sample.value && !isEmpty.value
  Object.assign(job, sampleInputs(lists.value, sampleAbout()))
  colorRows.value = []
  designFile.value = null
  fileError.value = null
  clearPicture()
  sample.value = true
  if (hadOwn)
    undoNote.show({ text: t('job.sampleLoaded'), undoLabel: t('job.undoSample'), undo: () => restore(saved), dropOnEdit: true })
}

function startOwn() {
  const saved = snapshot()
  const wasSample = sample.value
  Object.assign(job, blankInputs())
  colorRows.value = []
  designFile.value = null
  fileError.value = null
  clearPicture()
  sample.value = false
  pasteProblems.value = {}
  if (!wasSample)
    undoNote.show({ text: t('job.cleared'), undoLabel: t('job.undoClear'), undo: () => restore(saved), dropOnEdit: true })
  nextTick(() => document.getElementById('job-stitches')?.focus())
}

// Clearing the person's own order asks first, in the bar itself; "Keep editing" takes the focus.
const asking = ref(false)
const clearButton = ref<HTMLButtonElement | null>(null)
const keepButton = ref<HTMLButtonElement | null>(null)
async function askClear() {
  asking.value = true
  await nextTick()
  keepButton.value?.focus()
}
async function keepEditing() {
  asking.value = false
  await nextTick()
  clearButton.value?.focus()
}
function confirmClear() {
  asking.value = false
  startOwn()
}
function questionLeft(event: FocusEvent) {
  if (!(event.currentTarget as HTMLElement).contains(event.relatedTarget as Node | null))
    asking.value = false
}

// ----------------------------------------------------------------- the logo's design file
// A DST file fills the stitch count, the colors and the trims; the backend reads it in memory and does not keep the
// file. Each of those fields then says whether it still holds the file's number or was typed over it, and so does the
// result, which compares them the same way (as numbers). The file's size is shown beside it; no formula uses it.
const fileInput = ref<HTMLInputElement | null>(null)
// The refusal itself is kept, not its words, so the message follows a language switch.
const fileError = ref<unknown>(null)
const fileProblem = computed(() => (fileError.value === null ? '' : errorText(fileError.value)))
const reading = ref(false)
const FILE_FIELDS = ['stitches', 'colors', 'trims'] as const
type FileField = typeof FILE_FIELDS[number]
const isFileField = (key: string): key is FileField => (FILE_FIELDS as readonly string[]).includes(key)
function fileMark(key: string): '' | 'file' | 'typed' {
  const file = designFile.value
  if (!file || !isFileField(key))
    return ''
  const typed = String(job[key]).trim()
  if (typed === '')
    return ''
  return Number(typed) === file[key] ? 'file' : 'typed'
}
async function onFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  // Cleared, so picking the same file again reads it again.
  input.value = ''
  if (!file || reading.value)
    return
  fileError.value = null
  // Checked here too, so a file over the limit gets its own message rather than a dropped connection.
  if (file.size > DESIGN_FILE_MAX_BYTES) {
    fileError.value = new ApiError(413, { error: 'file_too_large', field: 'design_file', params: { maximum_kb: DESIGN_FILE_MAX_BYTES / 1000 } })
    return
  }
  reading.value = true
  const owner = kept.owner.value
  try {
    const read: DesignFile = await api.readDesignFile(file)
    // Another person signed in while the file was read: it is not theirs to fill.
    if (kept.owner.value !== owner)
      return
    const saved = snapshot()
    for (const key of FILE_FIELDS)
      job[key] = String(read[key])
    designFile.value = read
    // A job has one logo source: the file takes the picture's place.
    clearPicture()
    edited()
    undoNote.show({ text: t('job.file.read', { name: read.name || t('job.file.unnamed') }), undoLabel: t('job.file.undo'), undo: () => restore(saved), dropOnEdit: true })
  }
  catch (error) {
    if (kept.owner.value === owner)
      fileError.value = error
  }
  finally {
    reading.value = false
  }
}
// ----------------------------------------------------------------- the logo's picture
// With no design file, a JPEG or PNG picture and one side of the logo's size give a range of stitches (the backend
// reads the picture in memory and keeps nothing). The middle of the range fills the stitch count and the regions the
// colors, each marked like the file's numbers; the person can change a region's type or type over either number.
const pictureInput = ref<HTMLInputElement | null>(null)
const pictureError = ref<unknown>(null)
const pictureProblem = computed(() => (pictureError.value === null ? '' : errorText(pictureError.value)))
const readingPicture = ref(false)
const estimating = ref(false)
const PICTURE_FIELDS = ['stitches', 'colors'] as const
type PictureField = typeof PICTURE_FIELDS[number]
const isPictureField = (key: string): key is PictureField => (PICTURE_FIELDS as readonly string[]).includes(key)
const guessOf = (est: PictureEstimate, key: PictureField) => (key === 'stitches' ? est.middle : est.colors)
// The first estimate after a picture is read fills both fields; a later one moves only a field still holding the
// last estimate's number, so a number the person typed stays theirs.
let fillOnEstimate = false
function pictureMark(key: string): '' | 'picture' | 'typed' {
  const est = pictureEstimate.value
  if (!picture.value || !est || !isPictureField(key))
    return ''
  const typed = String(job[key]).trim()
  if (typed === '')
    return ''
  return Number(typed) === guessOf(est, key) ? 'picture' : 'typed'
}
function pictureNumber(key: string) {
  const est = pictureEstimate.value
  return est && isPictureField(key) ? numberFormat(locale.value)(guessOf(est, key), 0) : ''
}
// One mark per logo field: from the file, from the picture, or typed over either.
function logoMark(key: string): { kind: string, text: string } | null {
  const file = fileMark(key)
  if (file)
    return { kind: file, text: t(`job.file.mark.${file}`, { n: fileNumber(key) }) }
  const pic = pictureMark(key)
  if (pic)
    return { kind: pic === 'picture' ? 'file' : 'typed', text: t(`job.picture.mark.${pic}`, { n: pictureNumber(key) }) }
  return null
}
async function onPicture(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || readingPicture.value)
    return
  pictureError.value = null
  if (file.size > PICTURE_MAX_BYTES) {
    pictureError.value = new ApiError(413, { error: 'picture_too_large', field: 'picture', params: { maximum_mb: PICTURE_MAX_BYTES / 1_000_000 } })
    return
  }
  readingPicture.value = true
  const owner = kept.owner.value
  try {
    const read: Picture = await api.readPicture(file)
    if (kept.owner.value !== owner)
      return
    const saved = snapshot()
    // A job has one logo source: the picture takes the design file's place.
    designFile.value = null
    fileError.value = null
    picture.value = read
    pictureEstimate.value = null
    fillOnEstimate = true
    syncSides()
    edited()
    undoNote.show({ text: t('job.picture.read', { name: read.name || t('job.picture.unnamed') }), undoLabel: t('job.picture.undo'), undo: () => restore(saved), dropOnEdit: true })
    nextTick(() => document.getElementById('job-picture-width')?.focus())
  }
  catch (error) {
    if (kept.owner.value === owner)
      pictureError.value = error
  }
  finally {
    readingPicture.value = false
  }
}
function pickPicture() {
  if (!readingPicture.value)
    pictureInput.value?.click()
}
function dropPicture() {
  const saved = snapshot()
  clearPicture()
  edited()
  undoNote.show({ text: t('job.picture.dropped'), undoLabel: t('job.picture.undoDrop'), undo: () => restore(saved) })
}
// The two sides as text: the typed one as the person typed it, the other from the picture's proportions.
const sides = ref({ width: '', height: '' })
const sideUnit = computed(() => (store.units === 'metric' ? 'mm' : 'in'))
function sideText(mm: number | null) {
  if (mm === null)
    return ''
  return store.units === 'metric' ? String(Math.round(mm * 10) / 10) : String(Math.round(mm / 25.4 * 100) / 100)
}
function syncSides() {
  const pic = picture.value
  if (!pic) {
    sides.value = { width: '', height: '' }
    return
  }
  const other = pic.size_side === 'width' ? 'height' : 'width'
  sides.value = { ...sides.value, [pic.size_side]: sideText(pic.size_mm), [other]: sideText(otherSideMm(pic)) }
}
watch(() => store.units, syncSides)
// A picture put back from outside this screen (the quick answer's Undo) shows its sides too.
watch(picture, syncSides)
// Back from another tab with a picture kept: its sides show again.
syncSides()
function setSide(side: 'width' | 'height', text: string) {
  const pic = picture.value
  if (!pic)
    return
  pic.size_side = side
  pic.size_mm = typedSizeMm(text, store.units)
  const other = side === 'width' ? 'height' : 'width'
  sides.value = { ...sides.value, [side]: text, [other]: sideText(otherSideMm(pic)) }
  edited()
}
function setRegionType(n: number, type: RegionType) {
  const pic = picture.value
  if (!pic)
    return
  pic.regions[n].type = type
  edited()
}
let estimateTimer: ReturnType<typeof setTimeout> | undefined
let estimateAsked = 0
watch([() => picture.value && { side: picture.value.size_side, mm: picture.value.size_mm, types: picture.value.regions.map(r => r.type) }, oneRun], () => {
  clearTimeout(estimateTimer)
  estimateTimer = setTimeout(estimate, 250)
}, { deep: true })
onBeforeUnmount(() => clearTimeout(estimateTimer))
async function estimate() {
  const mine = ++estimateAsked
  const pic = picture.value
  if (!pic || pic.size_mm === null) {
    pictureEstimate.value = null
    estimating.value = false
    return
  }
  estimating.value = true
  try {
    const est = await api.estimatePicture({ picture: pic, one_run: canOverride.value ? { ...oneRun } : {} })
    if (mine !== estimateAsked || picture.value !== pic)
      return
    const before = pictureEstimate.value
    for (const key of PICTURE_FIELDS) {
      if (estimateMoves(String(job[key]), before === null ? null : guessOf(before, key), fillOnEstimate))
        job[key] = String(guessOf(est, key))
    }
    fillOnEstimate = false
    pictureEstimate.value = est
    pictureError.value = null
  }
  catch (error) {
    if (mine !== estimateAsked)
      return
    pictureEstimate.value = null
    pictureError.value = error
  }
  finally {
    if (mine === estimateAsked)
      estimating.value = false
  }
}
const pictureLine = computed(() => {
  const pic = picture.value
  if (!pic)
    return ''
  const f = numberFormat(locale.value)
  return t('job.picture.summary', {
    name: pic.name || t('job.picture.unnamed'),
    regions: t('job.picture.regions', { n: pic.regions.length }, pic.regions.length),
    artwork: `${f(pic.artwork_width_px, 0)} x ${f(pic.artwork_height_px, 0)}`,
    pixels: `${f(pic.source_width_px, 0)} x ${f(pic.source_height_px, 0)}`,
  })
})
const rangeLine = computed(() => {
  const est = pictureEstimate.value
  if (!est)
    return ''
  const f = numberFormat(locale.value)
  // "fills the stitch count" only while the field holds the middle; a typed number is the person's own.
  const fills = String(job.stitches).trim() !== '' && Number(job.stitches) === est.middle
  return t(fills ? 'job.picture.range' : 'job.picture.rangePlain', {
    low: f(est.low, 0),
    high: f(est.high, 0),
    middle: f(est.middle, 0),
    colors: t('job.picture.colors', { n: est.colors }, est.colors),
  })
})
const regionRows = computed(() => {
  const est = pictureEstimate.value
  const pic = picture.value
  if (!est || !pic)
    return []
  const f = numberFormat(locale.value)
  return est.regions.map((r, n) => ({
    n,
    color: r.color,
    area: shownArea(r.area_mm2, store.units, locale.value),
    stroke: shownLength(r.stroke_mm, store.units, locale.value, 3),
    auto: r.share === null
      ? t('job.picture.byWidth', { type: t(`job.picture.types.${r.auto_type}`) })
      : t('job.picture.byWidthBlend', {
          type: t(`job.picture.types.${r.auto_type}`),
          share: sharePercent(r.share, locale.value),
          wider: t(`job.picture.types.${r.auto_type === 'line_satin' ? 'satin' : 'fill'}`),
        }),
    type: pic.regions[n]?.type ?? 'auto',
    stitches: r.used_type === 'ignore' ? '—' : t('job.picture.rangeCell', { low: f(r.low, 0), high: f(r.high, 0) }),
  }))
})
const REGION_TYPES = ['fill', 'satin', 'line', 'ignore'] as const

// The file's own number for a field, as the mark "typed over the file's N" shows it.
function fileNumber(key: string) {
  const file = designFile.value
  return file && isFileField(key) ? numberFormat(locale.value)(file[key], 0) : ''
}
function pickFile() {
  if (!reading.value)
    fileInput.value?.click()
}
function dropFile() {
  const saved = snapshot()
  designFile.value = null
  edited()
  undoNote.show({ text: t('job.file.dropped'), undoLabel: t('job.file.undoDrop'), undo: () => restore(saved) })
}
const fileLine = computed(() => {
  const file = designFile.value
  if (!file)
    return ''
  const f = numberFormat(locale.value)
  return t('job.file.summary', {
    name: file.name || t('job.file.unnamed'),
    stitches: f(file.stitches, 0),
    colors: t('job.file.colors', { n: file.colors }, file.colors),
    trims: t('job.file.trims', { n: file.trims }, file.trims),
    size: designSize(file, store.units, locale.value),
  })
})
const perColorLine = computed(() => {
  const file = designFile.value
  if (!file || file.stitches_per_color.length < 2)
    return ''
  const f = numberFormat(locale.value)
  return t('job.file.perColor', { list: file.stitches_per_color.map(n => f(n, 0)).join(' · ') })
})

// ----------------------------------------------------------------- stitches per color, with paste (rule 17)
const rowId = (row: Row, key: string) => `color-${row.id}-${key}`
async function addColor(focus = true) {
  colorRows.value.push({ id: kept.nextRow.value++, stitches: '', thread_item_id: lists.value.thread_items[0]?.id ?? '' })
  edited()
  if (focus) {
    await nextTick()
    document.getElementById(rowId(colorRows.value.at(-1)!, 'stitches'))?.focus()
  }
}
function removeColor(index: number) {
  const saved = snapshot()
  colorRows.value.splice(index, 1)
  edited()
  undoNote.show({ text: t('job.colorRemoved', { n: index + 1 }), undoLabel: t('job.undoColor', { n: index + 1 }), undo: () => restore(saved) })
}
function onColorEnter(event: KeyboardEvent, index: number) {
  if (event.isComposing || index !== colorRows.value.length - 1)
    return
  event.preventDefault()
  addColor()
}
// A shipped list name ("Machine 2") reads in the page's language; a name a person typed stays as typed.
const listWord = (name: unknown) => String(store.settings?.labels[locale.value as Lang]?.lists?.[String(name)] ?? name)
const threadLabel = (row: { name: string, color?: unknown }) => `${listWord(row.name)} (${listWord(row.color)})`
const threadNames = (row: { id: string, name: string, color?: unknown }) => [row.id, row.name, listWord(row.name), String(row.color), threadLabel(row)]
// The sample runs on a 21-head machine; on a machine list without one it runs on the first machine and says so
// (a machine is never added to the person's list).
const sampleSource = computed(() => {
  return sampleSourceLine(lists.value, t, listWord)
})
const pasteFields = computed<PasteField[]>(() => [
  { key: 'stitches', kind: 'number', names: ['stitches', 'stitch count', 'puntadas', t('job.colorStitches').toLowerCase()] },
  {
    key: 'thread_item_id',
    kind: 'choice',
    options: lists.value.thread_items.flatMap(threadNames),
    names: ['thread', 'thread item', 'color', 'hilo', t('job.colorItem').toLowerCase()],
  },
])
function itemFor(value: string) {
  const v = value.toLowerCase()
  return lists.value.thread_items.find(row => threadNames(row).some(x => x.toLowerCase() === v))?.id ?? ''
}
function onPaste(event: ClipboardEvent) {
  const target = event.target as HTMLElement
  const key = target.dataset.key
  const text = event.clipboardData?.getData('text') ?? ''
  if (!key || !isRowPaste(text))
    return
  event.preventDefault()
  const pasted = readRows(text, pasteFields.value, key)
  if (!pasted.rows.length)
    return
  const saved = snapshot()
  const start = Math.max(0, colorRows.value.findIndex(row => rowId(row, key) === target.id))
  let flagged = 0
  pasted.rows.forEach((row, i) => {
    if (start + i >= colorRows.value.length)
      colorRows.value.push({ id: kept.nextRow.value++, stitches: '', thread_item_id: lists.value.thread_items[0]?.id ?? '' })
    const line = colorRows.value[start + i]
    if ('stitches' in row.values)
      line.stitches = String(row.values.stitches)
    if ('thread_item_id' in row.values && row.values.thread_item_id !== '')
      line.thread_item_id = itemFor(String(row.values.thread_item_id))
    for (const [k, p] of Object.entries(row.problems)) {
      pasteProblems.value[rowId(line, k)] = p
      flagged++
    }
  })
  edited()
  undoNote.show({
    text: [t('job.pasted', { rows: pasted.rows.length }, pasted.rows.length), flagged ? t('job.pastedFlagged', { count: flagged }, flagged) : ''].filter(Boolean).join(' '),
    undoLabel: t('job.undoPaste'),
    undo: () => restore(saved),
    keepFocus: true,
    dropOnEdit: true,
  })
}
function pasteMessage(row: Row, key: string) {
  const p = pasteProblems.value[rowId(row, key)]
  return p ? t(`calc.paste.${p.code}`, { raw: p.raw }) : ''
}

// ----------------------------------------------------------------- choices and the one-run settings
const withDefault = (rows: { value: string, label: string }[]) => [{ value: '', label: t('job.useDefault', { name: rows[0]?.label ?? '' }) }, ...rows]
const hoopOptions = computed(() => withDefault(lists.value.hoops.map(row => ({ value: row.id, label: `${listWord(row.name)}: ${row.length_in} x ${row.width_in} in` }))))
const threadOptions = computed(() => withDefault(lists.value.thread_items.map(row => ({ value: row.id, label: threadLabel(row) }))))
const colorItemOptions = computed(() => lists.value.thread_items.map(row => ({ value: row.id, label: threadLabel(row) })))
const machineOptions = computed(() => withDefault(lists.value.machines.map(row => ({
  value: row.id,
  label: `${listWord(row.name)}: ${t('job.machineLine', { heads: row.heads }, Number(row.heads))}`,
}))))
const bobbinOptions = computed(() => withDefault(lists.value.bobbins.map(row => ({ value: row.id, label: listWord(row.name) }))))
const machineHeads = computed(() => (lists.value.machines.find(row => row.id === job.machine_id) ?? lists.value.machines[0])?.heads)

// A one-run change of these settings counts, so the field follows what this run will use.
const operatorOn = computed(() => Boolean('operator_model_on' in oneRun ? oneRun.operator_model_on : store.settings?.settings.operator_model_on?.value))
const headsPerOperator = computed(() => ('heads_per_operator' in oneRun ? oneRun.heads_per_operator : store.settings?.settings.heads_per_operator?.value) as number | string | undefined)
const bobbinLife = computed<number | null>(() => view.value?.output?.cross_check?.bobbin_lasts_stitches ?? null)
type NumberField = { key: keyof Inputs, label: string, required?: boolean, placeholder?: string, hint?: string, wide?: boolean }
const requiredField = (key: RequiredField): NumberField => ({ key, label: t(`job.${key}`), required: true })
// The inputs in the order a job reaches the embroidery floor (owner, Dec 20): the logo (from the design file), then
// the order (how many, by when), then the floor (the machine, its speed, who tends it, how it is hooped).
const logoFields = computed<NumberField[]>(() => [
  requiredField('stitches'),
  requiredField('colors'),
  { key: 'trims', label: t('job.trims'), placeholder: '0' },
  { key: 'logos', label: t('job.logos'), placeholder: '1' },
])
const floorFields = computed<NumberField[]>(() => [
  // Only while the operator model is on: how many heads one operator tends on this job (owner, Dec 20).
  ...(operatorOn.value
    ? [{ key: 'heads_per_operator' as const, label: t('job.headsPerOperator'), placeholder: String(headsPerOperator.value ?? '') }]
    : []),
  { key: 'pieces_per_hoop', label: t('job.piecesPerHoop'), placeholder: '1' },
  { key: 'compare_heads', label: t('job.compareHeads'), placeholder: String(machineHeads.value ?? '') },
  // A typed bobbin life replaces the calculated one for bobbin change time, and the result marks it as typed.
  // Its hint ("Calculated from the bobbin", 184 px) is longer than one column, so the field takes two (wide).
  { key: 'bobbin_stitches', label: t('job.bobbinStitches'), wide: true, hint: bobbinLife.value === null
    ? t('job.bobbinCalculatedPlain')
    : t('job.bobbinCalculated', { value: numberFormat(locale.value)(bobbinLife.value, 0) }) },
])
const stabilizerFields = computed<NumberField[]>(() => [{ key: 'layers', label: t('job.layers'), placeholder: '1' }])
const pickedMachine = computed(() => lists.value.machines.find(row => row.id === job.machine_id) ?? lists.value.machines[0])
// The machine's speed shows beside it, from the machine list: a speed is the machine's own, set under Settings and
// lists, so it is read here, never typed per job.
const speedLine = computed(() => (pickedMachine.value ? t('job.speedLine', { speed: numberFormat(locale.value)(Number(pickedMachine.value.speed_spm), 0) }) : ''))
// A due date is a day after today; the field offers no earlier day.
const tomorrow = computed(() => {
  const d = new Date()
  d.setDate(d.getDate() + 1)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
})

const settingOptions = computed(() => Object.keys(store.settings!.settings)
  .filter(key => !(key in oneRun))
  .map(key => ({ value: key, label: fieldName(key) })))
// The setting the dropdown shows, so the line under it never names one the dropdown does not show.
const pickedSettingName = computed(() => settingOptions.value.find(o => o.value === oneRunPick.value)?.label ?? '')
function addOverride() {
  const key = oneRunPick.value || settingOptions.value[0]?.value
  if (!key)
    return
  const meta = store.settings!.settings[key]
  oneRun[key] = meta.kind === 'bool' ? Boolean(meta.value) : String(meta.value ?? '')
  oneRunPick.value = ''
  edited()
}
function removeOverride(key: string) {
  delete oneRun[key]
  edited()
}
const oneRunNames = computed(() => Object.keys(view.value?.one_run_changes ?? {}).map(fieldName).join(', '))
</script>

<template>
  <div class="@container">
    <div v-if="canRun" class="shell-wrap gbar">
      <GuideSwitch :on="guide.isOn.value" @toggle="guide.toggle" />
      <button v-if="sample" type="button" class="obtn" data-testid="start-own" @click="startOwn">
        <IconEraser class="ic" aria-hidden="true" />{{ t('job.startOwn') }}
      </button>
      <template v-else>
        <button type="button" class="obtn" data-testid="load-sample" @click="loadSample">
          <IconClipboardText class="ic" aria-hidden="true" />{{ t('job.loadSample') }}
        </button>
        <button v-if="!isEmpty && !asking" ref="clearButton" type="button" class="obtn" data-testid="clear-order" @click="askClear">
          <IconEraser class="ic" aria-hidden="true" />{{ t('job.clear') }}
        </button>
        <span
          v-if="asking"
          class="conf"
          role="alertdialog"
          aria-labelledby="job-clear-question"
          data-testid="clear-question"
          @focusout="questionLeft"
          @keydown.escape="keepEditing"
        >
          <span id="job-clear-question">{{ t('job.clearQuestion') }}</span>
          <button type="button" class="obtn danger" data-testid="clear-yes" @click="confirmClear">{{ t('job.clear') }}</button>
          <button ref="keepButton" type="button" class="obtn" data-testid="clear-keep" @click="keepEditing">{{ t('job.keepEditing') }}</button>
        </span>
      </template>
    </div>

    <p v-if="!canRun" class="shell-wrap pt-5 text-body text-muted-foreground" data-testid="reader-note">
      {{ t('job.readerNote') }}
    </p>

    <CalcLayout v-else>
      <template #answer>
        <EmbroideryAnswer :view="view" :empty="t('answer.empty')" math-id="job-math">
          <!-- While the sample is untouched its source leads the card; once the order is the person's own, the line that
               the system adapts to their shop closes the card, after the people it may not match yet. -->
          <template v-if="sample" #note>
            <SampleNote :sample="sample" :source="sampleSource" />
          </template>
          <template v-else #footnote>
            <SampleNote :sample="sample" :source="sampleSource" />
          </template>
          <p v-if="oneRunNames" class="chip info">{{ t('result.oneRunNote', { names: oneRunNames }) }}</p>
          <template #actions>
            <button v-if="view" type="button" class="obtn" :disabled="saving || savedId !== null" data-testid="save" @click="save">
              <IconDeviceFloppy class="ic" aria-hidden="true" />{{ savedId !== null ? t('job.savedButton') : t('job.run') }}
            </button>
          </template>
        </EmbroideryAnswer>
        <ExportLinks v-if="savedId !== null" :id="savedId" class="mt-3" />
      </template>

      <template #inputs>
        <form class="panel" data-testid="job-form" aria-labelledby="job-heading" @submit.prevent="save">
          <div class="ph">
            <h2 id="job-heading" class="hic"><IconClipboardList class="ic" aria-hidden="true" />{{ t('job.title') }}</h2>
          </div>
          <GuideHint v-if="guide.isOn.value" id="job-guide" :text="hint" />
          <p class="legend">{{ t('job.legend') }}</p>

          <section class="step" aria-labelledby="job-logo" data-testid="job-logo">
            <h3 id="job-logo" class="sub first hic"><IconPalette class="ic" aria-hidden="true" />{{ t('job.logoTitle') }}</h3>
            <p class="legend">{{ t('job.logoLead') }}</p>
            <div class="dfile" data-testid="design-file">
              <input
                id="job-dst"
                ref="fileInput"
                type="file"
                accept=".dst"
                class="sr-only"
                tabindex="-1"
                aria-hidden="true"
                data-testid="design-file-input"
                @change="onFile"
              >
              <!-- While a file is read the button stays focusable (no disabled, which would drop the focus) and says so. -->
              <button type="button" class="obtn self-start" :aria-busy="reading" aria-describedby="job-dst-hint" data-testid="design-file-pick" @click="pickFile">
                <IconFileUpload class="ic" aria-hidden="true" />{{ designFile ? t('job.file.again') : t('job.file.pick') }}
              </button>
              <span class="sr-only" role="status">{{ reading ? t('job.file.reading') : '' }}</span>
              <p v-if="reading" class="aside" aria-hidden="true">{{ t('job.file.reading') }}</p>
              <p id="job-dst-hint" class="aside">{{ t('job.file.hint') }}</p>
              <p v-if="fileProblem" role="alert" class="problem" data-testid="design-file-problem">{{ fileProblem }}</p>
              <div v-if="designFile" class="fline" data-testid="design-file-summary">
                <p class="num">{{ fileLine }}</p>
                <p v-if="perColorLine" class="aside num">{{ perColorLine }}</p>
                <button type="button" class="ibtn" :aria-label="t('job.file.drop', { name: designFile.name || t('job.file.unnamed') })" data-testid="design-file-drop" @click="dropFile">
                  <IconX class="ic" aria-hidden="true" />
                </button>
              </div>
            </div>
            <div class="dfile" data-testid="picture">
              <input
                id="job-picture"
                ref="pictureInput"
                type="file"
                accept=".png,.jpg,.jpeg,image/png,image/jpeg"
                class="sr-only"
                tabindex="-1"
                aria-hidden="true"
                data-testid="picture-input"
                @change="onPicture"
              >
              <button type="button" class="obtn self-start" :aria-busy="readingPicture" aria-describedby="job-picture-hint" data-testid="picture-pick" @click="pickPicture">
                <IconPhoto class="ic" aria-hidden="true" />{{ picture ? t('job.picture.again') : t('job.picture.pick') }}
              </button>
              <span class="sr-only" role="status">{{ readingPicture ? t('job.picture.reading') : '' }}</span>
              <p v-if="readingPicture" class="aside" aria-hidden="true">{{ t('job.picture.reading') }}</p>
              <p id="job-picture-hint" class="aside">{{ t('job.picture.hint') }}</p>
              <p v-if="pictureProblem" role="alert" class="problem" data-testid="picture-problem">{{ pictureProblem }}</p>
              <div v-if="picture" class="pbox" data-testid="picture-summary">
                <div class="fline">
                  <p class="num">{{ pictureLine }}</p>
                  <button type="button" class="ibtn" :aria-label="t('job.picture.drop', { name: picture.name || t('job.picture.unnamed') })" data-testid="picture-drop" @click="dropPicture">
                    <IconX class="ic" aria-hidden="true" />
                  </button>
                </div>
                <div class="fields two">
                  <div v-for="side in (['width', 'height'] as const)" :key="side" class="f">
                    <label :for="`job-picture-${side}`">{{ t(`job.picture.${side}`, { unit: sideUnit }) }}</label>
                    <input
                      :id="`job-picture-${side}`"
                      :value="sides[side]"
                      inputmode="decimal"
                      :aria-describedby="`job-picture-${side}-mark`"
                      :data-testid="`picture-${side}`"
                      @input="setSide(side, ($event.target as HTMLInputElement).value)"
                    >
                    <span v-if="picture.size_mm !== null" :id="`job-picture-${side}-mark`" class="mark" :class="{ file: picture.size_side !== side }">{{ picture.size_side === side ? t('job.picture.typedSide') : t('job.picture.otherSide') }}</span>
                  </div>
                </div>
                <p v-if="picture.size_mm === null" class="aside" data-testid="picture-needs-size">{{ t('job.picture.needsSize') }}</p>
                <p v-else-if="!pictureEstimate" class="aside" aria-live="polite">{{ estimating ? t('job.picture.estimating') : '' }}</p>
                <template v-if="pictureEstimate && picture.size_mm !== null">
                  <p class="num prange" data-testid="picture-range" aria-live="polite">{{ rangeLine }}</p>
                  <h4 class="minor">{{ t('job.picture.regionsTitle') }}</h4>
                  <p class="aside">{{ t('job.picture.regionsLead') }}</p>
                  <div class="ptable-wrap">
                    <table class="ptable" data-testid="picture-regions">
                      <thead>
                        <tr>
                          <th scope="col">{{ t('job.picture.color') }}</th>
                          <th scope="col" class="r">{{ t('job.picture.area') }}</th>
                          <th scope="col" class="r">{{ t('job.picture.stroke') }}</th>
                          <th scope="col">{{ t('job.picture.countedAs') }}</th>
                          <th scope="col" class="r">{{ t('job.picture.stitches') }}</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr v-for="r in regionRows" :key="r.n" :data-testid="`picture-region-${r.n + 1}`">
                          <td><span class="swatch" :style="{ background: r.color }" aria-hidden="true" /><span class="num">{{ r.color }}</span></td>
                          <td class="r num">{{ r.area }}</td>
                          <td class="r num">{{ r.stroke }}</td>
                          <td>
                            <select :aria-label="t('job.picture.typeOf', { n: r.n + 1 })" :value="r.type" :data-testid="`picture-type-${r.n + 1}`" @change="setRegionType(r.n, ($event.target as HTMLSelectElement).value as RegionType)">
                              <option value="auto">{{ r.auto }}</option>
                              <option v-for="k in REGION_TYPES" :key="k" :value="k">{{ t(`job.picture.types.${k}`) }}</option>
                            </select>
                          </td>
                          <td class="r num">{{ r.stitches }}</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </template>
              </div>
            </div>
            <div class="fields">
              <div v-for="o in logoFields" :key="o.key" class="f" :class="{ next: isNext(o.key), hinted: !o.required }">
                <label :for="`job-${o.key}`">{{ o.label }}<i v-if="o.required" aria-hidden="true">*</i></label>
                <input
                  :id="`job-${o.key}`"
                  :value="job[o.key]"
                  inputmode="numeric"
                  :required="o.required"
                  :placeholder="o.required ? undefined : (o.hint ?? t('job.defaultIs', { value: o.placeholder }))"
                  :aria-describedby="[describedBy(o.key), logoMark(o.key) ? `job-${o.key}-mark` : ''].filter(Boolean).join(' ') || undefined"
                  @input="setField(o.key, ($event.target as HTMLInputElement).value)"
                >
                <span v-if="logoMark(o.key)" :id="`job-${o.key}-mark`" class="mark" :class="logoMark(o.key)!.kind" :data-testid="`mark-${o.key}`">{{ logoMark(o.key)!.text }}</span>
              </div>
            </div>
            <div class="fields two">
              <div class="f">
                <label for="job-thread">{{ t('job.threadItem') }}</label>
                <select id="job-thread" :value="job.thread_item_id" @change="setField('thread_item_id', ($event.target as HTMLSelectElement).value)">
                  <option v-for="o in threadOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
                </select>
              </div>
            </div>

            <fieldset class="group" data-testid="per-color">
              <legend class="hic"><IconPalette class="ic" aria-hidden="true" />{{ t('job.perColor') }}</legend>
              <p class="legend">{{ t('job.perColorHint') }}</p>
              <div @paste="onPaste">
                <div v-for="(row, n) in colorRows" :key="row.id" class="crow">
                  <div class="f">
                    <label :for="rowId(row, 'stitches')">{{ t('job.colorRow', { n: n + 1 }) }}: {{ t('job.colorStitches') }}</label>
                    <input
                      :id="rowId(row, 'stitches')"
                      v-model="row.stitches"
                      data-key="stitches"
                      inputmode="numeric"
                      :aria-invalid="pasteMessage(row, 'stitches') ? 'true' : undefined"
                      @input="edited"
                      @keydown.enter="onColorEnter($event, n)"
                    >
                    <span v-if="pasteMessage(row, 'stitches')" class="msg">{{ pasteMessage(row, 'stitches') }}</span>
                  </div>
                  <div class="f">
                    <label :for="rowId(row, 'thread_item_id')">{{ t('job.colorItem') }}</label>
                    <select :id="rowId(row, 'thread_item_id')" v-model="row.thread_item_id" data-key="thread_item_id" @change="edited">
                      <option v-for="o in colorItemOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
                    </select>
                    <span v-if="pasteMessage(row, 'thread_item_id')" class="msg">{{ pasteMessage(row, 'thread_item_id') }}</span>
                  </div>
                  <button type="button" class="ibtn" :aria-label="t('job.removeColor', { n: n + 1 })" @click="removeColor(n)">
                    <IconX class="ic" aria-hidden="true" />
                  </button>
                </div>
              </div>
              <button type="button" class="obtn self-start" data-testid="add-color" @click="addColor()">
                <IconPlus class="ic" aria-hidden="true" />{{ t('job.addColor') }}
              </button>
            </fieldset>
          </section>

          <section class="step" aria-labelledby="job-order" data-testid="job-order">
            <h3 id="job-order" class="sub hic"><IconCalendarEvent class="ic" aria-hidden="true" />{{ t('job.orderTitle') }}</h3>
            <p class="legend">{{ t('job.orderLead') }}</p>
            <div class="fields two">
              <div class="f">
                <label for="job-product">{{ t('job.product') }}</label>
                <input id="job-product" :value="job.product" maxlength="120" :placeholder="t('job.productHint')" @input="setField('product', ($event.target as HTMLInputElement).value)">
              </div>
              <div class="f">
                <label for="job-description">{{ t('job.description') }}</label>
                <input id="job-description" :value="job.description" maxlength="240" :placeholder="t('job.descriptionHint')" @input="setField('description', ($event.target as HTMLInputElement).value)">
              </div>
            </div>
            <div class="fields">
              <div class="f" :class="{ next: isNext('quantity') }">
                <label for="job-quantity">{{ t('job.quantity') }}<i aria-hidden="true">*</i></label>
                <input
                  id="job-quantity"
                  :value="job.quantity"
                  inputmode="numeric"
                  required
                  :aria-describedby="describedBy('quantity')"
                  @input="setField('quantity', ($event.target as HTMLInputElement).value)"
                >
              </div>
              <div class="f">
                <label for="job-due_date">{{ t('job.dueDate') }}</label>
                <input
                  id="job-due_date"
                  type="date"
                  :value="job.due_date"
                  :min="tomorrow"
                  aria-describedby="job-due-hint"
                  @input="setField('due_date', ($event.target as HTMLInputElement).value)"
                >
              </div>
            </div>
            <p id="job-due-hint" class="legend">{{ t('job.dueDateHint') }}</p>
          </section>

          <section class="step" aria-labelledby="job-floor" data-testid="job-floor">
            <h3 id="job-floor" class="sub hic"><IconBuildingFactory2 class="ic" aria-hidden="true" />{{ t('job.floorTitle') }}</h3>
            <p class="legend">{{ t('job.floorLead') }}</p>
            <div class="fields two">
              <div class="f">
                <label for="job-machine">{{ t('job.machine') }}</label>
                <select id="job-machine" :value="job.machine_id" aria-describedby="job-speed" @change="setField('machine_id', ($event.target as HTMLSelectElement).value)">
                  <option v-for="o in machineOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
                </select>
                <span id="job-speed" class="aside num" data-testid="job-speed">{{ speedLine }}</span>
              </div>
            </div>
            <div class="fields">
              <div v-for="o in floorFields" :key="o.key" class="f hinted" :class="{ wide: o.wide }">
                <label :for="`job-${o.key}`">{{ o.label }}</label>
                <input
                  :id="`job-${o.key}`"
                  :value="job[o.key]"
                  inputmode="numeric"
                  :placeholder="o.hint ?? t('job.defaultIs', { value: o.placeholder })"
                  @input="setField(o.key, ($event.target as HTMLInputElement).value)"
                >
              </div>
            </div>
            <h4 class="minor">{{ t('job.hoopingLead') }}</h4>
            <div class="fields two">
              <div class="f">
                <label for="job-hoop">{{ t('job.hoop') }}</label>
                <select id="job-hoop" :value="job.hoop_id" @change="setField('hoop_id', ($event.target as HTMLSelectElement).value)">
                  <option v-for="o in hoopOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
                </select>
              </div>
              <div class="f">
                <label for="job-bobbin">{{ t('job.bobbin') }}</label>
                <select id="job-bobbin" :value="job.bobbin_id" @change="setField('bobbin_id', ($event.target as HTMLSelectElement).value)">
                  <option v-for="o in bobbinOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
                </select>
              </div>
            </div>
            <div class="fields">
              <div v-for="o in stabilizerFields" :key="o.key" class="f hinted">
                <label :for="`job-${o.key}`">{{ o.label }}</label>
                <input
                  :id="`job-${o.key}`"
                  :value="job[o.key]"
                  inputmode="numeric"
                  :placeholder="t('job.defaultIs', { value: o.placeholder })"
                  @input="setField(o.key, ($event.target as HTMLInputElement).value)"
                >
              </div>
            </div>
            <label class="check">
              <input type="checkbox" :checked="job.topping" @change="setField('topping', ($event.target as HTMLInputElement).checked)">
              {{ t('job.topping') }}
            </label>
          </section>

          <fieldset v-if="canOverride" class="group" data-testid="one-run">
            <legend class="hic"><IconSettings class="ic" aria-hidden="true" />{{ t('job.oneRun') }}</legend>
            <p class="legend">{{ t('job.oneRunHint') }}</p>
            <div v-for="(value, key) in oneRun" :key="key" class="orow">
              <div class="f">
                <label :for="`one-${key}`">{{ settingLabel(String(key)) }}</label>
                <select v-if="store.settings!.settings[key].kind === 'choice'" :id="`one-${key}`" v-model="oneRun[key] as string" @change="edited">
                  <option v-for="c in store.settings!.settings[key].choices ?? []" :key="c" :value="c">{{ choiceLabel(c) }}</option>
                </select>
                <input v-else-if="store.settings!.settings[key].kind === 'bool'" :id="`one-${key}`" v-model="oneRun[key]" type="checkbox" class="size-5" @change="edited">
                <input v-else :id="`one-${key}`" v-model="oneRun[key] as string" @input="edited">
              </div>
              <button type="button" class="ibtn" :aria-label="t('job.oneRunRemove', { name: fieldName(String(key)) })" @click="removeOverride(String(key))">
                <IconX class="ic" aria-hidden="true" />
              </button>
            </div>
            <div class="orow pick">
              <div class="f">
                <label for="one-pick">{{ t('job.oneRunPick') }}</label>
                <select id="one-pick" v-model="oneRunPick">
                  <option v-for="o in settingOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
                </select>
                <!-- On a narrow screen a setting's name can be longer than its dropdown: the line under it says it whole. -->
                <span class="aside picked" aria-hidden="true" data-testid="one-pick-name">{{ pickedSettingName }}</span>
              </div>
              <button type="button" class="obtn" @click="addOverride">{{ t('job.oneRunAdd') }}</button>
            </div>
          </fieldset>

          <div class="f save">
            <label for="job-name">{{ t('job.name') }}</label>
            <input id="job-name" v-model="name" maxlength="120">
          </div>
          <p v-if="problem" role="alert" class="problem" data-testid="job-problem">{{ problem }}</p>
        </form>
      </template>

      <template #side>
        <MaterialsPanel :view="view" />
      </template>

      <div v-if="view" class="shell-wrap">
        <ResultDetails :view="view" math-id="job-math" />
      </div>
    </CalcLayout>
  </div>
</template>

<style scoped>
.gbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; padding-block: 12px 4px; }
.conf { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 8px; min-height: 44px; font-size: 14px; font-weight: 600; color: var(--foreground); border: 1px solid var(--warning-line); background: var(--warning-soft); border-radius: 12px; padding: 4px 4px 4px 12px; }
.conf .obtn { min-height: 36px; }
.obtn.danger { border-color: var(--warning); color: var(--warning); }
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 20px; }
.ph { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
.ph h2 { font-size: 17px; font-weight: 700; }
.hic { display: inline-flex; align-items: center; gap: 8px; font-weight: 700; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.legend { font-size: 14px; color: var(--subtle-foreground); margin: 2px 0 12px; }
.sub { font-size: 16px; font-weight: 700; margin: 18px 0 2px; padding-top: 14px; border-top: 1px solid var(--border); }
.sub.first { margin-top: 4px; padding-top: 0; border-top: 0; }
.minor { font-size: 14px; font-weight: 600; color: var(--muted-foreground); margin: 6px 0 6px; }
.aside { font-size: 13px; color: var(--muted-foreground); margin-top: 4px; }
/* A number field is at least 10rem (160 px) wide, which leaves 138 px between its paddings: room for a two-digit
   default's grey hint, "Predeterminado: 21" (134 px in CI's browser test) included (Mac check, Dec 24: at 9.5rem, 130 px
   between paddings, it lost the end of its last digit at 742, 906 and 1210 px). A wide field, whose hint is longer
   still, takes two columns. */
.fields { display: grid; grid-template-columns: repeat(auto-fill, minmax(10rem, 1fr)); gap: 10px 12px; margin-bottom: 12px; }
.fields > .f.wide { grid-column: span 2; }
.fields.two { grid-template-columns: repeat(auto-fill, minmax(15rem, 1fr)); }
.f { display: flex; flex-direction: column; justify-content: flex-end; min-width: 0; }
.f label { font-size: 14px; font-weight: 500; color: var(--muted-foreground); margin-bottom: 4px; line-height: 1.3; }
.f label i { color: var(--warning); font-style: normal; margin-left: 2px; }
.f input:not([type="checkbox"]), .f select { width: 100%; height: 42px; border: 1px solid var(--input); border-radius: 9px; background: var(--card); padding: 0 10px; font-size: 16px; color: var(--foreground); }
.f input[inputmode="numeric"] { text-align: right; }
.f input::placeholder { color: var(--subtle-foreground); }
.f input:hover, .f select:hover { border-color: var(--subtle-foreground); }
.f input:focus, .f select:focus { outline: 2px solid var(--ring); outline-offset: 2px; border-color: var(--ring); }
.f.next input { background: var(--secondary); border-left: 4px solid var(--chart-1); padding-left: 8px; }
.f .msg { font-size: 13px; color: var(--warning); margin-top: 3px; }
.f .mark { font-size: 13px; color: var(--muted-foreground); margin-top: 3px; }
.f .mark.file { color: var(--primary); font-weight: 600; }
.dfile { display: flex; flex-direction: column; gap: 4px; margin-bottom: 12px; }
.dfile .problem { margin-top: 4px; }
.fline { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 10px; align-items: start; border: 1px solid var(--border); border-radius: 10px; padding: 8px 8px 8px 12px; font-size: 15px; }
.fline .aside { grid-column: 1; margin-top: 0; }
.fline .ibtn { grid-row: 1 / span 2; grid-column: 2; }
.pbox { display: flex; flex-direction: column; gap: 6px; border: 1px solid var(--border); border-radius: 10px; padding: 8px 12px 12px; }
.pbox .fline { border: 0; padding: 0; }
.prange { font-size: 15px; font-weight: 600; }
.ptable-wrap { overflow-x: auto; }
.ptable { width: 100%; border-collapse: collapse; font-size: 14px; }
.ptable th, .ptable td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
.ptable th { font-weight: 600; color: var(--muted-foreground); }
.ptable .r { text-align: right; }
.ptable select { min-height: 36px; border: 1px solid var(--border-strong); border-radius: 8px; padding: 0 8px; background: var(--background); }
.ptable select:focus { outline: 2px solid var(--ring); outline-offset: 2px; }
.swatch { display: inline-block; width: 14px; height: 14px; border-radius: 3px; border: 1px solid var(--border-strong); margin-right: 6px; vertical-align: -2px; }
.minor { font-size: 14px; font-weight: 600; color: var(--muted-foreground); margin: 8px 0 0; }
.check { display: inline-flex; align-items: center; gap: 8px; font-size: 15px; min-height: 44px; }
.check input { width: 18px; height: 18px; }
.group { display: flex; flex-direction: column; gap: 6px; border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px 14px; margin-top: 14px; }
.group legend { padding: 0 6px; font-size: 15px; }
.crow { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr) auto; gap: 10px; align-items: end; margin-bottom: 8px; }
.orow { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: end; margin-bottom: 8px; }
.picked { display: none; }
.save { margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--border); }
.problem { margin: 12px 0 0; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--warning-line); background: var(--warning-soft); color: var(--foreground); font-size: 15px; }
.chip { display: inline-flex; border-radius: 12px; padding: 6px 12px; font-size: 14px; font-weight: 600; margin-top: 12px; border: 1px solid var(--border-strong); color: var(--muted-foreground); background: var(--card); }
@container (max-width: 700px) {
  .panel { padding: 14px; border-radius: var(--radius); }
  .fields { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  /* A field with a grey hint in its box ("Predeterminado: 15", "Calculated: 123,456") takes the whole row, so the
     hint shows whole, last digit included; half a 360 px row leaves 121 px, and the Spanish defaults need 126 px */
  .fields > .f.hinted { grid-column: 1 / -1; }
  .crow { grid-template-columns: minmax(0, 1fr) auto; }
  .crow > .f:nth-child(2) { grid-column: 1; }
  .gbar { gap: 8px; padding-block: 8px 0; }
  /* The setting picker takes the whole row, its Add button under it, and the picked name shows whole below it */
  .orow.pick { grid-template-columns: minmax(0, 1fr); }
  .orow.pick .obtn { justify-self: start; }
  .picked { display: block; overflow-wrap: anywhere; }
  /* A phone's tap targets are 44 px tall and its words 14 px or more */
  .f input:not([type="checkbox"]), .f select { height: 44px; }
  .conf .obtn, .ptable select { min-height: 44px; }
  .aside, .f .msg, .f .mark { font-size: 14px; }
}
</style>
