# agent-artifacts

Typed, local artifacts for coding agents. Ask your agent for a doc, a wiki, a deck, a dashboard, a design canvas, a diagram or a small app, and it builds a consistent HTML page on your machine instead of a one-off file. Browse everything in a local gallery.

![The agent-artifacts gallery: a tile per type and a card per artifact](docs/gallery.png)

- **Types, not blank pages.** Seven artifact types, each a fixed shell (shared CSS/JS) plus writing rules. The agent fills in content; the type owns the look. Change a type once and every artifact of that type follows.
- **A local gallery.** Thumbnails, search, filters by type and project, and a top bar on every artifact with rename, move and delete.
- **One CLI** for people and agents: `agent-artifacts new | build | list | open | rename | move | delete | start`.
- **A skill** for Claude Code and other agents that read `~/.agents/skills`, so the agent picks a type, scaffolds it and follows its rules.
- **Offline and dependency-free.** Python standard library, vendored Mermaid and Geist, no CDN. Shiki (code highlighting) is optional.

## Types

| Type | For | The agent writes |
|---|---|---|
| `doc` | One written page: report, analysis, ADR, plan. `format: a4` for print and PDF | `content.md` |
| `wiki` | Several linked pages with a sidebar: design docs, specs, handbooks | `source/*.md` |
| `slides` | 16:9 decks: keyboard navigation, overview, full screen, PDF | slides in `index.html` |
| `data` | Dashboards: stat tiles, SVG charts, tables, sources on every number | layout + a JSON block |
| `design` | Artboards on a pan-and-zoom canvas: screens, landing pages, posters | the boards |
| `diagram` | Big diagrams on the same canvas, Mermaid or hand-drawn SVG | the diagrams |
| `app` | Tools, calculators, playgrounds, games | `index.html` |

Every type has a working example in [`examples/`](examples).

## Install

macOS is the main target (thumbnails and PDFs use Google Chrome, delete uses the macOS Trash). The core works anywhere Python 3.9+ runs.

```bash
git clone https://github.com/rub1cc/agent-artifacts.git ~/agent-artifacts
~/agent-artifacts/_bin/agent-artifacts setup     # CLI on PATH (~/.local/bin), skill linked, Shiki installed
agent-artifacts doctor                           # checks Chrome, node, vendor files, PATH, skill, gallery
```

`setup` links the skill into `~/.agents/skills/artifacts` and into every `~/.claude*/skills` folder that doesn't already see it. Nothing is copied: update with `git pull`.

## Use

```bash
agent-artifacts start --open                     # gallery at http://127.0.0.1:4747
agent-artifacts new doc work/q4-plan --title "Q4 plan"
agent-artifacts build work/q4-plan [--pdf]       # doc and wiki render Markdown; --pdf prints with Chrome
agent-artifacts list [--type data] [--project work] [-q words] [--json]
agent-artifacts open q4-plan                     # in the gallery's viewer, or the file
agent-artifacts rename q4-plan "Q4 plan, final"
agent-artifacts move q4-plan archive             # fixes relative links for the new depth
agent-artifacts delete q4-plan                   # to the Trash, after asking
agent-artifacts stop
```

With an agent, just ask: *"make a dashboard of these numbers"*, *"write up this decision as a doc"*, *"turn this into slides"*. In Claude Code, `/artifacts` loads the skill.

## Your artifacts stay yours

Artifacts live next to the system, one folder per project: `~/agent-artifacts/<project>/<name>/`. The `.gitignore` ignores everything except the system folders (`_bin`, `_gallery`, `_skill`, `_types`, `_vendor`) and `examples/`, so your projects and `index.md` never reach git, and `git pull` never touches them.

The gallery listens on `127.0.0.1` only. Changes (rename, move, delete) are accepted only from the gallery page itself: requests need the right host, origin and a custom header, so other websites can't trigger them.

## Layout

```
_bin/agent-artifacts      CLI entry (runs _types/art.py)
_types/                   the types: shared base, Markdown renderer, one folder per type (TYPE.md, template, runtime)
_gallery/                 local server, gallery, viewer, actions menu
_skill/artifacts/         the agent skill (linked into ~/.agents/skills)
_vendor/                  Mermaid, Geist, Shiki (pinned, with checksums in _vendor/README.md)
examples/                 one example per type
<your projects>/          ignored by git
```

See [`_types/README.md`](_types/README.md) to change a type or add one.

## License

MIT. Vendored libraries keep their own licenses (see `_vendor/`).
