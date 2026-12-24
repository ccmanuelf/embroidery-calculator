<script setup lang="ts">
import type { Account, Role } from '@/api'
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { toast } from 'vue-sonner'
import { api } from '@/api'
import Field from '@/components/shared/Field.vue'
import NativeSelect from '@/components/shared/NativeSelect.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { errorText, store } from '@/store'

const emit = defineEmits<{ modeChanged: [] }>()
const { t } = useI18n()
const ROLES: Role[] = ['reader', 'creator', 'poweruser', 'admin']
const roleOptions = computed(() => ROLES.map(role => ({ value: role, label: t(`roles.${role}`) })))

const users = ref<Account[]>([])
const problem = ref('')
const first = reactive({ username: '', password: '' })
const fresh = reactive({ username: '', password: '', role: 'creator' as Role })
const passwords = reactive<Record<number, string>>({})

async function load() {
  if (store.me?.mode === 'team')
    users.value = await api.users()
}

onMounted(load)

async function attempt(work: () => Promise<unknown>) {
  problem.value = ''
  try {
    await work()
  }
  catch (error) {
    problem.value = errorText(error)
  }
}

const toTeam = () => attempt(async () => {
  await api.setMode('team', first.username.trim() || undefined, first.password || undefined)
  first.password = ''
  emit('modeChanged')
})

const toSolo = () => attempt(async () => {
  await api.setMode('solo')
  emit('modeChanged')
})

const add = () => attempt(async () => {
  await api.addUser(fresh.username.trim(), fresh.password, fresh.role)
  fresh.username = ''
  fresh.password = ''
  await load()
})

const change = (user: Account, what: { role?: Role, active?: boolean, password?: string }) => attempt(async () => {
  await api.changeUser(user.id, what)
  if (what.password !== undefined) {
    passwords[user.id] = ''
    toast.success(t('accounts.setPassword'))
  }
  await load()
})
</script>

<template>
  <section class="flex max-w-3xl flex-col gap-4" data-testid="accounts">
    <h2 class="text-heading-4">
      {{ t('accounts.title') }}
    </h2>
    <fieldset class="flex flex-col gap-2 rounded-md border border-border p-3">
      <legend class="px-1 text-label">
        {{ t('accounts.mode') }}
      </legend>
      <p class="text-body">
        {{ store.me?.mode === 'solo' ? t('accounts.soloMode') : t('accounts.teamMode') }}
      </p>
      <template v-if="store.me?.mode === 'solo'">
        <p class="text-body-compact text-muted-foreground">
          {{ t('accounts.firstAdmin') }}
        </p>
        <div class="grid gap-2 md:grid-cols-2">
          <Field v-slot="{ id }" :label="t('signIn.username')">
            <Input :id="id" v-model="first.username" autocomplete="username" />
          </Field>
          <Field v-slot="{ id }" :label="t('signIn.password')">
            <Input :id="id" v-model="first.password" type="password" autocomplete="new-password" />
          </Field>
        </div>
        <p class="text-body-compact text-muted-foreground">
          {{ t('accounts.passwordRule') }}
        </p>
        <Button variant="primary" class="self-start" @click="toTeam">
          {{ t('accounts.toTeam') }}
        </Button>
      </template>
      <template v-else>
        <p class="text-body-compact text-muted-foreground">
          {{ t('accounts.toSoloWarning') }}
        </p>
        <Button variant="destructive" class="self-start" @click="toSolo">
          {{ t('accounts.toSolo') }}
        </Button>
      </template>
    </fieldset>

    <p v-if="problem" role="alert" class="text-destructive" data-testid="accounts-problem">
      {{ problem }}
    </p>

    <template v-if="store.me?.mode === 'team'">
      <h3 class="text-heading-compact">
        {{ t('accounts.users') }}
      </h3>
      <!-- On a phone the table scrolls inside its own box, so the page never scrolls sideways. -->
      <div class="overflow-x-auto" data-testid="users-table">
        <table class="w-full text-body">
          <thead class="text-label text-muted-foreground">
            <tr>
              <th class="py-1 text-left">
                {{ t('signIn.username') }}
              </th>
              <th class="py-1 text-left">
                {{ t('accounts.role') }}
              </th>
              <th class="py-1 text-left">
                {{ t('accounts.active') }}
              </th>
              <th class="py-1 text-left">
                {{ t('signIn.password') }}
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="user in users" :key="user.id" class="border-t border-border" :data-user="user.username">
              <!-- On a phone a long name wraps, anywhere in it when it has no hyphen or space, and keeps 8 px clear of the
                   role dropdown (overflow-wrap: anywhere lets the cell shrink below the name's width; break-word does not). -->
              <td class="py-1 @max-[700px]:pr-2 @max-[700px]:wrap-anywhere">
                {{ user.username }}
              </td>
              <td class="py-1">
                <!-- On a phone the dropdown is as wide as its longest role, so the table cannot squeeze it unreadable. -->
                <NativeSelect
                  class="@max-[700px]:w-auto"
                  :model-value="user.role"
                  :options="roleOptions"
                  :aria-label="t('accounts.roleOf', { name: user.username })"
                  @update:model-value="role => change(user, { role: role as Role })"
                />
              </td>
              <td class="py-1">
                <!-- On a phone, the label around the box is its 44 px tap target. -->
                <label class="inline-flex cursor-pointer items-center @max-[700px]:size-11 @max-[700px]:justify-center">
                  <input
                    type="checkbox"
                    class="size-4"
                    :checked="user.active"
                    :aria-label="t(user.active ? 'accounts.deactivate' : 'accounts.activate', { name: user.username })"
                    @change="change(user, { active: !user.active })"
                  >
                </label>
              </td>
              <td class="flex gap-2 py-1">
                <Input
                  v-model="passwords[user.id]"
                  class="@max-[700px]:min-w-36"
                  type="password"
                  autocomplete="new-password"
                  :aria-label="t('accounts.newPassword', { name: user.username })"
                />
                <Button variant="outline" size="sm" :disabled="!passwords[user.id]" @click="change(user, { password: passwords[user.id] })">
                  {{ t('accounts.setPassword') }}
                </Button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <fieldset class="flex flex-col gap-2 rounded-md border border-border p-3">
        <legend class="px-1 text-label">
          {{ t('accounts.add') }}
        </legend>
        <div class="grid gap-2 md:grid-cols-3">
          <Field v-slot="{ id }" :label="t('signIn.username')">
            <Input :id="id" v-model="fresh.username" />
          </Field>
          <Field v-slot="{ id }" :label="t('signIn.password')">
            <Input :id="id" v-model="fresh.password" type="password" autocomplete="new-password" />
          </Field>
          <Field v-slot="{ id }" :label="t('accounts.role')">
            <NativeSelect :id="id" v-model="fresh.role" :options="roleOptions" />
          </Field>
        </div>
        <Button variant="outline" class="self-start" @click="add">
          {{ t('accounts.add') }}
        </Button>
      </fieldset>
    </template>
  </section>
</template>
