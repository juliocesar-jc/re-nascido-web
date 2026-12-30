'use client'

import { useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore, type KeyboardEvent, type MouseEvent, type ReactNode, type ToggleEvent } from 'react'
import { useTranslations } from 'next-intl'
import { gsap, useGSAP, useMotion } from '@/motion'
import { useDrag } from '@/drag'
import s from './Questions.module.css'

export interface Topic { id: string; name: string; items: { id: string; question: string; text: string; words: string; answer: ReactNode }[] }

/** Lower case without accents, letter by letter, so a place in the result is the same place in the text. */
const fold = (text: string) => text.replace(/./gs, (c) => c.normalize('NFD')[0].toLowerCase())

/*
 * What was typed and the open question live in the entry of the browser history (its state and its address), so both are still
 * there when the visitor comes back to this page, and a new visit starts clean.
 */
const readers = new Set<() => void>()
const readTyped = () => (history.state?.typed as string | undefined) ?? ''
const useTyped = () => useSyncExternalStore((f) => { readers.add(f); return () => { readers.delete(f) } }, readTyped, () => '')
const tell = () => readers.forEach((f) => f())
function type(typed: string) { history.replaceState({ ...history.state, typed }, ''); tell() }
const setAddress = (hash: string) => history.replaceState(history.state, '', location.pathname + location.search + hash)

function Copy({ id }: { id: string }) {
  const t = useTranslations('page-questions'), [said, setSaid] = useState(''), clock = useRef(0)
  useEffect(() => () => clearTimeout(clock.current), [])
  const copy = async () => {
    const done = await navigator.clipboard?.writeText(`${location.origin}${location.pathname}#${id}`).then(() => true, () => false)
    setSaid(t(done ? 'copied' : 'notCopied')); clearTimeout(clock.current); clock.current = window.setTimeout(() => setSaid(''), 4000)
  }
  return <div className={s.copy}><button type="button" onClick={copy}>{t('copy')}</button><span role="status">{said}</span></div>
}

/**
 * Every question on sheets of old paper, over the front desk, in a room with one lantern. The light follows the mouse and the
 * keyboard; on a touch screen it stays in the middle of the window and the sheets go by under it. The open answer is always lit.
 */
