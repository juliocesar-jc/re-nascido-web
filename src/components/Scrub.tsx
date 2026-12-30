'use client'

import { useEffect, useRef, type CSSProperties, type ReactNode } from 'react'
import s from './Scrub.module.css'

/**
 * A pinned scene that plays with the scroll. `screens` = how many windows of scroll it lasts. While it goes by, the section gets
 * data-step (how many of the points in `steps` were passed) and --p (0 to 1), and the style sheet of the scene does the rest.
 * Without JavaScript, or in a window too short to pin anything, everything stands one below the other (data-flat).
 */
export function Scrub({ screens, steps, id, className, label, children }: { screens: number; steps: number[]; id?: string; className?: string; label?: string; children: ReactNode }) {
  const ref = useRef<HTMLElement>(null), points = steps.join()
  useEffect(() => {
    const e = ref.current!, at = points.split(',').map(Number), short = matchMedia('(max-height: 479px)'); let id = 0
    const read = () => {
      id = 0
      e.toggleAttribute('data-flat', short.matches)
      const b = e.getBoundingClientRect(), p = Math.min(1, Math.max(0, -b.top / Math.max(1, b.height - innerHeight)))
      e.style.setProperty('--p', p.toFixed(4)); const step = String(at.filter((x) => p >= x).length)
      if (e.dataset.step !== step) e.dataset.step = step
    }
    const f = () => { id ||= requestAnimationFrame(read) }
    read(); addEventListener('scroll', f, { passive: true }); addEventListener('resize', f)
    return () => { cancelAnimationFrame(id); removeEventListener('scroll', f); removeEventListener('resize', f) }
  }, [points])
  return (
    <section ref={ref} id={id} className={`${s.track} ${className ?? ''}`} data-step="0" aria-labelledby={label} style={{ '--screens': screens } as CSSProperties}>
      <div className={s.stage}>{children}</div>
    </section>
  )
}
