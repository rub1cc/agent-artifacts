"""Release timeline for the Releases page. Placed with [[VIZ:timeline]]; returns HTML."""

RELEASES = [('4.0', 'Aug 2026', 'New editor', 'done'), ('4.1', 'Oct 2026', 'CRDT sync for 5%', 'done'),
            ('4.2', 'Dec 2026', 'CRDT sync for all', 'new'), ('4.3', 'Feb 2027', 'Shared notes', 'todo')]


def render(ctx):
    items = ''.join(
        f'<li><span class="chip {state}">{version}</span><b>{what}</b><span>{when}</span></li>'
        for version, when, what, state in RELEASES)
    return ('<style>.tl{list-style:none;padding:0;margin:20px 0 28px;display:grid;grid-template-columns:repeat(4,1fr);'
            'gap:10px}.tl li{border:1px solid var(--line);border-radius:10px;padding:14px;display:grid;gap:6px;'
            'background:var(--soft)}.tl b{font-size:15px;font-weight:600}.tl span:last-child{font-size:13px;'
            'color:var(--muted)}@media(max-width:700px){.tl{grid-template-columns:1fr 1fr}}</style>'
            f'<ol class="tl">{items}</ol>')
