// Build-time syntax highlighting with Shiki (GitHub light and dark themes).
// Usage: echo '[{"lang":"ts","code":"const a = 1"}]' | node highlight.mjs
// Prints a JSON array of HTML strings, one per input block, in the same order.
// Unknown or empty languages fall back to plain text.
import { createHighlighter, bundledLanguages } from 'shiki'

const chunks = []
for await (const chunk of process.stdin) chunks.push(chunk)
const blocks = JSON.parse(Buffer.concat(chunks).toString('utf8') || '[]')

const ALIASES = { sh: 'bash', shell: 'bash', zsh: 'bash', js: 'javascript', ts: 'typescript', cs: 'csharp', yml: 'yaml', md: 'markdown' }
const resolve = lang => {
  const l = (lang || '').toLowerCase()
  const name = ALIASES[l] || l
  return name && name in bundledLanguages ? name : 'text'
}

const langs = [...new Set(blocks.map(b => resolve(b.lang)).filter(l => l !== 'text'))]
const highlighter = await createHighlighter({ themes: ['github-light', 'github-dark'], langs })

const html = blocks.map(b =>
  highlighter.codeToHtml(b.code, {
    lang: resolve(b.lang),
    themes: { light: 'github-light', dark: 'github-dark' },
    defaultColor: 'light',
  })
)
process.stdout.write(JSON.stringify(html))
