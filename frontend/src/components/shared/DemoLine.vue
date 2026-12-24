<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { onDemo } from '@/store'

const { t } = useI18n()
</script>

<!-- The public demo's line, at the top of every screen while the backend says it runs as the demo (SPEC, Public demo). -->
<template>
  <p v-if="onDemo()" role="note" class="shell-wrap pt-3 text-body-compact" data-testid="demo-line">
    {{ t('demo.line') }}
  </p>
</template>
