<script setup lang="ts">
import type { Inputs, Lang, ResultView } from '@/api'
import type { SimpleField, SimpleOrder } from '@/lib/simple'
import type { Formula } from '@/lib/formula'
import { IconBuildingFactory2, IconCalendarEvent, IconChevronDown, IconCircleCheck, IconClipboardList, IconClockHour4, IconMathFunction, IconPalette, IconStack2, IconUsers } from '@tabler/icons-vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import AnswerCard from '@/components/calc/AnswerCard.vue'
import FormulaLine from '@/components/calc/FormulaLine.vue'
import MathStep from '@/components/calc/MathStep.vue'
import SampleNote from '@/components/calc/SampleNote.vue'
import { api } from '@/api'
import { motionAllowed } from '@/composables/useMotion'
import { useUndoNote } from '@/composables/useUndoNote'
import { fillKept, kept, ownLastInputs } from '@/lib/calcState'
import { numberFormat } from '@/lib/embroidery'
import { blankOrder, dayAfter, DUE_DAYS, dueDate, editField, isRealDay, isSample, pickedDue, readOrder, sampleOrder, settingsUsed, shownFields, SIMPLE_FIELDS, simpleAnswer, simpleBody, simpleJob, simpleReady, simpleSteps } from '@/lib/simple'
import { sampleSourceLine } from '@/lib/words'
import { atLeast, errorText, store } from '@/store'

// The quick answer (SPEC S12): the first screen for every role. One floor question, the inputs a line leader knows
// (the logo, the quantity, the heads they can run and the due date; no machine or other list is picked here), and one
// answer read from the same backend run the Calculate tab makes for the same order; the full planner is one press
// away, filled in with this order.
const emit = defineEmits<{ openPlanner: [] }>()
const { t, locale } = useI18n()
const undoNote = useUndoNote()
const lists = computed(() => store.settings!.lists)
const canRun = computed(() => atLeast('creator'))
const canOverride = computed(() => atLeast('poweruser'))
const owner = `${store.me?.mode ?? ''}:${store.me?.username ?? ''}`
const num = computed(() => numberFormat(locale.value))
const about = () => ({ product: t('sample.product'), description: t('sample.description') })
const listWord = (name: unknown) => String(store.settings?.labels[locale.value as Lang]?.lists?.[String(name)] ?? name)

// ----------------------------------------------------------------- the order, kept on this computer
// A new visitor meets the sample; a returning one their last order here. A due date that has passed goes back to the
// sample's one week.
const STORE_KEY = `simple-order:${owner}`
function stored(): SimpleOrder | null {
  try {
    const order = readOrder(JSON.parse(localStorage.getItem(STORE_KEY) ?? 'null'))
    if (order && 'date' in order.due && order.due.date <= dayAfter(new Date(), 0))
      order.due = sampleOrder().due
    return order
  }
  catch {
    return null
  }
}
const order = ref<SimpleOrder>(stored() ?? sampleOrder())
watch(order, (now) => {
  try {
    localStorage.setItem(STORE_KEY, JSON.stringify(now))
  }
  catch {
    // Storage can be blocked; the screen still works for this visit.
  }
}, { deep: true })

const fields = computed(() => shownFields(order.value, lists.value))
const sample = computed(() => isSample(order.value))
const sampleSource = computed(() => sampleSourceLine(lists.value, t, listWord, 'simple'))
const LABELS: Record<SimpleField, string> = { stitches: 'job.stitches', colors: 'job.colors', quantity: 'job.quantity', heads: 'simple.heads' }

function setField(field: SimpleField, value: string) {
  order.value = editField(order.value, field, value, lists.value, about())
}
function pickDays(days: number) {
  order.value = { ...order.value, due: { days } }
}
// While the person types, a whole day takes effect at once; once they leave the field, a cleared or partial date goes
// back to the pressed button's date (or one week), and the field shows the date in use again.
function pickDate(date: string) {
  if (isRealDay(date))
    order.value = { ...order.value, due: { date } }
}
function leaveDate(field: HTMLInputElement) {
  const due = pickedDue(order.value.due, field.value)
  if (JSON.stringify(due) !== JSON.stringify(order.value.due))
    order.value = { ...order.value, due }
  nextTick(() => {
    if (field.value !== shownDate.value)
      field.value = shownDate.value
  })
}
const shownDate = computed(() => dueDate(order.value.due, new Date()))
const tomorrow = computed(() => dayAfter(new Date(), 1))
const dueButtons = computed(() => DUE_DAYS.map(days => ({
  days,
  label: t(`simple.dueIn.${days}`),
  date: dayAfter(new Date(), days),
  pressed: 'days' in order.value.due && order.value.due.days === days,
})))

