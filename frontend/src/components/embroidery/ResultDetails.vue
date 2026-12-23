<script setup lang="ts">
import type { ColDef } from 'ag-grid-community'
import type { DesignFile, Picture, PictureEstimate, ResultView } from '@/api'
import type { Formula } from '@/lib/formula'
import { IconAlertTriangle, IconFileUpload, IconListDetails, IconMathFunction, IconPhoto, IconSettings, IconTable } from '@tabler/icons-vue'
import { computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import FoldButton from '@/components/calc/FoldButton.vue'
import FormulaLine from '@/components/calc/FormulaLine.vue'
import MathStep from '@/components/calc/MathStep.vue'
import DataGrid from '@/components/shared/DataGrid.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import { designSize, numberFormat } from '@/lib/embroidery'
import { useFolds } from '@/lib/folds'
import { fieldName, store } from '@/store'

// Under the answer: the inputs that took a default, the math behind every number (rule 16), then the full tables in
// the reports' one order (Dec 23): the result's rows, the heads compared, the settings the result used (read-only to
// Creator and Reader, beside the result they shape) and any warning.
// The math, the heads compared, the tables and the settings start folded, each behind its own button, so the answer
// leads; the inputs that took a default, the logo's file or picture and every warning always show. The settings open by
// themselves when this result changed one for this run only, so that flag is in view. The "estimated until verified"
// tag, which every placeholder default carries, is a flag the reader needs, so the heading counts those settings, open
// or folded.
const props = defineProps<{ view: ResultView, mathId: string }>()
const { t, locale } = useI18n()
const ids = computed(() => ({ math: props.mathId, heads: `${props.mathId}-heads`, rows: `${props.mathId}-rows`, settings: `${props.mathId}-settings` }))
const fold = useFolds(() => Object.values(ids.value))
const estimates = computed(() => (props.view.settings ?? []).filter(s => s.estimated).length)
const settingsFlagged = computed(() => (props.view.settings ?? []).some(s => s.one_run))
watch(settingsFlagged, (flagged) => {
  if (flagged)
    fold[ids.value.settings] = true
}, { immediate: true })

function grid(columns: string[], rows: string[][], numeric: number[] = [], wide = 1) {
  const defs: ColDef[] = columns.map((header, i) => ({
    field: `c${i}`,
    headerName: header,
    sortable: false,
    ...(numeric.includes(i) ? { type: 'rightAligned' } : {}),
    ...(i === wide ? { flex: 1, minWidth: 240 } : {}),
  }))
  const data = rows.map((row, n) => Object.fromEntries([['id', n], ...row.map((cell, i) => [`c${i}`, cell])]))
  return { defs, data }
}

const shown = computed(() => props.view.shown)
const rows = computed(() => (shown.value ? grid(shown.value.columns, shown.value.rows, [2, 3, 4]) : null))
const heads = computed(() => (shown.value ? grid(shown.value.head_columns, shown.value.heads, shown.value.head_columns.map((_, i) => i), -1) : null))
const settings = computed(() => (shown.value ? grid(shown.value.settings_columns, shown.value.settings, [], 0) : null))
const warnings = computed(() => shown.value?.warnings ?? [])

// Each input that took a default, with the value it took, so a default is never mistaken for a typed value.
const defaults = computed(() => {
  const used = props.view.output.inputs_used
  const lists: Record<string, { id: string, name: string }[]> = (props.view.lists as any) ?? {}
  const listName: Record<string, string> = { hoop_id: 'hoops', thread_item_id: 'thread_items', machine_id: 'machines', bobbin_id: 'bobbins' }
  return ((props.view.output.defaults_used ?? []) as string[]).map((name) => {
    let value: unknown = used[name]
    if (listName[name])
      value = (lists[listName[name]] ?? []).find((row: { id: string }) => row.id === value)?.name ?? value
    if (name === 'topping')
      value = value ? t('defaults.yes') : t('defaults.no')
    return { name, label: fieldName(name), value: String(value) }
  })
})
// The logo's design file, when one was read: its name and size, and the inputs that still hold its numbers (an input
// typed over the file's number is typed, and says nothing here).
const designFile = computed(() => {
  const file = props.view.output.inputs_used?.design_file as null | DesignFile
  if (!file)
    return null
  const f = numberFormat(locale.value)
  const used = props.view.output.inputs_used
  const fromFile = ((props.view.output.from_file ?? []) as string[]).map(name => ({ name, label: fieldName(name), value: f(Number(used[name]), 0) }))
  const blocks = file.stitches_per_color.length > 1
    ? t('job.file.perColor', { list: file.stitches_per_color.map(n => f(n, 0)).join(' · ') })
    : ''
  // A number typed over the file's, beside the file's own number, as the exports show it.
  const typedOver = ((props.view.output.typed_over_file ?? []) as ('stitches' | 'colors' | 'trims')[]).map(name => ({
    name,
    label: fieldName(name),
    value: t('result.typedOverValue', { value: f(Number(used[name]), 0), file: f(file[name], 0) }),
  }))
  return { name: file.name || t('job.file.unnamed'), size: designSize(file, store.units, locale.value), fromFile, typedOver, blocks }
})
// The logo's picture, when its stitches were estimated from one: name, size, the range, and the inputs that still hold
// the estimate's numbers or were typed over them, as the exports show them.
const pictureUsed = computed(() => {
  const pic = props.view.output.inputs_used?.picture as null | Picture
  const est = props.view.output.picture as null | PictureEstimate
  if (!pic || !est)
    return null
  const f = numberFormat(locale.value)
  const used = props.view.output.inputs_used
  const guess = (name: string) => (name === 'stitches' ? est.middle : est.colors)
  const fromPicture = ((props.view.output.from_picture ?? []) as string[]).map(name => ({ name, label: fieldName(name), value: f(Number(used[name]), 0) }))
  const typedOver = ((props.view.output.typed_over_picture ?? []) as string[]).map(name => ({
    name,
    label: fieldName(name),
    value: t('result.typedOverEstimate', { value: f(Number(used[name]), 0), estimate: f(guess(name), 0) }),
  }))
  const range = t('job.picture.rangePlain', {
    low: f(est.low, 0),
    high: f(est.high, 0),
    middle: f(est.middle, 0),
    colors: t('job.picture.colors', { n: est.colors }, est.colors),
  })
  return { name: pic.name || t('job.picture.unnamed'), size: designSize(est, store.units, locale.value), range, fromPicture, typedOver }
})
const asFormula = (f: unknown) => f as Formula
</script>

<template>
  <div class="details">
    <section v-if="defaults.length" class="panel" aria-labelledby="defaults-heading" data-testid="defaults-used">
      <div class="ph">
        <h3 id="defaults-heading" class="hic"><IconListDetails class="ic" aria-hidden="true" />{{ t('defaults.title') }}</h3>
        <span class="muted">{{ t('defaults.lead') }}</span>
      </div>
      <ul class="chips">
        <li v-for="d in defaults" :key="d.name" class="dchip"><span>{{ d.label }}</span><b class="num">{{ d.value }}</b></li>
      </ul>
    </section>

    <section v-if="designFile" class="panel" aria-labelledby="file-heading" data-testid="from-file">
      <div class="ph">
        <h3 id="file-heading" class="hic"><IconFileUpload class="ic" aria-hidden="true" />{{ t('result.fromFile') }}</h3>
        <span class="muted num">{{ designFile.name }} · {{ designFile.size }}</span>
      </div>
      <ul v-if="designFile.fromFile.length" class="chips" data-testid="from-file-chips">
        <li v-for="d in designFile.fromFile" :key="d.name" class="dchip"><span>{{ d.label }}</span><b class="num">{{ d.value }}</b></li>
      </ul>
      <p v-else class="muted">{{ t('result.fromFileNone') }}</p>
      <template v-if="designFile.typedOver.length">
        <h4 class="minor">{{ t('result.typedOverFile') }}</h4>
        <ul class="chips" data-testid="typed-over-file">
          <li v-for="d in designFile.typedOver" :key="d.name" class="dchip"><span>{{ d.label }}</span><b class="num">{{ d.value }}</b></li>
        </ul>
      </template>
      <p v-if="designFile.blocks" class="muted num mt-2" data-testid="from-file-blocks">{{ designFile.blocks }}</p>
    </section>

    <section v-if="pictureUsed" class="panel" aria-labelledby="picture-heading" data-testid="from-picture">
      <div class="ph">
        <h3 id="picture-heading" class="hic"><IconPhoto class="ic" aria-hidden="true" />{{ t('result.fromPicture') }}</h3>
        <span class="muted num">{{ pictureUsed.name }} · {{ pictureUsed.size }}</span>
      </div>
      <p class="num mb-2" data-testid="from-picture-range">{{ pictureUsed.range }}</p>
      <ul v-if="pictureUsed.fromPicture.length" class="chips" data-testid="from-picture-chips">
        <li v-for="d in pictureUsed.fromPicture" :key="d.name" class="dchip"><span>{{ d.label }}</span><b class="num">{{ d.value }}</b></li>
      </ul>
      <p v-else class="muted">{{ t('result.fromPictureNone') }}</p>
      <template v-if="pictureUsed.typedOver.length">
        <h4 class="minor">{{ t('result.typedOverPicture') }}</h4>
        <ul class="chips" data-testid="typed-over-picture">
          <li v-for="d in pictureUsed.typedOver" :key="d.name" class="dchip"><span>{{ d.label }}</span><b class="num">{{ d.value }}</b></li>
        </ul>
      </template>
    </section>

    <section v-if="view.math?.length" :id="ids.math" class="panel" :class="{ folded: !fold[ids.math] }" :aria-labelledby="`${mathId}-heading`" data-testid="math">
      <div class="ph">
        <h3 :id="`${mathId}-heading`" class="hic" tabindex="-1"><IconMathFunction class="ic" aria-hidden="true" />{{ t('calc.mathTitle') }}</h3>
        <span class="muted">{{ t('calc.mathLead') }}</span>
        <FoldButton v-model:open="fold[ids.math]" :controls="`${ids.math}-body`" :show="t('calc.fold.showMath')" :hide="t('calc.fold.hideMath')" />
      </div>
      <div v-show="fold[ids.math]" :id="`${ids.math}-body`" data-testid="math-body">
        <p class="mread">{{ t('calc.mathRead') }}</p>
        <MathStep v-for="(step, i) in view.math" :key="step.key" :index="i + 1" :title="step.title" :result="step.result">
          <p v-if="step.note" class="mnote" data-testid="math-note">{{ step.note }}</p>
          <FormulaLine v-for="f in step.formulas" :key="f.code" :formula="asFormula(f)" />
        </MathStep>
      </div>
    </section>

    <section v-if="rows" :id="ids.rows" class="panel" :class="{ folded: !fold[ids.rows] }" aria-labelledby="rows-heading" data-testid="rows">
      <div class="ph">
        <h3 id="rows-heading" class="hic"><IconTable class="ic" aria-hidden="true" />{{ t('result.tables') }}</h3>
        <FoldButton v-model:open="fold[ids.rows]" :controls="`${ids.rows}-body`" :name="t('result.tables')" />
      </div>
      <div v-show="fold[ids.rows]" :id="`${ids.rows}-body`">
        <DataGrid :rows="rows.data" :columns="rows.defs" data-testid="result-rows" />
      </div>
    </section>

    <section v-if="heads" :id="ids.heads" class="panel" :class="{ folded: !fold[ids.heads] }" aria-labelledby="heads-heading" data-testid="heads">
      <div class="ph">
        <h3 id="heads-heading" class="hic"><IconTable class="ic" aria-hidden="true" />{{ shown?.head_title }}</h3>
        <span class="muted">{{ t('heads.lead') }}</span>
        <FoldButton v-model:open="fold[ids.heads]" :controls="`${ids.heads}-body`" :name="shown?.head_title" />
      </div>
      <div v-show="fold[ids.heads]" :id="`${ids.heads}-body`">
        <p v-if="shown?.heads_note" class="muted" data-testid="heads-not-recorded">{{ shown.heads_note }}</p>
        <DataGrid v-else :rows="heads.data" :columns="heads.defs" data-testid="result-heads" />
      </div>
    </section>

    <section v-if="settings" :id="ids.settings" class="panel" :class="{ folded: !fold[ids.settings] }" aria-labelledby="settings-used-heading" data-testid="settings-used">
      <div class="ph">
        <h3 id="settings-used-heading" class="hic"><IconSettings class="ic" aria-hidden="true" />{{ t('result.settingsUsed') }}</h3>
        <span class="muted">{{ t('result.settingsLead') }}</span>
        <StatusChip v-if="estimates" tone="warning" :label="t('result.estimatedCount', { n: estimates }, estimates)" data-testid="estimate-count" />
        <FoldButton v-model:open="fold[ids.settings]" :controls="`${ids.settings}-body`" :name="t('result.settingsUsed')" />
      </div>
      <div v-show="fold[ids.settings]" :id="`${ids.settings}-body`">
        <DataGrid :rows="settings.data" :columns="settings.defs" data-testid="result-settings" />
      </div>
    </section>
    <section v-if="warnings.length" class="panel warn" aria-labelledby="warnings-heading" data-testid="result-warnings">
      <div class="ph">
        <h3 id="warnings-heading" class="hic"><IconAlertTriangle class="ic" aria-hidden="true" />{{ t('result.warnings') }}</h3>
      </div>
      <ul class="wl">
        <li v-for="(row, n) in warnings" :key="n">{{ row.join(': ') }}</li>
      </ul>
    </section>

  </div>
</template>

<style scoped>
.details { display: flex; flex-direction: column; gap: 20px; padding-top: 28px; }
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 20px; min-width: 0; }
.panel.warn { border-color: var(--warning-line); }
.folded > .ph { margin-bottom: 0; }
.ph { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
.ph h3 { font-size: 17px; font-weight: 700; }
.hic { display: inline-flex; align-items: center; gap: 8px; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.muted { color: var(--muted-foreground); font-size: 14px; }
.mread { font-size: 14px; color: var(--muted-foreground); margin: 0 0 8px; max-width: 70ch; }
.mnote { font-size: 14px; color: var(--muted-foreground); margin: 4px 0 8px; max-width: 70ch; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 0; padding: 0; list-style: none; }
.dchip { display: inline-flex; gap: 6px; align-items: baseline; border: 1px solid var(--border-strong); border-radius: 10px; padding: 4px 10px; font-size: 14px; color: var(--muted-foreground); }
.dchip b { color: var(--foreground); font-weight: 600; }
.wl { margin: 0; padding-left: 20px; font-size: 15px; }
.minor { font-size: 14px; font-weight: 600; color: var(--muted-foreground); margin: 12px 0 6px; }
.wl li { margin: 4px 0; }
@container (max-width: 700px) { .panel { padding: 14px; border-radius: var(--radius); } }
</style>
