'use client'

import Image from 'next/image'
import { useRouter as useGo } from 'next/navigation'
import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'
import { useLocale, useTranslations } from 'next-intl'
import { getPathname, Link, usePathname } from '@/i18n/navigation'
import { routing, type Route } from '@/i18n/routing'
import { setPreferences, usePreferences } from '@/preferences'
import { TRAILER, VERSION } from '@/project'
import { startSound, stopSound } from '@/sound'
import { Ecg } from './Ecg'
import s from './parts.module.css'

const openPanel = () => dispatchEvent(new Event('panel'))

/** PT EN ES. Keeps the visitor on the same page, at the same height. */
export function Languages() {
  const t = useTranslations('nav'), current = useLocale(), route = usePathname(), go = useGo()
  return (
    <nav className={s.languages} aria-label={t('language')}>
      {routing.locales.map((l) => (
        <Link key={l} href={route} locale={l} scroll={false} hrefLang={l} lang={l} aria-current={l === current || undefined} onClick={(e) => {
          if (!location.hash) return
          // the places of a page have the same #name in the three languages, and the link of Next only knows the page
          if (e.ctrlKey || e.metaKey || e.shiftKey) { e.currentTarget.hash = location.hash; return }
          e.preventDefault(); if (l !== current) go.push(e.currentTarget.pathname + location.hash, { scroll: false })
        }}>{l.slice(0, 2).toUpperCase()}</Link>
      ))}
    </nav>
  )
}

/** Menu of the title screen, with the brush stroke and the description of the chosen item. */
export function Menu({ items }: { items: { href: Route | '#trailer'; name: string; text: string }[] }) {
  const t = useTranslations('title.keys')
  const [i, setI] = useState(0), list = useRef<HTMLUListElement>(null)
  const onKey = (e: KeyboardEvent) => {
    const d = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0
    if (!d) return
    e.preventDefault()
    const n = (i + d + items.length) % items.length
    setI(n); list.current?.querySelectorAll('a')[n]?.focus({ preventScroll: true })
  }
  return (
    <>
      <ul className={s.menu} ref={list} onKeyDown={onKey}>
        {items.map((m, n) => {
          const p = { 'data-on': n === i || undefined, onPointerEnter: () => setI(n), onFocus: () => setI(n), children: m.name }
          return <li key={m.href}>{m.href.startsWith('#') ? <a href={m.href} {...p} /> : <Link href={m.href as Route} {...p} />}</li>
        })}
      </ul>
      <div className={s.help}>
        <p key={i}>{items[i].text}</p>
        <p className={s.keys} aria-hidden="true"><kbd>Enter</kbd>{t('confirm')} <kbd>↑</kbd><kbd>↓</kbd>{t('choose')} <kbd>F8</kbd>{t('panel')}</p>
      </div>
    </>
  )
}

/** Thin bar with the main pages. On the home page it shows up after the title screen, on the others it is always there. */
export function Bar({ inner, children }: { inner?: boolean; children?: ReactNode }) {
  const t = useTranslations('nav'), route = usePathname()
  const [on, setOn] = useState(!!inner)
  useEffect(() => {
    if (inner) return
    const f = () => setOn(scrollY > innerHeight * .6)
    f(); addEventListener('scroll', f, { passive: true })
    return () => removeEventListener('scroll', f)
  }, [inner])
  const link = (href: Route, name: string) => <Link href={href} aria-current={route === href ? 'page' : undefined}>{t(`short.${name}`)}</Link>
  return (
    <header className={s.bar} data-on={on || undefined} inert={!on}>
      <Link href="/" aria-label="RE:NASCIDO"><Image src="/logo.webp" alt="" width={1200} height={321} sizes="120px" /></Link>
      <nav aria-label={t('main')}>
        {link('/features', 'features')}{link('/download', 'download')}{link('/troubleshooting', 'troubleshooting')}{link('/faq', 'faq')}{link('/security', 'security')}
      </nav>
      {children}
      <Ecg w={92} h={22} className={s.barEcg} />
      <button type="button" onClick={openPanel}><kbd>F8</kbd>{t('panel')}</button>
    </header>
  )
}

export function PanelButton({ children }: { children: ReactNode }) {
  return <button type="button" className={s.outline} onClick={openPanel}><kbd>F8</kbd>{children}</button>
}

const PAGES = [['/features', 'features'], ['/troubleshooting', 'troubleshooting'], ['/faq', 'faq'], ['/security', 'security']] as const

