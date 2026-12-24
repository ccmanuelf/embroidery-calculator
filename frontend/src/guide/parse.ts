// The in-app guide is plain text with three kinds of block: "## " headings, paragraphs, and ```example blocks
// whose lines are "Label: value" inputs and "=> Item, Column: value" expectations. backend/tests/test_guide.py
// runs every example through the calculator, so a number in the guide is a checked number. A ```picture-example
// block reads the same way; backend/tests/test_picture.py runs it through the picture's estimate. A ```simple-example
// block is the quick answer's: test_guide.py runs it through the API, tests/unit/simple.test.ts through the body the
// screen sends, and the e2e quick answer test through the screen itself. Inside a paragraph, **words** name an on-screen
// control, field or tab, and show in bold.

/** A run of a paragraph's words: plain, or the on-screen name of a control, field or tab, shown in bold. */
export interface GuidePart { text: string, bold: boolean }

/** A paragraph's words split at its **bold** names; `text` is the same words without the asterisks. */
export function guideParts(paragraph: string): GuidePart[] {
  return paragraph.split(/\*\*(.+?)\*\*/).map((text, i) => ({ text, bold: i % 2 === 1 })).filter(part => part.text)
}

// A number in an example box ("1,211.7", "48%", "(1", "-74.67") is drawn on the line of the word after it, its unit
// or the thing it counts, so a narrow box never shows "1,211.7" on one line and "pieces" on the next. The guide's text is
// untouched: the parts joined are the same characters, and the screen only keeps each run on one line.
const NUMBER = /^[(\-\u2212]?\d/

/** An example's label or value split into runs; a `keep` run (a number and the word after it) is drawn on one line. */
export interface GuideRun { text: string, keep: boolean }

export function keepTogether(text: string): GuideRun[] {
  const pieces = text.split(/(\s+)/)
  const runs: GuideRun[] = []
  const plain = (piece: string) => {
    const last = runs.at(-1)
    if (last && !last.keep)
      last.text += piece
    else if (piece)
      runs.push({ text: piece, keep: false })
  }
  const followed = (n: number) => n % 2 === 0 && NUMBER.test(pieces[n]!) && !!pieces[n + 2]
  for (let n = 0; n < pieces.length;) {
    if (followed(n)) {
      let end = n + 2
      while (followed(end))
        end += 2
      runs.push({ text: pieces.slice(n, end + 1).join(''), keep: true })
      n = end + 1
    }
    else {
      plain(pieces[n]!)
      n++
    }
  }
  return runs
}

export type GuideBlock =
  | { kind: 'heading', text: string }
  | { kind: 'paragraph', text: string, parts: GuidePart[] }
  | { kind: 'example', inputs: [string, string][], expects: [string, string][] }

export function parseGuide(text: string): GuideBlock[] {
  const blocks: GuideBlock[] = []
  const lines = text.split('\n')
  let paragraph: string[] = []
  const flush = () => {
    if (paragraph.length) {
      const parts = guideParts(paragraph.join(' '))
      blocks.push({ kind: 'paragraph', text: parts.map(part => part.text).join(''), parts })
    }
    paragraph = []
  }
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim()
    if (line.startsWith('```example') || line.startsWith('```picture-example') || line.startsWith('```simple-example')) {
      flush()
      const example: GuideBlock = { kind: 'example', inputs: [], expects: [] }
      for (i++; i < lines.length && !lines[i].trim().startsWith('```'); i++) {
        const row = lines[i].trim()
        const expect = row.startsWith('=> ')
        const body = expect ? row.slice(3) : row
        const cut = body.lastIndexOf(': ')
        if (cut > 0)
          (expect ? example.expects : example.inputs).push([body.slice(0, cut), body.slice(cut + 2)])
      }
      blocks.push(example)
    }
    else if (line.startsWith('## ')) {
      flush()
      blocks.push({ kind: 'heading', text: line.slice(3) })
    }
    else if (!line) {
      flush()
    }
    else {
      paragraph.push(line)
    }
  }
  flush()
  return blocks
}
