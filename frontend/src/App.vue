<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import AppShell from '@/components/shared/AppShell.vue'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import AccountsScreen from '@/screens/AccountsScreen.vue'
import CalculateScreen from '@/screens/CalculateScreen.vue'
import GuideScreen from '@/screens/GuideScreen.vue'
import ResultsScreen from '@/screens/ResultsScreen.vue'
import SettingsScreen from '@/screens/SettingsScreen.vue'
import SignInScreen from '@/screens/SignInScreen.vue'
import { atLeast, errorText, loadMe, setUnits, store } from '@/store'

const { t } = useI18n()
const tab = ref('calculate')
const failed = ref('')

const units = computed({
  get: () => store.units,
  set: (value) => {
    if (value === 'us' || value === 'metric')
      setUnits(value)
  },
})

async function start() {
  failed.value = ''
  try {
    await loadMe()
  }
  catch (error) {
    failed.value = errorText(error)
  }
}

async function signOut() {
  await api.signOut()
  tab.value = 'calculate'
  await start()
}

function openResult(id: number) {
  store.resultId = id
  tab.value = 'calculate'
}

onMounted(start)
</script>

<template>
  <AppShell>
    <p v-if="failed" role="alert" class="text-destructive">
      {{ failed }}
    </p>
    <SignInScreen v-else-if="store.me && !store.me.signed_in" @signed-in="start" />
    <div v-else-if="store.me && store.settings" class="flex flex-col gap-3">
      <div class="flex flex-wrap items-center gap-3 text-body-compact text-muted-foreground">
        <span data-testid="who">
          {{ store.me.mode === 'solo' ? t('who.solo') : t('who.signedInAs', { name: store.me.username, role: t(`roles.${store.me.role}`) }) }}
        </span>
        <Button v-if="store.me.mode === 'team'" variant="ghost" size="sm" @click="signOut">
          {{ t('who.signOut') }}
        </Button>
        <div class="ml-auto flex items-center gap-2">
          <span id="units-label">{{ t('units.label') }}</span>
          <ToggleGroup v-model="units" type="single" variant="outline" size="sm" aria-labelledby="units-label">
            <ToggleGroupItem value="us">
              {{ t('units.us') }}
            </ToggleGroupItem>
            <ToggleGroupItem value="metric">
              {{ t('units.metric') }}
            </ToggleGroupItem>
          </ToggleGroup>
        </div>
      </div>
      <Tabs v-model="tab">
        <TabsList class="max-w-full flex-wrap justify-start group-data-horizontal/tabs:h-auto">
          <TabsTrigger value="calculate">
            {{ t('tabs.calculate') }}
          </TabsTrigger>
          <TabsTrigger value="results">
            {{ t('tabs.results') }}
          </TabsTrigger>
          <TabsTrigger value="settings">
            {{ t('tabs.settings') }}
          </TabsTrigger>
          <TabsTrigger v-if="atLeast('admin')" value="accounts">
            {{ t('tabs.accounts') }}
          </TabsTrigger>
          <TabsTrigger value="guide">
            {{ t('tabs.guide') }}
          </TabsTrigger>
        </TabsList>
        <TabsContent value="calculate">
          <CalculateScreen />
        </TabsContent>
        <TabsContent value="results">
          <ResultsScreen @open="openResult" />
        </TabsContent>
        <TabsContent value="settings">
          <SettingsScreen />
        </TabsContent>
        <TabsContent v-if="atLeast('admin')" value="accounts">
          <AccountsScreen @mode-changed="start" />
        </TabsContent>
        <TabsContent value="guide">
          <GuideScreen />
        </TabsContent>
      </Tabs>
    </div>
  </AppShell>
</template>
