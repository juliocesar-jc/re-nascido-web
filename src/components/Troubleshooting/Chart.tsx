'use client'

import { memo, useState, type CSSProperties, type ReactNode } from 'react'
import { useTranslations } from 'next-intl'
import { useShort } from '@/components/Screen'
import { Link } from '@/i18n/navigation'
import type { Route } from '@/i18n/routing'
import { ISSUES } from '@/project'
import { Copy } from './Copy'
import type { Sheet } from './sheets'
import { Shot } from './Shot'
import s from './Troubleshooting.module.css'

const LANGUAGES = ['pt', 'en', 'es']
/** One beat of the launcher's heart monitor, 60 by 34. */
const BEAT = 'M0 22h12l3-3 3 3h3l2 3 3-22 3 27 3-8h4l5-5 6 5h13'

/** The monitor of the launcher. Here each step done is one beat: with all of them the line is alive again. */
function Monitor({ total, done }: { total: number; done: number }) {
  return (
    <svg className={s.monitor} viewBox={`0 0 ${total * 60} 34`} style={{ '--n': total } as CSSProperties} aria-hidden="true">
      {Array.from({ length: total }, (_, i) => <g key={i} transform={`translate(${i * 60} 0)`} data-on={i < done || undefined}><path d="M0 22h60" /><path d={BEAT} pathLength={1} /></g>)}
      <circle r="2.6" cy="22" style={{ transform: `translateX(${done * 60}px)` }} />
    </svg>
  )
}

const Part = ({ title, children }: { title: string; children: ReactNode }) => <section className={s.part}><h4>{title}</h4><div>{children}</div></section>

/** The sheet of one symptom: what it means, what to do, how to know that it worked and where to go if it did not. */
export const Chart = memo(function Chart({ sheet: { id, says, to = '#report', shot }, hidden }: { sheet: Sheet; hidden: boolean }) {
  const t = useTranslations('page-troubleshooting'), lang = LANGUAGES.indexOf(useShort()), [done, setDone] = useState<number[]>([])
  const steps = (t.raw(`sheets.${id}.steps`) as string[]).length, well = done.length === steps
  const text = (key: string) => t.rich(`sheets.${id}.${key}`, {
    b: (c) => <b>{c}</b>,
    a: (c) => (to.startsWith('/') ? <Link href={to as Route}>{c}</Link> : <a href={to}>{c}</a>),
    issue: (c) => <a href={ISSUES}>{c}</a>, test: (c) => <a href="#tests">{c}</a>, report: (c) => <a href="#report">{c}</a>,
  })
  return (
    <article id={id} className={s.chart} aria-labelledby={`${id}-name`} tabIndex={-1} hidden={hidden} data-well={well || undefined}>
      <header>
        <p className={s.name} aria-hidden="true">{t(`sheets.${id}.name`)}</p>
        <p className={s.state}><Monitor total={steps} done={done.length} />{well ? t('chart.finished') : t('chart.done', { n: done.length, total: steps })}</p>
      </header>
      {says && <Part title={t('chart.says')}>{says.map((x) => <p key={x[0]} className={s.said}>{x[lang]}</p>)}</Part>}
      <Part title={t('chart.means')}><p>{text('means')}</p></Part>
      <Part title={t('chart.do')}>
        <ol role="list">
          {Array.from({ length: steps }, (_, i) => (
            <li key={i}>
              <label>
                <span className={s.box}><input type="checkbox" checked={done.includes(i)} onChange={() => setDone(done.includes(i) ? done.filter((x) => x !== i) : [...done, i])} /><i aria-hidden="true">{i + 1}</i></span>
                <span>{text(`steps.${i}`)}</span>
              </label>
            </li>
          ))}
        </ol>
        {shot && <Shot part={shot} sizes="(max-width: 999px) 200vw, 1500px" />}
      </Part>
      <Part title={t('chart.works')}><p>{text('works')}</p></Part>
      <Part title={t('chart.else')}><p>{text('else')}</p></Part>
      <Copy id={id}>{t('copy.sheet')}</Copy>
    </article>
  )
})
