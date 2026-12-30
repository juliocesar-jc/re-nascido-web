'use client'

import { useTranslations } from 'next-intl'
import { useMotion } from '@/motion'
import { type, useFound } from './state'
import s from './Troubleshooting.module.css'

/** The field where the visitor says where it hurts. `top` = the one under the title of the page, which leads to the one over the list. */
export function Ask({ top }: { top?: boolean }) {
  const t = useTranslations('page-troubleshooting.ask'), motion = useMotion(), { typed, found } = useFound()
  const go = () => {
    if (!top) { document.querySelector<HTMLElement>('[data-symptom]')?.focus(); return }
    const field = document.getElementById('ask')!
    field.scrollIntoView({ block: 'start', behavior: motion ? 'smooth' : 'instant' }); field.focus({ preventScroll: true })
  }
  return (
    <form className={s.ask} data-top={top || undefined} role={top ? undefined : 'search'} aria-label={t('label')} onSubmit={(e) => { e.preventDefault(); if (found?.length) go() }}>
      <div className={s.field}>
        <label htmlFor={top ? 'ask-top' : 'ask'}>{t('label')}</label>
        <input id={top ? 'ask-top' : 'ask'} type="search" value={typed} placeholder={t('example')} enterKeyHint="search" autoComplete="off" autoCapitalize="none" spellCheck={false}
          onChange={(e) => type(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Escape') type(''); if (e.key === 'ArrowDown' && found?.length) { e.preventDefault(); go() } }} />
        {typed && <button type="button" aria-label={t('clear')} onClick={(e) => { type(''); e.currentTarget.parentElement!.querySelector('input')!.focus() }}><svg viewBox="0 0 14 14" width="14" aria-hidden="true"><path d="M1 1l12 12M13 1 1 13" stroke="currentColor" strokeWidth="1.5" /></svg></button>}
      </div>
      {top && found && (found.length ? <button type="submit" className={s.see}>{t('see', { n: found.length })}</button> : <p className={s.see}>{t('none')}</p>)}
      {!top && <p role="status" className="visually-hidden">{found ? t('found', { n: found.length }) : ''}</p>}
    </form>
  )
}
