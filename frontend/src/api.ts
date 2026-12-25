// Every call the page makes to the backend, in one place. backend/tests/test_no_orphans.py reads this file and checks
// that each route has a caller here and each call here has a route: write each call as call('METHOD', '/api/...').

export type Role = 'reader' | 'creator' | 'poweruser' | 'admin'
export type Units = 'us' | 'metric'
export type Lang = 'en' | 'es'

/** `demo` is true on the public demo only (EMBROIDERY_DEMO=1); the backend leaves it out otherwise. */
export interface Me { mode: 'solo' | 'team', signed_in: boolean, username?: string, role?: Role, demo?: boolean }

export interface SettingMeta {
  group: string
  value: unknown
  unit: string
  kind: 'number' | 'choice' | 'bool'
  min?: number
  max?: number
  choices?: string[]
  optional?: boolean
  integer?: boolean
  source: string
  estimated?: boolean
  note?: string
}

export interface ListRow { id: string, name: string, [field: string]: string | number }
export interface Lists { thread_items: ListRow[], hoops: ListRow[], machines: ListRow[], bobbins: ListRow[] }

export interface Labels {
  settings: Record<string, string>
  words: Record<string, string>
  warnings: Record<string, string>
  sources: Record<string, string>
  units: Record<string, string>
  notes: Record<string, string>
  choices: Record<string, string>
  /** The seed file's shipped list names in this language; a name a person typed is not here and stays as written. */
  lists: Record<string, string>
}

export interface Settings {
  version: number
  saved_by: string
  saved_by_code: string | null
  saved_at: string
  settings: Record<string, SettingMeta>
  lists: Lists
  read_only: boolean
  shows_costs: boolean
  source_tags: string[]
  legal_max_hours: number
  labels: Record<Lang, Labels>
}

export interface ColorRow { stitches: string, thread_item_id: string }

/** What the backend read from a logo's DST file (backend/app/designfile.py). The DST records carry no thread colors,
 * only the stops where the machine changes color, so colors counts the blocks of stitches between those stops. */
export interface DesignFile {
  name: string
  format: 'DST'
  stitches: number
  colors: number
  trims: number
  width_mm: number
  height_mm: number
  stitches_per_color: number[]
}

/** A color region of a logo's picture, measured in pixels (backend/app/picture.py), with the type the person picked
 * for it, or 'auto' to let its average stroke width decide. */
export type RegionType = 'auto' | 'fill' | 'satin' | 'line' | 'ignore'
export interface PictureRegion {
  color: string
  pixels: number
  edges: number
  type: RegionType
}

/** What the backend read from a logo's picture, plus the size the person typed for one of its sides, in mm. The
 * picture itself is not kept: these fields travel back with a run, and the picture does not. */
export interface Picture {
  name: string
  format: 'PNG' | 'JPEG'
  /** The logo's artwork, trimmed of any margin, at the size it was measured. */
  width_px: number
  height_px: number
  source_width_px: number
  source_height_px: number
  /** The artwork in the picture's own pixels. */
  artwork_width_px: number
  artwork_height_px: number
  background: string
  regions: PictureRegion[]
  size_side: 'width' | 'height'
  size_mm: number | null
}

/** A stroke near a width limit is counted partly as each type: a running line to a satin, or a satin to a fill. */
export type BlendType = 'line_satin' | 'satin_fill'
export type AutoType = Exclude<RegionType, 'auto' | 'ignore'> | BlendType

export interface EstimatedRegion extends PictureRegion {
  area_mm2: number
  outline_mm: number
  stroke_mm: number
  auto_type: AutoType
  /** A blend's share of the wider type, 0 to 1; null for a single type. */
  share: number | null
  used_type: AutoType | 'ignore'
  low: number
  high: number
}

/** The stitch range for a picture at its typed size: its middle fills the stitch count, its regions the colors. */
export interface PictureEstimate {
  scale_mm_per_px: number
  width_mm: number
  height_mm: number
  /** Where each blend begins and ends, in mm of stroke width. */
  bands: Record<BlendType, [number, number]>
  regions: EstimatedRegion[]
  low: number
  high: number
  middle: number
  colors: number
}

// Numbers travel as the text the person typed; the backend checks them and names the field it refuses.
export interface Inputs {
  // What the numbers are for (owner, Dec 22): optional text the reports repeat, never calculated with.
  product: string
  description: string
  stitches: string
  colors: string
  trims: string
  logos: string
  pieces_per_hoop: string
  quantity: string
  hoop_id: string
  layers: string
  topping: boolean
  thread_item_id: string
  machine_id: string
  bobbin_id: string
  compare_heads: string
  bobbin_stitches: string
  heads_per_operator: string
  due_date: string
  stitches_per_color?: ColorRow[]
  design_file?: DesignFile
  picture?: Picture
}

export interface Shown {
  columns: string[]
  rows: string[][]
  settings_columns: string[]
  settings: string[][]
  warnings: string[][]
  head_title: string
  head_columns: string[]
  heads: string[][]
  /** "not recorded" for a result saved before heads were compared; empty otherwise. */
  heads_note: string
}

