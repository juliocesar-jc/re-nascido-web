import gsap from 'gsap'

/*
 * One way of opening and closing for every <details> of the site. The height moves in whole pixels, and what grows or shrinks above
 * the question that was pressed is taken off the scroll in the same frame: the question stays under the pointer.
 */
const running = new WeakMap<HTMLDetailsElement, gsap.core.Tween>()

function run(e: HTMLDetailsElement, opens: boolean, anchor: Element, moving: boolean) {
  running.get(e)?.kill()
  const summary = e.querySelector('summary')!, style = getComputedStyle(e), o = { h: e.getBoundingClientRect().height }
  const place = (change: () => void) => {
    const a = anchor.getBoundingClientRect().top
    change()
    const d = anchor.getBoundingClientRect().top - a
    if (Math.abs(d) > .1) scrollBy({ top: d, behavior: 'instant' })
  }
  const put = () => place(() => { e.style.height = `${Math.round(o.h)}px` })
  const end = () => place(() => {
    if (!opens) { e.open = false; if (e.dataset.name) e.name = e.dataset.name }
    delete e.dataset.closing; delete e.dataset.name; e.style.height = e.style.clipPath = ''; running.delete(e)
  })
  // two with the same name are never open together: the one that is closing gives its name back at the end
  if (opens) { if (e.dataset.name) e.name = e.dataset.name; delete e.dataset.closing; e.style.height = `${o.h}px`; e.open = true }
  else { e.dataset.closing = ''; if (e.name) { e.dataset.name = e.name; e.removeAttribute('name') } }
  if (!moving) return end()
  let to = summary.getBoundingClientRect().bottom - e.getBoundingClientRect().top + parseFloat(style.paddingBottom) + parseFloat(style.borderBottomWidth)
  if (opens) { e.style.height = ''; to = e.getBoundingClientRect().height; e.style.height = `${o.h}px` }
  // the sides stay free, for the paper that is wider than its question
  e.style.clipPath = 'inset(-60px -60px -1px)'
  running.set(e, gsap.to(o, { h: to, duration: Math.min(.6, .3 + Math.abs(to - o.h) / 1400), ease: 'power3.inOut', onUpdate: put, onComplete: end }))
}

/** Answers a click on a <summary> in place of the browser. */
export function fold(summary: Element, moving: boolean) {
  const e = summary.parentElement as HTMLDetailsElement, opens = !e.open || e.dataset.closing !== undefined, name = e.name || e.dataset.name
  // the browser would correct the scroll too, and both together would be too much
  const root = document.documentElement.style; root.overflowAnchor = 'none'; gsap.delayedCall(.8, () => { root.overflowAnchor = '' })
  if (opens && name) for (const x of document.querySelectorAll<HTMLDetailsElement>('details[open]')) if (x !== e && x.name === name) run(x, false, summary, moving)
  run(e, opens, summary, moving)
}
