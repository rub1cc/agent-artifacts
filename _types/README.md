# Artifact types

Every artifact starts from a type. A type is a fixed shell (shared CSS and JS, linked, never copied) plus rules (`TYPE.md`), so artifacts of one kind look and behave the same. The agent writes the content; the type owns the look.

| Type | For | You fill | Build |
|---|---|---|---|
| `doc` | One written page: report, analysis, ADR, plan, brief. `format: a4` for print and PDF | `content.md` | yes |
| `wiki` | Several connected pages with a sidebar: design doc sets, specs, handbooks | `source/*.md` + `pages` in `artifact.json` | yes |
| `slides` | A 16:9 deck | `<section class="slide">` in `index.html` | no |
| `data` | Dashboards, KPI pages, data reports | layout + JSON block in `index.html` | no |
| `design` | Artboards on a canvas: screens, landing pages, posters, social posts | `.board` figures in `index.html` | no |
| `diagram` | Big diagrams on a pan-and-zoom canvas | Mermaid / SVG boards in `index.html` | no |
| `app` | Interactive tools, calculators, playgrounds, games, small sites | `index.html` | no |

Spreadsheets: make an `.xlsx` file (xlsx skill), or a `data` artifact when it's for reading. PDF is an output, not a type: `doc` (with `format: a4`), `wiki` and `slides` print to PDF with `agent-artifacts build --pdf`.

Each type has a working example in `~/agent-artifacts/examples/<type>/` (sample content about a made-up notes app, Fieldnote). Start there to see what a type can do.

## Commands

```bash
agent-artifacts types
agent-artifacts new <type> <project>/<name> --title "..." --description "..." [--temp]
agent-artifacts build <folder> [--pdf]
agent-artifacts list [--type T|untyped] [--project P] [-q words] [--json]
agent-artifacts open <project>/<name> [--print]
```

## Layout

```
_types/
  _base/base.css           fonts (Geist from _vendor), tokens light/dark, typography, tables, chips, buttons, print
  _base/mermaid-theme.js   Mermaid themed from the tokens
  _lib/md.py               Markdown renderer (doc, wiki)
  _lib/reader.css, .js     reader layout (doc, wiki)
  _lib/catalog.py          finds artifacts and types (art.py list/open and the gallery)
  <type>/type.json         label, summary, gallery colours and icon
  <type>/TYPE.md           rules for writing that type
  <type>/template/         starter files copied by `art.py new` ({{ROOT}}, {{TITLE}}, {{DESCRIPTION}}, {{DATE}} filled in)
  <type>/*.css, *.js       the type's runtime (slides, data, design/canvas)
  art.py                   the agent-artifacts CLI (_bin/agent-artifacts runs it)
```

Every artifact gets an `artifact.json`: `type`, `title`, `description`, `project`, `created`, `updated`, `sample`, plus type-specific keys. The gallery (`_gallery/server.py`) reads it.

## Changing a type

Edit the shared files and every artifact of that type changes with them (doc and wiki pick up `reader.css`/`reader.js` at once; rebuild them only when `md.py` or `art.py` output changes). Check a change against one artifact of each type before keeping it. Adding a type: a folder with `type.json`, `TYPE.md`, `template/`, then add it to this table and to the skill.
