'use client'

import Image from 'next/image'
import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { useTranslations } from 'next-intl'
import { ScrollTrigger, useGSAP } from '@/motion'
import s from './Medals.module.css'

export const MEDALS = ['lion', 'unicorn', 'maiden'] as const
export type Medal = (typeof MEDALS)[number]

/* What was found lives only while the page is open: nothing is stored. */
const NONE: readonly Medal[] = []
let found: readonly Medal[] = NONE
const readers = new Set<() => void>()
function find(m: Medal) { if (found.includes(m)) return false; found = [...found, m]; readers.forEach((f) => f()); return true }

/** For React: which medals were found, in order, and how many. */
export function useMedals() {
  const list = useSyncExternalStore((f) => { readers.add(f); return () => { readers.delete(f) } }, () => found, () => NONE)
  return { found: list, count: list.length }
}

/** Invisible point of the page. Going past it finds the medal, also with the keyboard, an anchor or a jump to the end. */
export function MedalMark({ medal }: { medal: Medal }) {
  const ref = useRef<HTMLSpanElement>(null)
  useGSAP(() => {
    const born = performance.now()
    ScrollTrigger.create({ trigger: ref.current, start: 'top 62%', once: true, onEnter: () => {
      // a page opened halfway already had it: no notice for that
      if (find(medal) && performance.now() - born > 1200) dispatchEvent(new CustomEvent('medal', { detail: medal }))
    } })
  }, [medal])
  return <span ref={ref} className={s.mark} data-medal={medal} aria-hidden="true" />
}

/** Three sockets for the bar. Each one takes its medal when it is found. */
export function MedalHud({ className }: { className?: string }) {
  const t = useTranslations('medals'), { found: list, count } = useMedals()
  return (
    <span className={`${s.hud} ${className ?? ''}`} role="img" aria-label={t('hud', { n: count })} title={t('hud', { n: count })}>
      {MEDALS.map((m) => <span key={m} data-found={list.includes(m) || undefined}><Image src={`/medals/${m}.webp`} alt="" width={384} height={384} sizes="64px" /></span>)}
    </span>
  )
}

/** Notice that drops from under the bar, drawn like the one the launcher shows for an achievement. Once per page. */
export function MedalNotice() {
  const t = useTranslations('medals'), [now, setNow] = useState<{ medal: Medal; count: number } | null>(null), [open, setOpen] = useState(false)
  useEffect(() => {
    let id = 0
    const f = (e: Event) => { setNow({ medal: (e as CustomEvent<Medal>).detail, count: found.length }); setOpen(true); clearTimeout(id); id = window.setTimeout(() => setOpen(false), innerWidth < 760 ? 3500 : 5200) }
    addEventListener('medal', f)
    return () => { clearTimeout(id); removeEventListener('medal', f) }
  }, [])
  return (
    <div className={s.notice} role="status" data-open={open || undefined}>
      {now && <>
        <Image key={now.medal} src={`/medals/${now.medal}.webp`} alt="" width={384} height={384} sizes="160px" />
        <div><p>{t('found')}<span>{t('count', { n: now.count })}</span></p><p>{t(`names.${now.medal}`)}</p><p>{t(`lines.${MEDALS[Math.max(0, now.count - 1)]}`)}</p></div>
      </>}
    </div>
  )
}
