// @vitest-environment node
// This test reads files and needs no DOM. Under jsdom, Vite rewrites new URL('...', import.meta.url) as an asset path.
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'

const frontend = fileURLToPath(new URL('../..', import.meta.url))

function sourceFiles(folder: string): string[] {
  return readdirSync(folder).flatMap((entry) => {
    const path = join(folder, entry)
    if (statSync(path).isDirectory())
      return sourceFiles(path)
    return /\.(?:vue|ts|js|css)$/.test(entry) ? [path] : []
  })
}

describe('tokens.css is the only source of color', () => {
  const tokens = resolve(frontend, 'src/design-system/tokens.css')
  // A hex value, also inside brackets (bg-[#f00]), or a color function. color-mix() is how a token is softened, so it passes.
  const literal = /(?:^|[\s:'"(,[=])#[0-9a-f]{3,8}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(/i
  // CSS's named colors.
  const keywords = 'aliceblue|antiquewhite|aqua|aquamarine|azure|beige|bisque|black|blanchedalmond|blue|blueviolet|brown|burlywood|cadetblue|chartreuse|chocolate|coral|cornflowerblue|cornsilk|crimson|cyan|darkblue|darkcyan|darkgoldenrod|darkgray|darkgreen|darkgrey|darkkhaki|darkmagenta|darkolivegreen|darkorange|darkorchid|darkred|darksalmon|darkseagreen|darkslateblue|darkslategray|darkslategrey|darkturquoise|darkviolet|deeppink|deepskyblue|dimgray|dimgrey|dodgerblue|firebrick|floralwhite|forestgreen|fuchsia|gainsboro|ghostwhite|gold|goldenrod|gray|green|greenyellow|grey|honeydew|hotpink|indianred|indigo|ivory|khaki|lavender|lavenderblush|lawngreen|lemonchiffon|lightblue|lightcoral|lightcyan|lightgoldenrodyellow|lightgray|lightgreen|lightgrey|lightpink|lightsalmon|lightseagreen|lightskyblue|lightslategray|lightslategrey|lightsteelblue|lightyellow|lime|limegreen|linen|magenta|maroon|mediumaquamarine|mediumblue|mediumorchid|mediumpurple|mediumseagreen|mediumslateblue|mediumspringgreen|mediumturquoise|mediumvioletred|midnightblue|mintcream|mistyrose|moccasin|navajowhite|navy|oldlace|olive|olivedrab|orange|orangered|orchid|palegoldenrod|palegreen|paleturquoise|palevioletred|papayawhip|peachpuff|peru|pink|plum|powderblue|purple|rebeccapurple|red|rosybrown|royalblue|saddlebrown|salmon|sandybrown|seagreen|seashell|sienna|silver|skyblue|slateblue|slategray|slategrey|snow|springgreen|steelblue|tan|teal|thistle|tomato|turquoise|violet|wheat|white|whitesmoke|yellow|yellowgreen'
  // Tailwind's palette in every utility that takes a color (bg-red-500, outline-red-500), or a named color in brackets (bg-[red]).
  const palette = 'white|black|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose|slate|gray|zinc|neutral|stone'
  const utility = 'bg|text|border(?:-[trblxyse])?|ring(?:-offset)?|fill|stroke|outline|shadow|inset-shadow|drop-shadow|from|via|to|decoration|accent|caret|divide|placeholder'
  const named = new RegExp(`\\b(?:${utility})-(?:(?:${palette})\\b|\\[(?:${keywords})\\])`)
  // A named color as the value of a color property, in CSS or in a JavaScript style object: color: red.
  const keyword = new RegExp(`\\b(?:color|background(?:-color)?|border(?:-[a-z]+)?-color|outline-color|fill|stroke|caret-color|accent-color)\\s*:\\s*['"]?(?:${keywords})\\b(?![-(])`, 'i')
  // A named color anywhere in a shorthand value, up to ; or }: border: 1px solid red, box-shadow: 0 0 4px black. The
  // name must stand alone, so var(--chart-red) is not a color.
  const shorthands = 'border(?:-(?:top|right|bottom|left|block|inline)(?:-(?:start|end))?)?|outline|box-shadow|text-shadow|text-decoration|background'
  const shorthand = new RegExp(`\\b(?:${shorthands})\\s*:[^;}]*?(?<![-\\w])(?:${keywords})(?![-\\w(])`, 'i')
  const ownColor = (code: string) =>
    code.match(named)?.[0] ?? code.match(literal)?.[0] ?? code.match(keyword)?.[0] ?? code.match(shorthand)?.[0]

  // The guard proves nothing until it flags each way of writing a color, and passes what the tokens are used through.
  it.each([
    'class="bg-red-500"',
    'class="bg-[#ff0000]"',
    'class="text-[#123]"',
    'class="bg-[red]"',
    'class="outline-red-500"',
    'class="shadow-red-500"',
    'class="from-red-500"',
    'class="decoration-red-500"',
    'class="accent-red-500"',
    '.x { color: red }',
    '.x { background: white; }',
    '{ color: \'red\' }',
    '.x { color: #fff }',
    '.x { color: rgb(0 0 0) }',
    '.x { color: hsl(0 0% 0%) }',
    '.x { color: hwb(0 0% 0%) }',
    '.x { color: lab(50% 0 0) }',
    '.x { color: lch(50% 0 0) }',
    '.x { color: oklab(0.5 0 0) }',
    '.x { color: oklch(0.5 0 0) }',
    '.x { color: color(srgb 1 0 0) }',
    '.x { border: 1px solid red }',
    '.x { outline: 2px solid blue }',
    '.x { box-shadow: 0 0 4px black }',
  ])('flags %s', (sample) => {
    expect(ownColor(sample)).toBeDefined()
  })

  it.each([
    'class="bg-primary text-muted-foreground border-border"',
    'class="bg-destructive-soft text-success"',
    '.x { background: var(--primary) }',
    '.x { border: 1px solid var(--border) }',
    '.x { border: 1px solid var(--chart-red) }',
    '.ds-editable { background: color-mix(in srgb, var(--primary-soft) 35%, transparent); }',
    '.x { color: currentColor; fill: none }',
    '{ color: token(\'--subtle-foreground\') }',
    'function mainColor(context) { return token(\'--primary\') }',
  ])('passes %s', (sample) => {
    expect(ownColor(sample)).toBeUndefined()
  })

  // The vendor file adds no color of its own: its #000 values are scroll-fade masks, which set transparency, and its
  // oklch() values derive from currentColor, in a shimmer utility nothing here uses.
  const vendor = resolve(frontend, 'src/vendor/shadcn-vue-tailwind.css')
  const checked = sourceFiles(resolve(frontend, 'src')).filter(path => path !== tokens && path !== vendor)

  it.each(checked)('%s defines no color of its own', (path) => {
    expect(ownColor(readFileSync(path, 'utf-8'))).toBeUndefined()
  })
})

describe('rule 4: rows are 32 px (header 36 px), and 48 px on a phone (700 px wide or less), set only by the approved grid theme', () => {
  const designSystem = resolve(frontend, 'src/design-system')
  const height = /\b(?:getRowHeight|rowHeight|headerHeight)\b|\b(?:row|header)-height\b/

  it('no file in src/ outside src/design-system sets them', () => {
    const offenders = sourceFiles(resolve(frontend, 'src'))
      .filter(path => !path.startsWith(designSystem))
      .filter(path => height.test(readFileSync(path, 'utf-8')))
    expect(offenders).toEqual([])
  })

  // The theme's own CSS, as AG Grid writes it for the page: 32 px rows and a 36 px header unless the phone variables
  // are set. No grid option sets a height, since one would win over the theme and keep 32 px on a phone.
  it('the approved grid theme sets 32 px rows and a 36 px header, and lets the phone variables change them', async () => {
    const { gridDefaults, gridTheme } = await import('@/design-system/grid-theme.js')
    // _getParamsCss() is AG Grid's own, not public, call for the CSS its theme writes; checked against AG Grid
    // Community 36 (36.2.0, package.json). A new major version may rename it or change what it returns.
    const css = (gridTheme as unknown as { _getParamsCss: () => string })._getParamsCss()
    expect(css).toMatch(/--ag-row-height: var\(--ag-inherited-row-height, var\(--ds-grid-row-height, 32px\)\)/)
    expect(css).toMatch(/--ag-header-height: var\(--ag-inherited-header-height, var\(--ds-grid-header-height, 36px\)\)/)
    expect(Object.keys(gridDefaults).filter(key => height.test(key))).toEqual([])
  })

  // The phone block of grid-theme.css, comments left out: its start and the index of its own closing brace
  const withoutComments = (text: string) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:])\/\/.*$/gm, '$1')
  function phoneBlock(css: string) {
    const start = css.indexOf('@container (max-width: 700px)')
    let depth = 0
    let end = css.indexOf('{', start)
    for (let i = end; start > -1 && i < css.length; i += 1) {
      depth += css[i] === '{' ? 1 : css[i] === '}' ? -1 : 0
      if (depth === 0) {
        end = i
        break
      }
    }
    return { start, end }
  }
  // A declaration of either phone variable, in CSS (--ds-grid-row-height: 48px), as an object key or through
  // setProperty; reading one (var(--ds-grid-row-height, 32px)) is not setting it
  const setsPhoneHeight = /--ds-grid-(?:row|header)-height['"`]?\s*:|setProperty\(\s*['"`]--ds-grid-(?:row|header)-height/

  it('on a phone (a container 700 px wide or less) the grid stylesheet makes rows and header 48 px', () => {
    const css = withoutComments(readFileSync(resolve(designSystem, 'grid-theme.css'), 'utf-8'))
    const { start, end } = phoneBlock(css)
    expect(start).toBeGreaterThan(-1)
    const rule = css.slice(start, end).match(/\.ds-grid\s*\{([^}]*)\}/)?.[1] ?? ''
    expect(rule).toMatch(/--ds-grid-row-height:\s*48px/)
    expect(rule).toMatch(/--ds-grid-header-height:\s*48px/)
  })

  // Nowhere else under src/design-system, so wider screens keep the theme's 32 px and 36 px (outside it, the first
  // check above already fails any row or header height)
  it.each(sourceFiles(designSystem))('%s sets the phone row and header variables only inside grid-theme.css\'s phone block', (path) => {
    let text = withoutComments(readFileSync(path, 'utf-8'))
    const { start, end } = phoneBlock(text)
    if (path === resolve(designSystem, 'grid-theme.css') && start > -1)
      text = text.slice(0, start) + text.slice(end + 1)
    expect(text).not.toMatch(setsPhoneHeight)
  })

  it('every grid carries the class the phone rule sets them on', () => {
    expect(readFileSync(resolve(frontend, 'src/components/shared/DataGrid.vue'), 'utf-8')).toMatch(/<AgGridVue[^>]*class="ds-grid\b/)
  })
})
