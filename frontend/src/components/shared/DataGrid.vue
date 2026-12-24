<script setup lang="ts">
import type { AutoSizeStrategy, CellValueChangedEvent, ColDef, GridApi, GridOptions, GridReadyEvent, GridSizeChangedEvent, SelectionChangedEvent } from 'ag-grid-community'
import { AllCommunityModule, ModuleRegistry } from 'ag-grid-community'
import { AgGridVue } from 'ag-grid-vue3'
import { watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { autoSizeFor, gridDefaults } from '@/design-system/grid-theme.js'

ModuleRegistry.registerModules([AllCommunityModule])

type Row = Record<string, any>
type RowId = string | number

const props = withDefaults(defineProps<{
  rows: Row[]
  columns: ColDef[]
  selectedId?: RowId | null
  rowId?: string
}>(), {
  selectedId: null,
  rowId: 'id',
})

const emit = defineEmits<{
  // null when the user clears the selection in the grid (Space or Ctrl/Cmd-click on the selected row).
  select: [id: RowId | null]
  cellEdit: [change: { id: RowId, field: string, value: unknown }]
}>()

const { t, locale } = useI18n()

let api: GridApi | undefined

function syncSelection() {
  if (!api)
    return
  const node = props.selectedId === null ? undefined : api.getRowNode(String(props.selectedId))
  if (node)
    node.setSelected(true, true, 'api')
  else
    api.deselectAll('all', 'api')
}

// grid-theme.js is plain JavaScript, so TypeScript reads its fixed strings (the row selection mode, the sizing
// strategy) as any string. These two lines give its values AG Grid's types; the approved file stays as it is.
const defaults = gridDefaults as GridOptions<Row>
const autoSizeStrategy = (columns: ColDef[]) => autoSizeFor(columns) as AutoSizeStrategy<Row>

// Rule 5: columns fit their content. The font loads after the first paint, so measure again once it has.
function fitColumns() {
  api?.autoSizeColumns(autoSizeFor(props.columns).colIds)
}

// A grid built inside a folded section is measured while it is hidden, where every cell reads as zero wide, so its
// columns came out too narrow once the section opened (the plan year read "202" at 1280 px, Mac check, Dec 23). So
// measure again each time the grid comes into view: AG Grid reports its size from zero to a width then.
let width = 0
function onGridSizeChanged(event: GridSizeChangedEvent) {
  const appeared = width === 0 && event.clientWidth > 0
  width = event.clientWidth
  if (appeared)
    fitColumns()
}

function onGridReady(event: GridReadyEvent) {
  api = event.api
  width = 0 // a language change builds a new grid, which is measured afresh
  syncSelection()
  document.fonts?.ready.then(fitColumns)
}

function onSelectionChanged(event: SelectionChangedEvent) {
  if (event.source === 'api')
    return
  const [row] = event.api.getSelectedRows()
  emit('select', row ? row[props.rowId] : null)
}

function onCellValueChanged(event: CellValueChangedEvent) {
  emit('cellEdit', {
    id: event.data[props.rowId],
    field: event.colDef.field ?? '',
    value: event.newValue,
  })
}

function onRowDataUpdated() {
  syncSelection()
  fitColumns()
}

watch(() => props.selectedId, syncSelection)
watch(() => props.columns, fitColumns, { flush: 'post' })
</script>

<template>
  <!-- AG Grid reads its own text once, so a language change builds the grid again. -->
  <AgGridVue
    :key="locale"
    v-bind="defaults"
    class="ds-grid w-full"
    dom-layout="autoHeight"
    :row-data="rows"
    :column-defs="columns"
    :auto-size-strategy="autoSizeStrategy(columns)"
    :get-row-id="(params: { data: Row }) => String(params.data[rowId])"
    :locale-text="{ noRowsToShow: t('grid.noRows') }"
    @grid-ready="onGridReady"
    @selection-changed="onSelectionChanged"
    @cell-value-changed="onCellValueChanged"
    @row-data-updated="onRowDataUpdated"
    @grid-size-changed="onGridSizeChanged"
  />
</template>
