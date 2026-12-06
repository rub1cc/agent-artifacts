"""agent-artifacts: the CLI for ~/agent-artifacts (typed artifacts, gallery, skill). Standard library only.

Artifacts
  agent-artifacts types                                    list the artifact types
  agent-artifacts new <type> <project>/<name> --title T [--description D] [--temp]
  agent-artifacts build <folder> [--pdf]                   render doc/wiki, relink, update artifact.json
  agent-artifacts list [--type T|untyped] [--project P] [-q words] [--json]
  agent-artifacts open [<project>/<name>] [--print]        no name: the gallery
  agent-artifacts rename <artifact> "New title"
  agent-artifacts move <artifact> <folder>                 e.g. move financial-dashboard clients/acme
  agent-artifacts delete <artifact> [--yes]                moves it to the macOS Trash

Gallery (http://127.0.0.1:4747)
  agent-artifacts start [--port N] [--open]                run in the background
  agent-artifacts stop | status
  agent-artifacts serve [--port N]                         run in this terminal (Ctrl+C stops)

Setup
  agent-artifacts skill install [--copy] [--force]         link the skill into ~/.agents/skills and Claude's skill folders
  agent-artifacts skill status | uninstall
  agent-artifacts setup                                    put agent-artifacts on PATH (~/.local/bin) and install the skill
  agent-artifacts doctor                                   check Chrome, node/Shiki, vendor files, PATH, skill, gallery

Without the command on PATH: python3 -I ~/agent-artifacts/_types/art.py <command>
"""
import argparse
import signal
import time
import socket
import urllib.parse
import datetime
import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TYPES = Path(__file__).resolve().parent
ROOT = TYPES.parent                                   # ~/agent-artifacts
TEMP = Path('/tmp/agent-artifacts')
CHROME = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
MERMAID = '_vendor/mermaid/11.17.2/mermaid.min.js'
TEXT = {'.html', '.md', '.json', '.css', '.js', '.svg', '.txt', '.py'}

sys.path.insert(0, str(TYPES / '_lib'))
import md as mdlib  # noqa: E402
from catalog import scan  # noqa: E402
import ops  # noqa: E402


def today():
    return datetime.date.today().isoformat()


def catalog():
    out = []
    for d in sorted(TYPES.iterdir()):
        f = d / 'type.json'
        if d.is_dir() and f.exists():
            out.append({'id': d.name, **json.loads(f.read_text())})
    return sorted(out, key=lambda t: t.get('order', 99))


def root_prefix(folder):
    """How a page in folder reaches ~/agent-artifacts: relative inside it, an absolute file URL outside."""
    folder = folder.resolve()
    if ROOT in folder.parents:
        return os.path.relpath(ROOT, folder).replace(os.sep, '/') + '/'
    return ROOT.as_uri() + '/'


def read_manifest(folder):
    f = folder / 'artifact.json'
    if not f.exists():
        sys.exit(f'no artifact.json in {folder}')
    return json.loads(f.read_text())


def write_manifest(folder, m):
    (folder / 'artifact.json').write_text(json.dumps(m, indent=2, ensure_ascii=False) + '\n')


# new

def cmd_new(a):
    types = {t['id']: t for t in catalog()}
    if a.type not in types:
        sys.exit(f'unknown type {a.type!r}; types: {", ".join(types)}')
    rel = a.path.strip('/')
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]*(/[a-z0-9][a-z0-9._-]*)+', rel):
        sys.exit('path must be <project>/<name>, lowercase and hyphenated (nested allowed: <project>/<parent>/<name>)')
    folder = (TEMP if a.temp else ROOT) / rel
    if folder.exists() and any(folder.iterdir()):
        sys.exit(f'{folder} already has files; pick another name or update that artifact instead')
    folder.mkdir(parents=True, exist_ok=True)
    values = {'{{ROOT}}': root_prefix(folder), '{{TITLE}}': html.escape(a.title),
              '{{TITLE_RAW}}': a.title, '{{DESCRIPTION}}': html.escape(a.description or ''), '{{DATE}}': today()}
    template = TYPES / a.type / 'template'
    for src in sorted(template.rglob('*')):
        dst = folder / src.relative_to(template)
        if src.is_dir():
            dst.mkdir(exist_ok=True)
        elif src.suffix in TEXT:
            text = src.read_text()
            for k, v in values.items():
                text = text.replace(k, v)
            dst.write_text(text)
        else:
            shutil.copy2(src, dst)
    m = {'type': a.type, 'title': a.title, 'description': a.description or '', 'project': rel.split('/')[0],
         'created': today(), 'updated': today(), 'sample': False}
    extra = folder / 'manifest.extra.json'   # type-specific keys shipped with the template
    if extra.exists():
        m.update(json.loads(extra.read_text()))
        extra.unlink()
    write_manifest(folder, m)
    if types[a.type].get('build'):
        build(folder, pdf=False)
    print(f'created {a.type}: {folder}')
    print(f'next: read {TYPES / a.type / "TYPE.md"}, then fill: {", ".join(types[a.type].get("fill", ["index.html"]))}')


