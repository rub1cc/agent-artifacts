"""Change artifacts on disk: rename, move, delete. Shared by the CLI (art.py) and the gallery server.

Every function takes paths relative to ~/agent-artifacts, checks them, and raises OpsError with a message
fit to show the user. Nothing here deletes for good: delete moves the folder to the macOS Trash (Put Back works on macOS 15+).
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from catalog import ROOT, SKIP

ART = ROOT / '_types' / 'art.py'
TRASH = Path.home() / '.Trash'
RELINK = {'.html', '.css', '.js', '.py', '.mjs'}
NAME = re.compile(r'[a-z0-9][a-z0-9._-]*')


class OpsError(Exception):
    pass


def artifact(rel):
    """The folder of the artifact at rel, after checking it is a real artifact inside ROOT."""
    rel = (rel or '').strip().strip('/')
    if not rel:
        raise OpsError('no artifact given')
    folder = (ROOT / rel).resolve()
    parts = folder.relative_to(ROOT).parts if ROOT in folder.parents else ()
    if not parts or any(p.startswith(('_', '.')) or p in SKIP for p in parts) or not (folder / 'index.html').exists():
        raise OpsError(f'not an artifact: {rel}')
    return folder


def rel_of(folder):
    return '/'.join(folder.relative_to(ROOT).parts)


def folders():
    """Places an artifact can move to: project and grouping folders, and artifacts that already hold other artifacts."""
    def hidden(parts):
        return any(p.startswith(('_', '.')) or p in SKIP for p in parts)
    homes = {p.parent.parent for p in ROOT.rglob('index.html') if not hidden(p.parent.relative_to(ROOT).parts)}
    out = []
    for d in sorted(ROOT.rglob('*')):
        if not d.is_dir():
            continue
        parts = d.relative_to(ROOT).parts
        if hidden(parts) or len(parts) > 4:
            continue
        is_artifact = (d / 'index.html').exists()
        inside_artifact = any((ROOT.joinpath(*parts[:i]) / 'index.html').exists() for i in range(1, len(parts)))
        if (not is_artifact and not inside_artifact) or (is_artifact and d in homes):
            out.append({'path': '/'.join(parts), 'artifact': is_artifact})
    return out


# index.md

def edit_index(fn):
    f = ROOT / 'index.md'
    if f.exists():
        text = f.read_text()
        new = fn(text)
        if new != text:
            f.write_text(new)


# rename

def rename(rel, title):
    folder = artifact(rel)
    title = ' '.join((title or '').split())
    if not title:
        raise OpsError('the title is empty')
    if len(title) > 200:
        raise OpsError('the title is too long')
    rel = rel_of(folder)
    manifest = folder / 'artifact.json'
    kind = None
    if manifest.exists():
        m = json.loads(manifest.read_text())
        kind = m.get('type')
        old = m.get('title', '')
        m['title'] = title
        m['updated'] = datetime.date.today().isoformat()
        manifest.write_text(json.dumps(m, indent=2, ensure_ascii=False) + '\n')
    if kind == 'doc':
        src = folder / json.loads(manifest.read_text()).get('source', 'content.md')
        if src.exists():
            src.write_text(re.sub(r'^# .*$', lambda _: '# ' + title, src.read_text(), count=1, flags=re.M))
    if kind in ('doc', 'wiki'):
        r = subprocess.run([sys.executable, '-I', str(ART), 'build', str(folder)], capture_output=True, text=True)
        if r.returncode:
            raise OpsError('renamed, but the rebuild failed: ' + (r.stderr or r.stdout).strip()[-300:])
    else:
        page = folder / 'index.html'
        text = page.read_text()
        esc = title.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        page.write_text(re.sub(r'<title>.*?</title>', lambda _: f'<title>{esc}</title>', text, count=1, flags=re.S | re.I))
    link = re.escape(rel) + r'/?index\.html'
    edit_index(lambda t: re.sub(r'(-\s*\[)[^\]]*(\]\(' + link + r'\))', lambda m: m.group(1) + title + m.group(2), t))
    return {'path': rel, 'title': title}


# move

def relink(old_folder, new_folder):
    """Rewrite the relative links to _types/ and _vendor/ in every text file for its new depth."""
    changed = 0
    for f in new_folder.rglob('*'):
        if f.suffix not in RELINK or not f.is_file() or 'node_modules' in f.parts:
            continue
        sub = f.parent.relative_to(new_folder)
        old = os.path.relpath(ROOT, old_folder / sub).replace(os.sep, '/') + '/'
        new = os.path.relpath(ROOT, f.parent).replace(os.sep, '/') + '/'
        if old == new:
            continue
        text = f.read_text(errors='surrogateescape')
        out = re.sub(r'(?<![./])' + re.escape(old) + r'(?=_types/|_vendor/)', new, text)
        if out != text:
            f.write_text(out, errors='surrogateescape')
            changed += 1
    return changed


def prune(folder):
    """Remove folders left empty by a move or delete, up to the artifacts root."""
    for d in [folder, *folder.parents]:
        if d == ROOT or ROOT not in d.parents:
            break
        try:
            leftovers = [p for p in d.iterdir() if p.name != '.DS_Store']
        except FileNotFoundError:
            continue
        if leftovers:
            break
        for p in d.iterdir():
            p.unlink()
        d.rmdir()


def move(rel, dest):
    folder = artifact(rel)
    rel = rel_of(folder)
    dest = (dest or '').strip().strip('/')
    if not dest:
        raise OpsError('no destination folder given')
    if not all(NAME.fullmatch(p) for p in dest.split('/')):
        raise OpsError('folder names are lowercase letters, digits and hyphens')
    target_parent = (ROOT / dest).resolve()
    if ROOT not in target_parent.parents:
        raise OpsError('the destination must be inside the artifacts folder')
    if target_parent == folder or folder in target_parent.parents:
        raise OpsError('an artifact cannot move into itself')
    if target_parent == folder.parent:
        raise OpsError('it is already in that folder')
    target = target_parent / folder.name
    if target.exists():
        raise OpsError(f'{dest}/{folder.name} already exists')
    target_parent.mkdir(parents=True, exist_ok=True)
    old_parent = folder.parent
    shutil.move(str(folder), str(target))
    relinked = relink(folder, target)
    new_rel = rel_of(target)
    manifest = target / 'artifact.json'
    if manifest.exists():
        m = json.loads(manifest.read_text())
        m['project'] = new_rel.split('/')[0]
        manifest.write_text(json.dumps(m, indent=2, ensure_ascii=False) + '\n')
    edit_index(lambda t: t.replace(f']({rel}/', f']({new_rel}/'))
    prune(old_parent)
    return {'path': new_rel, 'from': rel, 'relinked_files': relinked}


# delete

def nested(folder):
    return [rel_of(p.parent) for p in folder.rglob('index.html')
            if p.parent != folder and not any(x.startswith(('_', '.')) or x in SKIP for x in p.parent.relative_to(folder).parts)]


def delete(rel):
    folder = artifact(rel)
    rel = rel_of(folder)
    inside = nested(folder)
    if Path('/usr/bin/trash').exists():          # macOS 15+: the real Trash, with Put Back in Finder
        r = subprocess.run(['/usr/bin/trash', str(folder)], capture_output=True, text=True)
        if r.returncode or folder.exists():
            raise OpsError('could not move it to the Trash: ' + (r.stderr or r.stdout).strip())
        dest = TRASH / folder.name
    else:
        TRASH.mkdir(exist_ok=True)
        dest = TRASH / folder.name
        if dest.exists():
            dest = TRASH / f'{folder.name} {datetime.datetime.now():%Y-%m-%d %H.%M.%S}'
        shutil.move(str(folder), str(dest))
    edit_index(lambda t: ''.join(l for l in t.splitlines(keepends=True) if f']({rel}/' not in l))
    prune(folder.parent)
    return {'path': rel, 'trash': str(dest), 'also_deleted': inside}
