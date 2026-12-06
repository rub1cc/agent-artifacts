"""Small Markdown renderer shared by the doc and wiki types (no third-party packages).

Supported:
  # to #### headings, paragraphs, lists (nested by 2 spaces, - * or 1.), tables, > blockquotes, ---,
  **bold**, *italic*, ~~strike~~, `code`, [links](url), ![images](src), <br> in table cells,
  ```lang fenced code (highlighted with Shiki at build time when node is available),
  ```mermaid and ::: mermaid blocks (rendered in the browser),
  ::: html ... ::: raw HTML passthrough,
  {open} {done} ... status chips (see CHIPS),
  [[VIZ:name]] on its own line: replaced by viz(name), a callback the caller passes,
  [[_TOC_]] on its own line: a list of the page's H2s.
A Field | Value table straight after the H1 becomes the page's meta row instead of a table.
"""
import html
import json
import re
import subprocess
from pathlib import Path

VENDOR = Path(__file__).resolve().parent.parent.parent / '_vendor'
SHIKI = VENDOR / 'shiki' / 'highlight.mjs'

CHIPS = ['open', 'resolved', 'conflict', 'proposed', 'accepted', 'draft', 'blocked', 'new', 'deferred',
         'done', 'partial', 'todo', 'info', 'ok', 'warn', 'error']


def slug(text):
    text = re.sub(r'\{\w+\}', '', re.sub(r'<[^>]+>', '', text))
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-') or 'section'


