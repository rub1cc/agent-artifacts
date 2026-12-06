// Data: declarative SVG charts read from <script type="application/json" id="data">.
//   <div class="chart" data-kind="line|area|bar|hbar|stacked|spark" data-from="key.path" data-format="number|percent|currency:USD|compact"></div>
// Series shape: { "labels": [...], "series": [{ "name": "Revenue", "values": [...] }] }
// Re-render after changing window.DATA with Data.render().
window.Data = (() => {
  const NS = 'http://www.w3.org/2000/svg'
  const el = (tag, attrs = {}, parent) => {
    const n = document.createElementNS(NS, tag)
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v)
    if (parent) parent.append(n)
    return n
  }
  const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  const colors = () => [1, 2, 3, 4, 5, 6].map(i => css('--c' + i))
  const get = (obj, path) => path.split('.').reduce((o, k) => (o == null ? o : o[k]), obj)

  // max: the largest absolute value the chart shows, so every label of one chart uses the same notation
  function formatter(spec = 'number', max = 0) {
    const [kind, arg] = spec.split(':')
    const lang = document.documentElement.lang || 'en'
    const compact = max >= 1e4
    if (kind === 'percent') return v => new Intl.NumberFormat(lang, { style: 'percent', maximumFractionDigits: 1 }).format(v)
    if (kind === 'currency') return v => new Intl.NumberFormat(lang, { style: 'currency', currency: arg || 'USD', notation: compact ? 'compact' : 'standard', maximumFractionDigits: compact ? 1 : 0 }).format(v)
    if (kind === 'compact') return v => new Intl.NumberFormat(lang, { notation: 'compact', maximumFractionDigits: 1 }).format(v)
    return v => new Intl.NumberFormat(lang, { maximumFractionDigits: 2 }).format(v)
  }

  function ticks(min, max, n = 4) {
    if (min === max) max = min + 1
    const step0 = (max - min) / n
    const mag = 10 ** Math.floor(Math.log10(step0))
    const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= step0)
    const lo = Math.floor(min / step) * step, hi = Math.ceil(max / step) * step
    const out = []
    for (let v = lo; v <= hi + step / 2; v += step) out.push(+v.toFixed(10))
    return out
  }

  function draw(box) {
    const data = get(window.DATA || {}, box.dataset.from)
    if (!data) { box.textContent = 'No data: ' + box.dataset.from; return }
    const kind = box.dataset.kind || 'line'
    const pal = colors()
    const series = data.series.map((s, k) => ({ ...s, color: s.color || pal[k % pal.length] }))
    const fmt = formatter(box.dataset.format, Math.max(...series.flatMap(s => s.values.map(Math.abs))))
    const labels = data.labels || series[0].values.map((_, k) => k + 1)
    box.querySelectorAll('svg, .tip').forEach(n => n.remove())
    const W = box.clientWidth, H = box.clientHeight
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': box.getAttribute('aria-label') || series.map(s => s.name).join(', ') }, box)

    if (kind === 'spark') {
      const v = series[0].values, lo = Math.min(...v), hi = Math.max(...v)
      const x = k => (k / (v.length - 1)) * W, y = n => H - 2 - ((n - lo) / (hi - lo || 1)) * (H - 4)
      el('path', { class: 'line', d: v.map((n, k) => `${k ? 'L' : 'M'}${x(k)},${y(n)}`).join(''), stroke: series[0].color, 'stroke-width': 1.5 }, svg)
      return
    }

    const horizontal = kind === 'hbar'
    const stacked = kind === 'stacked'
    const all = stacked ? labels.map((_, k) => series.reduce((a, s) => a + (s.values[k] || 0), 0)) : series.flatMap(s => s.values)
    const isBar = ['bar', 'hbar', 'stacked'].includes(kind)
    const t = ticks(isBar ? Math.min(0, ...all) : Math.min(...all), Math.max(...all))
    const lo = t[0], hi = t[t.length - 1]
    const left = horizontal ? Math.min(160, Math.max(...labels.map(l => String(l).length)) * 7 + 12) : Math.max(...t.map(v => fmt(v).length)) * 7 + 10
    const pad = { l: left, r: 8, t: 8, b: horizontal ? 22 : 24 }
    const iw = W - pad.l - pad.r, ih = H - pad.t - pad.b
    const grid = el('g', { class: 'grid' }, svg), axis = el('g', { class: 'axis' }, svg)
    const scale = v => (v - lo) / (hi - lo)

    if (horizontal) {
      t.forEach(v => {
        const x = pad.l + scale(v) * iw
        el('line', { x1: x, x2: x, y1: pad.t, y2: pad.t + ih }, grid)
        el('text', { x, y: H - 4, 'text-anchor': 'middle' }, axis).textContent = fmt(v)
      })
      const band = ih / labels.length, bh = Math.min(28, band * .7) / series.length
      labels.forEach((lab, k) => {
        el('text', { x: pad.l - 8, y: pad.t + band * k + band / 2 + 4, 'text-anchor': 'end' }, axis).textContent = lab
        series.forEach((s, j) => {
          const v = s.values[k], x0 = pad.l + scale(Math.min(0, v)) * iw
          const r = el('rect', { class: 'bar', x: x0, y: pad.t + band * k + (band - bh * series.length) / 2 + j * bh, width: Math.abs(scale(v) - scale(0)) * iw, height: bh - 2, rx: 3, fill: s.color }, svg)
          hover(r, k)
        })
      })
    } else {
      t.forEach(v => {
        const y = pad.t + (1 - scale(v)) * ih
        el('line', { x1: pad.l, x2: pad.l + iw, y1: y, y2: y }, grid)
        el('text', { x: pad.l - 8, y: y + 4, 'text-anchor': 'end' }, axis).textContent = fmt(v)
      })
      const n = labels.length
      const xAt = k => isBar ? pad.l + (iw / n) * (k + .5) : pad.l + (n === 1 ? iw / 2 : (k / (n - 1)) * iw)
      const every = Math.ceil(n / Math.max(1, Math.floor(iw / 72)))
      labels.forEach((lab, k) => {
        if (k % every) return
        el('text', { x: xAt(k), y: H - 6, 'text-anchor': isBar ? 'middle' : k === 0 ? 'start' : k === n - 1 ? 'end' : 'middle' }, axis).textContent = lab
      })
      const yAt = v => pad.t + (1 - scale(v)) * ih
      if (isBar) {
        const band = iw / n, bw = Math.min(48, band * .7)
        labels.forEach((_, k) => {
          let base = 0
          series.forEach((s, j) => {
            const v = s.values[k] || 0
            const w = stacked ? bw : bw / series.length
            const x = xAt(k) - bw / 2 + (stacked ? 0 : j * w)
            const y0 = stacked ? base : 0, y1 = y0 + v
            if (stacked) base = y1
            const r = el('rect', { class: 'bar', x, y: Math.min(yAt(y0), yAt(y1)), width: Math.max(1, w - (stacked ? 0 : 2)), height: Math.abs(yAt(y1) - yAt(y0)), rx: stacked ? 0 : 3, fill: s.color }, svg)
            hover(r, k)
          })
        })
      } else {
        series.forEach(s => {
          const d = s.values.map((v, k) => `${k ? 'L' : 'M'}${xAt(k)},${yAt(v)}`).join('')
          if (kind === 'area') el('path', { class: 'area', d: `${d}L${xAt(n - 1)},${yAt(Math.max(lo, 0))}L${xAt(0)},${yAt(Math.max(lo, 0))}Z`, fill: s.color }, svg)
          el('path', { class: 'line', d, stroke: s.color }, svg)
        })
        const cross = el('line', { class: 'cross', y1: pad.t, y2: pad.t + ih, visibility: 'hidden' }, svg)
        const dots = series.map(s => el('circle', { class: 'dot', r: 4, fill: s.color, visibility: 'hidden' }, svg))
        svg.addEventListener('pointermove', e => {
          const r = svg.getBoundingClientRect()
          const k = Math.max(0, Math.min(n - 1, Math.round(((e.clientX - r.left - pad.l) / iw) * (n - 1))))
          cross.setAttribute('x1', xAt(k)); cross.setAttribute('x2', xAt(k)); cross.setAttribute('visibility', 'visible')
          dots.forEach((d, j) => { d.setAttribute('cx', xAt(k)); d.setAttribute('cy', yAt(series[j].values[k])); d.setAttribute('visibility', 'visible') })
          tip(k, xAt(k), Math.min(...series.map(s => yAt(s.values[k]))))
        })
        svg.addEventListener('pointerleave', () => { cross.setAttribute('visibility', 'hidden'); dots.forEach(d => d.setAttribute('visibility', 'hidden')); hideTip() })
      }
    }

    function hover(rect, k) {
      rect.addEventListener('pointerenter', () => {
        const b = rect.getBBox()
        tip(k, b.x + b.width / 2, b.y)
      })
      rect.addEventListener('pointerleave', hideTip)
    }
    function tip(k, x, y) {
      let tipEl = box.querySelector('.tip')
      if (!tipEl) tipEl = Object.assign(document.createElement('div'), { className: 'tip' }), box.append(tipEl)
      tipEl.innerHTML = `<b>${labels[k]}</b>` + series.map(s => `<div class="row"><span><i style="display:inline-block;width:8px;height:8px;border-radius:2px;background:${s.color};margin-right:6px"></i>${s.name}</span><span>${fmt(s.values[k])}</span></div>`).join('')
      tipEl.style.left = Math.max(70, Math.min(W - 70, x)) + 'px'
      tipEl.style.top = y + 'px'
    }
    function hideTip() { box.querySelector('.tip')?.remove() }

    if (series.length > 1 && !box.nextElementSibling?.classList.contains('legend')) {
      const lg = document.createElement('div')
      lg.className = 'legend'
      lg.innerHTML = series.map(s => `<span><i style="background:${s.color}"></i>${s.name}</span>`).join('')
      box.after(lg)
    }
  }

  function render() {
    const src = document.getElementById('data')
    if (src && !window.DATA) window.DATA = JSON.parse(src.textContent)
    document.querySelectorAll('.chart[data-from]').forEach(draw)
  }
  const ro = new ResizeObserver(entries => entries.forEach(e => e.target.isConnected && draw(e.target)))
  addEventListener('DOMContentLoaded', () => { render(); document.querySelectorAll('.chart[data-from]').forEach(c => ro.observe(c)) })
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', render)
  return { render, format: formatter }
})()
