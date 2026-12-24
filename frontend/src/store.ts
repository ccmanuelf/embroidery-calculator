import type { Me, Role, Settings, Units } from '@/api'
import { reactive } from 'vue'
import { api, ApiError } from '@/api'
import { i18n } from '@/i18n'

const UNITS_KEY = 'units'
const RANK: Record<Role, number> = { reader: 1, creator: 2, poweruser: 3, admin: 4 }

function savedUnits(): Units {
  try {
    return localStorage.getItem(UNITS_KEY) === 'metric' ? 'metric' : 'us'
  }
  catch {
    return 'us'
  }
}

// What the whole page shares: who is signed in, the current settings and lists, and the unit switch.
export const store = reactive({
  me: null as Me | null,
  settings: null as Settings | null,
  units: savedUnits(),
  // The result the Calculate tab shows, and the one the Saved results tab opened.
  resultId: null as number | null,
})

export function setUnits(units: Units) {
  store.units = units
  try {
    localStorage.setItem(UNITS_KEY, units)
  }
  catch {
    // Storage can be blocked; the switch still works for this visit.
  }
}

/** The caller's role: Admin in solo use, the account's role in team use. */
export function role(): Role | null {
  if (!store.me?.signed_in)
    return null
  return store.me.role ?? null
}

export function atLeast(wanted: Role): boolean {
  const mine = role()
  return mine !== null && RANK[mine] >= RANK[wanted]
}

/** True on the public demo: every visitor its own PowerUser, nothing shared saved, no accounts. */
export function onDemo(): boolean {
  return store.me?.demo === true
}

/** The Accounts tab, with the solo/team switch: Admin only, and never on the public demo, where nobody can lock the
 * app. */
export function showsAccounts(): boolean {
  return atLeast('admin') && !onDemo()
}

export async function loadMe() {
  store.me = await api.me()
  store.settings = store.me.signed_in ? await api.settings() : null
}

export async function loadSettings() {
  store.settings = await api.settings()
}

const JOB_FIELDS: Record<string, string> = {
  product: 'job.product',
  description: 'job.description',
  stitches: 'job.stitches',
  colors: 'job.colors',
  trims: 'job.trims',
  logos: 'job.logos',
  pieces_per_hoop: 'job.piecesPerHoop',
  quantity: 'job.quantity',
  hoop_id: 'job.hoop',
  layers: 'job.layers',
  topping: 'job.topping',
  thread_item_id: 'job.threadItem',
  machine_id: 'job.machine',
  bobbin_id: 'job.bobbin',
  compare_heads: 'job.compareHeads',
  heads_per_operator: 'job.headsPerOperator',
  due_date: 'job.dueDate',
  stitches_per_color: 'job.perColor',
  design_file: 'job.file.field',
  picture: 'job.picture.field',
  username: 'signIn.username',
  password: 'signIn.password',
  role: 'accounts.role',
}

/** The name a person reads for a field the backend named, such as 'quantity' or 'machines.1.heads'. */
export function fieldName(field: string | undefined): string {
  if (!field)
    return ''
  const { t, locale } = i18n.global
  const lang = locale.value as 'en' | 'es'
  const settingWords = store.settings?.labels[lang].settings ?? {}
  if (settingWords[field])
    return settingWords[field]
  if (JOB_FIELDS[field])
    return t(JOB_FIELDS[field])
  const color = /^stitches_per_color\.(\d+)\./.exec(field)
  if (color)
    return t('job.colorRow', { n: color[1] })
  const row = /^(\w+)\.(\d+)(?:\.(\w+))?$/.exec(field)
  if (row) {
    const list = t(`settings.listNames.${row[1]}`)
    const column = row[3] ? `, ${t(`settings.fields.${row[3]}`)}` : ''
    return `${list} ${row[2]}${column}`
  }
  return field
}

/** A setting's name with its unit in brackets, in the reader's language, as Settings and lists writes it. A setting
 * with no unit gets no brackets. */
export function settingLabel(key: string): string {
  const unit = store.settings?.settings[key]?.unit
  if (!unit)
    return fieldName(key)
  const lang = i18n.global.locale.value as 'en' | 'es'
  const units = store.settings?.labels[lang].units ?? {}
  return `${fieldName(key)} (${units[unit] ?? unit})`
}

/** A choice setting's value as Settings and lists names it, in the reader's language, such as 'lb' as "pounds". */
export function choiceLabel(value: string): string {
  const lang = i18n.global.locale.value as 'en' | 'es'
  return store.settings?.labels[lang].choices[value] ?? value
}

/** A refusal in the reader's language, with the field named the way the page names it; `names` gives a screen's own
 * name for a field where it differs from the Calculate tab's. */
export function errorText(error: unknown, names: Record<string, string> = {}): string {
  const { t, te } = i18n.global
  if (!(error instanceof ApiError))
    return t('errors.offline')
  const code = error.detail.error ?? ''
  const params: Record<string, unknown> = { ...(error.detail.params ?? {}) }
  if (Array.isArray(params.choices))
    params.choices = params.choices.join(', ')
  params.field = names[error.detail.field ?? ''] ?? fieldName(error.detail.field)
  // A fault in a row's code names the row by its name, as the list shows it (a shipped name in the page's language),
  // since the code itself is not on the page (sweep, Dec 23)
  if (typeof params.row === 'string' && params.row) {
    const lang = i18n.global.locale.value as 'en' | 'es'
    const row = store.settings?.labels[lang].lists?.[params.row] ?? params.row
    params.field = `${params.field} (${row})`
  }
  return te(`errors.${code}`) ? t(`errors.${code}`, params) : t('errors.unknown', { status: error.status })
}
