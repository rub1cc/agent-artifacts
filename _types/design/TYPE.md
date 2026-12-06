# Design

A canvas of artboards: website and app screens, landing pages, UI mockups, wireframes, posters, social posts, ads, invitations. Each board is a fixed-size frame you can pan and zoom around, like a design tool. A working interactive tool is an **app**; a design system reference is a **doc** or **wiki**.

## Files

| File | You write it | Role |
|---|---|---|
| `index.html` | yes: the `<style>` block and the `.board` figures | The canvas |
| `artifact.json` | fields only | `title`, `description`, `sample` |
| `assets/` | optional | Images, logos (relative paths) |

Runtime (linked): `_types/design/canvas.css`, `canvas.js`.

## Boards

```html
<figure class="board" data-name="Home, desktop" style="width:1440px;height:900px">…</figure>
```

- Common sizes: desktop 1440×900, laptop 1280×800, tablet 834×1194, mobile 390×844, A4 poster 794×1123, social square 1080×1080, story 1080×1920, OG image 1200×630.
- Boards sit in a row with 120px gaps. Use `<div class="group">` to place related boards together, or `class="world rows"` for vertical flow.
- Boards are white with dark text by default, independent of the viewer's theme (they are the design). Add `.themed` to follow the light/dark tokens instead.
- Content inside boards is plain HTML and CSS: real text, real layout, no screenshots of designs. Scope styles under `.board` in the `<style>` block; define the design's own tokens there (`--brand`, fonts...).
- Each board's label shows its name and size; clicking it zooms to the board.
- Show variants side by side (desktop + mobile, light + dark, A/B) rather than across separate artifacts.
- Placeholder copy and imagery must look intentional; mark invented data with `"sample": true`.

Keys: drag the background or scroll to pan, Cmd/Ctrl + scroll or pinch to zoom, space + drag over boards, `1` fit, `0` 100%, `+`/`-`. Print puts one board per page.
