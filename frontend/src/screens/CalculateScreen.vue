<script setup lang="ts">
import type { Inputs, Lang } from '@/api'
import type { RequiredField } from '@/lib/embroidery'
import type { PasteField, PasteProblem } from '@/lib/paste'
import {
  IconBuildingFactory2,
  IconCalendarEvent,
  IconClipboardList,
  IconClipboardText,
  IconDeviceFloppy,
  IconEraser,
  IconPalette,
  IconPlus,
  IconSettings,
  IconX,
} from '@tabler/icons-vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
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
import { api } from '@/api'
import { useGuide } from '@/composables/useGuide'
import { useUndoNote } from '@/composables/useUndoNote'
import { blankInputs, hasRequired, numberFormat, payload, requiredFields, sampleInputs } from '@/lib/embroidery'
import { kept, resetKept } from '@/lib/calcState'
import type { KeptRow } from '@/lib/calcState'
import { isRowPaste, readRows } from '@/lib/paste'
import { atLeast, errorText, fieldName, store } from '@/store'

// The job screen in the calculator look: the answer leads and updates while the person types (nothing is saved until
// they press Save); the inputs need only stitches, colors and quantity, and every other field falls back to a default
// that the result names. A new person meets the sample order from a published study, with the guide on.
const { t, locale } = useI18n()
const guide = useGuide('embroidery-calculator')
const undoNote = useUndoNote()
const lists = computed(() => store.settings!.lists)

// The job and its answer live in calcState, so they are still here after the person opens another tab and comes back.
const { job, colorRows, name, oneRun, sample, view, problem, savedId } = kept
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

// ----------------------------------------------------------------- opening
// A returning person gets their last inputs; anyone else meets the sample order.
onMounted(async () => {
  if (!canRun.value)
    return
  if (returning) {
    // Back from another tab: the language or the units may have changed meanwhile, so the answer is asked again;
    // a saved result stays saved.
    if (hasRequired(job))
      refresh()
    return
  }
  const { inputs } = await api.lastInputs()
  if (inputs) {
    for (const key of Object.keys(job) as (keyof Inputs)[]) {
      const value = inputs[key]
      if (value !== undefined && value !== null)
        (job as any)[key] = typeof value === 'boolean' ? value : String(value)
    }
    colorRows.value = (inputs.stitches_per_color ?? []).map(row => ({ id: kept.nextRow.value++, stitches: String(row.stitches ?? ''), thread_item_id: row.thread_item_id }))
  }
  else {
    Object.assign(job, sampleInputs(lists.value))
    sample.value = true
  }
})

// ----------------------------------------------------------------- the live answer
const complete = (row: Row) => String(row.stitches).trim() !== '' && row.thread_item_id !== ''
function body() {
  const inputs: Partial<Inputs> = payload(job)
  const rows = colorRows.value.filter(complete).map(({ stitches, thread_item_id }) => ({ stitches, thread_item_id }))
  if (rows.length)
    inputs.stitches_per_color = rows
  return { name: name.value, inputs, one_run: canOverride.value ? { ...oneRun } : {} }
}

