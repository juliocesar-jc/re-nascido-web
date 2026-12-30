'use client'

import { useEffect, useRef, useState } from 'react'
import { useMotion } from '@/motion'
import { useDrag } from '@/drag'
import s from './Index.module.css'

/**
 * The functions of the page, as the tabs of the launcher: a thin list at the side, or a row that slides under the bar in narrow
 * windows. The lit line follows the reading. `first` = the item begins a group.
 */
export function Index({ label, items }: { label: string; items: { id: string; name: string; first: boolean }[] }) {
  const list = useRef<HTMLOListElement>(null), [at, setAt] = useState(-1), motion = useMotion()
  useDrag(list)

  useEffect(() => {
    const titles = items.map((x) => document.getElementById(x.id)); let id = 0
    const read = () => { id = 0; setAt(titles.findLastIndex((e) => e && e.getBoundingClientRect().top < innerHeight * .45)) }
    const f = () => { id ||= requestAnimationFrame(read) }
    read(); addEventListener('scroll', f, { passive: true }); addEventListener('resize', f)
    return () => { cancelAnimationFrame(id); removeEventListener('scroll', f); removeEventListener('resize', f) }
  }, [items])

  // the line goes to the item, and the item comes into the row
  useEffect(() => {
    const l = list.current!, e = l.children[Math.max(0, at)] as HTMLElement
    const f = () => {
      for (const [k, v] of Object.entries({ x: e.offsetLeft, y: e.offsetTop, w: e.offsetWidth, h: e.offsetHeight })) l.style.setProperty(`--${k}`, `${v}px`)
      l.scrollTo({ left: e.offsetLeft - (l.clientWidth - e.offsetWidth) / 2, top: e.offsetTop - l.clientHeight / 2, behavior: motion ? 'smooth' : 'instant' })
    }
    f(); void document.fonts.ready.then(f); addEventListener('resize', f)
    return () => removeEventListener('resize', f)
  }, [at, motion])

  return (
    <nav className={s.index} aria-label={label}>
      {/* the browser leaves a half hidden item where it is when the keyboard gets to it */}
      <ol ref={list} data-on={at >= 0 || undefined} onFocus={(e) => { if (e.target.matches(':focus-visible')) e.target.scrollIntoView({ block: 'nearest', inline: 'center' }) }}>
        {items.map((x, i) => <li key={x.id} data-first={x.first || undefined}><a href={`#${x.id}`} aria-current={i === at ? 'location' : undefined}>{x.name}</a></li>)}
      </ol>
    </nav>
  )
}
