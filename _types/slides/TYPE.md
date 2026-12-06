# Slides

A 16:9 deck to present, page through, or send as a PDF. For reading material with lots of text use **doc**.

## Files

| File | You write it | Role |
|---|---|---|
| `index.html` | yes: the `<section class="slide">` elements and the deck's `<style>` block | The deck |
| `artifact.json` | fields only | `title`, `description`, `sample` |
| `assets/` | optional | Images used by slides (relative paths) |

The runtime is linked, not copied: `_types/slides/slides.css` and `slides.js`. Don't edit them for one deck.
PDF: `python3 -I ~/agent-artifacts/_types/art.py build <folder> --pdf` (one slide per page), or the PDF button.

## The slide canvas

Every slide is 1600×900 px, scaled to fit the window. Design in those units: body text 30px, `h2` 56px, `h1` 88px. Padding 96px 120px. Nothing scrolls: if it doesn't fit, split the slide.

## Layouts (classes on the section)

| Class | Use |
|---|---|
| `slide title` | Opening slide: kicker, `h1`, `p.lead` |
| `slide section` | Divider between parts (inverted colours) |
| `slide center` | A single statement or closing slide |
| `slide` (plain) | Kicker + `h2` + content |

Inside a slide: `.kicker`, `.lead`, `.cols` (two columns; `.cols.wide-left`, `.cols.three`), `.card`, `.big` (one huge number), `.stat-row` (children with `.value` and `.label`), `.fill` (an image or diagram that takes the remaining height), `.foot` (bottom row: source, page), `.table`, `.chip`, and Mermaid in `<div class="diagram"><pre class="mermaid">…</pre></div>` (add `_vendor/mermaid/11.17.2/mermaid.min.js` and `_types/_base/mermaid-theme.js` before slides.js). `.notes` holds speaker notes (hidden).

## Writing rules

- The `h2` of each slide is the takeaway, as a full sentence ("Revenue grew 6% on new accounts"), not a label ("Revenue").
- At most ~6 bullets, ~12 words each. One idea per slide.
- Numbers: show the figure big, the comparison small, the source in `.foot`.
- Label sample data on the slide (`<span class="sample">Sample data</span>`) and set `"sample": true`.
- Keys: ← → space, Home/End, O overview, F full screen. Click the right two-thirds to advance, left third to go back.