# build

def page_tools():
    """Copy page split button: main action copies the page's Markdown; the menu adds View as Markdown and PDF."""
    icon = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true">{d}</svg>'
    copy = icon('<rect x="8" y="8" width="12" height="12" rx="2.5"/><path d="M16 8V6.5A2.5 2.5 0 0 0 13.5 4h-7A2.5 2.5 0 0 0 4 6.5v7A2.5 2.5 0 0 0 6.5 16H8"/>')
    md = icon('<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><path d="M6 15V9l2.5 3L11 9v6M16.5 9v6M14.5 13l2 2 2-2"/>')
    pdf = icon('<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M5 20h14"/>')
    item = lambda tool, ic, title, sub: (f'<button type="button" role="menuitem" data-tool="{tool}">{ic}'
                                         f'<span><b>{title}</b><small>{sub}</small></span></button>')
    return ('<div class="tools no-print"><div class="split">'
            f'<button type="button" class="split-main" data-tool="copy">{copy}<span>Copy page</span></button>'
            '<button type="button" class="split-toggle" aria-haspopup="menu" aria-expanded="false" aria-label="More page actions">'
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button></div>'
            '<div class="tools-menu" role="menu" aria-label="Page actions" hidden>'
            + item('copy', copy, 'Copy page', 'Copy page as Markdown for LLMs')
            + item('markdown', md, 'View as Markdown', 'Open this page as plain text')
            + item('pdf', pdf, 'Download PDF', 'Save this page as a PDF file')
            + '</div></div>')


