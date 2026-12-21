<script setup lang="ts">
import { IconChevronDown } from '@tabler/icons-vue'
import { useI18n } from 'vue-i18n'

// The button that opens and closes one folded section of working detail (lib/folds.ts). It sits in the section's
// header, says what it does in words, and names its section for a screen reader, so the fold buttons under one answer
// each read with their own section's name (for example "Show Results"), not as identical "Show"s.
// The section's content carries the id named in `controls`.
defineProps<{ controls: string, name?: string, show?: string, hide?: string }>()
const open = defineModel<boolean>('open', { default: false })
const { t } = useI18n()
</script>

<template>
  <button
    type="button"
    class="obtn fold-btn"
    :aria-expanded="open ? 'true' : 'false'"
    :aria-controls="controls"
    data-testid="fold-toggle"
    @click="open = !open"
  >
    <IconChevronDown class="ic chev" :class="{ up: open }" aria-hidden="true" />
    <span>{{ open ? (hide ?? t('calc.fold.hide')) : (show ?? t('calc.fold.show')) }}</span><span v-if="name" class="sr-only">&#32;{{ name }}</span>
  </button>
</template>

<style scoped>
.fold-btn { margin-left: auto; min-height: 40px; }
.chev { transition: transform var(--duration-fast); }
.chev.up { transform: rotate(180deg); }
</style>
