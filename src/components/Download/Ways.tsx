'use client'

import { useEffect, useRef, useState, type KeyboardEvent, type MouseEvent, type ReactNode } from 'react'
import { Path, type Step } from './Path'
import s from './Ways.module.css'

export interface Way { id: string; name: string; lead: ReactNode; steps: Step[] }

/**
 * Folder tabs with one path in each. Every tab is a link to its own address (#join), so a choice can be sent to a friend, and
 * without JavaScript all the paths are open and the links just go to them.
 */
export function Ways({ ways, label, caption, drawing }: { ways: Way[]; label: string; caption: string; drawing: string }) {
  const [id, setId] = useState(ways[0].id), tabs = useRef<HTMLDivElement>(null)
  const tab = (n: string) => tabs.current!.querySelector<HTMLAnchorElement>(`[href="#${n}"]`)

  useEffect(() => {
    // the panel asked for may still be closed, so the browser cannot go there by itself
    const read = (e?: Event) => {
      const n = location.hash.slice(1)
      if (!tab(n)) return
      setId(n); tabs.current!.scrollIntoView()
      if (e) tab(n)!.focus({ preventScroll: true })
    }
    const first = requestAnimationFrame(() => read())
    addEventListener('hashchange', read)
    return () => { cancelAnimationFrame(first); removeEventListener('hashchange', read) }
  }, [])

  // the choice changes the address without filling the history with tabs
  const choose = (n: string) => { setId(n); history.replaceState(null, '', `#${n}`) }
  const onClick = (e: MouseEvent, n: string) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); choose(n) }
  const onKey = (e: KeyboardEvent) => {
    const at = ways.findIndex((w) => w.id === id), last = ways.length - 1
    const to = { ArrowRight: at + 1, ArrowDown: at + 1, ArrowLeft: at - 1, ArrowUp: at - 1, Home: 0, End: last, ' ': at }[e.key]
    if (to === undefined) return
    e.preventDefault()
    const n = ways[(to + ways.length) % ways.length].id
    choose(n); tab(n)!.focus({ preventScroll: true })
  }
  return (
    <>
      <div className={s.tabs} ref={tabs} role="tablist" aria-labelledby={label} onKeyDown={onKey}>
        {ways.map((w) => (
          <a key={w.id} href={`#${w.id}`} id={`way-${w.id}`} role="tab" aria-selected={w.id === id} aria-controls={w.id} tabIndex={w.id === id ? 0 : -1} onClick={(e) => onClick(e, w.id)}>{w.name}</a>
        ))}
      </div>
      {ways.map((w) => (
        <div key={w.id} id={w.id} role="tabpanel" aria-labelledby={`way-${w.id}`} className={s.panel} hidden={w.id !== id}>
          <p className={s.name}>{w.name}</p>
          <p className={s.lead}>{w.lead}</p>
          <Path steps={w.steps} caption={caption} drawing={drawing} />
        </div>
      ))}
    </>
  )
}
