<script setup lang="ts">
import { IconRuler2 } from '@tabler/icons-vue'
import { computed, nextTick, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api } from '@/api'
import AppShell from '@/components/shared/AppShell.vue'
import DemoLine from '@/components/shared/DemoLine.vue'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import AccountsScreen from '@/screens/AccountsScreen.vue'
import CalculateScreen from '@/screens/CalculateScreen.vue'
import GuideScreen from '@/screens/GuideScreen.vue'
import ResultPanel from '@/screens/ResultPanel.vue'
import ResultsScreen from '@/screens/ResultsScreen.vue'
import SettingsScreen from '@/screens/SettingsScreen.vue'
import SignInScreen from '@/screens/SignInScreen.vue'
import SimpleScreen from '@/screens/SimpleScreen.vue'
import { errorText, loadMe, onDemo, setUnits, showsAccounts, store } from '@/store'

const { t } = useI18n()
// The quick answer is the first screen for every role (owner, Dec 23); the full planner is the Calculate tab.
const tab = ref('simple')
const failed = ref('')

const metric = computed(() => store.units === 'metric')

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
  tab.value = 'simple'
  await start()
}

// "Open the full planner" on the quick answer: the Calculate tab, filled with that order, from its top.
async function openPlanner() {
  tab.value = 'calculate'
  await nextTick()
  window.scrollTo({ top: 0 })
}

function openResult(id: number) {
  store.resultId = id
}

onMounted(start)
</script>

<template>
  <AppShell :subtitle="t('app.subtitle')">
    <template #controls>
      <div class="seg" role="group" :aria-label="t('units.label')">
        <button type="button" :aria-pressed="!metric" :aria-label="t('units.us')" @click="setUnits('us')">
          <IconRuler2 class="ic @max-[700px]:hidden" aria-hidden="true" /><span class="@max-[700px]:hidden">{{ t('units.usShort') }}</span><span class="@min-[701px]:hidden">{{ t('units.usTiny') }}</span>
        </button>
        <button type="button" :aria-pressed="metric" :aria-label="t('units.metric')" @click="setUnits('metric')">
          <span class="@max-[700px]:hidden">{{ t('units.metricShort') }}</span><span class="@min-[701px]:hidden">{{ t('units.metricTiny') }}</span>
        </button>
      </div>
    </template>
    <DemoLine />
    <p v-if="failed" role="alert" class="shell-wrap pt-5 text-destructive">
      {{ failed }}
    </p>
    <SignInScreen v-else-if="store.me && !store.me.signed_in" class="shell-wrap pt-5" @signed-in="start" />
    <div v-else-if="store.me && store.settings">
      <Tabs v-model="tab">
        <div class="shell-wrap tabbar">
          <TabsList class="max-w-full flex-wrap justify-start group-data-horizontal/tabs:h-auto">
            <TabsTrigger value="simple">{{ t('tabs.simple') }}</TabsTrigger>
            <TabsTrigger value="calculate">{{ t('tabs.calculate') }}</TabsTrigger>
            <TabsTrigger value="results">{{ t('tabs.results') }}</TabsTrigger>
            <TabsTrigger value="settings">{{ t('tabs.settings') }}</TabsTrigger>
            <TabsTrigger v-if="showsAccounts()" value="accounts">{{ t('tabs.accounts') }}</TabsTrigger>
            <TabsTrigger value="guide">{{ t('tabs.guide') }}</TabsTrigger>
          </TabsList>
          <span class="who" data-testid="who">
            {{ onDemo() ? t('who.demo') : store.me.mode === 'solo' ? t('who.solo') : t('who.signedInAs', { name: store.me.username, role: t(`roles.${store.me.role}`) }) }}
          </span>
          <button v-if="store.me.mode === 'team'" type="button" class="obtn" @click="signOut">{{ t('who.signOut') }}</button>
        </div>
        <TabsContent value="simple">
          <SimpleScreen @open-planner="openPlanner" />
        </TabsContent>
        <TabsContent value="calculate">
          <CalculateScreen />
        </TabsContent>
        <TabsContent value="results">
          <div class="shell-wrap pt-5">
            <ResultsScreen @open="openResult" />
          </div>
          <ResultPanel v-if="store.resultId !== null" :id="store.resultId" />
        </TabsContent>
        <TabsContent value="settings">
          <div class="shell-wrap pt-5"><SettingsScreen /></div>
        </TabsContent>
        <TabsContent v-if="showsAccounts()" value="accounts">
          <div class="shell-wrap pt-5"><AccountsScreen @mode-changed="start" /></div>
        </TabsContent>
        <TabsContent value="guide">
          <div class="shell-wrap pt-5"><GuideScreen /></div>
        </TabsContent>
      </Tabs>
    </div>
    <template #footer>
      {{ t('app.footer') }}
    </template>
  </AppShell>
</template>

<style scoped>
.tabbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; padding-top: 14px; }
.who { margin-left: auto; font-size: 14px; color: var(--muted-foreground); }
/* On a phone each tab is a 44 px tap target. */
@container (max-width: 700px) {
  .tabbar :deep([data-slot="tabs-trigger"]) { min-height: 44px; padding-inline: 10px; }
}
</style>
