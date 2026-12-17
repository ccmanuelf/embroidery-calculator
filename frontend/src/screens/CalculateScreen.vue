<script setup lang="ts">
import type { ColorRow, Inputs } from '@/api'
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { api } from '@/api'
import Field from '@/components/shared/Field.vue'
import NativeSelect from '@/components/shared/NativeSelect.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import ResultPanel from '@/screens/ResultPanel.vue'
import { atLeast, errorText, fieldName, store } from '@/store'

const { t } = useI18n()
const lists = computed(() => store.settings!.lists)

function blank(): Inputs {
  return {
    stitches: '',
    colors: '',
    trims: '0',
    logos: '1',
    pieces_per_hoop: '1',
    quantity: '',
    hoop_id: lists.value.hoops[0]?.id ?? '',
    layers: '1',
    topping: false,
    thread_item_id: lists.value.thread_items[0]?.id ?? '',
    machine_id: lists.value.machines[0]?.id ?? '',
    bobbin_id: lists.value.bobbins[0]?.id ?? '',
    compare_heads: '',
  }
}

const job = reactive<Inputs>(blank())
const colorRows = ref<ColorRow[]>([])
const name = ref('')
const oneRun = reactive<Record<string, string | boolean>>({})
const oneRunPick = ref('')
const problem = ref('')
const busy = ref(false)

const canRun = computed(() => atLeast('creator'))
const canOverride = computed(() => atLeast('poweruser'))

// Each saved person's last inputs come back, so a repeat job starts where it ended.
onMounted(async () => {
  const { inputs } = await api.lastInputs()
  if (!inputs)
    return
  for (const key of Object.keys(job) as (keyof Inputs)[]) {
    if (inputs[key] !== undefined && inputs[key] !== null)
      (job as any)[key] = typeof inputs[key] === 'boolean' ? inputs[key] : String(inputs[key])
  }
  colorRows.value = (inputs.stitches_per_color ?? []).map(row => ({ stitches: String(row.stitches ?? ''), thread_item_id: row.thread_item_id }))
})

const options = (rows: { id: string, name: string }[]) => rows.map(row => ({ value: row.id, label: row.name }))
const threadOptions = computed(() => lists.value.thread_items.map(row => ({ value: row.id, label: `${row.name} (${row.color})` })))
const machineOptions = computed(() => lists.value.machines.map(row => ({
  value: row.id,
  label: `${row.name}: ${t('job.machineLine', { heads: row.heads, speed: row.speed_spm })}`,
})))
// Left empty, the heads table stops at the picked machine's own heads; the hint under the field says how many.
const machineHeads = computed(() => (lists.value.machines.find(row => row.id === job.machine_id) ?? lists.value.machines[0])?.heads)
const settingOptions = computed(() => Object.keys(store.settings!.settings)
  .filter(key => !(key in oneRun))
  .map(key => ({ value: key, label: fieldName(key) })))

function addColor() {
  colorRows.value.push({ stitches: '', thread_item_id: lists.value.thread_items[0]?.id ?? '' })
}

function addOverride() {
  const key = oneRunPick.value || settingOptions.value[0]?.value
  if (!key)
    return
  const meta = store.settings!.settings[key]
  oneRun[key] = meta.kind === 'bool' ? Boolean(meta.value) : String(meta.value ?? '')
  oneRunPick.value = ''
}

