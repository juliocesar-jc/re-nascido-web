'use client'

import { useEffect, useRef, useState } from 'react'
import { useMotion } from '@/motion'
import s from './Legal.module.css'

/** One sentence for each article, as rows of the launcher. The lit row is the article being read. */
export function Summary({ label, items }: { label: string; items: { id: string; text: string }[] }) {
  const [on, setOn] = useState<string>(), nav = useRef<HTMLElement>(null), motion = useMotion()

  useEffect(() => {
    // the last article that began above a line a quarter of the way down the window, however far the page jumped
    const begun = new Set<string>()
    const reading = new IntersectionObserver((seen) => {
      seen.forEach((e) => { if (e.isIntersecting) begun.add(e.target.id); else begun.delete(e.target.id) })
      setOn(items.findLast((x) => begun.has(x.id))?.id)
    }, { rootMargin: '999999px 0px -75%' })
    items.forEach((x) => reading.observe(document.getElementById(x.id)!))
    return () => reading.disconnect()
  }, [items])

  // in a low window the list is taller than its place: it follows the reading
  useEffect(() => {
    const box = nav.current!, row = box.querySelector<HTMLElement>('[data-on]')
    if (row && box.scrollHeight > box.clientHeight) box.scrollTo({ top: row.offsetTop - (box.clientHeight - row.offsetHeight) / 2, behavior: motion ? 'smooth' : 'instant' })
  }, [on, motion])

  return (
    <nav ref={nav} className={s.summary} aria-label={label} data-lenis-prevent>
      <ol>
        {items.map((x, i) => (
          <li key={x.id}><a className="row" href={`#${x.id}`} data-on={x.id === on || undefined} aria-current={x.id === on ? 'location' : undefined}><span>{i + 1}.</span>{x.text}</a></li>
        ))}
      </ol>
    </nav>
  )
}
