'use client'

import { useEffect, useState } from 'react'
import { useTranslations } from 'next-intl'
import s from './Troubleshooting.module.css'

/** Copies a text, or the address of a part of this page. Where the browser does not let it, the text shows up to be copied by hand. */
export function Copy({ text, id, children }: { text?: string; id?: string; children: string }) {
  const t = useTranslations('page-troubleshooting.copy'), [state, setState] = useState<'done' | 'failed' | null>(null)
  const value = () => text ?? `${location.origin}${location.pathname}#${id}`
  useEffect(() => {
    if (state !== 'done') return
    const wait = setTimeout(() => setState(null), 2600)
    return () => clearTimeout(wait)
  }, [state])
  const copy = async () => { try { await navigator.clipboard.writeText(value()); setState('done') } catch { setState('failed') } }
  return (
    <div className={s.copy}>
      <button type="button" onClick={copy}>{children}</button>
      <div role="status">{state === 'done' ? t('done') : state === 'failed' ? <>{t('failed')} <code>{value()}</code></> : null}</div>
    </div>
  )
}