let timer: ReturnType<typeof setTimeout> | undefined
let asked = 0
// A change to the job makes a new result to save; a change of language or units only redraws the same result, so a
// saved one stays saved and its export links follow the new language and units.
watch([job, colorRows, oneRun], () => {
  savedId.value = null
}, { deep: true })
watch([job, colorRows, oneRun, locale, () => store.units], () => {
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
  return savedId.value !== null ? t('guideHint.saved', { name: view.value?.name ?? '' }) : t('guideHint.done')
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

const snapshot = () => ({ job: { ...job }, rows: colorRows.value.map(row => ({ ...row })), sample: sample.value })
function restore(saved: ReturnType<typeof snapshot>) {
  Object.assign(job, saved.job)
  colorRows.value = saved.rows
  sample.value = saved.sample
  pasteProblems.value = {}
}
const isEmpty = computed(() => Object.entries(job).every(([k, v]) => (k === 'topping' ? !v : v === '')) && !colorRows.value.length)

function loadSample() {
  const saved = snapshot()
  const hadOwn = !sample.value && !isEmpty.value
  Object.assign(job, sampleInputs(lists.value))
  colorRows.value = []
  sample.value = true
  if (hadOwn)
    undoNote.show({ text: t('job.sampleLoaded'), undoLabel: t('job.undoSample'), undo: () => restore(saved), dropOnEdit: true })
}

function startOwn() {
  const saved = snapshot()
  const wasSample = sample.value
  Object.assign(job, blankInputs())
  colorRows.value = []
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
const threadLabel = (row: { name: string, color?: unknown }) => `${row.name} (${row.color})`
const threadNames = (row: { id: string, name: string, color?: unknown }) => [row.id, row.name, String(row.color), threadLabel(row)]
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
const hoopOptions = computed(() => withDefault(lists.value.hoops.map(row => ({ value: row.id, label: `${row.name}: ${row.length_in} x ${row.width_in} in` }))))
const threadOptions = computed(() => withDefault(lists.value.thread_items.map(row => ({ value: row.id, label: threadLabel(row) }))))
const colorItemOptions = computed(() => lists.value.thread_items.map(row => ({ value: row.id, label: threadLabel(row) })))
const machineOptions = computed(() => withDefault(lists.value.machines.map(row => ({
  value: row.id,
  label: `${row.name}: ${t('job.machineLine', { heads: row.heads, speed: row.speed_spm }, Number(row.heads))}`,
}))))
const bobbinOptions = computed(() => withDefault(lists.value.bobbins.map(row => ({ value: row.id, label: row.name }))))
const machineHeads = computed(() => (lists.value.machines.find(row => row.id === job.machine_id) ?? lists.value.machines[0])?.heads)

// A one-run change of these settings counts, so the field follows what this run will use.
const operatorOn = computed(() => Boolean('operator_model_on' in oneRun ? oneRun.operator_model_on : store.settings?.settings.operator_model_on?.value))
const headsPerOperator = computed(() => ('heads_per_operator' in oneRun ? oneRun.heads_per_operator : store.settings?.settings.heads_per_operator?.value) as number | string | undefined)
const bobbinLife = computed<number | null>(() => view.value?.output?.cross_check?.bobbin_lasts_stitches ?? null)
type NumberField = { key: keyof Inputs, label: string, required?: boolean, placeholder?: string, hint?: string }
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
    ? [{ key: 'heads_per_operator' as const, label: t('job.headsPerOperator'), placeholder: String(headsPerOperator.value ?? ''), hint: t('job.headsPerOperatorHint', { value: headsPerOperator.value }) }]
    : []),
  { key: 'pieces_per_hoop', label: t('job.piecesPerHoop'), placeholder: '1' },
  { key: 'compare_heads', label: t('job.compareHeads'), placeholder: String(machineHeads.value ?? '') },
  // A typed bobbin life replaces the calculated one for bobbin change time, and the result marks it as typed.
  { key: 'bobbin_stitches', label: t('job.bobbinStitches'), hint: bobbinLife.value === null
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
            <SampleNote :sample="sample" :source="t('job.sampleSource')" />
          </template>
          <template v-else #footnote>
            <SampleNote :sample="sample" :source="t('job.sampleSource')" />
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
            <div class="fields">
              <div v-for="o in logoFields" :key="o.key" class="f" :class="{ next: isNext(o.key) }">
                <label :for="`job-${o.key}`">{{ o.label }}<i v-if="o.required" aria-hidden="true">*</i></label>
                <input
                  :id="`job-${o.key}`"
                  :value="job[o.key]"
                  inputmode="numeric"
                  :required="o.required"
                  :placeholder="o.required ? undefined : (o.hint ?? t('job.defaultIs', { value: o.placeholder }))"
                  :aria-describedby="describedBy(o.key)"
                  @input="setField(o.key, ($event.target as HTMLInputElement).value)"
                >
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
              <div v-for="o in floorFields" :key="o.key" class="f">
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
              <div v-for="o in stabilizerFields" :key="o.key" class="f">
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
                <label :for="`one-${key}`">{{ fieldName(String(key)) }} ({{ store.settings!.settings[key].unit }})</label>
                <select v-if="store.settings!.settings[key].kind === 'choice'" :id="`one-${key}`" v-model="oneRun[key] as string" @change="edited">
                  <option v-for="c in store.settings!.settings[key].choices ?? []" :key="c" :value="c">{{ c }}</option>
                </select>
                <input v-else-if="store.settings!.settings[key].kind === 'bool'" :id="`one-${key}`" v-model="oneRun[key]" type="checkbox" class="size-5" @change="edited">
                <input v-else :id="`one-${key}`" v-model="oneRun[key] as string" @input="edited">
              </div>
              <button type="button" class="ibtn" :aria-label="t('job.oneRunRemove', { name: fieldName(String(key)) })" @click="removeOverride(String(key))">
                <IconX class="ic" aria-hidden="true" />
              </button>
            </div>
            <div class="orow">
              <div class="f">
                <label for="one-pick">{{ t('job.oneRunPick') }}</label>
                <select id="one-pick" v-model="oneRunPick">
                  <option v-for="o in settingOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
                </select>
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
.fields { display: grid; grid-template-columns: repeat(auto-fill, minmax(9.5rem, 1fr)); gap: 10px 12px; margin-bottom: 12px; }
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
.check { display: inline-flex; align-items: center; gap: 8px; font-size: 15px; min-height: 44px; }
.check input { width: 18px; height: 18px; }
.group { display: flex; flex-direction: column; gap: 6px; border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px 14px; margin-top: 14px; }
.group legend { padding: 0 6px; font-size: 15px; }
.crow { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr) auto; gap: 10px; align-items: end; margin-bottom: 8px; }
.orow { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: end; margin-bottom: 8px; }
.save { margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--border); }
.problem { margin: 12px 0 0; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--warning-line); background: var(--warning-soft); color: var(--foreground); font-size: 15px; }
.chip { display: inline-flex; border-radius: 12px; padding: 6px 12px; font-size: 14px; font-weight: 600; margin-top: 12px; border: 1px solid var(--border-strong); color: var(--muted-foreground); background: var(--card); }
@container (max-width: 700px) {
  .panel { padding: 14px; border-radius: var(--radius); }
  .fields { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .crow { grid-template-columns: minmax(0, 1fr) auto; }
  .crow > .f:nth-child(2) { grid-column: 1; }
  .gbar { gap: 8px; padding-block: 8px 0; }
}
</style>