def load_viz(folder):
    def viz(name):
        f = folder / 'viz' / f'{name}.py'
        if not f.exists():
            print(f'  missing visual viz/{name}.py')
            return f'<p class="caption">Missing visual: {html.escape(name)}</p>'
        spec = importlib.util.spec_from_file_location(f'viz_{name}', f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.render({'folder': folder, 'root': ROOT})
    return viz


def build_reader(folder, m, pdf):
    kind = m['type']
    if kind == 'doc':
        specs = [{'id': 'doc', 'title': m['title'], 'source': m.get('source', 'content.md')}]
    else:
        specs = m.get('pages') or []
        if not specs:
            sys.exit('wiki artifact.json needs "pages": [{"id", "title", "source", "hint"}]')
    links = {Path(s['source']).name: '#' + s['id'] for s in specs} if kind == 'wiki' else {}
    viz = load_viz(folder)
    pages, sources = [], {}
    for s in specs:
        src = folder / s['source']
        text = src.read_text() if src.exists() else f'# {s["title"]}\n\nMissing source: {s["source"]}\n'
        sources[s['id']] = text
        p = mdlib.Page(text, prefix=(s['id'] + '--') if kind == 'wiki' else '', viz=viz, links=links)
        p.spec = s
        pages.append(p)
    mdlib.highlight(pages)

    R = root_prefix(folder)
    pdf_dir = folder / 'pdf'
    articles, nav = [], []
    for p in pages:
        s = p.spec
        meta = ''.join(f'<span><b>{html.escape(k)}</b>{v}</span>' for k, v in p.meta)
        body = p.html.replace('\x01META\x01', f'<div class="meta">{meta}</div>' if meta else '')
        if not p.title:
            body = f'<h1>{html.escape(s["title"])}</h1>\n' + body
        pdf_file = pdf_dir / f'{s["id"]}.pdf'
        pdf_attr = f' data-pdf="pdf/{s["id"]}.pdf"' if pdf_file.exists() or pdf else ''
        articles.append(f'<article class="page" id="{s["id"]}" data-title="{html.escape(p.title or s["title"])}"{pdf_attr}>'
                        f'{page_tools()}\n{body}\n</article>')
        sections = ''.join(f'<a href="#{sid}">{label}</a>' for sid, label, _ in p.toc)
        hint = f'<span class="nav-hint">{html.escape(s.get("hint", ""))}</span>' if s.get('hint') else ''
        nav.append(f'<a class="nav-page" href="#{s["id"]}">{html.escape(s["title"])}{hint}</a>'
                   f'<div class="nav-sections">{sections}</div>')

    has_mermaid = 'class="mermaid"' in ''.join(articles)
    title = m['title']
    side = ''
    if kind == 'wiki':
        side = (f'<aside class="side" aria-label="Pages"><div class="brand"><div class="brand-title">{html.escape(title)}</div>'
                f'<div class="brand-sub">{html.escape(m.get("description", ""))}</div></div>'
                f'<nav class="nav" aria-label="Pages">{"".join(nav)}</nav>'
                f'<div class="side-foot">Updated {today()}</div></aside>')
    classes = f'reader {kind}' + (' a4' if kind == 'doc' and m.get('format') == 'a4' else '')
    page = f'''<!DOCTYPE html>
<html lang="{m.get('lang', 'en')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(m.get('description', ''))}">
<link rel="stylesheet" href="{R}_types/_base/base.css">
<link rel="stylesheet" href="{R}_types/_lib/reader.css">
{'<link rel="stylesheet" href="style.css">' if (folder / 'style.css').exists() else ''}
</head>
<body class="{classes}" data-title="{html.escape(title)}">
<div class="shell">
{side}
<main class="content">
{chr(10).join(articles)}
</main>
<aside class="rail no-print" aria-label="{'In this section' if kind == 'wiki' else 'On this page'}" data-empty="true">
<p class="rail-title">{'In this section' if kind == 'wiki' else 'On this page'}</p><nav></nav>
</aside>
</div>
<script type="application/json" id="page-md">{json.dumps(sources, ensure_ascii=False).replace('</', '<\\/')}</script>
{f'<script src="{R}{MERMAID}"></script><script src="{R}_types/_base/mermaid-theme.js"></script>' if has_mermaid else ''}
<script src="{R}_types/_lib/reader.js"></script>
</body>
</html>
'''
    (folder / 'index.html').write_text(page)
    print(f'  built index.html ({len(pages)} page{"s" if len(pages) != 1 else ""})')
    if pdf:
        pdf_dir.mkdir(exist_ok=True)
        for s in specs:
            print_pdf(folder / 'index.html', pdf_dir / f'{s["id"]}.pdf', '#' + s['id'] if kind == 'wiki' else '')


def print_pdf(page, out, fragment=''):
    if not CHROME.exists():
        print('  Chrome not found; use the PDF button (browser print) instead')
        return
    cmd = [str(CHROME), '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--hide-scrollbars',
           '--virtual-time-budget=8000', f'--print-to-pdf={out}', page.resolve().as_uri() + fragment]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    print(f'  pdf {out.name}' if out.exists() else f'  pdf failed: {r.stderr.strip()[:300]}')


def relink(folder):
    """Point shared links at the right root for where the folder is now (a promoted preview links by file:// URL)."""
    want = root_prefix(folder)
    absolute = ROOT.as_uri() + '/'
    if want == absolute:
        return
    for f in folder.rglob('*'):
        if f.suffix in ('.html', '.css', '.js') and f.is_file():
            text = f.read_text()
            if absolute in text:
                f.write_text(text.replace(absolute, want))
                print(f'  relinked {f.relative_to(folder)}')


def build(folder, pdf):
    folder = Path(folder).expanduser().resolve()
    m = read_manifest(folder)
    relink(folder)
    if m['type'] in ('doc', 'wiki'):
        build_reader(folder, m, pdf)
    elif pdf:
        (folder / 'pdf').mkdir(exist_ok=True)
        print_pdf(folder / 'index.html', folder / 'pdf' / f'{folder.name}.pdf')
    m['updated'] = today()
    write_manifest(folder, m)


def cmd_build(a):
    build(a.folder, a.pdf)
    print(f'built {Path(a.folder).expanduser()}')


GALLERY_PORT = int(os.environ.get('AGENT_ARTIFACTS_PORT', 4747))
GALLERY = ROOT / '_gallery'
STATE = GALLERY / '.cache'
PIDFILE = STATE / 'server.pid'
LOGFILE = STATE / 'server.log'
SKILLS_SRC = ROOT / '_skill'
BIN_SRC = ROOT / '_bin' / 'agent-artifacts'
HOME = Path.home()


def gallery_running():
    return port_open(GALLERY_PORT)


def cmd_list(a):
    items = scan()
    if a.type:
        items = [i for i in items if (i['type'] is None if a.type == 'untyped' else i['type'] == a.type)]
    if a.project:
        items = [i for i in items if i['project'] == a.project]
    if a.q:
        words = a.q.lower().split()
        items = [i for i in items if all(w in ' '.join(str(i[k] or '') for k in ('title', 'description', 'path', 'type')).lower() for w in words)]
    live = gallery_running()
    for i in items:
        i['file'] = str(ROOT / i['path'] / 'index.html')
        i['gallery_url'] = f'http://127.0.0.1:{GALLERY_PORT}/view{i["url"]}'
        i['updated'] = datetime.datetime.fromtimestamp(i['updated']).strftime('%Y-%m-%d %H:%M')
    if a.json:
        print(json.dumps({'gallery_running': live, 'items': items}, indent=2, ensure_ascii=False))
        return
    if not items:
        print('no artifacts match')
        return
    w = max(len(i['path']) for i in items) + 2
    for i in items:
        print(f'{i["updated"][:10]}  {(i["type"] or "-"):<8} {i["path"]:<{w}}{i["title"]}')
    print(f'\n{len(items)} artifact{"s" if len(items) != 1 else ""}; gallery {"running" if live else "not running"}')


def find(rel):
    """Resolve <project>/<name>, or a unique folder name or part of a path, to an artifact path."""
    rel = rel.strip('/')
    if (ROOT / rel / 'index.html').exists():
        return rel
    paths = [i['path'] for i in scan()]
    exact = [x for x in paths if x.endswith('/' + rel)]
    matches = exact if len(exact) == 1 else [x for x in paths if rel.lower() in x.lower()]
    if len(matches) == 1:
        return matches[0]
    sys.exit(f'no artifact at {rel}' + (f'; did you mean: {", ".join(matches[:8])}' if matches else ''))


def run_op(fn, *args):
    try:
        return fn(*args)
    except ops.OpsError as err:
        sys.exit(str(err))


def cmd_rename(a):
    r = run_op(ops.rename, find(a.path), a.title)
    print(f'renamed {r["path"]} to "{r["title"]}"')


def cmd_move(a):
    r = run_op(ops.move, find(a.path), a.dest)
    print(f'moved {r["from"]} -> {r["path"]}' + (f' ({r["relinked_files"]} file(s) relinked)' if r['relinked_files'] else ''))


def cmd_delete(a):
    rel = find(a.path)
    inside = ops.nested(ROOT / rel)
    if not a.yes:
        extra = f' and the {len(inside)} artifact(s) inside it' if inside else ''
        if input(f'Move {rel}{extra} to the Trash? [y/N] ').strip().lower() not in ('y', 'yes'):
            sys.exit('cancelled')
    r = run_op(ops.delete, rel)
    print(f'moved {r["path"]} to the Trash: {r["trash"]}')


def cmd_open(a):
    if not a.path:
        url = gallery_url()
        if not gallery_running():
            print('gallery is not running; start it with: agent-artifacts start --open')
            return
        print(url)
        if not a.print:
            subprocess.run(['open', url], check=False)
        return
    rel = a.path.strip('/')
    folder = (Path(rel).expanduser() if rel.startswith(('/', '~')) else ROOT / rel).resolve()
    page = folder / 'index.html'
    if not page.exists():
        paths = [i['path'] for i in scan()]
        exact = [x for x in paths if x == rel or x.endswith('/' + rel)]
        matches = exact if len(exact) == 1 else [x for x in paths if rel.lower() in x.lower()]
        if len(matches) == 1:
            folder, page = ROOT / matches[0], ROOT / matches[0] / 'index.html'
        else:
            sys.exit(f'no artifact at {rel}' + (f'; did you mean: {", ".join(matches[:8])}' if matches else ''))
    if ROOT in folder.parents and gallery_running():
        target = f'http://127.0.0.1:{GALLERY_PORT}/view/' + urllib.parse.quote(str(folder.relative_to(ROOT))) + '/'
    else:
        target = page.as_uri()
    print(target)
    if not a.print:
        subprocess.run(['open', target], check=False)


# gallery server

def gallery_url(port=None):
    return f'http://127.0.0.1:{port or GALLERY_PORT}/'


def port_open(port):
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=.3):
            return True
    except OSError:
        return False


