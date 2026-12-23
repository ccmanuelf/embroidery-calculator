<script setup lang="ts">
import type { ColDef } from 'ag-grid-community'
import type { Lang, ListRow, Lists, Version } from '@/api'
import { computed, onMounted, reactive, ref, toRaw, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { api } from '@/api'
import DataGrid from '@/components/shared/DataGrid.vue'
import Field from '@/components/shared/Field.vue'
import NativeSelect from '@/components/shared/NativeSelect.vue'
import StatusChip from '@/components/shared/StatusChip.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { editableColumn, numberColumn } from '@/design-system/grid-theme.js'
import { localStamp, versionBy, versionNote } from '@/lib/words'
import { errorText, loadSettings, store } from '@/store'

const { t, locale } = useI18n()
const s = computed(() => store.settings!)
const words = computed(() => s.value.labels[locale.value as Lang])
const readOnly = computed(() => s.value.read_only)

// The store's settings are a reactive proxy, which structuredClone refuses; clone the plain object underneath.
function copyLists(): Lists {
  return structuredClone(toRaw(store.settings!.lists))
}

const GROUPS = ['thread', 'stabilizer', 'topping', 'machine', 'operator', 'capacity', 'picture']
const LIST_NAMES = ['thread_items', 'hoops', 'machines', 'bobbins'] as const
const NUMBER_FIELDS = new Set(['tex', 'waste_percent', 'cone_length_m', 'length_in', 'width_in', 'heads', 'speed_spm', 'length_m'])

// The form keeps what the person typed as text; the backend checks it and names any field it refuses.
const values = reactive<Record<string, string | boolean>>({})
const sources = reactive<Record<string, string>>({})
const lists = ref<Lists>(copyLists())
const note = ref('')
const problem = ref('')
const versions = ref<Version[]>([])
const selected = reactive<Record<string, string | number | null>>({})

function shown(value: unknown): string | boolean {
  if (typeof value === 'boolean')
    return value
  return value === null || value === undefined ? '' : String(value)
}

function reset() {
  for (const [name, meta] of Object.entries(s.value.settings)) {
    values[name] = shown(meta.value)
    sources[name] = meta.source
  }
  lists.value = copyLists()
  note.value = ''
}

watch(s, reset, { immediate: true })
onMounted(async () => {
  versions.value = await api.versions()
})

const grouped = computed(() => GROUPS.map(group => ({
  group,
  names: Object.keys(s.value.settings).filter(name => s.value.settings[name].group === group),
})).filter(g => g.names.length))

// Who saved a version and its note: a person's name and words as written; the app's own codes in the page's language;
// solo mode's one user as this computer.
function savedBy(v: { saved_by: string, saved_by_code: string | null }) {
  return versionBy(v, t)
}
function noteText(v: { note: string, note_code: string | null }) {
  return versionNote(v, t)
}

function defaultText(name: string) {
  const meta = s.value.settings[name]
  if (meta.kind === 'bool')
    return meta.default ? t('settings.on') : t('settings.off')
  if (meta.default === null || meta.default === undefined)
    return t('settings.empty')
  // A choice reads as its dropdown does ("pre-cut sheets", not "sheet")
  return meta.kind === 'choice' ? (words.value.choices[String(meta.default)] ?? String(meta.default)) : String(meta.default)
}

function listColumns(name: typeof LIST_NAMES[number]): ColDef[] {
  // A row's id ("hoop-1") is a code, not a word: the grid shows the row's name, and the id stays as stored (a new row
  // gets one by itself, below), so no code reads where a name belongs (sweep, Dec 23).
  const fields = Object.keys(s.value.lists[name][0] ?? lists.value[name][0] ?? { id: '', name: '' }).filter(field => field !== 'id')
  return fields.map(field => ({
    field,
    headerName: t(`settings.fields.${field}`),
    ...(field === 'name' ? { flex: 1, minWidth: 180 } : {}),
    // A shipped name ("Machine 2", "Polyester") reads in the page's language; the stored name is not changed, and
    // editing the cell edits it as stored.
    ...(['name', 'type', 'color'].includes(field) ? { valueFormatter: (p: { value: unknown }) => String(words.value.lists?.[String(p.value)] ?? p.value ?? '') } : {}),
    ...(NUMBER_FIELDS.has(field) ? numberColumn(['tex', 'heads', 'speed_spm', 'cone_length_m'].includes(field) ? 0 : 1) : {}),
    ...(readOnly.value ? {} : editableColumn),
    ...(NUMBER_FIELDS.has(field) && !readOnly.value ? { valueParser: (p: { newValue: string }) => p.newValue.trim() } : {}),
  }))
}

function cellEdit(name: typeof LIST_NAMES[number], change: { id: string | number, field: string, value: unknown }) {
  const row = lists.value[name].find(r => r.id === change.id)
  if (row)
    row[change.field] = change.value as string
}

function addRow(name: typeof LIST_NAMES[number]) {
  const rows = lists.value[name]
  const template = rows[0] ?? s.value.lists[name][0]
  const fresh: ListRow = { id: '', name: '' }
  for (const field of Object.keys(template ?? { id: '', name: '' }))
    fresh[field] = NUMBER_FIELDS.has(field) ? (template![field] as number) : ''
  let n = rows.length + 1
  const prefix = { thread_items: 'thread', hoops: 'hoop', machines: 'machine', bobbins: 'bobbin' }[name]
  while (rows.some(r => r.id === `${prefix}-${n}`)) n++
  fresh.id = `${prefix}-${n}`
  fresh.name = `${t(`settings.listNames.${name}`)} ${n}`
  rows.push(fresh)
}

function removeRow(name: typeof LIST_NAMES[number]) {
  lists.value[name] = lists.value[name].filter(r => r.id !== selected[name])
  selected[name] = null
}

async function save() {
  problem.value = ''
  const changed: Record<string, unknown> = {}
  const tags: Record<string, string> = {}
  for (const [name, meta] of Object.entries(s.value.settings)) {
    if (values[name] !== shown(meta.value))
      changed[name] = values[name] === '' ? null : values[name]
    if (sources[name] !== meta.source)
      tags[name] = sources[name]
  }
  try {
    const answer = await api.saveSettings({ settings: changed, sources: tags, lists: lists.value, note: note.value })
    await loadSettings()
    versions.value = await api.versions()
    toast.success(answer.changed ? t('settings.savedVersion', { version: answer.version }) : t('settings.nothingChanged'))
  }
  catch (error) {
    problem.value = errorText(error)
  }
}
</script>

<template>
  <section class="flex flex-col gap-4" data-testid="settings">
    <div>
      <h2 class="text-heading-4">
        {{ t('settings.title') }}
      </h2>
      <p class="text-body-compact text-muted-foreground">
        {{ t('settings.version', { version: s.version, by: savedBy(s), at: localStamp(s.saved_at, locale) }) }}
      </p>
      <p v-if="readOnly" class="text-body-compact" data-testid="settings-read-only">
        {{ t('settings.readOnly') }}
      </p>
    </div>

    <fieldset v-for="g in grouped" :key="g.group" class="flex flex-col gap-3 rounded-md border border-border p-3">
      <legend class="px-1 text-label">
        {{ t(`settings.groups.${g.group}`) }}
      </legend>
      <div v-for="name in g.names" :key="name" class="grid gap-2 md:grid-cols-[minmax(240px,1fr)_160px_minmax(200px,1fr)] md:items-end" :data-setting="name">
        <Field v-slot="{ id }" :label="`${words.settings[name] ?? name}${s.settings[name].unit ? ` (${words.units[s.settings[name].unit] ?? s.settings[name].unit})` : ''}`">
          <NativeSelect
            v-if="s.settings[name].kind === 'choice'"
            :id="id"
            v-model="values[name] as string"
            :disabled="readOnly"
            :options="(s.settings[name].choices ?? []).map(c => ({ value: c, label: words.choices[c] ?? c }))"
          />
          <input v-else-if="s.settings[name].kind === 'bool'" :id="id" v-model="values[name]" type="checkbox" class="size-4" :disabled="readOnly">
          <Input v-else :id="id" v-model="values[name] as string" :disabled="readOnly" inputmode="decimal" />
        </Field>
        <Field v-slot="{ id }" :label="t('settings.source')">
          <NativeSelect
            :id="id"
            v-model="sources[name]"
            :disabled="readOnly"
            :options="s.source_tags.map(tag => ({ value: tag, label: words.sources[tag] ?? tag }))"
          />
        </Field>
        <div class="flex flex-wrap items-center gap-2 text-body-compact text-muted-foreground">
          <span>{{ t('settings.default', { value: defaultText(name) }) }}</span>
          <StatusChip v-if="s.settings[name].estimated" tone="warning" :label="t('settings.estimated')" />
          <StatusChip v-if="s.settings[name].differs_from_default" tone="neutral" :label="t('settings.differs')" />
          <span v-if="name === 'machine_hours_per_week'">{{ t('settings.legalMax', { hours: s.legal_max_hours }) }}</span>
          <span v-if="s.settings[name].note">{{ words.notes[s.settings[name].note] ?? s.settings[name].note }}</span>
        </div>
      </div>
    </fieldset>

    <h3 class="text-heading-compact">
      {{ t('settings.lists') }}
    </h3>
    <div v-for="name in LIST_NAMES" :key="name" class="flex flex-col gap-2" :data-list="name">
      <h4 class="text-label">
        {{ t(`settings.listNames.${name}`) }}
      </h4>
      <DataGrid
        :rows="lists[name]"
        :columns="listColumns(name)"
        :selected-id="selected[name] ?? null"
        @select="id => (selected[name] = id)"
        @cell-edit="change => cellEdit(name, change)"
      />
      <div v-if="!readOnly" class="flex gap-2">
        <Button variant="outline" size="sm" @click="addRow(name)">
          {{ t('settings.addRow', { list: t(`settings.listNames.${name}`) }) }}
        </Button>
        <Button
          variant="destructive"
          size="sm"
          :disabled="!selected[name]"
          @click="removeRow(name)"
        >
          {{ t('settings.removeRow', { name: lists[name].find(r => r.id === selected[name])?.name ?? '' }) }}
        </Button>
      </div>
    </div>

    <div v-if="!readOnly" class="flex flex-col gap-2">
      <Field v-slot="{ id }" :label="t('settings.note')">
        <Input :id="id" v-model="note" maxlength="200" />
      </Field>
      <p v-if="problem" role="alert" class="text-destructive" data-testid="settings-problem">
        {{ problem }}
      </p>
      <Button variant="primary" class="self-start" @click="save">
        {{ t('settings.save') }}
      </Button>
    </div>

    <h3 class="text-heading-compact">
      {{ t('settings.versions') }}
    </h3>
    <ul class="text-body-compact" data-testid="versions">
      <li v-for="v in versions" :key="v.version">
        {{ t('settings.versionRow', { version: v.version, by: savedBy(v), at: localStamp(v.saved_at, locale) }) }}<span v-if="noteText(v)">: {{ noteText(v) }}</span>
      </li>
    </ul>
  </section>
</template>
