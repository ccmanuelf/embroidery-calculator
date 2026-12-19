<script setup lang="ts">
import { IconDownload, IconFileSpreadsheet, IconFileTypePdf, IconJson, IconTable } from '@tabler/icons-vue'
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import { store } from '@/store'

// The saved result's files: each one a copy of the saved result, in the language picked here.
const props = defineProps<{ id: number }>()
const { t, locale } = useI18n()
const lang = ref<string>(locale.value)
const purpose = ref('bom')
watch(locale, value => (lang.value = value))

function href(fmt: 'csv' | 'xlsx' | 'pdf' | 'json') {
  const query: Record<string, string> = { lang: lang.value, units: store.units }
  if (fmt === 'json')
    query.purpose = purpose.value
  return api.exportLink(props.id, fmt, query)
}
</script>

<template>
  <section class="exp" aria-labelledby="exports-heading" data-testid="exports">
    <h3 id="exports-heading" class="hic"><IconDownload class="ic" aria-hidden="true" />{{ t('result.exports') }}</h3>
    <div class="row">
      <label class="pick">
        <span>{{ t('result.language') }}</span>
        <select v-model="lang">
          <option value="en">{{ t('shell.english') }}</option>
          <option value="es">{{ t('shell.spanish') }}</option>
        </select>
      </label>
      <a class="obtn" :href="href('pdf')" download><IconFileTypePdf class="ic" aria-hidden="true" />PDF</a>
      <a class="obtn" :href="href('xlsx')" download><IconFileSpreadsheet class="ic" aria-hidden="true" />XLSX</a>
      <a class="obtn" :href="href('csv')" download><IconTable class="ic" aria-hidden="true" />CSV</a>
    </div>
    <div class="row">
      <label class="pick">
        <span>{{ t('result.purpose') }}</span>
        <select v-model="purpose">
          <option value="bom">{{ t('result.bom') }}</option>
          <option value="crp">{{ t('result.crp') }}</option>
        </select>
      </label>
      <a class="obtn" :href="href('json')" download><IconJson class="ic" aria-hidden="true" />{{ t('result.handoff') }}</a>
    </div>
  </section>
</template>

<style scoped>
.exp { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 16px 20px; display: flex; flex-direction: column; gap: 10px; }
.hic { display: inline-flex; align-items: center; gap: 8px; font-size: 16px; font-weight: 700; }
.hic :deep(svg) { color: var(--subtle-foreground); }
.row { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 8px; }
.pick { display: flex; flex-direction: column; gap: 4px; font-size: 14px; color: var(--muted-foreground); font-weight: 500; }
.pick select { height: 44px; border: 1px solid var(--input); border-radius: 9px; background: var(--card); padding: 0 10px; font-size: 15px; color: var(--foreground); }
.obtn { text-decoration: none; }
</style>