def server_pids(port):
    """PIDs of our gallery server listening on port (checked by command line, so other apps are left alone)."""
    r = subprocess.run(['lsof', '-tiTCP:%d' % port, '-sTCP:LISTEN'], capture_output=True, text=True)
    pids = []
    for pid in r.stdout.split():
        cmd = subprocess.run(['ps', '-o', 'command=', '-p', pid], capture_output=True, text=True).stdout
        if '_gallery/server.py' in cmd:
            pids.append(int(pid))
    return pids


def cmd_serve(a):
    port = a.port or GALLERY_PORT
    if port_open(port):
        sys.exit(f'port {port} is in use' + (' by the gallery (agent-artifacts stop)' if server_pids(port) else ''))
    os.execv(sys.executable, [sys.executable, '-I', str(GALLERY / 'server.py'), '--port', str(port)])


def cmd_start(a):
    port = a.port or GALLERY_PORT
    if server_pids(port):
        print(f'gallery already running: {gallery_url(port)}')
    elif port_open(port):
        sys.exit(f'port {port} is used by another program; try --port')
    else:
        STATE.mkdir(parents=True, exist_ok=True)
        with open(LOGFILE, 'a') as log:
            proc = subprocess.Popen([sys.executable, '-I', str(GALLERY / 'server.py'), '--port', str(port)],
                                    stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                    cwd=str(ROOT), start_new_session=True)
        for _ in range(50):
            if port_open(port):
                break
            if proc.poll() is not None:
                sys.exit(f'gallery failed to start; see {LOGFILE}')
            time.sleep(.1)
        PIDFILE.write_text(f'{proc.pid} {port}\n')
        print(f'gallery running: {gallery_url(port)}  (pid {proc.pid}, log {LOGFILE})')
    if a.open:
        subprocess.run(['open', gallery_url(port)], check=False)