function startOwn() {
  order.value = blankOrder(order.value.due)
  nextTick(() => document.getElementById('simple-stitches')?.focus())
}
function bringSample() {
  order.value = sampleOrder()
  nextTick(() => document.getElementById('simple-stitches')?.focus())
}

// ----------------------------------------------------------------- the answer, from the backend
const view = ref<ResultView | null>(null)
const problem = ref('')
let timer: ReturnType<typeof setTimeout> | undefined
let asked = 0
const job = () => simpleJob(order.value, lists.value, about(), new Date())
async function refresh() {
  const mine = ++asked
  try {
    const answer = await api.preview(simpleBody(order.value, lists.value, about(), new Date(), canOverride.value), locale.value as Lang, store.units)
    if (mine !== asked)
      return
    view.value = answer
    problem.value = ''
  }
  catch (error) {
    if (mine !== asked)
      return
    view.value = null
    // A refusal of the heads names the field as this screen names it, in the Calculate tab's own words otherwise.
    problem.value = errorText(error, { compare_heads: t('simple.heads') })
  }
}
watch([order, locale, () => store.units], () => {
  clearTimeout(timer)
  if (!canRun.value)
    return
  if (!simpleReady(job())) {
    asked++
    view.value = null
    problem.value = ''
    return
  }
  timer = setTimeout(refresh, 250)
}, { deep: true })
onMounted(() => {
  if (canRun.value && simpleReady(job()))
    refresh()
})
onBeforeUnmount(() => clearTimeout(timer))

const a = computed(() => simpleAnswer(view.value))
const headWord = (n: number) => t('answer.headWord', n)
const people = computed(() => {
  const x = a.value
  return x && x.peopleNeeded != null ? { people: num.value(x.peopleNeeded, 0), peopleWord: t('answer.personWord', x.peopleNeeded) } : null
})
const value = computed(() => (a.value ? num.value(a.value.headsNeeded, 0) : null))
const unit = computed(() => (a.value ? t('simple.unit', a.value.headsNeeded) : ''))
const second = computed(() => (people.value ? t('simple.people', people.value) : t('answer.modelOff')))
const week = computed(() => (a.value ? num.value(a.value.hoursPerWeek, 1) : ''))
const yours = computed(() => (a.value ? { heads: num.value(a.value.heads, 0), headWord: headWord(a.value.heads) } : null))
const verdict = computed(() => {
  const x = a.value
  if (!x)
    return ''
  const mine = { yours: yours.value!.heads, yourWord: yours.value!.headWord, week: week.value }
  return x.fits
    ? t('simple.fits', { ...mine, spare: num.value(x.hoursSpare, 2) })
    : t('simple.short', {
        ...mine,
        short: num.value(-x.hoursSpare, 2),
        heads: num.value(x.headsNeeded, 0),
        headWord: headWord(x.headsNeeded),
        andPeople: people.value ? t('simple.andPeople', people.value) : '',
      })
})
const shiftCell = (v: number | null) => (v == null ? t('result.notRecorded') : num.value(v, 1))
const slim = computed(() => {
  const x = a.value
  if (!x)
    return ''
  return `${second.value} · ${x.fits ? t('simple.slimFits', yours.value!) : t('simple.slimShort', { ...yours.value!, short: num.value(-x.hoursSpare, 2) })}`
})

// ----------------------------------------------------------------- how it's figured
const howOpen = ref(false)
const uses = computed(() => settingsUsed(view.value))
const steps = computed(() => simpleSteps(view.value))
// The machine the run takes by default (the first on the machine list, or the sample's own): its speed sets one
// head's pace. Listed here as the default it is, never as a pick.
const machineLabel = computed(() => (order.value.base === 'sample' ? t('simple.sampleMachine') : t('job.machine')))
const machineLine = computed(() => {
  const x = a.value
  return x ? t('simple.machineLine', { machine: listWord(x.machine), heads: x.machineHeads, headWord: headWord(x.machineHeads), speed: num.value(x.speed, 0) }) : ''
})
const asFormula = (f: unknown) => f as Formula

