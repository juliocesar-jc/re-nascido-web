'use client'

import { useRef, useState, type ReactNode } from 'react'
import { useTranslations } from 'next-intl'
import { KINDS, type Kind } from './versions'
import s from './Board.module.css'

/**
 * The cork board, with the tabs of the launcher along its top edge. The tabs stay at hand while the board goes by. The sheets are
 * all in the page: data-show says which ones the style sheet leaves on the cork.
 */
export function Board({ counts, children }: { counts: Record<Kind, number>; children: ReactNode }) {
  const t = useTranslations('page-news.filters'), board = useRef<HTMLDivElement>(null)
  const [show, setShow] = useState<Kind | 'all' | null>(null), on = show ?? 'all'
  const n = { ...counts, all: KINDS.reduce((sum, k) => sum + counts[k], 0) }
  const choose = (k: Kind | 'all') => {
    setShow(k)
    // the choice starts from the top of the board, and what was under the tabs may be gone
    const top = board.current!.getBoundingClientRect().top - 52
    if (top < 0) scrollTo({ top: scrollY + top, behavior: 'instant' })
  }
  return (
    <div ref={board} className={s.board} data-show={on} data-used={show ? '' : undefined}>
      <div className={s.lamp} aria-hidden="true" />
      <div className={s.rail} role="group" aria-label={t('label')}>
        {(['all', ...KINDS] as const).map((k) => (
          <button key={k} type="button" aria-pressed={k === on} onClick={() => choose(k)}>{t(k)} <span>{n[k]}</span></button>
        ))}
      </div>
      <p className="visually-hidden" role="status">{show && t('shown', { n: n[show] })}</p>
      {children}
    </div>
  )
}