def known_ports():
    ports = {GALLERY_PORT}
    if PIDFILE.exists():
        try:
            ports.add(int(PIDFILE.read_text().split()[1]))
        except (IndexError, ValueError):
            pass
    return ports


def cmd_stop(_):
    stopped = False
    for port in known_ports():
        for pid in server_pids(port):
            os.kill(pid, signal.SIGTERM)
            print(f'stopped gallery on port {port} (pid {pid})')
            stopped = True
    PIDFILE.unlink(missing_ok=True)
    if not stopped:
        print('gallery is not running')


def cmd_status(_):
    running = [(port, pid) for port in known_ports() for pid in server_pids(port)]
    if running:
        for port, pid in running:
            print(f'gallery running: {gallery_url(port)}  (pid {pid})')
    else:
        print('gallery is not running  (agent-artifacts start)')
    print(f'artifacts: {len(scan())} in {ROOT}')


# skill

def skill_targets():
    """Where skills get installed: ~/.agents/skills, plus every ~/.claude*/skills that isn't already a link to it."""
    agents = HOME / '.agents' / 'skills'
    out = [('agents', agents)]
    for d in sorted(HOME.glob('.claude*/skills')):
        if d.resolve() != agents.resolve():
            out.append((d.parent.name, d))
    return agents, out


def skill_names():
    return sorted(d.name for d in SKILLS_SRC.iterdir() if (d / 'SKILL.md').exists())


def describe(path):
    if path.is_symlink():
        return f'link -> {os.readlink(path)}'
    if path.is_dir():
        return 'folder (copy)'
    return 'missing'


