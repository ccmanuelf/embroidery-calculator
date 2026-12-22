<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import AppLogo from '@/components/shared/AppLogo.vue'
import Field from '@/components/shared/Field.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { errorText } from '@/store'

const emit = defineEmits<{ signedIn: [] }>()
const { t } = useI18n()
const username = ref('')
const password = ref('')
const problem = ref('')
const busy = ref(false)

async function submit() {
  busy.value = true
  problem.value = ''
  try {
    await api.signIn(username.value.trim(), password.value)
    password.value = ''
    emit('signedIn')
  }
  catch (error) {
    problem.value = errorText(error)
  }
  finally {
    busy.value = false
  }
}
</script>

<template>
  <form class="mx-auto mt-8 flex w-full max-w-sm flex-col gap-3" @submit.prevent="submit">
    <div class="flex items-center gap-3">
      <AppLogo :size="40" />
      <h2 class="text-heading-3">
        {{ t('signIn.title') }}
      </h2>
    </div>
    <Field v-slot="{ id }" :label="t('signIn.username')">
      <Input :id="id" v-model="username" autocomplete="username" />
    </Field>
    <Field v-slot="{ id }" :label="t('signIn.password')">
      <Input :id="id" v-model="password" type="password" autocomplete="current-password" />
    </Field>
    <p v-if="problem" role="alert" class="text-destructive">
      {{ problem }}
    </p>
    <Button type="submit" variant="primary" :disabled="busy">
      {{ t('signIn.submit') }}
    </Button>
  </form>
</template>
