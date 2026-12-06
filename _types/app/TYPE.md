# App

Interactive things people use: calculators, converters, playgrounds, simulators, trackers, forms, games, small websites. If people mostly read it, pick **doc**, **data** or **slides** instead.

## Files

| File | You write it | Role |
|---|---|---|
| `index.html` | yes | The app: markup, `<style>`, `<script>` |
| `artifact.json` | fields only | `title`, `description`, `sample` |
| `assets/`, extra `.js`/`.css` | optional | Split out once index.html passes ~800 lines |

## Rules

- Link `_types/_base/base.css` first and build on its tokens and classes (`.btn`, `.table`, `.chip`, inputs). Don't redefine colours or fonts unless the app is deliberately branded.
- Works offline from `file://` and from the gallery server: classic scripts only (no ES module imports of local files), libraries from `_vendor/` only.
- State that should survive a reload goes in `localStorage` under one key, `artifact:<title>`. Offer export (JSON/CSV download) when the data matters.
- Every control is a real `<button>`, `<input>`, `<select>` with a label; keyboard reachable; visible focus.
- Light and dark both work (use the tokens). Usable at 390px wide.
- Mock behaviour and invented data are labelled in the UI (`<span class="sample">Sample data</span>`) and `"sample": true` is set.
- Games: original mechanics and art only.
