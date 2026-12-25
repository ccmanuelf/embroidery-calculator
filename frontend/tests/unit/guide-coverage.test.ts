import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { guideParts, parseGuide } from '@/guide/parse'
import en from '@/locales/en.json'
import es from '@/locales/es.json'

// The guide covers every part of the app (owner, Dec 24): every tab the app shows has its own sections, in both
// languages, and the on-screen names of its controls appear in bold as the page writes them. What fails here: a tab
// added to App.vue without its sections, a setting added to labels.SETTINGS without its name in bold, and a control
// listed in NAMED whose words the guide does not give in bold. A new control is checked once its key is added to NAMED.
const guides = { en, es } as const
const guide = (lang: 'en' | 'es') => readFileSync(resolve(process.cwd(), `src/guide/${lang}.md`), 'utf8')
const headings = (lang: 'en' | 'es') => parseGuide(guide(lang)).flatMap(block => (block.kind === 'heading' ? [block.text] : []))
const bold = (lang: 'en' | 'es') => new Set(parseGuide(guide(lang)).flatMap(block => (block.kind === 'paragraph' ? block.parts.filter(p => p.bold).map(p => p.text) : [])))
const pick = (messages: object, path: string): string => path.split('.').reduce<any>((at, key) => at[key], messages)

// Every setting's on-screen name, as the backend's labels give it to the Settings and lists page, in each language.
const labels = readFileSync(resolve(process.cwd(), '../backend/app/labels.py'), 'utf8')
const settingsBlock = labels.slice(labels.indexOf('\nSETTINGS = {'), labels.indexOf('\n}\n', labels.indexOf('\nSETTINGS = {')))
const settingNames = (lang: 'en' | 'es') => [...settingsBlock.split(`"${lang}": {`)[1].split('\n    },')[0].matchAll(/"\w+": "([^"]+)"/g)].map(m => m[1])

// Each tab of App.vue and the guide sections that explain it, by the heading's place in the English and Spanish guides.
const SECTIONS: Record<string, { en: string[], es: string[] }> = {
  simple: { en: ['Will we make the date?', 'Quick answer: the sample and what it keeps'], es: ['¿Llegamos a la fecha?', 'Respuesta rápida: la muestra y lo que guarda'] },
  calculate: {
    en: ['Start from the sample order', 'Enter a job', 'Stitches per color', 'Read a DST file', 'Estimate from a picture', 'The picture\'s color regions', 'Save the result', 'Settings for this run only', 'Read the answer'],
    es: ['Empiece con la orden de muestra', 'Escriba una orden', 'Puntadas por color', 'Lea un archivo DST', 'Estime desde una imagen', 'Las regiones de color de la imagen', 'Guarde el resultado', 'Configuración solo para este cálculo', 'Lea la respuesta'],
  },
  results: { en: ['Saved results', 'Exports and the hand-off file'], es: ['Resultados guardados', 'Exportaciones y el archivo de entrega'] },
  settings: { en: ['Every value you can change', 'Change settings and lists', 'Settings versions and change notes'], es: ['Todo valor que puede cambiar', 'Cambie ajustes y listas', 'Versiones de ajustes y notas de cambio'] },
  accounts: { en: ['Accounts and roles', 'Manage people and the mode', 'Sign in and sign out'], es: ['Cuentas y roles', 'Administre las personas y el modo', 'Inicie y cierre sesión'] },
  guide: { en: ['Who this guide is for', 'The tabs'], es: ['Para quién es esta guía', 'Las pestañas'] },
}