/** The site's own F8 panel, drawn like the one inside the game. */
export function Panel() {
  const t = useTranslations('panel'), tn = useTranslations('nav')
  const dlg = useRef<HTMLDialogElement>(null), p = usePreferences(), locale = useLocale(), route = usePathname(), go = useGo()
  useEffect(() => {
    const toggle = () => { const d = dlg.current; if (d?.open) d.close(); else d?.showModal() }
    const onKey = (e: globalThis.KeyboardEvent) => { if (e.key === 'F8' && !e.repeat) { e.preventDefault(); toggle() } }
    addEventListener('panel', toggle); addEventListener('keydown', onKey)
    return () => { removeEventListener('panel', toggle); removeEventListener('keydown', onKey) }
  }, [])
  useEffect(() => { if (p.sound) startSound(); else stopSound(); return stopSound }, [p.sound])
  const onArrow = (e: KeyboardEvent) => {
    const d = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0
    if (!d) return
    e.preventDefault()
    // the pages are only drawn in a narrow window: what is not on the screen does not take its turn
    const b = [...dlg.current!.querySelectorAll<HTMLElement>('button, a')].filter((x) => x.getClientRects().length)
    b[(b.indexOf(document.activeElement as HTMLElement) + d + b.length) % b.length].focus()
  }
  const next = routing.locales[(routing.locales.indexOf(locale as 'pt-BR') + 1) % 3]
  const q = { auto: 'light', light: 'full', full: 'auto' } as const
  return (
    <dialog ref={dlg} className={s.panel} aria-label={t('title')} onKeyDown={onArrow} onClick={(e) => { if (e.target === dlg.current) dlg.current?.close() }}>
      <div>
        <p className={s.top}><Image src="/logo.webp" alt="RE:NASCIDO" width={1200} height={321} sizes="190px" /><span>{t('closes')}</span></p>
        <h2>{t('title')}</h2>
        <button type="button" onClick={() => setPreferences({ sound: !p.sound })}>{t('sound')}<b>{t(p.sound ? 'on' : 'off')}</b></button>
        <button type="button" onClick={() => setPreferences({ motion: !p.motion })}>{t('motion')}<b>{t(p.motion ? 'on' : 'paused')}</b></button>
        <button type="button" onClick={() => setPreferences({ quality: q[p.quality] })}>{t('quality')}<b>{t(p.quality)}</b></button>
        <button type="button" onClick={() => { dlg.current?.close(); go.replace(getPathname({ locale: next, href: route }) + location.hash, { scroll: false }) }}>{tn('language')}<b>{locale.slice(0, 2).toUpperCase()}</b></button>
        {route === '/' ? <a href="#download" onClick={() => dlg.current?.close()}>{t('download')}</a> : <Link href="/download" onClick={() => dlg.current?.close()}>{t('download')}</Link>}
        {/* the bar of a phone has room for two pages only: the others are here */}
        <nav className={s.pages} aria-label={tn('main')}>{PAGES.map(([href, name]) => <Link key={href} href={href} aria-current={route === href ? 'page' : undefined} onClick={() => dlg.current?.close()}>{tn(`short.${name}`)}</Link>)}</nav>
        <button type="button" onClick={() => dlg.current?.close()}>{t('back')}</button>
        <p className={s.foot}>{t('note')}</p>
      </div>
    </dialog>
  )
}

/** Capture of the program. Click to see it whole. */
export function Capture({ src, alt, w = 1280, h = 720, sizes, className, preload }: { src: string; alt: string; w?: number; h?: number; sizes: string; className?: string; preload?: boolean }) {
  const t = useTranslations(), d = useRef<HTMLDialogElement>(null)
  // a turned tablet may hide the place where the picture was: a picture that nobody sees must not hold the page
  useEffect(() => {
    const f = () => { const x = d.current; if (x?.open && !x.getClientRects().length) x.close() }
    addEventListener('resize', f)
    return () => removeEventListener('resize', f)
  }, [])
  return (
    <>
      <button type="button" className={`${s.capture} ${className ?? ''}`} onClick={() => d.current?.showModal()} aria-label={`${t('enlarge')}: ${alt}`}>
        <Image src={src} alt={alt} width={w} height={h} sizes={sizes} quality={90} preload={preload} />
      </button>
      <dialog ref={d} className={s.enlarged} aria-label={alt} onClick={(e) => { if (e.target === e.currentTarget) d.current?.close() }}>
        <button type="button" className={s.close} onClick={() => d.current?.close()}><kbd>Esc</kbd>{t('close')}</button>
        {/* on a phone it is wider than the screen, to be read by sliding */}
        <div><Image src={src} alt={alt} width={w} height={h} quality={90} sizes="100vw" loading="lazy" /></div>
      </dialog>
    </>
  )
}

/** YouTube is only contacted after the click. */
export function Trailer() {
  const t = useTranslations('trailer'), [on, setOn] = useState(false), player = useRef<HTMLIFrameElement>(null)
  useEffect(() => { if (on) player.current?.focus() }, [on])
  if (!TRAILER) return null
  return (
    <div className={s.trailer}>
      {on ? (
        <iframe ref={player} tabIndex={-1} src={`https://www.youtube-nocookie.com/embed/${TRAILER}?autoplay=1&rel=0`} title={t('frame')} allow="autoplay; encrypted-media; fullscreen; picture-in-picture" allowFullScreen />
      ) : (
        <a className={s.poster} href={`https://www.youtube.com/watch?v=${TRAILER}`} onClick={(e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); setOn(true) }}>
          <span className={s.play} aria-hidden="true"><svg viewBox="0 0 24 24" width="28"><path d="M6 3.5v17L20.5 12z" fill="currentColor" /></svg></span>
          <span><strong>{t('button')}</strong><small>{t('note')}</small></span>
        </a>
      )}
    </div>
  )
}

/** The one red button of the page: from the title it leads to the steps, at the gate it is the file itself. */
export function Download({ final }: { final?: boolean }) {
  const t = useTranslations()
  return final ? <a className="red" href={VERSION.file}>{t('download.button')}</a> : <Link className="red" href="/download">{t('title.button')}</Link>
}
