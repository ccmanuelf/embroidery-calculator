<script setup lang="ts">
import type { ResultView } from '@/api'
import { IconClockHour4, IconGauge, IconMathFunction, IconUsers } from '@tabler/icons-vue'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerCard from '@/components/calc/AnswerCard.vue'
import TickBar from '@/components/calc/TickBar.vue'
import { motionAllowed } from '@/composables/useMotion'
import { answerOf, numberFormat } from '@/lib/embroidery'
import { reveal } from '@/lib/folds'

// The answer card in the embroidery floor's own order (owner, Dec 20): the rate first (pieces an hour, then a shift;
// per head, per operator, then the whole job), then the time to finish the order, then the people the machine needs.
// The big number is one head's pieces an hour; the slim bar keeps it, its shift and the people in view while scrolling.
const props = defineProps<{ view: ResultView | null, empty: string, mathId?: string }>()
const { t, locale } = useI18n()
const num = computed(() => numberFormat(locale.value))
const a = computed(() => answerOf(props.view))

const value = computed(() => (a.value ? num.value(a.value.rate.per_head_hour, 1) : null))
// Names the product the numbers are for, as the order gives it, so a reader who did not fill the form knows.
const productLine = computed(() => {
  const inputs = props.view?.inputs as { product?: string, description?: string } | undefined
  const named = [inputs?.product?.trim(), inputs?.description?.trim()].filter(Boolean).join(' · ')
  return named ? t('answer.product', { product: named }) : t('answer.noProduct')
})
// A result saved before the shift length existed (Dec 20) recorded none: the shift length and every per-shift figure
// read "not recorded" (owner, D6, Dec 23).
const noShift = computed(() => a.value?.rate.shift_hours == null)
const shiftHours = computed(() => (a.value && !noShift.value ? num.value(a.value.rate.shift_hours as number, 0) : ''))
const second = computed(() => (a.value
  ? noShift.value
    ? t('answer.secondNoShift')
    : t('answer.second', { shift: num.value(a.value.rate.per_head_shift as number, 1), hours: shiftHours.value })
  : ''))
const shiftCell = (value: number | null) => (value == null ? t('result.notRecorded') : num.value(value, 1))

const headWord = (n: number) => t('answer.headWord', n)
// A date never breaks at its hyphens across two lines: a line is drawn in pieces, the date in a piece that does not
// wrap, so a copied date stays plain text.
function pieces(text: string): { text: string, date: boolean }[] {
  const date = a.value?.due?.due_date
  if (!date || !text.includes(date))
    return [{ text, date: false }]
  return text.split(date).flatMap((part, i) => (i ? [{ text: date, date: true }, { text: part, date: false }] : [{ text: part, date: false }]))
    .filter(piece => piece.text)
}
const rateRows = computed(() => {
  const x = a.value
  if (!x)
    return []
  const rows = [{ key: 'head', label: t('answer.levelHead'), hour: x.rate.per_head_hour, shift: x.rate.per_head_shift }]
  if (x.operator && x.rate.per_operator_hour != null) {
    const per = x.operator.heads_per_operator
    rows.push({ key: 'operator', label: t('answer.levelOperator', { n: per, headWord: headWord(per) }), hour: x.rate.per_operator_hour, shift: x.rate.per_operator_shift })
  }
  rows.push({ key: 'job', label: t('answer.levelJob', { heads: x.heads, headWord: headWord(x.heads) }), hour: x.rate.per_job_hour, shift: x.rate.per_job_shift })
  return rows
})

const time = computed(() => {
  const x = a.value
  if (!x)
    return null
  const line = x.rate.shifts_for_order == null
    ? t('answer.timeNoShift', { hours: num.value(x.hours, 2), weeks: num.value(x.weeks, 2) })
    : t('answer.time', {
        hours: num.value(x.hours, 2),
        shifts: num.value(x.rate.shifts_for_order, 2),
        shift: shiftHours.value,
        weeks: num.value(x.weeks, 2),
      })
  let due: { text: string, fits: boolean, finish: string } | null = null
  if (x.due) {
    const d = x.due
    due = {
      fits: d.fits,
      finish: dueFinish(d),
      text: t(d.fits ? 'answer.dueFits' : 'answer.dueShort', {
        due: d.due_date,
        days: num.value(d.days_left, 0),
        available: num.value(d.hours_available, 2),
        spare: num.value(d.hours_spare, 2),
        short: num.value(-d.hours_spare, 2),
      }),
    }
  }
  // The bar measures the order against the hours to the due date when there is one, and against one week otherwise.
  const horizon = x.due ? x.due.hours_available : x.hoursPerWeek
  const bar = x.due
    ? t('answer.barDue', { hours: num.value(x.hours, 2), available: num.value(x.due.hours_available, 2), due: x.due.due_date })
    : t('answer.barWeek', { hours: num.value(x.hours, 2), week: num.value(x.hoursPerWeek, 1), machine: x.machine, heads: x.heads }, x.heads)
  return { line, due, horizon, bar }
})

