import type { Lists } from '@/api'
import { sampleStandIn } from '@/lib/embroidery'

// Words the screens read from stored codes and stamps, kept here so the page's own wording is tested as the page uses
// it: SettingsScreen (who saved a version and its note), CalculateScreen (the sample's note) and the result screens
// (when a result was run).

type Translate = (key: string, params?: Record<string, unknown>) => string

/** Who saved a settings version: the app's own code in the page's language, solo mode's one user as this computer,
 * a person's name as written. */
export function versionBy(v: { saved_by: string, saved_by_code: string | null }, t: Translate): string {
  if (v.saved_by_code)
    return t(`settings.by.${v.saved_by_code}`)
  return v.saved_by === 'solo' ? t('settings.by.solo') : v.saved_by
}

/** A settings version's note: the app's own code in the page's language, a person's words as written. */
export function versionNote(v: { note: string, note_code: string | null }, t: Translate): string {
  return v.note_code ? t(`settings.notes.${v.note_code}`) : v.note
}

/** The sample's note: where the sample comes from, and, on a machine list with no 21-head machine, the machine it
 * runs on instead (named in the page's language); no machine is added to the list. The quick answer screen's note
 * (`words` 'simple') also names its made-up due date. */
export function sampleSourceLine(lists: Lists, t: Translate, listWord: (name: unknown) => string, words = 'job'): string {
  const standIn = sampleStandIn(lists)
  return standIn ? t(`${words}.sampleSourceNoMachine`, { machine: listWord(standIn.name) }) : t(`${words}.sampleSource`)
}

/** A time the API returns (ISO 8601 with its UTC offset) in this computer's own time zone, or in `timeZone`. */
export function localStamp(iso: string, locale: string, timeZone?: string): string {
  return new Date(iso).toLocaleString(locale, timeZone ? { timeZone } : undefined)
}
