<script setup lang="ts">
import type { ColDef } from 'ag-grid-community'
import type { ResultRow } from '@/api'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import DataGrid from '@/components/shared/DataGrid.vue'
import { numberColumn } from '@/design-system/grid-theme.js'
import { shownName } from '@/lib/embroidery'
import { localStamp } from '@/lib/words'
import { errorText, onDemo } from '@/store'

// Saved results are add-only: this list opens them, and nothing here edits or deletes one. On the public demo the list
// is this browser's own runs, so "Run by" reads the public demo.
const emit = defineEmits<{ open: [id: number] }>()
const { t, locale } = useI18n()
const rows = ref<ResultRow[]>([])
const problem = ref('')

async function load() {
  try {
    rows.value = await api.results()
  }
  catch (error) {
    problem.value = errorText(error)
  }
}

onMounted(load)

const columns = computed<ColDef[]>(() => [
  { field: 'name', headerName: t('results.name'), flex: 1, minWidth: 200, valueFormatter: p => shownName(p.value ?? '', p.data?.id, n => t('results.defaultName', { n })) },
  { field: 'run_by', headerName: t('results.runBy'), valueFormatter: p => (p.value === 'solo' ? t(onDemo() ? 'settings.by.demo' : 'settings.by.solo') : p.value) },
  { field: 'run_at', headerName: t('results.runAt'), valueFormatter: p => localStamp(p.value, locale.value) },
  { field: 'settings_version', headerName: t('results.version'), ...numberColumn(0) },
  { field: 'quantity', headerName: t('results.quantity'), ...numberColumn(0) },
  { field: 'stitches', headerName: t('results.stitches'), ...numberColumn(0) },
  { field: 'one_run', headerName: t('results.oneRun'), valueFormatter: p => (p.value ? t('results.yes') : '') },
])

function select(id: string | number | null) {
  if (id !== null)
    emit('open', Number(id))
}
</script>

<template>
  <section class="flex flex-col gap-3">
    <h2 class="text-heading-4">
      {{ t('results.title') }}
    </h2>
    <p class="text-body-compact text-muted-foreground" data-testid="results-add-only">
      {{ onDemo() ? t('results.demoAddOnly') : t('results.addOnly') }}
    </p>
    <p v-if="problem" role="alert" class="text-destructive">
      {{ problem }}
    </p>
    <DataGrid :rows="rows" :columns="columns" data-testid="results-grid" @select="select" />
  </section>
</template>
