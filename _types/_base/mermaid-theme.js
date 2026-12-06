// Mermaid themed from the base.css tokens, in light and dark. Load after mermaid.min.js.
//   await artMermaid.run(nodes)   // nodes: pre.mermaid elements (defaults to every one on the page)
window.artMermaid = (() => {
  // Stop Mermaid's own render-on-load (default theme) at once; we render, themed, when asked.
  if (window.mermaid) mermaid.initialize({ startOnLoad: false })
  let ready = false
  function init() {
    if (ready || !window.mermaid) return
    ready = true
    const css = getComputedStyle(document.documentElement)
    const v = name => css.getPropertyValue(name).trim()
    // <body data-mermaid="natural">: draw at natural size (canvas types) instead of shrinking to the column
    const fitWidth = document.body.dataset.mermaid !== 'natural'
    const each = {}
    for (const k of ['state', 'er', 'class', 'journey', 'gantt', 'mindmap', 'timeline', 'architecture', 'requirement', 'gitGraph'])
      each[k] = { useMaxWidth: fitWidth }
    mermaid.initialize({
      startOnLoad: false, securityLevel: 'strict', theme: 'base', ...each,
      flowchart: { htmlLabels: true, curve: 'basis', padding: 14, useMaxWidth: fitWidth },
      sequence: { actorMargin: 60, mirrorActors: false, useMaxWidth: fitWidth },
      themeVariables: {
        fontFamily: 'Geist, system-ui, sans-serif', fontSize: '15px',
        background: v('--bg'), mainBkg: v('--bg'), primaryColor: v('--bg'), primaryBorderColor: v('--line-2'),
        primaryTextColor: v('--fg'), nodeBorder: v('--line-2'),
        secondaryColor: v('--soft'), tertiaryColor: v('--soft'), clusterBkg: v('--soft'), clusterBorder: v('--line-2'),
        lineColor: v('--muted'), textColor: v('--fg-2'), edgeLabelBackground: v('--bg'),
        actorBkg: v('--soft'), actorBorder: v('--line-2'), actorTextColor: v('--fg'),
        signalColor: v('--fg-2'), signalTextColor: v('--fg'),
        labelBoxBkgColor: v('--soft'), labelBoxBorderColor: v('--line-2'), loopTextColor: v('--fg-2'),
        noteBkgColor: v('--amber-soft'), noteBorderColor: v('--amber-line'), noteTextColor: v('--fg'),
        activationBkgColor: v('--hover'), activationBorderColor: v('--line-2'),
      },
    })
  }
  async function run(nodes) {
    if (!window.mermaid) return
    nodes = nodes || document.querySelectorAll('pre.mermaid:not([data-processed])')
    if (!nodes.length) return
    await document.fonts.ready
    init()
    // Inside a scaled parent (canvas zoom, a fitted slide) Mermaid would measure shrunken text:
    // remove every ancestor transform while it renders, then put them back.
    const scaled = []
    for (let el = nodes[0].parentElement; el; el = el.parentElement)
      if (getComputedStyle(el).transform !== 'none') { scaled.push([el, el.style.transform]); el.style.transform = 'none' }
    try { await mermaid.run({ nodes }) } catch (e) { console.error(e) }
    for (const [el, t] of scaled) el.style.transform = t
  }
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
    if (document.querySelector('pre.mermaid[data-processed]')) location.reload()
  })
  return { run }
})()
