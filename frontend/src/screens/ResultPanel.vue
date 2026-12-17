<script setup lang="ts">
import type { ColDef } from 'ag-grid-community'
import type { Lang, ResultView } from '@/api'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import DataGrid from '@/components/shared/DataGrid.vue'
import Field from '@/components/shared/Field.vue'
import NativeSelect from '@/components/shared/NativeSelect.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import { buttonVariants } from '@/components/ui/button'
import { errorText, fieldName, store } from '@/store'

// One saved result, shown with the rows the exports write: the backend builds both from the same function.
const props = defineProps<{ id: number }>()
const { t, locale } = useI18n()

const view = ref<ResultView | null>(null)
const problem = ref('')
const exportLang = ref<string>(locale.value)
const purpose = ref('bom')

watch([() => props.id, locale, () => store.units], async () => {
  problem.value = ''
  try {
    view.value = await api.result(props.id, locale.value as Lang, store.units)
  }
  catch (error) {
    problem.value = errorText(error)
  }
}, { immediate: true })

watch(locale, (value) => {
  exportLang.value = value
})

// Rule 5: the per piece and per order columns hold numbers, so they are right-aligned.
function grid(columns: string[], rows: string[][], numeric: number[] = []) {
  const defs: ColDef[] = columns.map((header, i) => ({
    field: `c${i}`,
    headerName: header,
    sortable: false,
    ...(numeric.includes(i) ? { type: 'rightAligned' } : {}),
    ...(i === 1 ? { flex: 1, minWidth: 260 } : {}),
  }))
  const data = rows.map((row, n) => Object.fromEntries([['id', n], ...row.map((cell, i) => [`c${i}`, cell])]))
  return { defs, data }
}

const results = computed(() => view.value?.shown ? grid(view.value.shown.columns, view.value.shown.rows, [2, 3]) : null)
const settingsUsed = computed(() => view.value?.shown ? grid(view.value.shown.settings_columns, view.value.shown.settings) : null)
const heads = computed(() => view.value?.shown ? grid(view.value.shown.head_columns, view.value.shown.heads, [1, 2, 3, 4, 5]) : null)
const warnings = computed(() => view.value?.shown?.warnings ?? [])
const oneRunNames = computed(() => Object.keys(view.value?.one_run_changes ?? {}).map(fieldName).join(', '))

function exportLink(fmt: 'csv' | 'xlsx' | 'pdf' | 'json') {
  const query: Record<string, string> = { lang: exportLang.value, units: store.units }
  if (fmt === 'json')
    query.purpose = purpose.value
  return api.exportLink(props.id, fmt, query)
}

const linkClass = buttonVariants({ variant: 'outline' })
</script>

<template>
  <p v-if="problem" role="alert" class="text-destructive">
    {{ problem }}
  </p>
  <section v-else-if="view" class="flex flex-col gap-3" data-testid="result">
    <div>
      <h3 class="text-heading-4" data-testid="result-name">
        {{ view.name }}
      </h3>
      <p class="text-body-compact text-muted-foreground">
        {{ t('result.meta', { by: view.run_by, at: new Date(view.run_at).toLocaleString(locale), version: view.settings_version }) }}
      </p>
      <StatusChip v-if="oneRunNames" tone="warning" :label="t('result.oneRunNote', { names: oneRunNames })" />
    </div>

    <h4 class="text-heading-compact">
      {{ t('result.tables') }}
    </h4>
    <DataGrid v-if="results" :rows="results.data" :columns="results.defs" data-testid="result-rows" />

    <h4 class="text-heading-compact">
      {{ view?.shown?.head_title }}
    </h4>
    <DataGrid v-if="heads" :rows="heads.data" :columns="heads.defs" data-testid="result-heads" />

    <h4 class="text-heading-compact">
      {{ t('result.warnings') }}
    </h4>
    <p v-if="!warnings.length" class="text-body-compact">
      {{ t('result.noWarnings') }}
    </p>
    <ul v-else class="flex flex-col gap-1" data-testid="result-warnings">
      <li v-for="(row, n) in warnings" :key="n">
        <StatusChip tone="warning" :label="row.join(': ')" />
      </li>
    </ul>

    <h4 class="text-heading-compact">
      {{ t('result.exports') }}
    </h4>
    <div class="flex flex-wrap items-end gap-3">
      <Field v-slot="{ id }" :label="t('result.language')">
        <NativeSelect :id="id" v-model="exportLang" :options="[{ value: 'en', label: t('shell.english') }, { value: 'es', label: t('shell.spanish') }]" />
      </Field>
      <a :class="linkClass" :href="exportLink('csv')" download>CSV</a>
      <a :class="linkClass" :href="exportLink('xlsx')" download>XLSX</a>
      <a :class="linkClass" :href="exportLink('pdf')" download>PDF</a>
      <Field v-slot="{ id }" :label="t('result.purpose')">
        <NativeSelect :id="id" v-model="purpose" :options="[{ value: 'bom', label: t('result.bom') }, { value: 'crp', label: t('result.crp') }]" />
      </Field>
      <a :class="linkClass" :href="exportLink('json')" download>{{ t('result.handoff') }}</a>
    </div>

    <h4 class="text-heading-compact">
      {{ t('result.settingsUsed') }}
    </h4>
    <DataGrid v-if="settingsUsed" :rows="settingsUsed.data" :columns="settingsUsed.defs" data-testid="result-settings" />
  </section>
</template>