// The heads and people that would finish by the due date, shown beside the due line and again under People.
function dueFinish(d: NonNullable<NonNullable<ReturnType<typeof answerOf>>['due']>) {
  return d.people_needed != null
    ? t('answer.duePeople', { due: d.due_date, heads: d.heads_needed, headWord: headWord(d.heads_needed), people: d.people_needed, peopleWord: t('answer.personWord', d.people_needed) })
    : t('answer.dueHeads', { due: d.due_date, heads: d.heads_needed, headWord: headWord(d.heads_needed) })
}

// The people the machine needs lead this part, beside its heads; then which side sets the pace, how long a head waits
// for its operator, where it is hooped, and, on fewer heads than one operator tends, why one person still shows.
const people = computed(() => {
  const x = a.value
  if (!x)
    return null
  const op = x.operator
  const lines: string[] = []
  let headline: { value: string, unit: string }
  if (op) {
    headline = { value: num.value(op.people_needed, 0), unit: t('answer.peopleUnit', op.people_needed) }
    lines.push(t('answer.peopleOps', {
      operators: num.value(op.operators_exact, 2),
      heads: x.heads,
      headWord: headWord(x.heads),
      per: op.heads_per_operator,
      perWord: headWord(op.heads_per_operator),
    }))
    lines.push(t('answer.limit', {
      limit: op.limited_by === 'operator' ? t('answer.limitOperator') : t('answer.limitMachine'),
      perOperator: num.value(op.pieces_per_operator_week, 1),
    }))
    // A result saved before the wait was worked out (Dec 20) did not record it: it says so, never "heads don't wait".
    lines.push(op.head_wait_min == null
      ? t('answer.waitNotRecorded')
      : op.head_wait_min > 1e-9 ? t('answer.wait', { wait: num.value(op.head_wait_min, 2) }) : t('answer.waitNone'))
    lines.push(op.hooping === 'machine' ? t('answer.hoopingMachine') : t('answer.hoopingFrames'))
    if (x.heads < op.heads_per_operator) {
      lines.push(t('answer.shared', {
        per: op.heads_per_operator,
        heads: x.heads,
        here: t('answer.sharedHere', { heads: x.heads }, x.heads),
        rest: op.heads_per_operator - x.heads,
        operators: num.value(op.operators_exact, 2),
      }))
    }
  }
  else {
    headline = { value: num.value(x.heads, 0), unit: t('answer.headsUnit', x.heads) }
    lines.push(t('answer.modelOff'))
  }
  if (x.due) {
    lines.push(dueFinish(x.due))
  }
  return { headline, lines }
})

// The slim bar at the top of a scrolled page (a phone above all) keeps the rate's shift and the people in view.
const slim = computed(() => (people.value ? `${second.value} · ${people.value.headline.value} ${people.value.headline.unit}` : ''))

function seeTheMath() {
  if (!props.mathId)
    return
  // The math starts folded under the answer: open it, then take the reader to it.
  reveal(props.mathId)
  document.getElementById(props.mathId)?.scrollIntoView({ behavior: motionAllowed() ? 'smooth' : 'auto', block: 'start' })
  document.getElementById(`${props.mathId}-heading`)?.focus({ preventScroll: true })
}
</script>

