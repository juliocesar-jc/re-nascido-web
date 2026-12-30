'use client'

import { useEffect, useRef, useState } from 'react'
import { useTranslations } from 'next-intl'
import { VERSION } from '@/project'
import s from './Check.module.css'

/** Far above the published file: nobody needs to wait for the sum of a film picked by mistake. */
const TOO_BIG = 200e6
const COMMAND = 'Get-FileHash .\\RE-NASCIDO.exe'
type Result = { is: 'working' | 'fail' } | { is: 'same' | 'different' | 'big'; name: string; sum?: string }

function Copy({ text, label }: { text: string; label: string }) {
  const t = useTranslations('page-safety.check'), [did, setDid] = useState<'copied' | 'copyFail' | null>(null)
  useEffect(() => {
    if (!did) return
    const id = setTimeout(() => setDid(null), 2400)
    return () => clearTimeout(id)
  }, [did])
  // without the permission, or outside https, the text is still there to be selected
  const copy = async () => { try { await navigator.clipboard.writeText(text); setDid('copied') } catch { setDid('copyFail') } }
  return (
    <>
      <button type="button" className={s.button} onClick={copy} aria-label={label}>{t(did ?? 'copy')}</button>
      <span className="visually-hidden" role="status">{did && t(did)}</span>
    </>
  )
}

/** The published sum, and two ways to compare it with a file: in this browser, or with a command of Windows. */
export function Check() {
  const t = useTranslations('page-safety.check'), version = VERSION.number, [got, setGot] = useState<Result | null>(null), turn = useRef(0)
  const read = async (file?: File) => {
    if (!file) return
    const mine = ++turn.current, { name } = file
    if (file.size > TOO_BIG) { setGot({ is: 'big', name }); return }
    setGot({ is: 'working' })
    let next: Result
    try {
      const sum = [...new Uint8Array(await crypto.subtle.digest('SHA-256', await file.arrayBuffer()))].map((b) => b.toString(16).padStart(2, '0')).join('')
      next = { is: sum === VERSION.sha256 ? 'same' : 'different', name, sum }
    } catch { next = { is: 'fail' } }
    // the answer about an older choice does not cover the one of the last file
    if (mine === turn.current) setGot(next)
  }
  const sum = got && 'sum' in got ? got.sum : undefined, groups = VERSION.sha256.match(/.{8}/g)!
  return (
    <div className={s.check}>
      <div className={s.published}>
        <h3>{t('hash', { version })}</h3>
        <p className={s.sum}><code data-is={got?.is}>{groups.map((g, i) => <span key={i} data-equal={(sum && sum.slice(i * 8, i * 8 + 8) === g) || undefined}>{g}</span>)}</code></p>
        <Copy text={VERSION.sha256} label={t('copyHash')} />
      </div>
      <div className={s.here}>
        <h3>{t('here')}</h3>
        <p>{t('hereText')}</p>
        <label className={s.button}>{t('pick')}<input type="file" accept=".exe" onChange={(e) => { void read(e.target.files?.[0]); e.target.value = '' }} /></label>
        <div role="status" className={s.answer} data-is={got?.is}>
          {got && <p>{'name' in got ? t(got.is, { name: got.name, version }) : t(got.is)}</p>}
          {sum && got?.is === 'different' && <p className={s.other}><code>{sum}</code></p>}
        </div>
      </div>
      <div>
        <h3>{t('windows')}</h3>
        <p>{t('windowsText')}</p>
        <p className={s.command}><code>{COMMAND}</code><Copy text={COMMAND} label={t('copyCommand')} /></p>
      </div>
    </div>
  )
}
