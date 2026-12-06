"""Find artifacts and types under ~/agent-artifacts. Shared by art.py (list, open) and the gallery server."""
import html
import json
import re
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent      # ~/agent-artifacts
SKIP = {'node_modules', 'pdf', 'source', 'assets', 'viz', '__pycache__', '.git'}


def index_md_entries():
    """Title, description and date from the index.md lines: - [Title](path/index.html): description ... Updated YYYY-MM-DD."""
    f = ROOT / 'index.md'
    out = {}
    if not f.exists():
        return out
    for line in f.read_text().splitlines():
        m = re.match(r'\s*-\s*\[([^\]]+)\]\(([^)]+?)/?index\.html\):?\s*(.*)', line)
        if m:
            desc = re.sub(r'\s*(Project: [^.]+\.)?\s*Updated \d{4}-\d{2}-\d{2}\.?\s*$', '', m.group(3)).strip()
            date = re.search(r'Updated (\d{4}-\d{2}-\d{2})', line)
            out[m.group(2).strip('/')] = {'title': m.group(1), 'description': desc, 'date': date and date.group(1)}
    return out


def html_meta(page):
    head = page.read_text(errors='ignore')[:20000]
    t = re.search(r'<title[^>]*>(.*?)</title>', head, re.S | re.I)
    d = re.search(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)', head, re.I)
    return (html.unescape(t.group(1).strip()) if t else '', html.unescape(d.group(1).strip()) if d else '')


def scan():
    listed = index_md_entries()
    items = []
    for page in ROOT.rglob('index.html'):
        rel_parts = page.parent.relative_to(ROOT).parts
        if not rel_parts or any(p.startswith(('_', '.')) or p in SKIP for p in rel_parts):
            continue
        folder = page.parent
        rel = '/'.join(rel_parts)
        manifest = {}
        if (folder / 'artifact.json').exists():
            try:
                manifest = json.loads((folder / 'artifact.json').read_text())
            except json.JSONDecodeError:
                pass
        title, desc = html_meta(page)
        entry = listed.get(rel, {})
        newest = max(f.stat().st_mtime for f in [page, *folder.glob('artifact.json'), *folder.glob('source/*.md'), *folder.glob('*.md')])
        parent = next(('/'.join(rel_parts[:i]) for i in range(len(rel_parts) - 1, 0, -1)
                       if (ROOT.joinpath(*rel_parts[:i]) / 'index.html').exists()), None)
        items.append({
            'path': rel,
            'url': '/' + urllib.parse.quote(rel) + '/',
            'title': manifest.get('title') or entry.get('title') or title or rel_parts[-1].replace('-', ' ').title(),
            'description': manifest.get('description') or entry.get('description') or desc,
            'type': manifest.get('type'),
            'project': manifest.get('project') or rel_parts[0],
            'sample': bool(manifest.get('sample')),
            'updated': newest,
            'parent': parent,
            'listed': rel in listed or bool(manifest),
        })
    items.sort(key=lambda i: -i['updated'])
    return items


def types():
    out = []
    for f in sorted((ROOT / '_types').glob('*/type.json')):
        try:
            out.append({'id': f.parent.name, **json.loads(f.read_text())})
        except json.JSONDecodeError:
            pass
    return sorted(out, key=lambda t: t.get('order', 99))