<template>
  <AnswerCard :label="t('answer.label')" :value="value" :unit="t('answer.unit')" :second="second" :slim-second="slim" :empty="empty">
    <template #icon>
      <IconGauge class="ic" aria-hidden="true" />
    </template>
    <template #note>
      <slot name="note" />
    </template>
    <template #meter>
      <table v-if="a" class="rate num" data-testid="answer-rate">
        <caption class="sr-only">{{ t('answer.rateTitle') }}</caption>
        <thead>
          <tr>
            <th scope="col"><span class="sr-only">{{ t('answer.level') }}</span></th>
            <th scope="col">{{ t('answer.anHour') }}</th>
            <th scope="col">{{ noShift ? t('answer.aShiftNoShift') : t('answer.aShift', { hours: shiftHours }) }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rateRows" :key="row.key" :data-testid="`rate-${row.key}`">
            <th scope="row">{{ row.label }}</th>
            <td>{{ num(row.hour, 1) }}</td>
            <td>{{ shiftCell(row.shift) }}</td>
          </tr>
        </tbody>
      </table>
    </template>
    <p v-if="a" class="prod" data-testid="answer-product">{{ productLine }}</p>
    <section v-if="time && a" class="part" data-testid="answer-time" aria-labelledby="answer-time-title">
      <h3 id="answer-time-title" class="pt"><IconClockHour4 class="ic" aria-hidden="true" />{{ t('answer.timeTitle') }}</h3>
      <p class="pl strong num">{{ time.line }}</p>
      <p v-if="time.due" class="due num" :class="{ short: !time.due.fits }" data-testid="answer-due"><template v-for="(piece, i) in pieces(time.due.text)" :key="i"><span v-if="piece.date" class="keep">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></p>
      <p v-if="time.due" class="pl num" data-testid="answer-due-finish"><template v-for="(piece, i) in pieces(time.due.finish)" :key="i"><span v-if="piece.date" class="keep">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></p>
      <TickBar :used="a.hours" :horizon="time.horizon" :warn="!!time.due" />
      <p class="meter-words num" data-testid="answer-week"><template v-for="(piece, i) in pieces(time.bar)" :key="i"><span v-if="piece.date" class="keep">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></p>
    </section>
    <section v-if="people" class="part" data-testid="answer-people" aria-labelledby="answer-people-title">
      <h3 id="answer-people-title" class="pt"><IconUsers class="ic" aria-hidden="true" />{{ t('answer.peopleTitle') }}</h3>
      <p class="headline num" data-testid="answer-people-needed">
        <b>{{ people.headline.value }}</b> {{ people.headline.unit }}
      </p>
      <p v-for="line in people.lines" :key="line" class="pl num"><template v-for="(piece, i) in pieces(line)" :key="i"><span v-if="piece.date" class="keep">{{ piece.text }}</span><template v-else>{{ piece.text }}</template></template></p>
    </section>
    <slot />
    <slot name="footnote" />
    <template #actions>
      <button v-if="a && mathId" type="button" class="hbtn" @click="seeTheMath">
        <IconMathFunction class="ic" aria-hidden="true" />{{ t('calc.seeTheMath') }}
      </button>
      <slot name="actions" />
    </template>
  </AnswerCard>
</template>

<style scoped>
.keep { white-space: nowrap; }
.prod { margin: 10px 0 0; font-size: 15px; font-weight: 600; color: var(--foreground); overflow-wrap: anywhere; }
.rate { width: 100%; border-collapse: collapse; font-size: 15px; margin: 2px 0 6px; }
.rate th, .rate td { padding: 5px 8px; border-bottom: 1px solid var(--border); }
.rate thead th { font-size: 13px; font-weight: 600; color: var(--muted-foreground); text-align: right; }
.rate tbody th { text-align: left; font-weight: 500; color: var(--muted-foreground); }
.rate td { text-align: right; font-weight: 700; color: var(--foreground); white-space: nowrap; }
.rate tbody tr:first-child td { font-size: 17px; }
.part { margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--border); }
.pt { display: flex; align-items: center; gap: 8px; font: 600 15px/1.3 var(--font-sans); color: var(--muted-foreground); margin: 0 0 6px; }
.pt :deep(svg) { color: var(--subtle-foreground); }
.pl { font-size: 14px; color: var(--foreground); margin: 2px 0 0; }
.pl.strong { font-weight: 600; margin-bottom: 6px; }
.meter-words { font-size: 14px; color: var(--muted-foreground); margin: 0; }
.due { font-size: 14px; font-weight: 600; color: var(--foreground); margin: 6px 0 0; }
.due.short { color: var(--warning); }
.headline { margin: 0 0 4px; font-size: 16px; color: var(--muted-foreground); }
.headline b { font: 800 30px/1 var(--font-display); color: var(--foreground); margin-right: 4px; }
/* On a phone no word is under 14 px */
@container (max-width: 700px) { .rate thead th { font-size: 14px; } }
</style>
