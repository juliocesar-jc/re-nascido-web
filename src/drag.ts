import { useEffect, type RefObject } from 'react'

/**
 * Lets a mouse drag a list that scrolls sideways, as a finger does. Touch and pen already do it by themselves.
 * A drag never counts as a click on what is under the pointer, and the list comes to rest on its nearest item.
 */
export function useDrag(ref: RefObject<HTMLElement | null>, on = true) {
  useEffect(() => {
    const el = ref.current
    if (!el || !on) return
    const stop = new AbortController(), o = { signal: stop.signal }
    let x = 0, from = 0, id = -1, moved = false
    el.addEventListener('pointerdown', (e) => {
      moved = false
      if (e.pointerType !== 'mouse' || e.button !== 0 || el.scrollWidth <= el.clientWidth + 1) return
      x = e.clientX; from = el.scrollLeft; id = e.pointerId
    }, o)
    addEventListener('pointermove', (e) => {
      if (e.pointerId !== id) return
      const d = e.clientX - x
      if (!moved && Math.abs(d) < 6) return
      if (!moved) { moved = true; el.style.scrollSnapType = 'none'; el.dataset.dragging = '' }
      el.scrollLeft = from - d
    }, o)
    const end = (e: PointerEvent) => {
      if (e.pointerId !== id) return
      id = -1
      if (!moved) return
      delete el.dataset.dragging
      // rest on the item in the middle, a little further in the direction of the drag
      const c = el.scrollLeft + el.clientWidth / 2 + Math.sign(from - el.scrollLeft) * -el.clientWidth * .18
      let best = el.children[0] as HTMLElement, far = Infinity
      for (const k of el.children) { const h = k as HTMLElement, d = Math.abs(h.offsetLeft + h.offsetWidth / 2 - c); if (d < far) { far = d; best = h } }
      el.scrollTo({ left: best.offsetLeft + best.offsetWidth / 2 - el.clientWidth / 2, behavior: 'smooth' })
      setTimeout(() => { el.style.scrollSnapType = '' }, 420)
    }
    addEventListener('pointerup', end, o); addEventListener('pointercancel', end, o)
    // the click that the browser sends at the end of a drag is not a choice
    el.addEventListener('click', (e) => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false } }, { ...o, capture: true })
    el.addEventListener('dragstart', (e) => e.preventDefault(), o)
    return () => stop.abort()
  }, [ref, on])
}