export interface ResultView {
  id: number
  name: string
  run_by: string
  run_at: string
  settings_version: number
  inputs: Record<string, unknown>
  output: Record<string, any>
  one_run_changes: Record<string, unknown>
  shows_costs: boolean
  /** True when a public demo visitor made this run (the backend reads it from the stored row); left out otherwise. */
  on_demo?: boolean
  // The settings this result used, each marked when it was changed for this run only or is still an estimate.
  settings?: { name: string, one_run: boolean, estimated: boolean }[]
  shown?: Shown
  math?: MathStepView[]
  lists?: Lists
}

export interface FormulaPart { type: 'text' | 'name' | 'number', text: string }
export interface FormulaView { code: string, formula: FormulaPart[], values: FormulaPart[], unit: string, value: number }
// note: a line for a part of the step the result did not record (its shift length, when saved before Dec 20).
export interface MathStepView { key: string, title: string, result: string, formulas: FormulaView[], note?: string }

export type RunBody = { name: string, inputs: Partial<Inputs>, one_run?: Record<string, unknown> }

export interface ResultRow {
  id: number
  name: string
  run_by: string
  run_at: string
  settings_version: number
  quantity: number
  stitches: number
  one_run: boolean
}

/** A settings version: a person's name and note as written, or the app's own as codes the page reads in its language. */
export interface Version { version: number, saved_by: string, saved_by_code: string | null, saved_at: string, note: string, note_code: string | null }
export interface Account { id: number, username: string, role: Role, active: boolean }

/** A refusal from the backend: its status and the detail it sent, such as {error: 'required', field: 'quantity'}. */
export class ApiError extends Error {
  constructor(public status: number, public detail: { error?: string, field?: string, params?: Record<string, unknown> }) {
    super(detail.error ?? `HTTP ${status}`)
  }
}

// A file goes as it is, as the request body; anything else goes as JSON.
async function call<T>(method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE', path: string, body?: unknown): Promise<T> {
  const raw = body instanceof Blob
  const response = await fetch(path, {
    method,
    headers: body === undefined ? {} : { 'Content-Type': raw ? 'application/octet-stream' : 'application/json' },
    body: body === undefined ? undefined : raw ? body : JSON.stringify(body),
    credentials: 'same-origin',
  })
  let answer: any = null
  try {
    answer = await response.json()
  }
  catch {
    // An empty or non-JSON answer: the status below decides.
  }
  if (!response.ok)
    throw new ApiError(response.status, answer?.detail ?? {})
  return answer as T
}

/** An address for a link, such as a download; the browser fetches it with the same sign-in cookie. */
function link(_method: 'GET', path: string, query: Record<string, string>) {
  return `${path}?${new URLSearchParams(query)}`
}

export const api = {
  me: () => call<Me>('GET', '/api/me'),
  signIn: (username: string, password: string) => call<Me>('POST', '/api/session', { username, password }),
  signOut: () => call<{ signed_in: false }>('DELETE', '/api/session'),
  setMode: (mode: 'solo' | 'team', username?: string, password?: string) =>
    call<{ mode: string }>('POST', '/api/mode', { mode, username, password }),
  settings: () => call<Settings>('GET', '/api/settings'),
  saveSettings: (body: { settings?: Record<string, unknown>, sources?: Record<string, string>, notes?: Record<string, string>, lists?: Lists, note?: string }) =>
    call<{ version: number, changed: boolean }>('PUT', '/api/settings', body),
  versions: () => call<Version[]>('GET', '/api/settings/versions'),
  calculate: (body: RunBody, lang: Lang, units: Units) =>
    call<ResultView>('POST', `/api/calculate?${new URLSearchParams({ lang, units })}`, body),
  preview: (body: RunBody, lang: Lang, units: Units) =>
    call<ResultView>('POST', `/api/preview?${new URLSearchParams({ lang, units })}`, body),
  readDesignFile: (file: File) =>
    call<DesignFile>('POST', `/api/design-file?${new URLSearchParams({ name: file.name })}`, file),
  readPicture: (file: File) =>
    call<Picture>('POST', `/api/picture?${new URLSearchParams({ name: file.name })}`, file),
  estimatePicture: (body: { picture: Picture, one_run: Record<string, unknown> }) =>
    call<PictureEstimate>('POST', '/api/picture/estimate', body),
  lastInputs: () => call<{ inputs: Partial<Inputs> | null, picture_outdated: boolean }>('GET', '/api/last-inputs'),
  results: () => call<ResultRow[]>('GET', '/api/results'),
  result: (id: number, lang: Lang, units: Units) =>
    call<ResultView>('GET', `/api/results/${id}?${new URLSearchParams({ lang, units })}`),
  exportLink: (id: number, fmt: 'csv' | 'xlsx' | 'pdf' | 'json', query: Record<string, string>) =>
    link('GET', `/api/results/${id}/export/${fmt}`, query),
  users: () => call<Account[]>('GET', '/api/users'),
  addUser: (username: string, password: string, role: Role) => call<Account>('POST', '/api/users', { username, password, role }),
  changeUser: (id: number, change: { role?: Role, active?: boolean, password?: string }) =>
    call<Account>('PATCH', `/api/users/${id}`, change),
}
