'use client'

import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useTranslations } from 'next-intl'
import s from './Proof.module.css'

/** Copies `text` and says so in its own place. */
function Copy({ text, children }: { text: string; children: ReactNode }) {
  const t = useTranslations('page-guide.proof'), [said, setSaid] = useState<'copied' | 'failed' | null>(null), timer = useRef(0)
  useEffect(() => () => clearTimeout(timer.current), [])
  const copy = async () => {
    let answer: 'copied' | 'failed' = 'copied'
    try { await navigator.clipboard.writeText(text) } catch { answer = 'failed' }
    setSaid(answer); clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setSaid(null), answer === 'copied' ? 2400 : 7000)
  }
  return (
    <p className={s.copy}>
      <button type="button" onClick={copy} data-said={said ?? undefined}><span>{children}</span><span aria-hidden="true">{t('copied')}</span></button>
      <span role="status">{said === 'copied' ? <span className="visually-hidden">{t('copied')}</span> : said && t('failed')}</span>
    </p>
  )
}

/** The SHA-256 of the published file, the command that gives the one of the visitor's file, and a place to compare the two. */
export function Proof({ sha, command }: { sha: string; command: string }) {
  const t = useTranslations('page-guide.proof'), [answer, setAnswer] = useState('')
  // the answer of PowerShell comes in capital letters, with a heading and the path of the file around it
  const theirs = answer.match(/[0-9a-f]{64}/i)?.[0].toLowerCase()
  const result = !answer.trim() ? null : !theirs ? 'other' : theirs === sha ? 'same' : 'different'
  return (
    <div className={s.proof}>
      <h3 className="group-title">{t('title')}</h3>
      <p className={s.text}>{t('text')}</p>
      <p className={s.sha} data-result={result ?? undefined}>
        {sha.match(/.{8}/g)!.map((part, i) => <span key={i} data-off={theirs && theirs.slice(i * 8, i * 8 + 8) !== part || undefined}>{part}</span>)}
      </p>
      <Copy text={sha}>{t('copySha')}</Copy>
      <p className={s.text}>{t('how')}</p>
      <p className={s.command}><code>{command}</code></p>
      <Copy text={command}>{t('copyCommand')}</Copy>
      <div className={s.compare}>
        <label htmlFor="proof">{t('paste')}</label>
        <input id="proof" type="text" value={answer} onChange={(e) => setAnswer(e.target.value)} autoComplete="off" autoCapitalize="off" spellCheck={false} aria-describedby="proof-note" />
        <p role="status" id="proof-note" data-result={result ?? undefined}>{t(result ?? 'pasteNote')}</p>
      </div>
    </div>
  )
}
