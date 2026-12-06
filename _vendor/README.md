# Shared vendor libraries

Third-party libraries reused by artifacts under `~/agent-artifacts`. Everything here works offline. Reference files with relative paths from the artifact (for example `../../_vendor/mermaid/11.17.2/mermaid.min.js` from `<project>/<artifact>/index.html`).

| Library | Path | Version | Used for | Checksum |
|---|---|---|---|---|
| Mermaid | `mermaid/11.17.2/mermaid.min.js` (+ `LICENSE.txt`, MIT) | 11.17.2 | Rendering `::: mermaid` and ```` ```mermaid ```` blocks in the browser. Classic script, works from `file://` | npm integrity `sha512-V6K3C8EBdEsPFZXSKMJe6ppQOENxuHARr9GvHX4hh47lAbhMRD9qf4oEK7LoaRQxULMa80/qt5gHO73aCleBBg==`; file SHA-256 `581ed7d74bd9048d0e3a91363927d72ef22942d7722546b27f7cc29e35390eb8` |
| Shiki | `shiki/` (`package.json`, `package-lock.json`, `node_modules/`, `highlight.mjs`) | 4.5.0 | **Build-time** syntax highlighting with `github-light` and `github-dark`. Not loaded in the browser: ES modules don't load from `file://` | npm integrity `sha512-OcRW72ngQvc+MSVWBRIovC/BTW589iUE/Vxav7VeM4RcY9MUjqB+IR6ILG1k9nuW6LiG/nct9uma4/MBtnZbmQ==` (in `package-lock.json`) |
| Geist | `geist/1.9.2/` (`Geist-Variable.woff2`, `Geist-Italic-Variable.woff2`, `GeistMono-Variable.woff2`, `LICENSE.txt`, SIL OFL 1.1) | 1.9.2 | Body and code font via `@font-face` with a relative `url()`, works from `file://` | npm integrity `sha512-UU1x2q5Khob0+i4csFvXk1Ki4DePdu7xISuXyEcj1tzQMg64oN7Kbuy4e5z5QhcUWbbvOMJNs3ZxYQqpsEMV3w==`; file SHA-256 Geist-Variable `3626eba547294501c8a4d662c7d9ea3b49734409a4c5a1ccf12fa86429b1687e`, Geist-Italic-Variable `01115bfdb15e9aacfe1c950d81544061e0b0d2a5228755ec0b9e9ba3ab2c36a9`, GeistMono-Variable `5d93ee62680bbec1abc5405c2658311f9396f6f9a821ef8551ec463887e600d4` |

Mermaid and Shiki matched the npm registry on 2026-10-30, Geist on 2026-12-02.

## Mermaid in a page

```html
<script src="../../_vendor/mermaid/11.17.2/mermaid.min.js"></script>
<script>
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict',
    theme: matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'default' })
  mermaid.run({ querySelector: '.mermaid' })
</script>
```

Put the diagram source, HTML-escaped, in `<pre class="mermaid">…</pre>`. For blocks inside a hidden tab, call `mermaid.run` when the tab is first shown.

## Shiki at build time

```bash
echo '[{"lang":"ts","code":"const a = 1"}]' | node ~/agent-artifacts/_vendor/shiki/highlight.mjs
```

Input: a JSON array of `{ lang, code }`. Output: a JSON array of HTML strings in the same order. Unknown languages fall back to plain text. Batch all blocks into one call (startup is the slow part). For dark mode, add:

```css
@media (prefers-color-scheme: dark) {
  .shiki, .shiki span { color: var(--shiki-dark) !important; background-color: var(--shiki-dark-bg) !important; }
}
```

Example caller: `_types/_lib/md.py` (`highlight`).

## Adding or upgrading a library

1. Download into a new, empty folder outside `_vendor` (for npm: `npm pack <pkg>@<exact version>`, or `npm install --save-exact --ignore-scripts` in its own folder).
2. Compare the npm integrity with `npm view <pkg>@<version> dist.integrity`.
3. Copy only the files needed into `<library>/<version>/` (or a folder with its own `package.json` for build-time tools), with the license.
4. Update this table and every artifact that references the old path.