def cmd_skill(a):
    agents, targets = skill_targets()
    if a.action == 'status':
        for name in skill_names():
            print(f'{name}  (source {SKILLS_SRC / name})')
            for label, d in targets:
                t = d / name
                ok = t.exists() and (t.resolve() == (SKILLS_SRC / name).resolve()
                                     or (t / 'SKILL.md').read_text() == (SKILLS_SRC / name / 'SKILL.md').read_text())
                print(f'  {"ok " if ok else "-- "} {t}  {describe(t)}{"" if ok or not t.exists() else "  (differs from source)"}')
        return
    if a.action == 'uninstall':
        for name in skill_names():
            for _, d in targets:
                t = d / name
                if t.is_symlink() and t.resolve() == (SKILLS_SRC / name).resolve():
                    t.unlink()
                    print(f'removed {t}')
        return
    # install
    agents.mkdir(parents=True, exist_ok=True)
    for name in skill_names():
        src = SKILLS_SRC / name
        for label, d in targets:
            t = d / name
            want = src if label == 'agents' else agents / name     # Claude folders link via ~/.agents/skills
            if a.copy and label == 'agents':
                if t.is_symlink():
                    t.unlink()
                elif t.exists():
                    backup(t)
                shutil.copytree(src, t)
                print(f'copied  {t}')
                continue
            if t.is_symlink() and t.resolve() == src.resolve():
                print(f'ok      {t}')
                continue
            if t.exists() or t.is_symlink():
                if label != 'agents' and not a.force:
                    print(f'skipped {t}: {describe(t)}; --force replaces it (a backup is kept)')
                    continue
                backup(t)
            t.symlink_to(want)
            print(f'linked  {t} -> {want}')


def backup(path):
    dest = SKILLS_SRC / '.backup' / f'{path.parent.parent.name}-{path.name}-{datetime.datetime.now():%Y%m%d-%H%M%S}'
    dest.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        dest.with_suffix('.link').write_text(os.readlink(path) + '\n')
        path.unlink()
    else:
        shutil.move(str(path), dest)
    print(f'backup  {path} -> {dest}')


# setup and doctor

def bin_dir():
    return HOME / '.local' / 'bin'


def cmd_setup(a):
    d = bin_dir()
    d.mkdir(parents=True, exist_ok=True)
    link = d / 'agent-artifacts'
    if link.is_symlink() and link.resolve() == BIN_SRC.resolve():
        print(f'ok      {link}')
    else:
        if link.exists() or link.is_symlink():
            sys.exit(f'{link} exists and is not ours; remove it first')
        link.symlink_to(BIN_SRC)
        print(f'linked  {link} -> {BIN_SRC}')
    if str(d) not in os.environ.get('PATH', '').split(':'):
        print(f'note: {d} is not on PATH; add it in ~/.zshrc: export PATH="$HOME/.local/bin:$PATH"')
    shiki = ROOT / '_vendor' / 'shiki'
    if not (shiki / 'node_modules').exists():
        if shutil.which('npm'):
            print('installing Shiki (code highlighting) with npm ci ...')
            r = subprocess.run(['npm', 'ci', '--ignore-scripts', '--no-audit', '--no-fund'], cwd=shiki, capture_output=True, text=True)
            print('ok      _vendor/shiki' if r.returncode == 0 else f'Shiki install failed; code blocks stay unhighlighted:\n{r.stderr[-500:]}')
        else:
            print('note: npm not found; code blocks stay unhighlighted until you run npm ci in _vendor/shiki')
    a.action, a.copy = 'install', False
    cmd_skill(a)


