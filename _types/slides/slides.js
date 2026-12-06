// Slides: keyboard and click navigation, fit-to-window scaling, #n in the URL, O for an overview grid.
(() => {
  const body = document.body
  const box = document.querySelector('.slides')
  const slides = [...box.querySelectorAll(':scope > .slide, :scope > .thumb > .slide')]
  let i = Math.min(Math.max(parseInt(location.hash.slice(1)) - 1 || 0, 0), slides.length - 1)

  const bar = document.createElement('div')
  bar.className = 'deck-bar no-print'
  bar.innerHTML = '<button type="button" data-go="-1" aria-label="Previous slide">←</button><button type="button" data-go="1" aria-label="Next slide">→</button><button type="button" data-act="overview">Overview</button><button type="button" data-act="full">Full screen</button><button type="button" data-act="print">PDF</button><span class="count"></span>'
  const progress = Object.assign(document.createElement('div'), { className: 'progress no-print' })
  body.append(bar, progress)

  function fit() {
    const s = Math.min(innerWidth / 1600, innerHeight / 900) * (body.classList.contains('overview') ? 1 : .96)
    document.documentElement.style.setProperty('--scale', s)
  }
  function go(n) {
    i = Math.min(Math.max(n, 0), slides.length - 1)
    slides.forEach((s, k) => s.classList.toggle('current', k === i))
    bar.querySelector('.count').textContent = `${i + 1} / ${slides.length}`
    progress.style.width = `${((i + 1) / slides.length) * 100}%`
    history.replaceState(null, '', '#' + (i + 1))
    if (window.artMermaid) artMermaid.run(slides[i].querySelectorAll('pre.mermaid:not([data-processed])'))
  }
  function overview(on) {
    body.classList.toggle('overview', on)
    if (on) {
      slides.forEach(s => {
        if (!s.parentElement.classList.contains('thumb')) {
          const t = document.createElement('div'); t.className = 'thumb'
          s.before(t); t.append(s)
        }
        s.style.display = 'flex'
      })
      const w = slides[0].parentElement.clientWidth
      document.documentElement.style.setProperty('--thumb', w / 1600)
      slides[i].scrollIntoView({ block: 'center' })
    } else {
      slides.forEach(s => { s.style.display = ''; const t = s.parentElement; if (t.classList.contains('thumb')) { t.before(s); t.remove() } })
      fit()
    }
  }

  addEventListener('keydown', e => {
    if (e.target.closest('input, textarea, select, [contenteditable]')) return
    const k = e.key
    if (['ArrowRight', 'ArrowDown', 'PageDown', ' '].includes(k)) { e.preventDefault(); go(i + 1) }
    else if (['ArrowLeft', 'ArrowUp', 'PageUp'].includes(k)) { e.preventDefault(); go(i - 1) }
    else if (k === 'Home') go(0)
    else if (k === 'End') go(slides.length - 1)
    else if (k === 'o' || k === 'O') overview(!body.classList.contains('overview'))
    else if (k === 'Escape' && body.classList.contains('overview')) overview(false)
    else if (k === 'f' || k === 'F') document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()
  })
  addEventListener('click', e => {
    const b = e.target.closest('button')
    if (b?.dataset.go) return go(i + Number(b.dataset.go))
    if (b?.dataset.act === 'overview') return overview(!body.classList.contains('overview'))
    if (b?.dataset.act === 'full') return document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()
    if (b?.dataset.act === 'print') return window.print()
    if (body.classList.contains('overview')) {
      const s = e.target.closest('.slide')
      if (s) { go(slides.indexOf(s)); overview(false) }
      return
    }
    if (e.target.closest('a, button, input, select, textarea, summary')) return
    go(i + (e.clientX > innerWidth / 3 ? 1 : -1))
  })
  let tx = null
  addEventListener('touchstart', e => { tx = e.touches[0].clientX }, { passive: true })
  addEventListener('touchend', e => { if (tx == null) return; const dx = e.changedTouches[0].clientX - tx; if (Math.abs(dx) > 40) go(i + (dx < 0 ? 1 : -1)); tx = null })
  addEventListener('mousemove', () => { body.classList.add('show-bar'); clearTimeout(fit.t); fit.t = setTimeout(() => body.classList.remove('show-bar'), 1800) })
  addEventListener('resize', fit)
  addEventListener('beforeprint', () => window.artMermaid && artMermaid.run())
  // Draw every slide's diagrams once, off-screen, so overview and print/PDF show them too.
  async function prerender() {
    if (!window.artMermaid) return
    for (const s of slides) {
      const nodes = s.querySelectorAll('pre.mermaid:not([data-processed])')
      if (!nodes.length) continue
      s.classList.add('measuring')
      await artMermaid.run(nodes)
      s.classList.remove('measuring')
    }
  }
  fit(); go(i); prerender()
})()
