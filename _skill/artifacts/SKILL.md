---
name: artifacts
description: Create, save, update, and reopen typed artifacts (doc, wiki, slides, data, design, diagram, app) viewable in a browser and in a local gallery. Use when the user asks for an artifact or visual preview.
disable-model-invocation: true
---

# Locations

Read these settings before every operation. Treat them as the source of truth;
expand `~` to the user's home directory.

Artifacts location: `~/agent-artifacts`
Temp location: `/tmp/agent-artifacts`
Gallery: `http://127.0.0.1:4747/`
CLI: `agent-artifacts` (if not on PATH: `python3 -I <Artifacts location>/_types/art.py`)

# Artifacts

Create useful, focused artifacts viewable in a browser. Every new artifact has a
**type**, so artifacts of one kind look and behave the same.

## Types

| Type | Pick it for |
|---|---|
| `doc` | One written page: report, analysis, ADR, proposal, brief, plan, letter. `"format": "a4"` when it will be printed or sent as a PDF |
| `wiki` | Several connected pages with a sidebar: a design doc set, a spec, a project handbook |
| `slides` | A deck to present or page through |
| `data` | Dashboards, KPI trackers, metrics pages, data reports: numbers people read |
| `design` | Artboards on a canvas: screens, landing pages, mockups, wireframes, posters, social posts |
| `diagram` | A diagram too big or too central for a doc: flows, sequences, state, architecture |
| `app` | Anything people click and type into: tools, calculators, playgrounds, trackers, games, small sites |

Pick by what the reader does with it: reads one page → doc; navigates pages →
wiki; is presented to → slides; scans numbers → data; reviews visuals → design
or diagram; uses it → app. When two fit, take the simpler one and say which you
chose. A spreadsheet is an `.xlsx` file (xlsx skill), not an artifact. PDF is an
output of doc, wiki and slides, not a type.

Types live in `<Artifacts location>/_types/` (catalog in `_types/README.md`).
Each has a `TYPE.md` with its files, building blocks and writing rules.
**Read the chosen type's `TYPE.md` before writing content.**

## Storage

- Save permanent artifacts under `<Artifacts location>/<project>/<name>/`.
- Save disposable previews under `<Temp location>/<project>/<name>/`.
- Use lowercase, hyphenated folder names. Use `general` when there is no project.
- Check for existing folders before creating one. Never overwrite an unrelated
  artifact; choose a distinct name when necessary.
- Create directories only when needed. Never publish or upload without permission.

## Creation

1. Choose the type (see Types) and read `_types/<type>/TYPE.md`.
2. Scaffold it; never hand-write the shell:
   `agent-artifacts new <type> <project>/<name> --title "..." --description "..."`
   (add `--temp` for a disposable preview). This copies the type's template,
   links the shared CSS/JS with correct relative paths, and writes `artifact.json`.
3. Fill only the files the type says you write (`content.md`, `source/*.md`,
   the slides, the boards, the data block...). Keep `artifact.json`'s `title`,
   `description` and `sample` accurate.
4. doc and wiki: build after every change:
   `agent-artifacts build <folder>` (`--pdf` for PDFs).
   Never edit their generated `index.html`.
5. Build on `_types/_base/base.css` tokens and classes. Per-artifact styles go in
   the artifact's own `<style>` block or `style.css`, never in the shared files.
6. Prefer self-contained, offline pages. Shared libraries from `_vendor/` (see
   Shared Libraries) are allowed; nothing loads from a CDN.
7. Use relative paths for supporting assets.
8. Make layouts responsive, readable in light and dark, and controls accessible.
9. Label sample data, proposed behavior, and mock functionality clearly
   (`<span class="sample">Sample data</span>` and `"sample": true`).

This skill's source is `<Artifacts location>/_skill/artifacts/SKILL.md`; the
installed copies are links to it (`agent-artifacts skill status`). Edit the
source, never an installed copy.