async function run() {
  busy.value = true
  problem.value = ''
  try {
    const inputs: Partial<Inputs> = { ...job }
    if (colorRows.value.length)
      inputs.stitches_per_color = colorRows.value
    const result = await api.calculate({ name: name.value, inputs, one_run: canOverride.value ? { ...oneRun } : {} })
    store.resultId = result.id
    toast.success(t('job.saved', { name: result.name }))
  }
  catch (error) {
    problem.value = errorText(error)
  }
  finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="grid gap-4 lg:grid-cols-[minmax(320px,420px)_1fr]">
    <form v-if="canRun" class="flex flex-col gap-3" data-testid="job-form" @submit.prevent="run">
      <h2 class="text-heading-4">
        {{ t('job.title') }}
      </h2>
      <Field v-slot="{ id }" :label="t('job.name')">
        <Input :id="id" v-model="name" maxlength="120" />
      </Field>
      <div class="grid grid-cols-2 gap-3">
        <Field v-slot="{ id }" :label="t('job.stitches')">
          <Input :id="id" v-model="job.stitches" inputmode="numeric" />
        </Field>
        <Field v-slot="{ id }" :label="t('job.colors')">
          <Input :id="id" v-model="job.colors" inputmode="numeric" />
        </Field>
        <Field v-slot="{ id }" :label="t('job.trims')">
          <Input :id="id" v-model="job.trims" inputmode="numeric" />
        </Field>
        <Field v-slot="{ id }" :label="t('job.logos')">
          <Input :id="id" v-model="job.logos" inputmode="numeric" />
        </Field>
        <Field v-slot="{ id }" :label="t('job.piecesPerHoop')">
          <Input :id="id" v-model="job.pieces_per_hoop" inputmode="numeric" />
        </Field>
        <Field v-slot="{ id }" :label="t('job.quantity')">
          <Input :id="id" v-model="job.quantity" inputmode="numeric" />
        </Field>
        <Field v-slot="{ id }" :label="t('job.layers')">
          <Input :id="id" v-model="job.layers" inputmode="numeric" />
        </Field>
        <Field v-slot="{ id }" :label="t('job.hoop')">
          <NativeSelect :id="id" v-model="job.hoop_id" :options="options(lists.hoops)" />
        </Field>
      </div>
      <label class="flex items-center gap-2 text-body">
        <input v-model="job.topping" type="checkbox" class="size-4">
        {{ t('job.topping') }}
      </label>
      <Field v-slot="{ id }" :label="t('job.threadItem')">
        <NativeSelect :id="id" v-model="job.thread_item_id" :options="threadOptions" />
      </Field>
      <Field v-slot="{ id }" :label="t('job.machine')">
        <NativeSelect :id="id" v-model="job.machine_id" :options="machineOptions" />
      </Field>
      <Field v-slot="{ id }" :label="t('job.compareHeads')">
        <Input :id="id" v-model="job.compare_heads" inputmode="numeric" />
        <p v-if="machineHeads" class="text-body-compact text-muted-foreground" data-testid="compare-heads-hint">
          {{ t('job.compareHeadsEmpty', { heads: machineHeads }) }}
        </p>
      </Field>
      <Field v-slot="{ id }" :label="t('job.bobbin')">
        <NativeSelect :id="id" v-model="job.bobbin_id" :options="options(lists.bobbins)" />
      </Field>

      <fieldset class="flex flex-col gap-2 rounded-md border border-border p-3">
        <legend class="px-1 text-label">
          {{ t('job.perColor') }}
        </legend>
        <p class="text-body-compact text-muted-foreground">
          {{ t('job.perColorHint') }}
        </p>
        <div v-for="(row, n) in colorRows" :key="n" class="grid grid-cols-[1fr_1fr_auto] items-end gap-2">
          <Field v-slot="{ id }" :label="`${t('job.colorRow', { n: n + 1 })}: ${t('job.colorStitches')}`">
            <Input :id="id" v-model="row.stitches" inputmode="numeric" />
          </Field>
          <Field v-slot="{ id }" :label="t('job.colorItem')">
            <NativeSelect :id="id" v-model="row.thread_item_id" :options="threadOptions" />
          </Field>
          <Button type="button" variant="ghost" size="sm" :aria-label="t('job.removeColor', { n: n + 1 })" @click="colorRows.splice(n, 1)">
            ×
          </Button>
        </div>
        <Button type="button" variant="outline" size="sm" class="self-start" @click="addColor">
          {{ t('job.addColor') }}
        </Button>
      </fieldset>

      <fieldset v-if="canOverride" class="flex flex-col gap-2 rounded-md border border-border p-3" data-testid="one-run">
        <legend class="px-1 text-label">
          {{ t('job.oneRun') }}
        </legend>
        <p class="text-body-compact text-muted-foreground">
          {{ t('job.oneRunHint') }}
        </p>
        <div v-for="(value, key) in oneRun" :key="key" class="grid grid-cols-[1fr_auto] items-end gap-2">
          <Field v-slot="{ id }" :label="`${fieldName(String(key))} (${store.settings!.settings[key].unit})`">
            <NativeSelect
              v-if="store.settings!.settings[key].kind === 'choice'"
              :id="id"
              v-model="oneRun[key] as string"
              :options="(store.settings!.settings[key].choices ?? []).map(c => ({ value: c, label: c }))"
            />
            <input v-else-if="store.settings!.settings[key].kind === 'bool'" :id="id" v-model="oneRun[key]" type="checkbox" class="size-4">
            <Input v-else :id="id" v-model="oneRun[key] as string" />
          </Field>
          <Button type="button" variant="ghost" size="sm" :aria-label="t('job.oneRunRemove', { name: fieldName(String(key)) })" @click="delete oneRun[key]">
            ×
          </Button>
        </div>
        <div class="grid grid-cols-[1fr_auto] items-end gap-2">
          <Field v-slot="{ id }" :label="t('job.oneRunPick')">
            <NativeSelect :id="id" v-model="oneRunPick" :options="settingOptions" />
          </Field>
          <Button type="button" variant="outline" size="sm" @click="addOverride">
            {{ t('job.oneRunAdd') }}
          </Button>
        </div>
      </fieldset>

      <p v-if="problem" role="alert" class="text-destructive" data-testid="job-problem">
        {{ problem }}
      </p>
      <Button type="submit" variant="primary" :disabled="busy" class="self-start">
        {{ t('job.run') }}
      </Button>
    </form>
    <div class="min-w-0">
      <ResultPanel v-if="store.resultId !== null" :id="store.resultId" />
      <p v-else class="text-body-compact text-muted-foreground">
        {{ t('result.empty') }}
      </p>
    </div>
  </div>
</template>
