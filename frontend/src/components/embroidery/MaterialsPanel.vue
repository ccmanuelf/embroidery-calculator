<script setup lang="ts">
import type { ResultView } from '@/api'
import { IconCoin, IconLock, IconNeedleThread, IconPackage, IconSpiral, IconStack2 } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { numberFormat } from '@/lib/embroidery'
import { store } from '@/store'

// What to buy for the order (BOM), beside the answer: whole units to buy first, the exact figure under each.
const props = defineProps<{ view: ResultView | null }>()
const { t, locale } = useI18n()
const num = computed(() => numberFormat(locale.value))
const metric = computed(() => store.units === 'metric')

const length = (m: number) => (metric.value ? `${num.value(m, 1)} m` : `${num.value(m / 0.9144, 1)} yd`)

const tiles = computed(() => {
  const o = props.view?.output
  if (!o)
    return []
  const n = o.needle
  const b = o.bobbin
  // With no per-color rows each color needs its own cone, so the backend's cones to buy are at least one per color
  // (owner, Jan 1); a result saved before then recorded none and bought by length.
  const perColorMinimum = n.cones_to_buy !== undefined && !n.counted_per_color
  const out = [
    { key: 'cones', icon: IconNeedleThread, label: perColorMinimum ? t('materials.conesPerColor') : t('materials.cones'),
      value: num.value(perColorMinimum ? n.cones_to_buy : n.cones_up, 0),
      detail: t('materials.conesDetail', { exact: num.value(n.cones_exact, 2), lb: num.value(n.per_order_lb, 2), length: length(n.per_order_m) }) },
    { key: 'bobbins', icon: IconSpiral, label: t('materials.bobbins'), value: num.value(b.per_order_each_up, 0),
      detail: t('materials.bobbinsDetail', { exact: num.value(b.per_order_each_exact, 2), lb: num.value(b.per_order_lb, 2) }) },
  ]
  for (const key of ['backing', 'topping'] as const) {
    const s = o[key]
    if (!s)
      continue
    if (s.supply === 'sheet') {
      out.push({ key, icon: key === 'backing' ? IconStack2 : IconPackage, label: t(`materials.${key}Sheets`),
        value: num.value(s.sheets_per_order_up, 0), detail: t('materials.exact', { exact: num.value(s.sheets_per_order_exact, 2) }) })
    }
    else {
      out.push({ key, icon: key === 'backing' ? IconStack2 : IconPackage, label: t(`materials.${key}Rolls`),
        value: num.value(s.rolls_up, 0), detail: t('materials.rollsDetail', { exact: num.value(s.rolls_exact, 2), length: length(s.roll_length_per_order_m) }) })
    }
  }
  return out
})
const cost = computed(() => (props.view?.shows_costs ? props.view.output.cost : null))
</script>

<template>
  <section class="panel" aria-labelledby="materials-heading" data-testid="materials">
    <div class="ph">
      <h3 id="materials-heading" class="hic"><IconPackage class="ic" aria-hidden="true" />{{ t('materials.title') }}</h3>
    </div>
    <p v-if="!view" class="muted">{{ t('materials.empty') }}</p>
    <div v-else class="tiles">
      <div v-for="tile in tiles" :key="tile.key" class="tile" :data-testid="`tile-${tile.key}`">
        <div class="k"><component :is="tile.icon" class="ic" aria-hidden="true" />{{ tile.label }}</div>
        <div class="v num">{{ tile.value }}</div>
        <div class="d num">{{ tile.detail }}</div>
      </div>
      <div v-if="cost" class="tile" data-testid="tile-cost">
        <div class="k"><IconCoin class="ic" aria-hidden="true" />{{ t('materials.cost') }}</div>
        <div class="v num">{{ num(cost.thread_per_order_up, 2) }}</div>
        <div class="d num">{{ t('materials.costDetail', { exact: num(cost.thread_per_order_exact, 2), piece: num(cost.thread_per_piece, 4) }) }}</div>
      </div>
    </div>
    <p v-if="view && !view.shows_costs" class="lock"><IconLock class="ic" aria-hidden="true" />{{ t('materials.locked') }}</p>
  </section>
</template>

<style scoped>
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 20px; }
.ph { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
.ph h3 { font-size: 17px; font-weight: 700; }
.hic { display: inline-flex; align-items: center; gap: 8px; }
.hic :deep(svg), .k :deep(svg) { color: var(--subtle-foreground); }
.muted { color: var(--muted-foreground); font-size: 14px; }
/* Lines between tiles come from each tile, not from the grid's background, so a row with fewer tiles leaves no grey
   cell behind; the container clips the lines on the outer edge. */
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); background: var(--card); border: 1px solid var(--border); border-radius: var(--radius); overflow: hidden; }
.tile { background: var(--card); padding: 14px 16px; box-shadow: 1px 0 0 var(--border), 0 1px 0 var(--border); }
.k { display: flex; align-items: center; gap: 6px; font-size: 14px; color: var(--muted-foreground); font-weight: 500; }
.v { font: 700 26px/1.15 var(--font-display); letter-spacing: -0.02em; margin-top: 4px; }
.d { font-size: 13px; color: var(--muted-foreground); margin-top: 2px; }
.lock { display: inline-flex; align-items: center; gap: 6px; font-size: 14px; color: var(--subtle-foreground); margin: 12px 0 0; }
@container (max-width: 700px) { .panel { padding: 14px; border-radius: var(--radius); } .d { font-size: 14px; } }
</style>