// When the Calculate tab has not opened yet for this person, it would have opened on their last inputs as the backend
// keeps them; those are fetched first, so an order of their own among them gets the same Undo.
let opening = false
async function openPlanner() {
  if (opening)
    return
  opening = true
  let last: Partial<Inputs> | null = null
  if (kept.owner.value !== owner) {
    try {
      const samples = (['en', 'es'] as const).map(lang => ({ product: t('sample.product', {}, { locale: lang }), description: t('sample.description', {}, { locale: lang }) }))
      last = ownLastInputs((await api.lastInputs()).inputs, lists.value, samples)
    }
    catch {
      // Without them the planner still opens with this order; there is nothing to offer back.
    }
  }
  opening = false
  const filled = fillKept(owner, job(), sample.value, last)
  if (filled.replacedOwn)
    undoNote.show({ text: t('simple.filled'), undoLabel: t('simple.undoFill'), undo: filled.undo, dropOnEdit: true })
  emit('openPlanner')
}

// ----------------------------------------------------------------- on a phone, the answer follows down the page
// The inputs come first; while the answer card is still below the screen, a bar at the foot keeps its number in view.
const answerBox = ref<HTMLElement | null>(null)
const below = ref(false)
let observer: IntersectionObserver | undefined
onMounted(() => {
  if (typeof IntersectionObserver !== 'function' || !answerBox.value)
    return
  observer = new IntersectionObserver(([entry]) => {
    below.value = !entry.isIntersecting && entry.boundingClientRect.top > 0
  })
  observer.observe(answerBox.value)
})
onBeforeUnmount(() => observer?.disconnect())
function toAnswer() {
  answerBox.value?.scrollIntoView({ behavior: motionAllowed() ? 'smooth' : 'auto', block: 'start' })
  answerBox.value?.querySelector<HTMLElement>('[data-testid="answer-card"]')?.focus({ preventScroll: true })
}
</script>

