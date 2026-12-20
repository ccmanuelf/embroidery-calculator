<script setup lang="ts">
import type { ResultView } from '@/api'
import { IconCalendarStats, IconMathFunction } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerCard from '@/components/calc/AnswerCard.vue'
import TickBar from '@/components/calc/TickBar.vue'
import { motionAllowed } from '@/composables/useMotion'
import { answerOf, numberFormat } from '@/lib/embroidery'

// The answer card (rule 11): capacity in pieces leads; the order's weeks and machine hours are the working detail
// (conventions note, capacity in units). The tick bar shows how much of one week the order fills.
const props = defineProps<{ view: ResultView | null, empty: string, mathId?: string }>()
const { t, locale } = useI18n()
const num = computed(() => numberFormat(locale.value))
const a = computed(() => answerOf(props.view))

const value = computed(() => (a.value ? num.value(a.value.piecesPerWeek, 1) : null))
const second = computed(() => {
  const x = a.value
  if (!x)
    return ''
  return t('answer.second', {
    quantity: num.value(x.quantity, 0),
    weeks: num.value(x.weeks, 2),
    hours: num.value(x.hours, 2),
  })
})

// With the operator model on, the people the machine needs sit beside its heads (owner, Dec 20).
const people = computed(() => {
  const op = a.value?.operator
  if (!op)
    return null
  return [
    t('answer.people', { people: num.value(op.people_needed, 0), operators: num.value(op.operators_exact, 2), per: op.heads_per_operator }),
    t('answer.limit', {
      limit: op.limited_by === 'operator' ? t('answer.limitOperator') : t('answer.limitMachine'),
      perOperator: num.value(op.pieces_per_operator_week, 1),
    }),
    op.hooping === 'machine' ? t('answer.hoopingMachine') : t('answer.hoopingFrames'),
  ]
})

function seeTheMath() {
  if (!props.mathId)
    return
  document.getElementById(props.mathId)?.scrollIntoView({ behavior: motionAllowed() ? 'smooth' : 'auto', block: 'start' })
  document.getElementById(`${props.mathId}-heading`)?.focus({ preventScroll: true })
}
</script>

<template>
  <AnswerCard :label="t('answer.label')" :value="value" :unit="t('answer.unit')" :second="second" :empty="empty">
    <template #icon>
      <IconCalendarStats class="ic" aria-hidden="true" />
    </template>
    <template #note>
      <slot name="note" />
    </template>
    <template #meter>
      <TickBar v-if="a" :used="a.hours" :horizon="a.hoursPerWeek" />
      <p v-if="a" class="meter-words num" data-testid="answer-week">
        {{ t('answer.week', { hours: num(a.hoursPerWeek, 1), machine: a.machine, heads: a.heads }, a.heads) }}
      </p>
    </template>
    <div v-if="people" class="people num" data-testid="answer-people">
      <p v-for="line in people" :key="line">
        {{ line }}
      </p>
    </div>
    <slot />
    <template #actions>
      <button v-if="a && mathId" type="button" class="hbtn" @click="seeTheMath">
        <IconMathFunction class="ic" aria-hidden="true" />{{ t('calc.seeTheMath') }}
      </button>
      <slot name="actions" />
    </template>
  </AnswerCard>
</template>

<style scoped>
.meter-words { font-size: 14px; color: var(--muted-foreground); margin: 0; }
.people { font-size: 14px; color: var(--foreground); margin: 8px 0 0; }
.people p { margin: 2px 0 0; }
</style>
