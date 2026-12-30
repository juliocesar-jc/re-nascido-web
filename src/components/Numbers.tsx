'use client'

import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { useLocale, useTranslations } from 'next-intl'
import { gsap, ScrollTrigger, useGSAP, useMotion } from '@/motion'
import s from './Numbers.module.css'

const ITEMS = [['bots', 5], ['characters', 11], ['settings', 33], ['achievements', 12], ['languages', 3], ['ips', 0]] as const
const CHARACTERS = ['Leon', 'Claire', 'Hunk', 'Jill', 'Ada', 'Chris', 'Umber Eyes', 'Canine', 'Lobo', 'Night Howl', 'Tundra']
/** The 33 settings, by the list they are in. */
const GROUPS = [22, 7, 4]
const MENU = [['pt-BR', 'Jogar com bots'], ['en', 'Play with bots'], ['es', 'Jugar con bots']]
const BEAT = `M0 22${'h12l3-3 3 3h3l2 3 3-22 3 27 3-8h4l5-5 6 5h13'.repeat(3)}`
const k = (i: number) => ({ '--k': i }) as CSSProperties

/** One figure at a time, as tall as the window lets it be. Without movement they stand one below the other. */
export function Numbers({ id = 'numbers' }: { id?: string }) {
  const t = useTranslations('numbers'), locale = useLocale(), motion = useMotion()
  const root = useRef<HTMLElement>(null), [at, setAt] = useState(0), [here, setHere] = useState(false)

  useGSAP(() => {
    ScrollTrigger.create({ trigger: root.current, start: 'top top', end: 'bottom bottom', onUpdate: (x) => setAt(Math.min(ITEMS.length - 1, Math.floor(x.progress * ITEMS.length))) })
    ScrollTrigger.create({ trigger: root.current, start: 'top 45%', end: 'bottom 30%', onToggle: (x) => setHere(x.isActive) })
  }, { dependencies: [locale], revertOnUpdate: true })

  // the figure counts up when its turn comes; the last one counts down to nothing
  useEffect(() => {
    if (!motion || !here || !matchMedia('(min-height: 520px)').matches) return
    const e = root.current!.querySelectorAll<HTMLElement>(`.${s.figure} > span`)[at], to = ITEMS[at][1], c = { v: to ? 0 : 9 }
    const tween = gsap.to(c, { v: to, duration: .55 + Math.min(16, to || 9) * .045, delay: .12, ease: 'power2.out', onStart: () => { e.textContent = String(c.v) }, onUpdate: () => { e.textContent = String(Math.round(c.v)) } })
    return () => { tween.kill(); e.textContent = String(to) }
  }, [at, here, motion])

  const drawings: Record<(typeof ITEMS)[number][0], ReactNode> = {
    bots: <div className={s.beats}>{[1, 2, 3, 4, 5].map((n) => <span key={n} style={k(n)}>Bot {n}<svg viewBox="0 0 180 34"><path d="M0 22H180" /><path d={BEAT} /></svg></span>)}</div>,
    characters: <div className={s.names}>{CHARACTERS.map((c, i) => <span key={c} style={k(i)}>{c}</span>)}</div>,
    settings: <div className={s.groups}>{(t.raw('groups') as string[]).map((g, i) => <span key={g}><em>{g}</em><span>{Array.from({ length: GROUPS[i] }, (_, n) => <i key={n} style={{ ...k(n + i * 5), '--v': `${28 + ((n * 37 + i * 23) % 61)}%` } as CSSProperties} />)}</span><b>{GROUPS[i]}</b></span>)}</div>,
    achievements: <div className={s.locks}>{Array.from({ length: 12 }, (_, i) => <svg key={i} style={k(i)} viewBox="0 0 48 48"><path d="M24 3.5 42 14v20L24 44.5 6 34V14Z" /><path d="m15.500 24.500 6 6 11.500-13" /></svg>)}</div>,
    languages: <div className={s.menu}>{MENU.map(([l, c], i) => <span key={l} lang={l} data-on={l === locale || undefined} style={k(i)}>{c}</span>)}</div>,
    ips: <div className={s.address}><span className={s.field}>192.168.0.1<i /></span><span className="row" data-on="">Ana<b>{t('open')}</b></span></div>,
  }
  return (
    <section ref={root} className={s.track} aria-labelledby={id} data-here={here || undefined}>
      <div className={s.stage}>
        <h2 id={id}>{t('title')}</h2>
        <ul>
          {ITEMS.map(([key, value], i) => {
            const [name, text] = t.raw(`items.${key}`) as string[]
            return (
              <li key={key} data-state={i < at ? 'before' : i > at ? 'after' : 'on'}>
                <p className={s.figure}><span>{value}</span></p>
                <div className={s.side}>
                  <p className={s.name}>{name}</p>
                  <p className={s.text}>{text}</p>
                  <div className={s.drawing} aria-hidden="true">{drawings[key]}</div>
                </div>
              </li>
            )
          })}
        </ul>
        <div className={s.marks} aria-hidden="true">{ITEMS.map(([key], i) => <i key={key} data-on={i <= at || undefined} />)}</div>
      </div>
    </section>
  )
}
