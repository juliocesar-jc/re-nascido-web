'use client'

import Image from 'next/image'
import { useRef, type KeyboardEvent, type PointerEvent } from 'react'
import { useTranslations } from 'next-intl'
import { gsap, Reveal, useGSAP, useMotion } from '@/motion'
import s from './Compare.module.css'

const beat = (t: number) => [[.18, .035, .13], [.285, .012, -.16], [.32, .013, 1], [.352, .014, -.34], [.55, .05, .22]].reduce((v, [a, w, h]) => v + h * Math.exp(-(((t - a) / w) ** 2)), 0)
const PULSE = Array.from({ length: 601 }, (_, i) => `${i ? 'L' : 'M'}${i * 2} ${(100 - 88 * beat((i / 600 * 5) % 1)).toFixed(1)}`).join('')

/**
 * The same room before and after, split by a line of light. The dark side is our own drawing of a connection that never answers;
 * the lit side is a match. One heartbeat crosses both: flat in the dark, beating in the light.
 */
export function Compare({ id = 'compare' }: { id?: string }) {
  const t = useTranslations('compare'), motion = useMotion()
  const box = useRef<HTMLDivElement>(null), knob = useRef<HTMLDivElement>(null), at = useRef({ x: 50 })

  const paint = () => {
    const x = at.current.x, lit = Math.round(100 - x), k = knob.current!
    box.current!.style.setProperty('--x', `${x.toFixed(2)}%`)
    if (k.getAttribute('aria-valuenow') !== String(lit)) { k.setAttribute('aria-valuenow', String(lit)); k.setAttribute('aria-valuetext', t('value', { n: lit })) }
  }
  const move = (x: number, seconds: number, ease = 'power3.out') => {
    gsap.killTweensOf(at.current)
    gsap.to(at.current, { x: Math.min(98, Math.max(2, x)), duration: motion ? seconds : 0, ease, onUpdate: paint, onComplete: paint })
  }
  // the first time it comes into view, the light walks in from the right by itself
  useGSAP(() => {
    if (!motion || box.current!.getBoundingClientRect().top < innerHeight * .8) return
    at.current.x = 97; paint()
    gsap.to(at.current, { x: 50, duration: 2.4, ease: 'expo.inOut', onUpdate: paint, scrollTrigger: { trigger: box.current, start: 'top 45%', once: true } })
  }, { dependencies: [motion] })

  const point = (e: PointerEvent, seconds: number) => { const b = box.current!.getBoundingClientRect(); move(((e.clientX - b.left) / b.width) * 100, seconds) }
  const onDown = (e: PointerEvent) => { if (e.button) return; box.current!.setPointerCapture(e.pointerId); box.current!.dataset.drag = ''; if (e.pointerType === 'mouse') knob.current!.focus({ preventScroll: true }); point(e, .5) }
  const onMove = (e: PointerEvent) => { if (box.current!.dataset.drag !== undefined) point(e, .16) }
  const onUp = () => { delete box.current!.dataset.drag }
  const onKey = (e: KeyboardEvent) => {
    const x = at.current.x, to = { ArrowLeft: x - 4, ArrowDown: x + 4, ArrowRight: x + 4, ArrowUp: x - 4, PageUp: x - 20, PageDown: x + 20, Home: 98, End: 2 }[e.key]
    if (to === undefined) return
    e.preventDefault(); move(to, .25)
  }
  return (
    <section className={s.section} aria-labelledby={id}>
      <div className={s.head}>
        <Reveal lines><h2 id={id}>{t('title')}</h2></Reveal>
        <p>{t('text')}</p>
      </div>
      <figure>
        <div ref={box} className={s.box} onPointerDown={onDown} onPointerMove={onMove} onPointerUp={onUp} onPointerCancel={onUp}>
          <div className={s.dark}>
            <p className={s.connecting}>{t('connecting')}<i /><i /><i /></p>
            <p className={s.dead}>{t('dead')}</p>
            <p className={s.since}>{t('since')}</p>
            <svg viewBox="0 0 1200 140" preserveAspectRatio="none" aria-hidden="true"><path d="M0 100H1200" /></svg>
            <p className={s.stamp}>{t('illustration')}</p>
          </div>
          <div className={s.lit}>
            <Image src="/clips/match.webp" alt={t('alt')} width={1518} height={854} sizes="(max-width: 760px) 180vw, 1500px" quality={90} draggable={false} />
            <svg viewBox="0 0 1200 140" preserveAspectRatio="none" aria-hidden="true"><path d={PULSE} /><path d={PULSE} /></svg>
          </div>
          <div className={s.edge} aria-hidden="true" />
          <div ref={knob} className={s.knob} role="slider" tabIndex={0} aria-orientation="horizontal" aria-label={t('label')} aria-valuemin={2} aria-valuemax={98} aria-valuenow={50} aria-valuetext={t('value', { n: 50 })} onKeyDown={onKey}><span aria-hidden="true"><i /><i /></span></div>
          <p className={s.before}>{t('before')}</p>
          <p className={s.after}>{t('after')}</p>
        </div>
        <figcaption className="caption">{t('caption')}</figcaption>
      </figure>
    </section>
  )
}
