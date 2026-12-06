// Artifact actions: the rename / move / delete menu, shared by the gallery and the viewer.
//   Actions.open(button, item, { align: 'right' | 'left', info, extra, onDone })
//     item:   { path, title, updated } from /api/artifacts
//     info:   optional HTML shown at the top of the menu
//     extra:  optional [{ id, label, icon, key, run(item) }] shown above Rename
//     onDone: (action, result) after a rename, move or delete succeeded
//   Actions.say(text) shows a toast.
window.Actions = (() => {
  const ICON = {
    rename: '<path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L8 18l-4 1 1-4z"/><path d="m14.5 5.5 3 3"/>',
    move: '<path d="M4 19v-4a6 6 0 0 1 6-6h10"/><path d="m16 5 4 4-4 4"/>',
    delete: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/>',
    chev: '<path d="m9 6 6 6-6 6"/>',
    folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
  }
  const svg = (d, cls = '') => `<svg viewBox="0 0 24 24"${cls ? ` class="${cls}"` : ''} aria-hidden="true">${d}</svg>`
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])

  // DOM, created once
  const menu = Object.assign(document.createElement('div'), { className: 'ctx', hidden: true })
  menu.setAttribute('role', 'menu'); menu.setAttribute('aria-label', 'Artifact actions')
  const sub = Object.assign(document.createElement('div'), { className: 'ctx sub', hidden: true })
  sub.setAttribute('role', 'menu'); sub.setAttribute('aria-label', 'Move to')
  const dlg = document.createElement('dialog')
  dlg.className = 'ask'
  dlg.innerHTML = '<form method="dialog"><h2></h2><p></p><input autocomplete="off" spellcheck="false"><div class="err" role="alert"></div><div class="btns"><button class="btn" type="button" data-cancel>Cancel</button><button class="btn primary" data-ok></button></div></form>'
  const toast = Object.assign(document.createElement('div'), { className: 'toast' })
  toast.setAttribute('role', 'status')
  document.body.append(menu, sub, dlg, toast)

  let target = null, opener = null, opts = {}

  function say(text) {
    toast.textContent = text; toast.classList.add('show')
    clearTimeout(say.t); say.t = setTimeout(() => toast.classList.remove('show'), 1800)
  }

  async function api(path, body) {
    const r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Agent-Artifacts': '1' }, body: JSON.stringify(body) })
    const data = await r.json().catch(() => ({ error: r.statusText }))
    if (!r.ok) throw new Error(data.error || r.statusText)
    return data
  }

  function place(el, x, y, alignRight) {
    el.hidden = false
    const w = el.offsetWidth, h = el.offsetHeight
    let left = alignRight ? x - w : x, top = y
    if (left + w > innerWidth - 8) left = innerWidth - w - 8
    if (left < 8) left = 8
    if (top + h > innerHeight - 8) top = Math.max(8, innerHeight - h - 8)
    el.style.left = left + 'px'; el.style.top = top + 'px'
  }

  function open(btn, item, options = {}) {
    if (opener === btn) return close(true)
    close()
    target = item; opener = btn; opts = options
    const extra = (opts.extra || []).map(x => `<button role="menuitem" data-extra="${x.id}">${svg(x.icon)}${esc(x.label)}${x.key ? `<span class="k">${x.key}</span>` : ''}</button>`).join('')
    menu.innerHTML = (opts.info ? `<div class="info">${opts.info}</div><hr>` : '') +
      (extra ? extra + '<hr>' : '') +
      `<button role="menuitem" data-act="rename">${svg(ICON.rename)}Rename<span class="k">R</span></button>` +
      `<button role="menuitem" data-act="move" aria-haspopup="menu" aria-expanded="false">${svg(ICON.move)}Move to${svg(ICON.chev, 'chev')}</button>` +
      `<hr><button role="menuitem" data-act="delete" class="danger">${svg(ICON.delete)}Delete</button>`
    btn.setAttribute('aria-expanded', 'true')
    const r = btn.getBoundingClientRect()
    const right = opts.align !== 'left'
    place(menu, right ? r.right : r.left, r.bottom + 8, right)
    if (r.bottom + 8 + menu.offsetHeight > innerHeight - 8 && r.top > menu.offsetHeight + 16) place(menu, right ? r.right : r.left, r.top - menu.offsetHeight - 8, right)
    menu.querySelector('button').focus()
  }

  function close(refocus) {
    menu.hidden = true; sub.hidden = true
    if (opener) { opener.setAttribute('aria-expanded', 'false'); if (refocus) opener.focus() }
    opener = null
  }

  async function openMove(focusFirst) {
    const item = target
    const btn = menu.querySelector('[data-act="move"]')
    btn.setAttribute('aria-expanded', 'true'); btn.classList.add('on')
    const folders = await fetch('/api/folders').then(r => r.json())
    if (item !== target || menu.hidden) return
    const parent = item.path.split('/').slice(0, -1).join('/')
    const options = folders.filter(f => f.path !== item.path && !f.path.startsWith(item.path + '/'))
    sub.innerHTML = '<div class="head">Move to</div>' + options.map(f => {
      const depth = f.path.split('/').length - 1, name = f.path.split('/').pop(), here = f.path === parent
      return `<button role="menuitem" data-dest="${esc(f.path)}" ${here ? 'disabled' : ''} style="padding-left:${12 + depth * 18}px" title="${esc(f.path)}">${svg(ICON.folder)}<span>${esc(name)}</span>${here ? '<span class="here">current</span>' : ''}</button>`
    }).join('') + `<hr><button role="menuitem" data-dest="">${svg(ICON.plus)}New folder…</button>`
    const m = menu.getBoundingClientRect(), b = btn.getBoundingClientRect()
    sub.hidden = false
    let x = m.right + 6
    if (x + sub.offsetWidth > innerWidth - 8) x = m.left - sub.offsetWidth - 6
    place(sub, x, b.top - 34)
    if (focusFirst) sub.querySelector('button:not(:disabled)')?.focus()
  }
  function closeMove() {
    sub.hidden = true
    const b = menu.querySelector('[data-act="move"]')
    b?.classList.remove('on'); b?.setAttribute('aria-expanded', 'false')
  }

  function ask({ title, text = '', value = null, placeholder = '', ok, danger = false, check }) {
    const [h, p, input, err, okBtn] = ['h2', 'p', 'input', '.err', '[data-ok]'].map(s => dlg.querySelector(s))
    h.textContent = title
    p.textContent = text; p.hidden = !text
    input.hidden = value === null; input.value = value ?? ''; input.placeholder = placeholder
    err.textContent = ''
    okBtn.textContent = ok; okBtn.className = 'btn ' + (danger ? 'danger' : 'primary')
    return new Promise(resolve => {
      let result = null
      dlg.querySelector('[data-cancel]').onclick = () => dlg.close()
      dlg.querySelector('form').onsubmit = async e => {
        e.preventDefault()
        okBtn.disabled = true
        try { result = await check(value === null ? true : input.value); dlg.close() }
        catch (x) { err.textContent = x.message }
        okBtn.disabled = false
      }
      dlg.onclose = () => resolve(result)
      dlg.showModal()
      if (value !== null) { input.focus(); input.select() } else okBtn.focus()
    })
  }

  async function act(name, dest) {
    const item = target, done = opts.onDone || (() => {})
    close()
    if (!item) return
    if (name === 'rename') {
      const r = await ask({ title: 'Rename', value: item.title, ok: 'Rename',
        check: v => { if (!v.trim()) throw new Error('Enter a title'); return api('/api/rename', { path: item.path, title: v }) } })
      if (r) { say('Renamed'); done('rename', r) }
    } else if (name === 'move') {
      if (!dest) {
        const r = await ask({ title: 'Move to a new folder', text: 'A folder under ~/agent-artifacts. Lowercase and hyphens; use / for subfolders.', value: '', placeholder: 'project-name or project/group', ok: 'Move',
          check: v => api('/api/move', { path: item.path, dest: v.trim() }) })
        if (r) { say(`Moved to ${r.path.split('/').slice(0, -1).join('/')}`); done('move', r) }
        return
      }
      try { const r = await api('/api/move', { path: item.path, dest }); say(`Moved to ${dest}`); done('move', r) }
      catch (x) { say(x.message) }
    } else if (name === 'delete') {
      const inside = (opts.nested ?? 0)
      const r = await ask({ title: `Delete “${item.title}”?`, ok: 'Move to Trash', danger: true,
        text: `The folder ${item.path} moves to the Trash; you can restore it from there.` + (inside ? ` The ${inside} artifact${inside > 1 ? 's' : ''} inside it ${inside > 1 ? 'go' : 'goes'} too.` : ''),
        check: () => api('/api/delete', { path: item.path }) })
      if (r) { say('Moved to Trash'); done('delete', r) }
    }
  }

  document.addEventListener('click', e => {
    const a = e.target.closest('.ctx:not(.sub) button')
    if (a) {
      if (a.dataset.extra) { const x = (opts.extra || []).find(x => x.id === a.dataset.extra); const item = target; close(); return x?.run(item) }
      return a.dataset.act === 'move' ? openMove(false) : act(a.dataset.act)
    }
    const d = e.target.closest('.ctx.sub button')
    if (d && !d.disabled) return act('move', d.dataset.dest)
    if (!e.target.closest('.ctx') && !e.target.closest('[aria-haspopup="menu"]')) close()
  }, true)
  menu.addEventListener('pointerover', e => {
    const b = e.target.closest('button')
    if (!b) return
    if (b.dataset.act === 'move') { if (sub.hidden) openMove(false) } else closeMove()
  })
  addEventListener('keydown', e => {
    if (menu.hidden) return
    const inSub = !!e.target.closest('.ctx.sub')
    const list = [...(inSub ? sub : menu).querySelectorAll('button:not(:disabled)')]
    const k = list.indexOf(document.activeElement)
    const moveBtn = menu.querySelector('[data-act="move"]')
    if (e.key === 'Escape') { e.preventDefault(); if (inSub) { closeMove(); moveBtn.focus() } else close(true) }
    else if (e.key === 'ArrowDown') { e.preventDefault(); list[(k + 1) % list.length]?.focus() }
    else if (e.key === 'ArrowUp') { e.preventDefault(); list[(k - 1 + list.length) % list.length]?.focus() }
    else if (e.key === 'ArrowRight' && document.activeElement === moveBtn) { e.preventDefault(); openMove(true) }
    else if (e.key === 'ArrowLeft' && inSub) { e.preventDefault(); closeMove(); moveBtn.focus() }
    else if (!inSub && (e.key === 'r' || e.key === 'R')) { e.preventDefault(); act('rename') }
    else if (!inSub && (e.key === 'm' || e.key === 'M')) { e.preventDefault(); openMove(true) }
    else if (!inSub && (e.key === 'Delete' || e.key === 'Backspace')) { e.preventDefault(); act('delete') }
    else if (!inSub && !e.metaKey && !e.ctrlKey) {
      const x = (opts.extra || []).find(x => x.key && x.key.toLowerCase() === e.key.toLowerCase())
      if (x) { e.preventDefault(); const item = target; close(); x.run(item) }
      else if (e.key === 'Tab') close()
    }
  })
  addEventListener('scroll', () => close(), { passive: true })
  addEventListener('resize', () => close())
  addEventListener('blur', () => close())

  return { open, close, say, isOpen: () => !menu.hidden || dlg.open }
})()