<template>
  <div class="@container simple" data-testid="simple">
    <div class="shell-wrap top">
      <h2 class="ask" data-testid="simple-question">{{ t('simple.question') }}</h2>
      <p class="lead">{{ t('simple.lead') }}</p>

      <p v-if="!canRun" class="reader text-body text-muted-foreground" data-testid="reader-note">
        {{ t('job.readerNote') }}
      </p>

      <div v-else class="grid">
        <form class="panel" data-testid="simple-form" aria-labelledby="simple-heading" @submit.prevent>
          <h3 id="simple-heading" class="sr-only">{{ t('simple.question') }}</h3>
          <section class="block" aria-labelledby="simple-logo">
            <p id="simple-logo" class="step"><span class="n" aria-hidden="true">1</span><IconPalette class="ic" aria-hidden="true" />{{ t('job.logoTitle') }}</p>
            <div class="fields">
              <div v-for="key in SIMPLE_FIELDS.slice(0, 2)" :key="key" class="f">
                <label :for="`simple-${key}`">{{ t(LABELS[key]) }}</label>
                <input :id="`simple-${key}`" :value="fields[key]" inputmode="numeric" autocomplete="off" :data-testid="`simple-${key}`" @input="setField(key, ($event.target as HTMLInputElement).value)">
              </div>
            </div>
          </section>
          <section class="block" aria-labelledby="simple-order">
            <p id="simple-order" class="step"><span class="n" aria-hidden="true">2</span><IconClipboardList class="ic" aria-hidden="true" />{{ t('job.orderTitle') }}</p>
            <div class="fields">
              <div class="f">
                <label for="simple-quantity">{{ t(LABELS.quantity) }}</label>
                <input id="simple-quantity" :value="fields.quantity" inputmode="numeric" autocomplete="off" data-testid="simple-quantity" @input="setField('quantity', ($event.target as HTMLInputElement).value)">
              </div>
            </div>
          </section>
          <section class="block" aria-labelledby="simple-floor">
            <p id="simple-floor" class="step"><span class="n" aria-hidden="true">3</span><IconBuildingFactory2 class="ic" aria-hidden="true" />{{ t('job.floorTitle') }}</p>
            <div class="fields">
              <div class="f">
                <label for="simple-heads">{{ t(LABELS.heads) }}</label>
                <input id="simple-heads" :value="fields.heads" inputmode="numeric" autocomplete="off" data-testid="simple-heads" @input="setField('heads', ($event.target as HTMLInputElement).value)">
              </div>
            </div>
          </section>
          <section class="block" aria-labelledby="simple-due">
            <p id="simple-due" class="step"><span class="n" aria-hidden="true">4</span><IconCalendarEvent class="ic" aria-hidden="true" />{{ t('simple.dueStep') }}</p>
            <p class="help">{{ t('simple.dueHelp') }}</p>
            <div class="due" role="group" aria-labelledby="simple-due" data-testid="simple-due">
              <button v-for="b in dueButtons" :key="b.days" type="button" :aria-pressed="b.pressed" :data-testid="`due-${b.days}`" @click="pickDays(b.days)">
                <b>{{ b.label }}</b><span class="num">{{ b.date }}</span>
              </button>
            </div>
            <div class="f date">
              <label for="simple-date">{{ t('simple.pickDate') }}</label>
              <input id="simple-date" type="date" :value="shownDate" :min="tomorrow" data-testid="simple-date" @input="pickDate(($event.target as HTMLInputElement).value)" @change="leaveDate($event.target as HTMLInputElement)">
            </div>
          </section>
          <p v-if="problem" role="alert" class="problem" data-testid="simple-problem">{{ problem }}</p>
        </form>

        <div ref="answerBox" class="ans">
          <AnswerCard
            :label="t('simple.label')"
            :value="value"
            :unit="unit"
            :second="second"
            :slim-second="slim"
            :empty="t('simple.empty')"
            :tone="a && !a.fits ? 'warning' : 'normal'"
          >
            <template #icon>
              <IconUsers class="ic" aria-hidden="true" />
            </template>
            <template #meter>
              <div v-if="a" class="tiles">
                <div class="tile" data-testid="simple-head-shift">
                  <span>{{ t('simple.tileHead') }}</span>
                  <b class="num">{{ shiftCell(a.perHeadShift) }}</b>
                  <small v-if="a.shiftHours != null">{{ t('simple.tileHeadSmall', { hours: num(a.shiftHours, 0) }) }}</small>
                </div>
                <div class="tile" data-testid="simple-heads-week">
                  <span>{{ t('simple.tileWeek') }}</span>
                  <b class="num">{{ num(a.piecesPerWeek, 1) }}</b>
                  <small>{{ t('simple.tileWeekSmall', { ...yours!, week }) }}</small>
                </div>
              </div>
            </template>
            <template #empty>
              <button v-if="!sample" type="button" class="link" data-testid="simple-sample-back" @click="bringSample">{{ t('simple.sampleBack') }}</button>
            </template>
            <template v-if="a">
              <p class="verdict num" :class="{ short: !a.fits }" data-testid="simple-verdict">
                <IconCircleCheck v-if="a.fits" class="ic" aria-hidden="true" /><IconClockHour4 v-else class="ic" aria-hidden="true" />
                <span>{{ verdict }}</span>
              </p>
              <ul class="facts num">
                <li data-testid="simple-due-date"><span>{{ t('simple.dueFact') }}</span><b>{{ a.due }}</b></li>
                <li data-testid="simple-takes"><span>{{ t('simple.takes', yours!) }}</span><b>{{ t('simple.takesValue', { hours: num(a.hoursPerOrder, 2) }) }}</b></li>
                <li data-testid="simple-available"><span>{{ t('simple.available') }}</span><b>{{ t('simple.availableValue', { hours: num(a.hoursAvailable, 2) }) }}</b></li>
              </ul>
              <div class="snote">
                <SampleNote :sample="sample" :source="sampleSource" />
                <button v-if="sample" type="button" class="link" data-testid="simple-start-own" @click="startOwn">{{ t('job.startOwn') }}</button>
                <button v-else type="button" class="link" data-testid="simple-sample-back" @click="bringSample">{{ t('simple.sampleBack') }}</button>
              </div>
              <button type="button" class="hbtn howbtn" :aria-expanded="howOpen ? 'true' : 'false'" aria-controls="simple-how" data-testid="simple-how-toggle" @click="howOpen = !howOpen">
                <span class="hl"><IconMathFunction class="ic" aria-hidden="true" />{{ howOpen ? t('simple.hide') : t('simple.how') }}</span>
                <IconChevronDown class="ic chev" :class="{ up: howOpen }" aria-hidden="true" />
              </button>
              <div v-show="howOpen" id="simple-how" class="how" data-testid="simple-how">
                <h3>{{ t('simple.uses') }}</h3>
                <dl class="uses num" data-testid="simple-uses">
                  <dt>{{ machineLabel }}</dt><dd>{{ machineLine }}</dd>
                  <template v-for="s in uses" :key="s.key">
                    <dt>{{ s.name }}</dt><dd>{{ s.unit ? `${s.value} ${s.unit}` : s.value }}</dd>
                  </template>
                </dl>
                <p class="note">{{ t('simple.usesNote') }}</p>
                <h3>{{ t('simple.steps') }}</h3>
                <p class="note">{{ t('calc.mathRead') }}</p>
                <p class="note" data-testid="simple-heads-note">{{ t('simple.headsNote', { ...yours!, takes: num(a.hoursPerOrder, 2), available: num(a.hoursAvailable, 2), spare: num(a.hoursSpare, 2) }) }}</p>
                <MathStep v-for="(step, i) in steps" :key="step.key" :index="i + 1" :title="step.title" :result="step.result">
                  <p v-if="step.note" class="note">{{ step.note }}</p>
                  <FormulaLine v-for="f in step.formulas" :key="f.code" :formula="asFormula(f)" />
                </MathStep>
                <button type="button" class="obtn planner" data-testid="open-planner" @click="openPlanner">
                  <IconStack2 class="ic" aria-hidden="true" /><span>{{ t('simple.planner') }}</span>
                </button>
              </div>
            </template>
          </AnswerCard>
        </div>
      </div>
    </div>
    <button v-if="canRun && value != null && below" type="button" class="slimb num" data-testid="simple-slim" @click="toAnswer">
      <b>{{ value }}</b><span>{{ unit }} · {{ slim }}</span>
    </button>
  </div>
