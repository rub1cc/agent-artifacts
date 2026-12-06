// Canvas: pan (drag the background, or scroll), zoom (Cmd/Ctrl + scroll, pinch, + and -), fit (1), 100% (0).
// Boards: <figure class="board" data-name="Desktop" style="width:1440px;height:900px">…</figure>
// Canvas.fit() after content changes size (the diagram type calls it after Mermaid renders).
window.Canvas = (() => {
  const vp = document.querySelector('.viewport')
  const world = vp.querySelector('.world')
  let x = 0, y = 0, z = 1
  const root = document.documentElement

  const tools = document.createElement('div')
  tools.className = 'canvas-tools no-print'
  tools.innerHTML = '<button type="button" data-z="out" aria-label="Zoom out">−</button><span class="zoom"></span><button type="button" data-z="in" aria-label="Zoom in">+</button><button type="button" data-z="fit">Fit</button><button type="button" data-z="100">100%</button>'
  document.body.append(tools)

  function apply() {
    world.style.transform = `translate(${x}px, ${y}px) scale(${z})`
    root.style.setProperty('--z', z)
    vp.style.setProperty('--bgx', x + 'px'); vp.style.setProperty('--bgy', y + 'px')
    tools.querySelector('.zoom').textContent = Math.round(z * 100) + '%'
  }
  function zoomAt(nz, cx = innerWidth / 2, cy = innerHeight / 2) {
    nz = Math.min(8, Math.max(.05, nz))
    x = cx - (cx - x) * (nz / z); y = cy - (cy - y) * (nz / z); z = nz
    apply()
  }
  function fitTo(el) {
    const pad = 60, top = el === world ? 70 : 90, max = el === world ? 1 : 2
    let w, h, ox, oy
    if (el === world) { w = world.scrollWidth; h = world.scrollHeight; ox = 0; oy = 0 }
    else {
      const r = el.getBoundingClientRect()
      w = r.width / z; h = r.height / z; ox = (r.left - x) / z; oy = (r.top - y) / z
    }
    z = Math.min((innerWidth - pad * 2) / w, (innerHeight - top - pad) / h, max)
    x = (innerWidth - w * z) / 2 - ox * z
    y = top + (innerHeight - top - pad - h * z) / 2 - oy * z
    apply()
  }
  const fit = () => fitTo(world)

  // labels
  function labels() {
    world.querySelectorAll('.board').forEach(b => {
      if (b.parentElement.classList.contains('frame')) return
      const frame = document.createElement('div')
      frame.className = 'frame'
      b.before(frame)
      const l = document.createElement('div')
      l.className = 'board-label no-print'
      const size = b.classList.contains('auto') ? '' : `${b.offsetWidth} × ${b.offsetHeight}`
      l.innerHTML = `${b.dataset.name || ''}<span>${size}</span>`
      l.addEventListener('click', () => fitTo(b))
      frame.append(l, b)
    })
  }

  // pan and zoom
  let drag = null
  vp.addEventListener('pointerdown', e => {
    const onBoard = e.target.closest('.board') && !e.target.closest('.board-label')
    if (e.button !== 0 && e.button !== 1) return
    if (onBoard && !spaceDown && e.button !== 1) return
    drag = { sx: e.clientX - x, sy: e.clientY - y }
    vp.setPointerCapture(e.pointerId); vp.classList.add('panning')
  })
  vp.addEventListener('pointermove', e => { if (drag) { x = e.clientX - drag.sx; y = e.clientY - drag.sy; apply() } })
  vp.addEventListener('pointerup', () => { drag = null; vp.classList.remove('panning') })
  vp.addEventListener('wheel', e => {
    e.preventDefault()
    if (e.ctrlKey || e.metaKey) zoomAt(z * Math.exp(-e.deltaY * .01), e.clientX, e.clientY)
    else { x -= e.deltaX; y -= e.deltaY; apply() }
  }, { passive: false })
  let spaceDown = false
  addEventListener('keydown', e => {
    if (e.target.closest('input, textarea, select, [contenteditable]')) return
    if (e.key === ' ') { spaceDown = true; vp.style.cursor = 'grab'; e.preventDefault() }
    else if (e.key === '+' || e.key === '=') zoomAt(z * 1.25)
    else if (e.key === '-') zoomAt(z / 1.25)
    else if (e.key === '0') zoomAt(1)
    else if (e.key === '1') fit()
  })
  addEventListener('keyup', e => { if (e.key === ' ') { spaceDown = false; vp.style.cursor = '' } })
  tools.addEventListener('click', e => {
    const k = e.target.closest('button')?.dataset.z
    if (k === 'in') zoomAt(z * 1.25)
    else if (k === 'out') zoomAt(z / 1.25)
    else if (k === 'fit') fit()
    else if (k === '100') zoomAt(1)
  })

  labels(); apply()
  document.fonts.ready.then(fit)
  return { fit, fitTo, refresh() { labels(); fit() } }
})()
