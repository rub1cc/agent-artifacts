# Wiki

Several connected pages with a sidebar: a design doc set (high-level design, detailed design, open items, tasks), a spec, a project handbook, a knowledge base. One page only → use **doc**.

Layout: a sidebar with the pages and their sections, the content, and a right rail with the subsections of the section in view.

## Files

| File | You write it | Role |
|---|---|---|
| `source/<page>.md` | yes | One Markdown file per page |
| `artifact.json` → `pages` | yes | Page order: `[{ "id", "title", "hint", "source" }]`. `id` is short and lowercase (`hld`, `dd`, `open-items`); `hint` is one word shown at the right of the sidebar link |
| `style.css` | optional | Extra rules for this wiki. Linked automatically when present |
| `viz/<name>.py` | optional | Custom visuals: `def render(ctx) -> str` returning HTML; place with `[[VIZ:name]]` on its own line. `ctx` has `folder` and `root` |
| `index.html` | **no** | Generated |
| `pdf/<id>.pdf` | no | One per page, from `build --pdf` |

Build after every change: `python3 -I ~/agent-artifacts/_types/art.py build <folder>` (add `--pdf` for PDFs).

## Writing rules

Everything in the doc type's rules applies to each page (H1 + Field/Value meta + lead, `##` sections, chips, mermaid, tables). In addition:

- Each page's `##` headings appear under it in the sidebar; `###` headings appear in the right rail while their section is in view. Keep `##` titles short (2–5 words).
- Link between pages with their file name: `[Open items](open-items.md)` or to a section `[DR-04](detailed-design.md#dr-04-retry)`; the build turns them into in-page links. Heading ids are `<page id>--<slug of heading>`.
- Keep the Markdown portable to Azure DevOps / GitHub wikis: `::: mermaid` blocks, `[[_TOC_]]`, plain tables. Strip `[[VIZ:...]]` lines before pasting elsewhere.
- Stable IDs for things people reference (`G1`, `DR-04`, `Q-12`, `FE-07`) in the first column of tables.
- A typical design set: Overview, High-level design, Detailed design, Open items (questions, risks, gaps with status chips), Tasks.

## Look

`_types/_base/base.css` + `_types/_lib/reader.css`. Three columns over 1280px, the rail hides below 1280px, one column below 860px. Print shows only the current page.