</template>

<style scoped>
.top { padding-top: 24px; padding-bottom: 32px; }
.ask { font: 800 clamp(28px, 5cqi, 42px)/1.08 var(--font-display); letter-spacing: -0.01em; margin: 0 0 6px; max-width: 22ch; }
.lead { font-size: 15px; color: var(--muted-foreground); margin: 0 0 18px; max-width: 70ch; }
.reader { padding-top: 4px; }
.grid { display: grid; gap: 20px; grid-template-columns: minmax(0, 1fr); align-items: start; }
.panel { background: var(--card); border: 1px solid var(--border); border-radius: var(--radius-xl); box-shadow: var(--shadow-card); padding: 18px 18px 20px; min-width: 0; }
.block + .block { margin-top: 20px; padding-top: 16px; border-top: 1px solid var(--border); }
.step { display: flex; align-items: center; gap: 8px; font: 700 18px/1.3 var(--font-display); margin: 0 0 10px; }
.step .n { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: var(--secondary); border: 1px solid var(--border-strong); font: 700 14px/1 var(--font-sans); }
.step .ic { color: var(--subtle-foreground); }
.help { margin: -4px 0 10px; font-size: 15px; color: var(--subtle-foreground); }
.fields { display: grid; grid-template-columns: repeat(auto-fill, minmax(9.5rem, 1fr)); gap: 10px 12px; }
.f { display: flex; flex-direction: column; justify-content: flex-end; min-width: 0; }
.f label { font-size: 14px; font-weight: 600; color: var(--muted-foreground); margin-bottom: 4px; line-height: 1.3; }
.f input { width: 100%; min-height: 46px; border: 1px solid var(--input); border-radius: var(--radius-md); background: var(--card); padding: 0 12px; font-size: 17px; color: var(--foreground); }
.f input[inputmode="numeric"] { text-align: right; font-variant-numeric: tabular-nums; }
.f input:hover { border-color: var(--subtle-foreground); }
.f input:focus { outline: 2px solid var(--ring); outline-offset: 2px; border-color: var(--ring); }
.f.date { margin-top: 12px; max-width: 16rem; }
.due { display: flex; flex-wrap: wrap; gap: 8px; }
.due button { display: grid; text-align: left; border: 1px solid var(--input); background: var(--card); color: var(--foreground); border-radius: var(--radius-md); min-height: 52px; min-width: 96px; padding: 6px 12px; cursor: pointer; }
.due button b { font-size: 16px; }
.due button span { font-size: 14px; color: var(--subtle-foreground); }
.due button:hover { background: var(--secondary); }
.due button[aria-pressed="true"] { background: var(--foreground); color: var(--background); border-color: var(--foreground); }
.due button[aria-pressed="true"] span { color: var(--background); }
.problem { margin: 14px 0 0; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--warning-line); background: var(--warning-soft); color: var(--foreground); font-size: 15px; }
.tiles { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 8px; margin: 4px 0 12px; }
.tile { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 8px 12px; min-width: 0; }
.tile span { display: block; font-size: 14px; font-weight: 600; color: var(--muted-foreground); }
.tile b { display: block; font: 800 clamp(20px, 5.6cqi, 26px)/1.15 var(--font-display); color: var(--foreground); }
.tile small { display: block; font-size: 14px; color: var(--subtle-foreground); overflow-wrap: anywhere; }
.verdict { display: flex; gap: 10px; align-items: flex-start; border-radius: 12px; padding: 10px 12px; margin: 0; font-size: 16px; line-height: 1.4; font-weight: 600; background: var(--success-soft); color: var(--success); overflow-wrap: anywhere; }
.verdict .ic { margin-top: 3px; }
.verdict.short { background: var(--card); color: var(--warning); border: 1px solid var(--warning-line); }
.facts { list-style: none; padding: 0; margin: 12px 0 0; display: grid; gap: 8px; }
.facts li { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; justify-content: space-between; border-top: 1px solid var(--border-strong); padding-top: 8px; font-size: 16px; }
.facts li span { color: var(--muted-foreground); }
.facts li b { font-weight: 700; text-align: right; }
.snote { margin-top: 12px; padding-top: 8px; border-top: 1px dashed var(--border-strong); }
.link { border: 0; background: none; padding: 0 2px; min-height: 44px; min-width: 44px; color: var(--primary); font-weight: 600; font-size: 15px; cursor: pointer; text-decoration: underline; text-underline-offset: 3px; text-align: left; }
.howbtn { display: flex; width: 100%; justify-content: space-between; min-height: 44px; margin-top: 12px; white-space: normal; text-align: left; }
.howbtn .hl { display: inline-flex; align-items: center; gap: 6px; }
.chev { transition: transform var(--duration-fast); }
.chev.up { transform: rotate(180deg); }
.how { margin-top: 14px; }
.how h3 { font: 700 16px/1.3 var(--font-display); margin: 16px 0 6px; }
.how h3:first-child { margin-top: 0; }
.uses { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 12px; font-size: 15px; margin: 0; }
.uses dt { color: var(--muted-foreground); }
.uses dd { margin: 0; text-align: right; font-weight: 600; overflow-wrap: anywhere; }
.note { font-size: 14px; color: var(--subtle-foreground); margin: 8px 0; }
.planner { margin-top: 16px; min-height: 48px; height: auto; padding-block: 8px; white-space: normal; text-align: left; }
.slimb { position: fixed; left: 0; right: 0; bottom: 0; z-index: 5; display: flex; align-items: center; gap: 10px; width: 100%; min-height: 48px; padding: 10px 16px calc(10px + env(safe-area-inset-bottom)); background: var(--answer); color: var(--foreground); border: 0; border-top: 1px solid var(--border-strong); box-shadow: var(--shadow-card); font-size: 15px; text-align: left; cursor: pointer; }
.slimb b { flex: none; font: 800 22px/1 var(--font-display); }
.slimb span { min-width: 0; overflow-wrap: anywhere; }
@container (min-width: 880px) {
  .grid { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  .ans { position: sticky; top: 16px; }
  .slimb { display: none; }
}
@container (max-width: 879px) {
  .top { padding-bottom: 88px; }
}
@container (max-width: 700px) {
  .top { padding-top: 16px; }
  .panel { padding: 14px; }
}
</style>
