// Reader behaviour for the doc and wiki types: page routing (wiki), scroll tracking for the sidebar
// and rail, Mermaid rendering, and the page tools (Copy Markdown, View Markdown, PDF).
(() => {
  const body = document.body
  const isWiki = body.classList.contains('wiki')
  const pages = [...document.querySelectorAll('article.page')]
  const markdown = JSON.parse(document.getElementById('page-md')?.textContent || '{}')
  const rail = document.querySelector('.rail')
  const railNav = rail?.querySelector('nav')
  let current = pages[0]

  // Routing: the hash is a page id, or a heading id that starts with '<page id>--'
  const pageFor = hash => pages.find(p => hash === p.id || hash.startsWith(p.id + '--')) || pages[0]

  function show(hash, scroll) {
    const page = isWiki ? pageFor(hash) : pages[0]
    if (page !== current || !page.classList.contains('current')) {
      pages.forEach(p => p.classList.toggle('current', p === page))
      current = page
      document.querySelectorAll('.nav-page').forEach(a => {
        if (a.getAttribute('href') === '#' + page.id) a.setAttribute('aria-current', 'page')
        else a.removeAttribute('aria-current')
      })
      document.title = page.dataset.title + (isWiki ? ' · ' + body.dataset.title : '')
      renderDiagrams(page)
    }
    const target = hash && hash !== page.id ? document.getElementById(hash) : null
    if (scroll) target ? target.scrollIntoView() : window.scrollTo(0, 0)
    track()
  }

  // Scroll tracking: the current section is the last h2 whose top is above 140px
  function track() {
    const h2s = [...current.querySelectorAll(':scope > h2')]
    let active = null
    for (const h of h2s) if (h.getBoundingClientRect().top < 140) active = h
    active = active || h2s[0]
    document.querySelectorAll('.nav-sections a').forEach(a =>
      a.setAttribute('aria-current', String(!!active && a.getAttribute('href') === '#' + active.id)))
    if (!railNav) return
    // wiki rail: the h3s of the section in view; doc rail: every h2, plus the h3s of the one in view
    const links = []
    const h3sOf = h2 => {
      const out = []
      for (let el = h2?.nextElementSibling; el && el.tagName !== 'H2'; el = el.nextElementSibling)
        if (el.tagName === 'H3') out.push(el)
      return out
    }
    let activeSub = null
    const subs = h3sOf(active)
    for (const h of subs) if (h.getBoundingClientRect().top < 140) activeSub = h
    if (isWiki) subs.forEach(h => links.push([h, '', h === activeSub]))
    else h2s.forEach(h => {
      links.push([h, '', h === active && !activeSub])
      if (h === active) subs.forEach(s => links.push([s, 'sub', s === activeSub]))
    })
    const key = links.map(([h, c, on]) => h.id + c + on).join()
    if (railNav.dataset.key === key) return
    railNav.dataset.key = key
    railNav.innerHTML = ''
    for (const [h, cls, on] of links) {
      const a = document.createElement('a')
      a.href = '#' + h.id
      a.textContent = h.textContent
      if (cls === 'sub') a.className = 'sub'
      a.setAttribute('aria-current', String(on))
      railNav.append(a)
    }
    rail.dataset.empty = String(!links.length)
  }

  // Mermaid (themed by _base/mermaid-theme.js), rendered per page on first view
  const rendered = new Set()
  function renderDiagrams(page) {
    if (!window.artMermaid || rendered.has(page)) return
    rendered.add(page)
    artMermaid.run(page.querySelectorAll('pre.mermaid:not([data-processed])'))
  }

  // Page tools
  const toast = Object.assign(document.createElement('div'), { className: 'toast', role: 'status' })
  document.body.append(toast)
  const say = text => {
    toast.textContent = text
    toast.classList.add('show')
    clearTimeout(say.t)
    say.t = setTimeout(() => toast.classList.remove('show'), 1600)
  }
  const CHECK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>'
  function closeMenus(except) {
    document.querySelectorAll('.tools-menu:not([hidden])').forEach(m => {
      if (m === except) return
      m.hidden = true
      m.closest('.tools').querySelector('.split-toggle').setAttribute('aria-expanded', 'false')
    })
  }
  async function copyPage(md, tools) {
    try { await navigator.clipboard.writeText(md) } catch {
      const t = Object.assign(document.createElement('textarea'), { value: md })
      document.body.append(t); t.select(); document.execCommand('copy'); t.remove()
    }
    const main = tools.querySelector('.split-main')
    const before = main.innerHTML
    main.innerHTML = CHECK + '<span>Copied</span>'
    clearTimeout(main.t)
    main.t = setTimeout(() => { main.innerHTML = before }, 1800)
  }
  document.addEventListener('click', async e => {
    const toggle = e.target.closest('.split-toggle')
    if (toggle) {
      const menu = toggle.closest('.tools').querySelector('.tools-menu')
      closeMenus(menu)
      menu.hidden = !menu.hidden
      toggle.setAttribute('aria-expanded', String(!menu.hidden))
      if (!menu.hidden) menu.querySelector('button').focus()
      return
    }
    const btn = e.target.closest('[data-tool]')
    if (!btn) { if (!e.target.closest('.tools-menu')) closeMenus(); return }
    const tools = btn.closest('.tools')
    closeMenus()
    const md = markdown[current.id] || ''
    if (btn.dataset.tool === 'copy') {
      await copyPage(md, tools)
      if (btn.closest('.tools-menu')) say('Page copied as Markdown')
    } else if (btn.dataset.tool === 'markdown') {
      window.open(URL.createObjectURL(new Blob([md], { type: 'text/plain;charset=utf-8' })), '_blank')
    } else if (btn.dataset.tool === 'pdf') {
      const pdf = current.dataset.pdf
      if (pdf) window.open(pdf, '_blank')
      else window.print()
    }
  })
  document.addEventListener('keydown', e => {
    const open = document.querySelector('.tools-menu:not([hidden])')
    if (!open) {
      if (e.key === 'ArrowDown' && e.target.closest?.('.split-toggle')) { e.preventDefault(); e.target.click() }
      return
    }
    const items = [...open.querySelectorAll('button')]
    const k = items.indexOf(document.activeElement)
    if (e.key === 'Escape') { e.preventDefault(); closeMenus(); open.closest('.tools').querySelector('.split-toggle').focus() }
    else if (e.key === 'ArrowDown') { e.preventDefault(); items[(k + 1) % items.length].focus() }
    else if (e.key === 'ArrowUp') { e.preventDefault(); items[(k - 1 + items.length) % items.length].focus() }
    else if (e.key === 'Tab') closeMenus()
  })

  addEventListener('hashchange', () => show(decodeURIComponent(location.hash.slice(1)), true))
  let ticking = false
  addEventListener('scroll', () => {
    if (ticking) return
    ticking = true
    requestAnimationFrame(() => { ticking = false; track() })
  }, { passive: true })

  const initial = decodeURIComponent(location.hash.slice(1))
  current = null
  show(initial, !!initial)
})()
