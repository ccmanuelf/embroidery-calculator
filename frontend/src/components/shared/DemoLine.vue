<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { onDemo } from '@/store'

const { t } = useI18n()
</script>

<!-- The public demo's lines, at the top of every screen while the backend says it runs as the demo (SPEC, Public demo):
     the first says nothing is kept, the second where what a visitor types goes. -->
<template>
  <div v-if="onDemo()" role="note" class="shell-wrap pt-3 text-body-compact">
    <p data-testid="demo-line">
      {{ t('demo.line') }}
    </p>
    <p data-testid="demo-sent">
      {{ t('demo.sent') }}
    </p>
  </div>
</template>