// The page's own words, by their locale keys, that the guide names in bold: each tab, and each control, field, switch
// and message of the screens. A key whose words take a number or a name ({n}) is named by its words before it.
const NAMED = [
  'tabs.simple', 'tabs.calculate', 'tabs.results', 'tabs.settings', 'tabs.accounts', 'tabs.guide',
  'who.solo', 'who.demo', 'demo.line', 'demo.sent', 'settings.demoReadOnly', 'who.signOut', 'shell.apiConnected', 'shell.apiUnreachable', 'shell.dark', 'shell.motion', 'units.usShort', 'units.metricShort',
  'simple.question', 'simple.heads', 'simple.dueStep', 'simple.dueIn.1', 'simple.dueIn.3', 'simple.dueIn.7', 'simple.dueIn.14', 'simple.dueIn.28',
  'simple.pickDate', 'simple.label', 'simple.tileHead', 'simple.tileWeek', 'simple.dueFact', 'simple.available', 'simple.how', 'simple.hide',
  'simple.uses', 'simple.steps', 'simple.filled', 'simple.sampleBack',
  'job.title', 'job.logoTitle', 'job.orderTitle', 'job.floorTitle', 'job.hoopingLead', 'job.stitches', 'job.colors', 'job.trims', 'job.logos',
  'job.threadItem', 'job.perColor', 'job.product', 'job.description', 'job.quantity', 'job.dueDate', 'job.machine', 'job.headsPerOperator',
  'job.piecesPerHoop', 'job.compareHeads', 'job.bobbinStitches', 'job.hoop', 'job.bobbin', 'job.layers', 'job.topping', 'job.addColor',
  'job.colorStitches', 'job.colorItem', 'job.startOwn', 'job.loadSample', 'job.clear', 'job.clearQuestion', 'job.keepEditing', 'job.run',
  'job.savedButton', 'job.name', 'job.oneRun', 'job.oneRunPick', 'job.oneRunAdd', 'job.readerNote',
  'job.file.pick', 'job.file.again', 'job.picture.pick', 'job.picture.again', 'job.picture.regionsTitle', 'job.picture.color',
  'job.picture.area', 'job.picture.stroke', 'job.picture.countedAs', 'job.picture.stitches', 'job.picture.types.fill',
  'job.picture.types.satin', 'job.picture.types.line', 'job.picture.types.ignore',
  'calc.guide.name', 'calc.guide.short', 'calc.guide.on', 'calc.guide.off', 'calc.undo',
  'defaults.title', 'materials.locked', 'result.settingsUsed', 'result.exports', 'result.language', 'result.purpose', 'result.bom', 'result.crp',
  'result.handoff', 'result.fromFile', 'result.fromPicture', 'result.typedOverFile', 'result.typedOverPicture',
  'results.addOnly', 'results.demoAddOnly', 'settings.by.demo', 'results.name', 'results.runBy', 'results.runAt', 'results.version', 'results.quantity', 'results.stitches',
  'results.oneRun', 'results.yes', 'grid.noRows',
  'settings.source', 'settings.estimated', 'settings.lists', 'settings.listNames.thread_items', 'settings.listNames.hoops',
  'settings.listNames.machines', 'settings.listNames.bobbins', 'settings.note', 'settings.save', 'settings.nothingChanged',
  'settings.readOnly', 'settings.versions', 'settings.by.seed', 'settings.by.upgrade', 'settings.by.solo',
  'settings.groups.thread', 'settings.groups.stabilizer', 'settings.groups.topping', 'settings.groups.machine', 'settings.groups.operator',
  'settings.groups.capacity', 'settings.groups.picture',
  'accounts.mode', 'accounts.soloMode', 'accounts.teamMode', 'accounts.firstAdmin', 'accounts.toTeam', 'accounts.toSolo', 'accounts.users',
  'accounts.add', 'accounts.role', 'accounts.active', 'accounts.setPassword', 'signIn.title', 'signIn.username', 'signIn.password',
  'errors.too_many_tries', 'errors.wrong_sign_in', 'simple.empty', 'answer.empty', 'answer.product', 'answer.timeTitle',
  'answer.peopleTitle', 'materials.title', 'calc.seeTheMath', 'calc.fold.show', 'calc.fold.hide', 'calc.fold.showMath',
  'calc.fold.hideMath', 'result.warnings', 'job.file.reading', 'job.picture.reading',
]
// A key whose words take a number or a name is matched by its words before the placeholder; every other key exactly.
const message = (lang: 'en' | 'es', key: string) => pick(guides[lang], key).split(' | ')[0]
const words = (lang: 'en' | 'es', key: string) => message(lang, key).split('{')[0].trim()
const named = (lang: 'en' | 'es', key: string, bolds: Set<string>) => (message(lang, key).includes('{')
  ? [...bolds].some(text => text.startsWith(words(lang, key)))
  : bolds.has(words(lang, key)))

