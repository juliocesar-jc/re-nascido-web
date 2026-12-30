'use client'

import Image from 'next/image'
import { useCallback, useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react'
import { useTranslations } from 'next-intl'
import { gsap, useMotion } from '@/motion'
import { useShort } from './Screen'
import s from './Highlights.module.css'

/** Scroll of the strip that brings panel i to the left margin, or as close as the end of the strip lets it. */
const place = (l: HTMLElement, i: number) => Math.min(l.scrollWidth - l.clientWidth, (l.children[i] as HTMLElement).offsetLeft - (l.children[0] as HTMLElement).offsetLeft)
/** Which panel is nearest to its place when the strip stands at `left`. */
const nearest = (l: HTMLElement, left: number) => { const d = CLIPS.map((_, i) => Math.abs(place(l, i) - left)); return d.indexOf(Math.min(...d)) }

/** Panels in order, with the seconds each clip lasts (public/clips/<id>.mp4, and .webp for the picture). */
const CLIPS = [['bots', 5.2], ['friends', 6.5], ['f8', 6.2], ['program', 6.6], ['languages', 6.3], ['code', 6]] as const
/** These show the launcher, so there is one of each for every language (<id>-<pt|en|es>). */
const SPOKEN = ['friends', 'f8', 'program']
/** For these, WebM is smaller than MP4. The others only have the MP4. */
const LIGHTER = ['bots', 'f8']

/**
 * Wide panels side by side. The strip scrolls by itself, by drag, touch, buttons and arrows. The first one in sight plays its clip
 * and fills its mark below. It waits while somebody is over it, focused on it, has pressed pause, or it is out of the window.
 */
export function Highlights({ id = 'highlights' }: { id?: string }) {
  const short = useShort(), t = useTranslations('highlights'), motion = useMotion()
  const strip = useRef<HTMLUListElement>(null), fill = useRef<gsap.core.Tween | null>(null), glide = useRef<gsap.core.Tween | null>(null)
  const [at, setAt] = useState(0), [near, setNear] = useState(false), [seen, setSeen] = useState(false), [paused, setPaused] = useState(false), [held, setHeld] = useState(false)
  const n = CLIPS.length, playing = motion && !paused && !held && seen

  const go = useCallback((i: number, slow = true) => {
    const l = strip.current!, to = Math.min(n - 1, Math.max(0, i))
    glide.current?.kill(); l.dataset.free = ''
    // without snapping while it glides: the two would fight
    glide.current = gsap.to(l, { scrollLeft: place(l, to), duration: slow && motion ? 1.05 : 0, ease: 'expo.inOut', onComplete: () => { delete l.dataset.free } })
    setAt(to)
  }, [motion, n])

  // clips only load when the strip is close; they only play while it is on the screen
  useEffect(() => {
    const e = strip.current!, a = new IntersectionObserver(([x]) => { if (x.isIntersecting) { setNear(true); a.disconnect() } }, { rootMargin: '120% 0px' })
    const b = new IntersectionObserver(([x]) => setSeen(x.isIntersecting && !document.hidden), { threshold: .55 })
    const tab = () => { if (document.hidden) setSeen(false); else { b.unobserve(e); b.observe(e) } }
    a.observe(e); b.observe(e); document.addEventListener('visibilitychange', tab)
    return () => { a.disconnect(); b.disconnect(); document.removeEventListener('visibilitychange', tab) }
  }, [])

  // the panel nearest to its place is the current one, whoever moved the strip
  useEffect(() => {
    const l = strip.current!
    let id = 0
    const read = () => {
      id = 0
      if (glide.current?.isActive()) return
      setAt(nearest(l, l.scrollLeft))
    }
    const f = () => { id ||= requestAnimationFrame(read) }
    l.addEventListener('scroll', f, { passive: true })
    return () => { cancelAnimationFrame(id); l.removeEventListener('scroll', f) }
  }, [])

  // one clock per panel: it fills the mark and, at the end, calls the next panel
  useEffect(() => {
    const mark = strip.current!.parentElement!.querySelectorAll<HTMLElement>('[data-mark] i')[at]
    if (!motion) return
    fill.current = gsap.fromTo(mark, { scaleX: 0 }, { scaleX: 1, duration: CLIPS[at][1], ease: 'none', paused: true, onComplete: () => go((at + 1) % n) })
    return () => { fill.current?.revert(); fill.current = null }
  }, [at, motion, go, n])
  useEffect(() => {
    fill.current?.paused(!playing)
    strip.current!.querySelectorAll('video').forEach((v, i) => {
      if (i === at && playing) void v.play().catch(() => { /* the picture stays */ })
      else { v.pause(); if (i !== at) v.currentTime = 0 }
    })
  }, [at, playing, near, motion])

  const onKey = (e: KeyboardEvent) => {
    const to = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: n - 1 }[e.key]
    if (to === undefined) return
    e.preventDefault(); go(to)
  }

  // drag with the mouse; touch already scrolls the strip
  const drag = useRef<{ x: number; left: number; t: number; v: number; last: number } | null>(null)
  const onDown = (e: PointerEvent) => {
    if (e.pointerType !== 'mouse' || e.button) return
    glide.current?.kill(); const l = strip.current!
    drag.current = { x: e.clientX, left: l.scrollLeft, t: performance.now(), v: 0, last: e.clientX }; l.dataset.free = ''; l.dataset.drag = ''; l.setPointerCapture(e.pointerId)
  }
  const onMove = (e: PointerEvent) => {
    const d = drag.current; if (!d) return
    const now = performance.now(); d.v = d.v * .6 + ((e.clientX - d.last) / Math.max(1, now - d.t)) * .4; d.t = now; d.last = e.clientX
    strip.current!.scrollLeft = d.left - (e.clientX - d.x)
  }
  const onUp = () => {
    const d = drag.current, l = strip.current!; if (!d) return
    drag.current = null; delete l.dataset.drag
    go(nearest(l, l.scrollLeft - d.v * 240))
  }

  const hold = { onPointerEnter: (e: PointerEvent) => { if (e.pointerType === 'mouse') setHeld(true) }, onPointerLeave: () => setHeld(false) }
  return (
    <section className={s.section} aria-labelledby={id}>
      <h2 className={s.title} id={id}>{t('title')}</h2>
      <div className={s.carousel} role="group" aria-roledescription="carousel" aria-label={t('region')} onKeyDown={onKey}
        onFocus={(e) => { if ((e.target as Element).matches(':focus-visible')) setHeld(true) }} onBlur={() => setHeld(false)}>
        <ul ref={strip} className={s.strip} tabIndex={0} aria-label={t('region')} onPointerDown={onDown} onPointerMove={onMove} onPointerUp={onUp} onPointerCancel={onUp} {...hold}>
          {CLIPS.map(([k], i) => {
            const [name, text, alt] = t.raw(`items.${k}`) as string[], clip = `/clips/${k}${SPOKEN.includes(k) ? `-${short}` : ''}`
            return (
              <li key={k} data-on={i === at || undefined} data-panel={k}>
                <Image src={`${clip}.webp`} alt={alt} width={1120} height={630} sizes="(max-width: 760px) 150vw, 1200px" quality={90} draggable={false} />
                {near && motion && <video muted playsInline loop preload={Math.abs(i - at) < 2 ? 'auto' : 'none'} aria-hidden="true" tabIndex={-1} data-ready={undefined} onPlaying={(e) => { e.currentTarget.dataset.ready = '' }}>{LIGHTER.includes(k) && <source src={`${clip}.webm`} type="video/webm" />}<source src={`${clip}.mp4`} type="video/mp4" /></video>}
                <p><span className="visually-hidden">{name}. </span>{text}</p>
              </li>
            )
          })}
        </ul>
        <div className={s.controls}>
          <div className={s.marks}>
            {CLIPS.map(([k], i) => {
              const [name] = t.raw(`items.${k}`) as string[]
              return <button key={k} type="button" data-mark="" data-on={i === at || undefined} data-past={i < at || undefined} aria-current={i === at || undefined} aria-label={t('go', { n: i + 1, name })} onClick={() => go(i)}><span aria-hidden="true">{name}</span><b><i /></b></button>
            })}
          </div>
          {motion && <button type="button" className={s.square} data-playing={!paused || undefined} onClick={() => setPaused(!paused)} aria-label={t(paused ? 'play' : 'pause')}><i data-play="" /></button>}
          <button type="button" className={s.square} onClick={() => go(at - 1)} aria-disabled={at === 0} aria-label={t('previous')}><i data-arrow="left" /></button>
          <button type="button" className={s.square} onClick={() => go(at + 1)} aria-disabled={at === n - 1} aria-label={t('next')}><i data-arrow="right" /></button>
        </div>
        <p className={`caption ${s.credit}`}>{t('caption')}</p>
      </div>
    </section>
  )
}