def cmd_doctor(_):
    def line(ok, text):
        print(f'{"ok " if ok else "-- "} {text}')
    line(sys.version_info >= (3, 9), f'python {sys.version.split()[0]}')
    line(CHROME.exists(), 'Google Chrome (thumbnails, PDFs)' + ('' if CHROME.exists() else f': not at {CHROME}'))
    node = shutil.which('node')
    line(bool(node), f'node {node or "not found"} (Shiki code highlighting at build time)')
    line((ROOT / '_vendor/shiki/node_modules').exists(), '_vendor/shiki installed')
    line((ROOT / MERMAID).exists(), MERMAID)
    line((ROOT / '_vendor/geist/1.9.2/Geist-Variable.woff2').exists(), '_vendor/geist')
    on_path = shutil.which('agent-artifacts')
    line(bool(on_path), f'agent-artifacts on PATH{": " + on_path if on_path else " (agent-artifacts setup)"}')
    _, targets = skill_targets()
    for name in skill_names():
        for _, d in targets:
            t = d / name
            line(t.exists(), f'skill {t}  {describe(t)}')
    pids = [p for port in known_ports() for p in server_pids(port)]
    line(bool(pids), f'gallery {"running at " + gallery_url() if pids else "not running (agent-artifacts start)"}')
    print(f'types: {", ".join(t["id"] for t in catalog())}')


def cmd_types(_):
    for t in catalog():
        print(f'{t["id"]:<10} {t["label"]:<10} {t["summary"]}')


def main():
    p = argparse.ArgumentParser(prog='agent-artifacts', description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter, usage=argparse.SUPPRESS)
    sub = p.add_subparsers(dest='cmd', metavar='<command>')
    sub.add_parser('types', help='list the artifact types').set_defaults(fn=cmd_types)
    n = sub.add_parser('new', help='create an artifact from a type')
    n.add_argument('type')
    n.add_argument('path', help='<project>/<name>')
    n.add_argument('--title', required=True)
    n.add_argument('--description', default='')
    n.add_argument('--temp', action='store_true', help='disposable preview under /tmp/agent-artifacts')
    n.set_defaults(fn=cmd_new)
    b = sub.add_parser('build', help='build an artifact')
    b.add_argument('folder')
    b.add_argument('--pdf', action='store_true')
    b.set_defaults(fn=cmd_build)
    ls = sub.add_parser('list', help='list artifacts')
    ls.add_argument('--type')
    ls.add_argument('--project')
    ls.add_argument('-q')
    ls.add_argument('--json', action='store_true')
    ls.set_defaults(fn=cmd_list)
    o = sub.add_parser('open', help='open an artifact, or the gallery')
    o.add_argument('path', nargs='?')
    o.add_argument('--print', action='store_true')
    o.set_defaults(fn=cmd_open)
    for name, fn, text in (('start', cmd_start, 'start the gallery in the background'),
                           ('serve', cmd_serve, 'run the gallery in this terminal')):
        g = sub.add_parser(name, help=text)
        g.add_argument('--port', type=int)
        if name == 'start':
            g.add_argument('--open', action='store_true', help='open it in the browser')
        g.set_defaults(fn=fn)
    r = sub.add_parser('rename', help="change an artifact's title")
    r.add_argument('path')
    r.add_argument('title')
    r.set_defaults(fn=cmd_rename)
    mv = sub.add_parser('move', help='move an artifact to another folder')
    mv.add_argument('path')
    mv.add_argument('dest', help='folder under ~/agent-artifacts, e.g. general or clients/acme')
    mv.set_defaults(fn=cmd_move)
    d = sub.add_parser('delete', help='move an artifact to the Trash')
    d.add_argument('path')
    d.add_argument('--yes', '-y', action='store_true')
    d.set_defaults(fn=cmd_delete)
    sub.add_parser('stop', help='stop the gallery').set_defaults(fn=cmd_stop)
    sub.add_parser('status', help='is the gallery running').set_defaults(fn=cmd_status)
    k = sub.add_parser('skill', help='install the artifacts skill')
    k.add_argument('action', choices=['install', 'status', 'uninstall'])
    k.add_argument('--copy', action='store_true', help='copy into ~/.agents/skills instead of linking')
    k.add_argument('--force', action='store_true', help="replace a skill already in a Claude folder (kept as a backup)")
    k.set_defaults(fn=cmd_skill)
    su = sub.add_parser('setup', help='put agent-artifacts on PATH and install the skill')
    su.add_argument('--force', action='store_true')
    su.set_defaults(fn=cmd_setup)
    sub.add_parser('doctor', help='check the installation').set_defaults(fn=cmd_doctor)
    a = p.parse_args()
    if not getattr(a, 'fn', None):
        p.print_help()
        return
    a.fn(a)


if __name__ == '__main__':
    main()