describe('the guide covers every part of the app', () => {
  it('has the sections of every tab the app shows, and no tab without them', () => {
    const app = readFileSync(resolve(process.cwd(), 'src/App.vue'), 'utf8')
    const tabs = [...app.matchAll(/<TabsTrigger[^>]*value="(\w+)"/g)].map(m => m[1])
    expect(tabs.sort()).toEqual(Object.keys(SECTIONS).sort())
    for (const lang of ['en', 'es'] as const) {
      const shown = headings(lang)
      for (const sections of Object.values(SECTIONS))
        expect(sections[lang].filter(h => !shown.includes(h)), lang).toEqual([])
      // The two guides have the same number of sections.
      expect(shown.length).toBe(headings('en').length)
    }
    // Each heading named above sits at the same place in both guides, so the sections come in the same order.
    for (const sections of Object.values(SECTIONS))
      expect(sections.es.map(h => headings('es').indexOf(h))).toEqual(sections.en.map(h => headings('en').indexOf(h)))
  })

  for (const lang of ['en', 'es'] as const) {
    it(`in ${lang}, names every tab and control in bold, as the page writes it`, () => {
      const bolds = bold(lang)
      const missing = NAMED.filter(key => !named(lang, key, bolds))
      expect(missing).toEqual([])
    })

    it(`in ${lang}, names every setting in bold, as Settings and lists writes it`, () => {
      const bolds = bold(lang)
      // The parser found the whole list (49 settings on Dec 24), not an empty or cut one.
      expect(settingNames(lang).length).toBeGreaterThanOrEqual(49)
      expect(settingNames(lang).filter(name => !bolds.has(name))).toEqual([])
    })

    // The owner's friend looked for the DST file and the picture on the first screen: the Quick answer's section says
    // they are on the Calculate tab, and how to get there.
    it(`in ${lang}, says on the Quick answer that the DST file and the picture are on the Calculate tab`, () => {
      const blocks = parseGuide(guide(lang))
      const start = blocks.findIndex(b => b.kind === 'heading' && b.text === SECTIONS.simple[lang][0])
      const end = blocks.findIndex((b, i) => i > start && b.kind === 'heading')
      const section = blocks.slice(start, end).flatMap(b => (b.kind === 'paragraph' ? [b.parts.filter(p => p.bold).map(p => p.text)] : []))
      const pointer = section.find(names => names.includes(pick(guides[lang], 'job.file.pick')) && names.includes(pick(guides[lang], 'job.picture.pick')))
      expect(pointer).toBeDefined()
      expect(pointer).toContain(pick(guides[lang], 'tabs.calculate'))
      expect(pointer).toContain(pick(guides[lang], 'simple.how'))
      expect(pointer).toContain(pick(guides[lang], 'simple.planner').split(':')[0])
    })
  }
})

describe('the guide\'s bold names', () => {
  it('split a paragraph into plain words and bold names', () => {
    expect(guideParts('Press **Save result** to keep it.')).toEqual([
      { text: 'Press ', bold: false },
      { text: 'Save result', bold: true },
      { text: ' to keep it.', bold: false },
    ])
  })

  it('show no asterisks in a paragraph\'s text', () => {
    for (const lang of ['en', 'es'] as const) {
      for (const block of parseGuide(guide(lang))) {
        if (block.kind === 'paragraph')
          expect(block.text).not.toContain('**')
      }
    }
  })
})
