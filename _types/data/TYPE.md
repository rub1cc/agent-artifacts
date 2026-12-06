# Data

Dashboards, KPI trackers, scorecards, metrics pages and data reports: a page of numbers, charts and tables for people to read. A tool people type into is an **app**; a long written analysis with a few charts is a **doc**.

## Files

| File | You write it | Role |
|---|---|---|
| `index.html` | yes: header, `.stats`, `.panels`, and the `<script type="application/json" id="data">` block | The page |
| `artifact.json` | fields only | `title`, `description`, `sample` |
| `data/*.csv` | optional | Raw inputs, kept next to the page so the numbers can be traced |

Runtime (linked, not copied): `_types/data/data.css`, `_types/data/data.js`. Read the `dataviz` skill before choosing charts.

## Building blocks

| Block | Markup |
|---|---|
| Header | `.dash-head` with `h1`, `p`, `.dash-meta` (as-of date, `.sample` badge, source) and optional `.dash-controls` (`.seg` buttons) |
| Stat tile | `.stats > .stat` with `.label`, `.value`, `.delta.up/.down`, optional spark `.chart` |
| Panel | `.panels > article.panel` (`.full`, `.two-thirds`, `.third`; default half width): `h2` takeaway, `.sub` units, chart or `.table`, `.source` |
| Chart | `<div class="chart" data-kind="line|area|bar|stacked|hbar|spark" data-from="key" data-format="number|percent|currency:USD|compact"></div>`; set height inline when 260px doesn't fit |
| Table | `.table > table`, numeric cells `class="num"`, statuses as `.chip` |

Chart data lives in the JSON block: `{ "key": { "labels": [...], "series": [{ "name", "values": [...], "color"? }] } }`. `data-from` accepts dotted paths. Colours come from `--c1`…`--c6` in order. Give a series its own `color` (a hex value) only when the colour means something, such as red for a target that was missed. After changing `window.DATA` in script, call `Data.render()`.

## Rules

- Every number says where it came from: a `.source` line per panel, and the as-of date in the header.
- Panel titles are the takeaway ("Revenue grew six months in a row"), the `.sub` says what is plotted and the unit.
- Line for trends over time, bar for comparing categories, hbar when labels are long, stacked only for parts of a whole over time. No pies, no 3D, no dual axes.
- Up to ~6 stat tiles; the most important first. Deltas say what they compare against.
- Invented numbers: keep the `.sample` badge, set `"sample": true`. Real numbers: remove the badge.