Changing a type's shared files (`_types/`) changes every artifact of that type.
Do it only when the user asks for a change to the type itself, and check one
artifact of each affected type afterwards.

## Shared Libraries

Reusable third-party libraries live in `<Artifacts location>/_vendor/`. Read
`_vendor/README.md` before using or adding one: it lists each library's path,
pinned version, checksum, and usage snippet.

- Reference them with relative paths from the artifact (for example
  `../../_vendor/mermaid/11.17.2/mermaid.min.js`); don't copy them into
  artifact folders or load them from a CDN.
- Mermaid: browser script for `mermaid` diagram blocks. Works from `file://`.
  Theme it with `_types/_base/mermaid-theme.js` (`artMermaid.run()`).
- Shiki: build-time syntax highlighting only (`node _vendor/shiki/highlight.mjs`,
  JSON in, HTML out, GitHub light and dark themes). ES modules don't load from
  `file://`, so don't use it in the browser. The doc and wiki build uses it.
- Geist: the font of every type, loaded by `base.css`.
- Add a library only with the user's permission: download into an empty folder,
  pin the exact version, check the npm integrity, and record it in the README.

## Discovery

- Find artifacts with `agent-artifacts list`
  (`--type T`, `--type untyped`, `--project P`, `-q words`, `--json` for paths,
  URLs and metadata). Use it before creating one, to avoid duplicates, and to
  resolve "that dashboard" style references.
- Open one with `agent-artifacts open <project>/<name>` (a unique folder name is
  enough): the gallery URL when the gallery is running, else the file.
  `--print` gives the URL without opening it.
- The gallery lists every artifact folder with an `index.html`, newest first,
  with thumbnails, filters by type and project, and search. It reads
  `artifact.json` for the type; older artifacts without one show as untyped.
  The user starts it themselves (`agent-artifacts start`); don't start it
  unless asked. `agent-artifacts status` says whether it is running. Give the artifact's gallery URL
  (`http://127.0.0.1:4747/view/<project>/<name>/`: the artifact under a top bar with a link home and a rename/move/delete menu) alongside its path.
- Also maintain `<Artifacts location>/index.md` with each permanent artifact's
  title, short description, type, project, last-updated date, and relative link
  to `index.html`. Keep entries newest-updated first. Preserve unrelated entries
  and avoid duplicates. Do not register temporary previews in the permanent index.

## Updates And Previews

- Update the requested artifact in place, preserving its path and type.
- Rename, move and delete with the CLI, never by hand, so titles, relative
  links and `index.md` stay right: `agent-artifacts rename <artifact> "Title"`,
  `agent-artifacts move <artifact> <folder>` (relinks `_types`/`_vendor` paths
  for the new depth), `agent-artifacts delete <artifact>` (to the macOS Trash).
  Delete only when the user asks, and confirm first; the gallery's ⋯ menu does
  the same.
- If the requested artifact is ambiguous, ask which one before editing.
- Artifacts made before types (no `artifact.json`) keep working as they are.
  Don't convert one to a type unless the user asks.
- "Keep this" promotes a preview into permanent storage. Copy it first, then
  run `agent-artifacts build <new folder>` (it makes the shared links relative and, for
  doc and wiki, rebuilds); verify its files and links, and update the permanent
  index. Leave the preview intact unless the
  user asks to remove it.
- Open the artifact in the default browser when requested (`agent-artifacts open`).
- Never claim browser verification unless actually performed. A headless Chrome
  screenshot (`--headless=new --screenshot`) counts; say that is what you did.

## Obsidian

To store artifacts in Obsidian, the user can set Artifacts location to their
vault's `Artifacts` folder. Do not guess a vault path or change this setting
without permission. Markdown is readable in Obsidian; interactive HTML opens in
a browser. Do not assume Obsidian executes HTML or JavaScript.

## Delivery

Return the artifact's type, full path, gallery URL, and a brief description.
State whether it was browser-tested. For permanent artifacts, also provide the
index path.
