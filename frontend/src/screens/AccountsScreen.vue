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
      <!-- On a phone each person's row stacks: the name on a line of its own, then the role and the active box, then the
           new password and its button, so neither the page nor the table scrolls sideways. The column headings move into
           the rows there: the active box carries its own word, and the password field its heading. The roles are written
           out, since a table drawn as blocks and flex rows loses them in some browsers (older Safari). -->
      <div class="overflow-x-auto" data-testid="users-table">
        <table role="table" class="w-full text-body @max-[700px]:block">
          <thead role="rowgroup" class="text-label text-muted-foreground @max-[700px]:sr-only">
            <tr role="row">
              <!-- Each column but the last keeps 12 px on its right (pr-3), heading and cells alike, so no heading or control
                   touches the next one beside it. -->
              <th role="columnheader" class="py-1 pr-3 text-left">
                {{ t('signIn.username') }}
              </th>
              <th role="columnheader" class="py-1 pr-3 text-left">
                {{ t('accounts.role') }}
              </th>
              <th role="columnheader" class="py-1 pr-3 text-left">
                {{ t('accounts.active') }}
              </th>
              <th role="columnheader" class="py-1 text-left">
                {{ t('signIn.password') }}
              </th>
            </tr>
          </thead>
          <tbody role="rowgroup" class="@max-[700px]:block">
            <tr
              v-for="user in users"
              :key="user.id"
              role="row"
              class="border-t border-border @max-[700px]:flex @max-[700px]:flex-wrap @max-[700px]:items-center @max-[700px]:gap-x-3 @max-[700px]:gap-y-2 @max-[700px]:py-2"
              :data-user="user.username"
            >
              <!-- Wider than a phone the name keeps 12 px clear of the role dropdown beside it, and a long name wraps
                   (overflow-wrap: anywhere, which lets the table narrow its column) rather than pressing the role column:
                   at its hyphens or spaces first, inside a word only when one word is wider than the column. On a phone the name has the row's whole width: a long name wraps at its hyphens or spaces,
                   and inside a word only when one word is wider than the line (overflow-wrap: break-word, min-width 0
                   so the row cannot be widened by it). -->
              <td role="cell" class="py-1 pr-3 @min-[700px]:wrap-anywhere @max-[700px]:min-w-0 @max-[700px]:basis-full @max-[700px]:wrap-break-word">
                {{ user.username }}
              </td>
              <td role="cell" class="py-1 @min-[700px]:pr-3">
                <!-- At every width the dropdown is as wide as its longest role (w-auto, set for each side of the phone
                     break so it wins over the field's own w-full), so neither a phone's row nor a long name beside it can
                     squeeze a role unreadable. -->
                <NativeSelect
                  class="@max-[700px]:w-auto @min-[700px]:w-auto"
                  :model-value="user.role"
                  :options="roleOptions"
                  :aria-label="t('accounts.roleOf', { name: user.username })"
                  @update:model-value="role => change(user, { role: role as Role })"
                />
              </td>
              <td role="cell" class="py-1 @min-[700px]:pr-3">
                <!-- On a phone, the label around the box is its 44 px tap target, and it shows the column's word. The box's
                     name starts with that same word and names the person; whether it is ticked says on or off. -->
                <label class="inline-flex cursor-pointer items-center @max-[700px]:min-h-11 @max-[700px]:min-w-11 @max-[700px]:gap-2">
                  <input
                    type="checkbox"
                    class="size-4"
                    :checked="user.active"
                    :aria-label="t('accounts.activeOf', { name: user.username })"
                    @change="change(user, { active: !user.active })"
                  >
                  <span class="hidden @max-[700px]:inline">{{ t('accounts.active') }}</span>
                </label>
              </td>
              <td role="cell" class="flex gap-2 py-1 @max-[700px]:basis-full @max-[700px]:flex-wrap @max-[700px]:gap-y-1">
                <span class="hidden text-label text-muted-foreground @max-[700px]:block @max-[700px]:basis-full" aria-hidden="true">{{ t('signIn.password') }}</span>
                <Input
                  v-model="passwords[user.id]"
                  class="@max-[700px]:min-w-36 @max-[700px]:flex-1"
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
