<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import en from '@/guide/en.md?raw'
import es from '@/guide/es.md?raw'
import { keepTogether, parseGuide } from '@/guide/parse'

const { t, locale } = useI18n()
const blocks = computed(() => parseGuide(locale.value === 'es' ? es : en))
</script>

<template>
  <article class="flex max-w-3xl flex-col gap-3" data-testid="guide">
    <h2 class="text-heading-3">
      {{ t('guide.title') }}
    </h2>
    <template v-for="(block, n) in blocks" :key="n">
      <h3 v-if="block.kind === 'heading'" class="mt-2 text-heading-4">
        {{ block.text }}
      </h3>
      <p v-else-if="block.kind === 'paragraph'" class="text-body">
        <template v-for="(part, i) in block.parts" :key="i"><strong v-if="part.bold">{{ part.text }}</strong><template v-else>{{ part.text }}</template></template>
      </p>
      <dl v-else class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 rounded-md border border-border bg-card p-3 text-body-compact">
        <template v-for="([label, value], i) in block.inputs" :key="`i${i}`">
          <dt class="text-muted-foreground">
            <template v-for="(run, r) in keepTogether(label)" :key="r"><span v-if="run.keep" class="whitespace-nowrap">{{ run.text }}</span><template v-else>{{ run.text }}</template></template>
          </dt>
          <dd class="tabular-nums">
            <template v-for="(run, r) in keepTogether(value)" :key="r"><span v-if="run.keep" class="whitespace-nowrap">{{ run.text }}</span><template v-else>{{ run.text }}</template></template>
          </dd>
        </template>
        <template v-for="([label, value], i) in block.expects" :key="`e${i}`">
          <dt class="font-semibold">
            <template v-for="(run, r) in keepTogether(label)" :key="r"><span v-if="run.keep" class="whitespace-nowrap">{{ run.text }}</span><template v-else>{{ run.text }}</template></template>
          </dt>
          <dd class="font-semibold tabular-nums">
            <template v-for="(run, r) in keepTogether(value)" :key="r"><span v-if="run.keep" class="whitespace-nowrap">{{ run.text }}</span><template v-else>{{ run.text }}</template></template>
          </dd>
        </template>
      </dl>
    </template>
  </article>
</template>
