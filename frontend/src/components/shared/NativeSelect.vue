<script setup lang="ts">
// A plain select with the same outline as the text fields. Give it the id from Field's slot (rule 6).
defineProps<{ options: { value: string, label: string }[], disabled?: boolean }>()
const model = defineModel<string>({ required: true })
</script>

<template>
  <select
    v-model="model"
    :disabled="disabled"
    class="border-input focus-visible:border-ring focus-visible:ring-ring/50 h-8 @max-[700px]:h-11 w-full min-w-0 rounded-md border bg-card px-2 text-base outline-none focus-visible:ring-3 disabled:cursor-not-allowed disabled:opacity-50 md:text-body"
  >
    <option v-for="option in options" :key="option.value" :value="option.value">
      {{ option.label }}
    </option>
  </select>
</template>