class Page:
    """Render one Markdown page. Results: html, title, meta [(field, value)], toc [(id, text, [(id, text)])]."""

    def __init__(self, md, prefix='', viz=None, links=None):
        self.prefix = prefix          # heading ids become f'{prefix}{slug}' so pages of a wiki don't clash
        self.viz = viz or (lambda name: f'<p class="caption">Missing visual: {html.escape(name)}</p>')
        self.links = links or {}      # 'other-page.md' -> '#page-id', so wiki pages link to each other
        self.code = []                # (lang, code), highlighted in one Shiki run by highlight()
        self.title, self.meta, self.toc, self.ids = '', [], [], set()
        self.html = self._render(md.replace('\r\n', '\n'))

    # inline
    def inline(self, text):
        text = html.escape(text, quote=False).replace('&lt;br&gt;', '<br>').replace('&lt;br/&gt;', '<br>')
        codes = []

        def keep(m):
            codes.append(m.group(1))
            return f'\x00{len(codes) - 1}\x00'

        text = re.sub(r'`([^`]+)`', keep, text)
        text = re.sub(r'!\[([^\]]*)\]\(([^)\s]+)\)',
                      lambda m: f'<img src="{html.escape(m.group(2))}" alt="{m.group(1)}" loading="lazy">', text)

        def link(m):
            label, href = m.group(1), m.group(2)
            base, _, frag = href.partition('#')
            if base in self.links:
                href = self.links[base] + (('--' + frag) if frag else '')
            return f'<a href="{html.escape(href, quote=True)}">{label}</a>'

        text = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', link, text)
        text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
        text = re.sub(r'(?<![*\w])\*([^*\s][^*]*)\*(?!\w)', r'<em>\1</em>', text)
        text = re.sub(r'~~([^~]+)~~', r'<del>\1</del>', text)
        for chip in CHIPS:
            text = text.replace('{' + chip + '}', f'<span class="chip {chip}">{chip}</span>')
        return re.sub(r'\x00(\d+)\x00', lambda m: f'<code>{codes[int(m.group(1))]}</code>', text)

    def _id(self, text):
        base = self.prefix + slug(text)
        sid, n = base, 2
        while sid in self.ids:
            sid, n = f'{base}-{n}', n + 1
        self.ids.add(sid)
        return sid

    # blocks
    def _list(self, lines):
        out, stack = [], []
        for line in lines:
            m = re.match(r'(\s*)([-*]|\d+\.)\s+(.*)', line)
            if not m:  # continuation line of the previous item
                out.append(' ' + self.inline(line.strip()))
                continue
            indent = len(m.group(1)) // 2
            tag = 'ol' if m.group(2)[0].isdigit() else 'ul'
            while len(stack) > indent + 1:
                out.append(f'</li></{stack.pop()}>')
            if len(stack) < indent + 1:
                stack.append(tag)
                out.append(f'<{tag}><li>')
            else:
                out.append('</li><li>')
            item = m.group(3)
            if t := re.match(r'\[( |x)\]\s+(.*)', item):
                box = '☑' if t.group(1) == 'x' else '☐'
                item = t.group(2)
                out.append(f'<span class="task" aria-hidden="true">{box}</span> ')
            out.append(self.inline(item))
        while stack:
            out.append(f'</li></{stack.pop()}>')
        return ''.join(out)

    def _table(self, lines):
        rows = [[c.strip() for c in re.split(r'(?<!\\)\|', l.strip().strip('|'))] for l in lines]
        head, body = rows[0], [r for r in rows[2:]]
        align = []
        for c in rows[1] if len(rows) > 1 else []:
            align.append(' class="num"' if c.endswith(':') and not c.startswith(':') else '')
        cls = lambda i: align[i] if i < len(align) else ''
        th = ''.join(f'<th{cls(i)}>{self.inline(c)}</th>' for i, c in enumerate(head))
        tb = ''.join('<tr>' + ''.join(f'<td{cls(i)}>{self.inline(c)}</td>' for i, c in enumerate(r)) + '</tr>'
                     for r in body)
        return f'<div class="table"><table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>'

    def _render(self, md):
        lines, out, i = md.split('\n'), [], 0
        is_list = lambda l: re.match(r'\s*([-*]|\d+\.)\s+', l)
        h2 = None
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
            elif line.strip() == '[[_TOC_]]':
                out.append('\x01TOC\x01')
                i += 1
            elif m := re.match(r'\[\[VIZ:([\w-]+)\]\]\s*$', line.strip()):
                out.append(self.viz(m.group(1)))
                i += 1
            elif m := re.match(r':::\s*(mermaid|html)\s*$', line):
                j = i + 1
                while j < len(lines) and lines[j].strip() != ':::':
                    j += 1
                body = '\n'.join(lines[i + 1:j])
                out.append(self._mermaid(body) if m.group(1) == 'mermaid' else body)
                i = j + 1
            elif line.startswith('```'):
                lang, j = line[3:].strip(), i + 1
                while j < len(lines) and not lines[j].startswith('```'):
                    j += 1
                raw = '\n'.join(lines[i + 1:j])
                if lang == 'mermaid':
                    out.append(self._mermaid(raw))
                else:
                    self.code.append((lang, raw))
                    out.append(f'\x02CODE{len(self.code) - 1}\x02')
                i = j + 1
            elif m := re.match(r'(#{1,4})\s+(.*)', line):
                level, text = len(m.group(1)), m.group(2).strip()
                if level == 1 and not self.title:
                    self.title = re.sub(r'\s*\{\w+\}', '', text)
                    out.append(f'<h1>{self.inline(text)}</h1>')
                    i += 1
                    # meta table straight after the title
                    j = i
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    if j < len(lines) and re.match(r'\|\s*Field\s*\|\s*Value\s*\|', lines[j], re.I):
                        k = j
                        while k < len(lines) and lines[k].startswith('|'):
                            k += 1
                        for row in lines[j + 2:k]:
                            cells = [c.strip() for c in row.strip().strip('|').split('|')]
                            if len(cells) >= 2 and cells[1]:
                                self.meta.append((cells[0], self.inline(cells[1])))
                        out.append('\x01META\x01')
                        i = k
                    continue
                sid = self._id(text)
                label = self.inline(re.sub(r'\s*\{\w+\}', '', text))
                if level == 2:
                    h2 = (sid, label, [])
                    self.toc.append(h2)
                elif level == 3 and h2:
                    h2[2].append((sid, label))
                out.append(f'<h{level} id="{sid}">{self.inline(text)}</h{level}>')
                i += 1
            elif re.match(r'(-{3,}|\*{3,})\s*$', line):
                out.append('<hr>')
                i += 1
            elif line.startswith('|'):
                j = i
                while j < len(lines) and lines[j].startswith('|'):
                    j += 1
                out.append(self._table(lines[i:j]))
                i = j
            elif line.startswith('>'):
                j = i
                while j < len(lines) and lines[j].startswith('>'):
                    j += 1
                paras = '\n'.join(re.sub(r'^>\s?', '', l) for l in lines[i:j]).split('\n\n')
                inner = ''.join(f'<p>{self.inline(" ".join(p.split()))}</p>' for p in paras if p.strip())
                out.append(f'<blockquote>{inner}</blockquote>')
                i = j
            elif is_list(line):
                j = i
                while j < len(lines) and (is_list(lines[j]) or (lines[j].startswith('  ') and lines[j].strip())):
                    j += 1
                out.append(self._list(lines[i:j]))
                i = j
            elif line.lstrip().startswith('<') and re.match(r'\s*</?(div|section|figure|details|summary|img|svg|table|p|span|iframe|video|aside)\b', line):
                j = i
                while j < len(lines) and lines[j].strip():
                    j += 1
                out.append('\n'.join(lines[i:j]))
                i = j
            else:
                j = i
                stop = r'(#{1,4}\s|```|:::|\||>|(-{3,}|\*{3,})\s*$)'
                while j < len(lines) and lines[j].strip() and not re.match(stop, lines[j]) and not is_list(lines[j]):
                    j += 1
                j = max(j, i + 1)
                out.append(f'<p>{self.inline(" ".join(l.strip() for l in lines[i:j]))}</p>')
                i = j
        body = '\n'.join(out)
        toc = '<ul class="toc">' + ''.join(f'<li><a href="#{s}">{t}</a></li>' for s, t, _ in self.toc) + '</ul>'
        return body.replace('\x01TOC\x01', toc)

    def _mermaid(self, src):
        for line in src.split('\n'):
            if re.search(r'#\d|;\s*$', line):
                print(f'  mermaid warning, "#digit" or a trailing ";" can break the diagram: {line.strip()}')
        return f'<div class="diagram"><pre class="mermaid">{html.escape(src)}</pre></div>'


def highlight(pages):
    """Fill the code blocks of every page with one Shiki run; plain <pre> when Shiki or node is missing."""
    blocks = [b for p in pages for b in p.code]
    rendered = None
    if blocks and SHIKI.exists():
        try:
            r = subprocess.run(['node', str(SHIKI)], input=json.dumps([{'lang': l, 'code': c} for l, c in blocks]),
                               capture_output=True, text=True, check=True, cwd=SHIKI.parent, timeout=120)
            rendered = json.loads(r.stdout)
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as err:
            print('  shiki unavailable, code left plain:', err)
    if rendered is None:
        rendered = [f'<pre><code>{html.escape(c)}</code></pre>' for _, c in blocks]
    n = 0
    for p in pages:
        offset = n
        p.html = re.sub(r'\x02CODE(\d+)\x02', lambda m: rendered[offset + int(m.group(1))], p.html)
        n += len(p.code)
