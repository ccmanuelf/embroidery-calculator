<script setup lang="ts">
import type { Lang, ResultView } from '@/api'
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import CalcLayout from '@/components/calc/CalcLayout.vue'
import EmbroideryAnswer from '@/components/embroidery/EmbroideryAnswer.vue'
import ExportLinks from '@/components/embroidery/ExportLinks.vue'
import MaterialsPanel from '@/components/embroidery/MaterialsPanel.vue'
import ResultDetails from '@/components/embroidery/ResultDetails.vue'
import { localStamp } from '@/lib/words'
import { errorText, fieldName, store } from '@/store'

// One saved result in the same look as the job screen: the answer, what to buy, its files, then the math, the
// heads compared and the settings it used. The backend builds the tables, the math and the files from the same view.
const props = defineProps<{ id: number }>()
const { t, locale } = useI18n()
const view = ref<ResultView | null>(null)
const problem = ref('')

watch([() => props.id, locale, () => store.units], async () => {
  problem.value = ''
  try {
    view.value = await api.result(props.id, locale.value as Lang, store.units)
  }
  catch (error) {
    problem.value = errorText(error)
  }
}, { immediate: true })
</script>

<template>
  <p v-if="problem" role="alert" class="shell-wrap text-destructive">{{ problem }}</p>
  <section v-else-if="view" data-testid="result">
    <div class="shell-wrap head">
      <h2 class="text-heading-4" data-testid="result-name">{{ view.name }}</h2>
      <p class="meta" data-testid="result-meta">{{ view.run_by === 'solo' ? t(view.on_demo ? 'result.metaDemo' : 'result.metaSolo', { at: localStamp(view.run_at, locale), version: view.settings_version }) : t('result.meta', { by: view.run_by, at: localStamp(view.run_at, locale), version: view.settings_version }) }}</p>
      <p v-if="Object.keys(view.one_run_changes).length" class="meta">
        {{ t('result.oneRunNote', { names: Object.keys(view.one_run_changes).map(fieldName).join(', ') }) }}
      </p>
    </div>
    <CalcLayout>
      <template #answer>
        <EmbroideryAnswer :view="view" :empty="''" :math-id="`saved-math-${view.id}`" />
      </template>
      <template #inputs>
        <ExportLinks :id="view.id" />
      </template>
      <template #side>
        <MaterialsPanel :view="view" />
      </template>
      <div class="shell-wrap">
        <ResultDetails :view="view" :math-id="`saved-math-${view.id}`" />
      </div>
    </CalcLayout>
  </section>
</template>

<style scoped>
.head { padding-top: 20px; }
.meta { font-size: 14px; color: var(--muted-foreground); margin: 2px 0 0; }
</style>
