# Diagram

Flowcharts, sequence diagrams, state machines, architecture and ER diagrams, too big or too important to sit inside a doc. They sit on the same pan-and-zoom canvas as the **design** type. A diagram that explains part of a written page belongs in that **doc** or **wiki** instead (```` ```mermaid ```` blocks).

## Files

| File | You write it | Role |
|---|---|---|
| `index.html` | yes: one `<figure class="board auto">` per diagram | The canvas |
| `artifact.json` | fields only | `title`, `description` |

Runtime (linked): `_types/design/canvas.css` and `canvas.js`, Mermaid from `_vendor`, themed by `_types/_base/mermaid-theme.js` (light and dark).

## Rules

- One board per diagram, `data-name` set to what it shows. Each board has a short `h2` and a `.caption` saying what to notice.
- Mermaid first (`<pre class="mermaid">`, source unindented). No `#` followed by a digit and no trailing `;` in labels.
- Hand-drawn inline SVG when Mermaid's layout fails the reader (architecture with zones, timelines): use `currentColor` and the CSS tokens (`var(--line-2)`, `var(--fg)`, `var(--c1)`) so it reads in both themes.
- Under ~20 nodes per diagram; split bigger ones into several boards (overview + detail).
- Label edges with the verb or the data that moves. Name nodes as the reader knows them.