export function Questions({ topics }: { topics: Topic[] }) {
  const t = useTranslations('page-questions'), motion = useMotion(), typed = useTyped()
  const root = useRef<HTMLDivElement>(null), under = useRef<HTMLDivElement>(null), over = useRef<HTMLDivElement>(null), index = useRef<HTMLUListElement>(null)
  const [here, setHere] = useState(topics[0].id)
  useDrag(index)

  const all = useMemo(() => topics.map((x) => ({ ...x, items: x.items.map((q) => ({ ...q, folded: fold([x.name, q.question, q.text, q.words].join(' ')) })) })), [topics])
  const words = useMemo(() => fold(typed).split(/\s+/).filter(Boolean), [typed])
  const shown = all.map((x) => ({ ...x, items: x.items.map((q) => ({ ...q, on: words.every((w) => q.folded.includes(w)) })) })).map((x) => ({ ...x, n: x.items.filter((q) => q.on).length }))
  const total = shown.reduce((n, x) => n + x.n, 0)

  // open by address: on arrival, and when the address changes with the page open
  useLayoutEffect(() => {
    const find = () => { const d = document.getElementById(location.hash.slice(1)); return d instanceof HTMLDetailsElement ? d : null }
    const arrive = () => { tell(); const d = find(); if (d) { d.open = true; requestAnimationFrame(() => d.scrollIntoView()) } }
    const d = find()
    if (d) d.open = true
    addEventListener('hashchange', arrive)
    return () => removeEventListener('hashchange', arrive)
  }, [])
  const onToggle = (e: ToggleEvent<HTMLDetailsElement>) => {
    const { id, open } = e.currentTarget
    if (open) setAddress(`#${id}`)
    else if (location.hash === `#${id}`) setAddress('')
  }
  // the answer that closes above must not push the question away from the finger
  const hold = (e: MouseEvent<HTMLElement>) => {
    const el = e.currentTarget, top = el.getBoundingClientRect().top
    requestAnimationFrame(() => scrollBy({ top: el.getBoundingClientRect().top - top, behavior: 'instant' }))
  }

  useGSAP(() => {
    if (!motion) return
    const layers = [under.current!, over.current!], at = { x: 0, y: 0 }
    let lit = false
    // the dark is as tall as the window and slides out of it at both ends of the desk
    const put = () => { const top = over.current!.getBoundingClientRect().top; for (const l of layers) { l.style.setProperty('--x', `${at.x}px`); l.style.setProperty('--y', `${at.y - top}px`) } }
    const go = (x: number, y: number) => {
      if (!lit) { lit = true; const c = getComputedStyle(over.current!); at.x = innerWidth * parseFloat(c.getPropertyValue('--x')) / 100; at.y = innerHeight * parseFloat(c.getPropertyValue('--y')) / 100 }
      gsap.to(at, { x, y, duration: .7, ease: 'power3.out', overwrite: true, onUpdate: put })
    }
    const onMove = (e: PointerEvent) => { if (e.pointerType === 'mouse') go(e.clientX, e.clientY) }
    const onFocus = (e: FocusEvent) => { const el = e.target as HTMLElement; if (el.matches(':focus-visible')) { const b = el.getBoundingClientRect(); go(b.left + Math.min(b.width / 2, 320), b.top + b.height / 2) } }
    const onScroll = () => { if (lit) put() }
    const el = root.current!
    addEventListener('pointermove', onMove, { passive: true }); addEventListener('scroll', onScroll, { passive: true }); el.addEventListener('focusin', onFocus)
    return () => { removeEventListener('pointermove', onMove); removeEventListener('scroll', onScroll); el.removeEventListener('focusin', onFocus); gsap.killTweensOf(at); for (const l of layers) l.removeAttribute('style') }
  }, { dependencies: [motion], revertOnUpdate: true })

  // which sheet is being read, for the index: the last one that begins above this line, also when the line falls between two sheets
  useEffect(() => {
    const sheets = [...root.current!.querySelectorAll<HTMLElement>('[data-topic]')]
    const read = () => { const s = sheets.filter((e) => !e.hidden), at = s.findLast((e) => e.getBoundingClientRect().top < innerHeight * .38) ?? s[0]; if (at) setHere(at.dataset.topic!) }
    const look = new IntersectionObserver(read, { rootMargin: '0px 0px -62% 0px' })
    sheets.forEach((e) => look.observe(e))
    return () => look.disconnect()
  }, [])
  useEffect(() => {
    const l = index.current!, on = l.querySelector<HTMLElement>('[aria-current]')?.parentElement
    if (on && l.scrollWidth > l.clientWidth) l.scrollTo({ left: on.offsetLeft - l.offsetLeft - (l.clientWidth - on.offsetWidth) / 2, behavior: motion ? 'smooth' : 'auto' })
  }, [here, motion])

  // the words found shine on the paper, where the browser knows how to
  useEffect(() => {
    if (!words.length || !CSS.highlights) return
    const found: Range[] = []
    root.current!.querySelectorAll('li:not([hidden]) > details :is(h3, p)').forEach((e) => {
      const walk = document.createTreeWalker(e, NodeFilter.SHOW_TEXT)
      for (let n = walk.nextNode(); n; n = walk.nextNode()) {
        const text = fold(n.nodeValue!)
        for (const w of words) for (let i = text.indexOf(w); w.length > 1 && i >= 0; i = text.indexOf(w, i + w.length)) { const r = new Range(); r.setStart(n, i); r.setEnd(n, i + w.length); found.push(r) }
      }
    })
    CSS.highlights.set(s.found, new Highlight(...found))
    return () => { CSS.highlights.delete(s.found) }
  }, [words])

  // the list gets shorter while one types: what was found is always in sight
  const search = (text: string) => {
    type(text)
    requestAnimationFrame(() => { const r = root.current!; if (r.getBoundingClientRect().top < -innerHeight / 3) r.scrollIntoView({ behavior: 'instant' }) })
  }
  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Escape') { e.preventDefault(); type('') }
    if (e.key === 'Enter') { e.preventDefault(); root.current!.querySelector<HTMLElement>('li:not([hidden]) > details > summary')?.focus() }
  }
  // the button goes away with the message, so the focus goes on to the first sheet
  const showAll = () => { type(''); requestAnimationFrame(() => document.getElementById(`topic-${topics[0].id}`)?.focus({ preventScroll: true })) }
  const jump = (e: MouseEvent<HTMLAnchorElement>) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return
    e.preventDefault()
    const title = document.getElementById(e.currentTarget.hash.slice(1))!
    title.focus({ preventScroll: true }); title.scrollIntoView({ behavior: 'instant' })
  }

  return (
    <div ref={root} className={s.room} data-still={!motion || undefined}>
      <div ref={under} className={s.under} aria-hidden="true" />
      <div ref={over} className={s.over} aria-hidden="true" />
      <div className={s.columns}>
        <div className={s.side}>
          <search className={s.search}>
            <label htmlFor="faq-search">{t('search')}</label>
            <span><input id="faq-search" type="search" value={typed} onChange={(e) => search(e.target.value)} onKeyDown={onKey} autoComplete="off" spellCheck={false} enterKeyHint="search" />
              {typed && <button type="button" onClick={() => { type(''); document.getElementById('faq-search')!.focus() }}>{t('clear')}</button>}</span>
            <p role="status">{t(words.length ? 'found' : 'count', { n: total })}</p>
          </search>
          <nav aria-label={t('topics')}>
            {/* the browser leaves a half hidden item where it is when the keyboard gets to it */}
            <ul ref={index} onFocus={(e) => { if (e.target.matches(':focus-visible')) e.target.scrollIntoView({ block: 'nearest', inline: 'center' }) }}>
              {shown.map((x) => (
                <li key={x.id} hidden={!x.n}>
                  <a className="row" href={`#topic-${x.id}`} aria-current={x.id === here || undefined} onClick={jump}>{x.name}<small aria-hidden="true">{x.n}</small></a>
                </li>
              ))}
            </ul>
          </nav>
        </div>
        <div className={s.sheets}>
          {shown.map((x) => (
            <section key={x.id} className={s.sheet} data-topic={x.id} aria-labelledby={`topic-${x.id}`} hidden={!x.n}>
              <h2 id={`topic-${x.id}`} tabIndex={-1}>{x.name}</h2>
              <ul>
                {x.items.map((q) => (
                  <li key={q.id} hidden={!q.on}>
                    {/* one name for all: a room with one lantern has one open answer */}
                    <details id={q.id} name="question" onToggle={onToggle}>
                      <summary onClick={hold}><h3>{q.question}</h3><i /></summary>
                      <div className={s.answer}>{q.answer}<Copy id={q.id} /></div>
                    </details>
                  </li>
                ))}
              </ul>
            </section>
          ))}
          {!total && <div className={s.empty}><p>{t('empty')}</p><button type="button" className="link" onClick={showAll}>{t('all')}</button></div>}
        </div>
      </div>
    </div>
  )
}
