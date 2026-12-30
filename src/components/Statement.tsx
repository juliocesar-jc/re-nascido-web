'use client'

import { Fragment, useRef } from 'react'
import { useTranslations } from 'next-intl'
import { gsap, useGSAP, useMotion } from '@/motion'
import s from './Statement.module.css'

const soft = (a: number, b: number, v: number) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t) }

/**
 * A big sentence painted on a dark wall. A flashlight reads it: each word lights up as the beam goes over it and stays lit.
 * `off` is lit cold, `on` and `end` warm. The words are ordinary text, lit from the start without JavaScript or movement.
 */
export function Statement({ line, id }: { line: 'off' | 'on' | 'end'; id?: string }) {
  const t = useTranslations('statement.lines'), text = t(line), motion = useMotion()
  const root = useRef<HTMLElement>(null), stage = useRef<HTMLDivElement>(null), beam = useRef<HTMLDivElement>(null), wall = useRef<HTMLDivElement>(null)
  useGSAP(() => {
    if (!motion) return
    const words = [...stage.current!.querySelectorAll<HTMLElement>('p > span')], n = words.length
    const at: { x: number; y: number }[] = [], lit = new Array(n).fill(-1)
    const measure = () => {
      const o = stage.current!.getBoundingClientRect()
      words.forEach((w, i) => { const b = w.getBoundingClientRect(); at[i] = { x: b.left + b.width / 2 - o.left, y: b.top + b.height / 2 - o.top } })
    }
    const paint = (head: number) => {
      const i = Math.min(n - 1, Math.max(0, Math.floor(head))), k = soft(0, 1, Math.min(1, Math.max(0, head - i))), a = at[i], b = at[Math.min(n - 1, i + 1)]
      const x = a.x + (b.x - a.x) * k + Math.min(0, head) * 190 + Math.max(0, head - n + 1) * 260, y = a.y + (b.y - a.y) * k
      // only transforms move: the window of light goes one way and the wall inside it the other
      beam.current!.style.transform = `translate3d(${x}px, ${y}px, 0)`; wall.current!.style.transform = `translate3d(${-x}px, ${-y}px, 0)`
      words.forEach((w, j) => {
        const l = Math.round(soft(j - .9, j + .5, head) * 50) / 50, f = Math.round(Math.exp(-(((head - j - .1) / 1.5) ** 2)) * 25) / 25, key = l * 100 + f
        if (key === lit[j]) return
        lit[j] = key; w.style.setProperty('--l', String(l)); w.style.setProperty('--f', String(f))
      })
    }
    const state = { head: -2.2 }
    measure(); paint(state.head); root.current!.dataset.beam = ''
    const tween = gsap.to(state, { head: n + 1.6, ease: 'none', onUpdate: () => paint(state.head), scrollTrigger: { trigger: root.current, start: 'top 42%', end: 'bottom 112%', scrub: .5, onRefresh: () => { measure(); paint(state.head) } } })
    return () => { tween.scrollTrigger?.kill(); delete root.current?.dataset.beam; words.forEach((w) => w.removeAttribute('style')) }
  }, { dependencies: [motion, text], scope: root, revertOnUpdate: true })
  return (
    <section ref={root} id={id} className={s.track} data-line={line}>
      <div ref={stage} className={s.stage}>
        <div ref={beam} className={s.beam} aria-hidden="true"><div ref={wall} className={s.wall} /><i /></div>
        <p className={s.text}>{text.split(' ').map((w, i) => <Fragment key={`${i}${w}`}><span>{w}</span>{' '}</Fragment>)}</p>
      </div>
    </section>
  )
}
