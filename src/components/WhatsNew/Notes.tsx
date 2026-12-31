import { useFormatter, useTranslations } from 'next-intl'
import type { CSSProperties, ReactNode } from 'react'
import { REPO } from '@/project'
import { Capture } from '../parts'
import { Screen } from '../Screen'
import { Print } from './Print'
import { Swap } from './Swap'
import type { Kind, Note, Version } from './versions'
import s from './Board.module.css'

type Text = {
  title: string; text: string[]; alt: string; caption?: string
  switch: string; options: string[]; alts: string[]
  figure?: [string, string]
  table?: { caption: string; head: string[]; rows: string[][] }
}
export type Fixes = { title: string; items: [string, string][] }[]

const SIZES = '(max-width: 860px) 160vw, 60vw'

function Sheet({ title, text, figure, table }: Text) {
  return (
    <article className={`${s.slot} ${s.sheet}`}>
      <div className={s.paper}>
        <h4>{title}</h4>
        {/* the text below says the same */}
        {figure && <p className={s.figure} aria-hidden="true"><s>{figure[0]}</s><b>{figure[1]}</b></p>}
        <div className={s.text}>{text.map((x) => <p key={x}>{x}</p>)}</div>
        {table && <Levels {...table} />}
      </div>
      <i className={s.pin} aria-hidden="true" />
    </article>
  )
}

/** On a phone each row becomes a small block, so the roles are written: the style of a table takes them away in some browsers. */
function Levels({ caption, head, rows }: NonNullable<Text['table']>) {
  return (
    <table className={s.table} role="table">
      <caption>{caption}</caption>
      <thead role="rowgroup"><tr role="row">{head.map((h) => <th key={h} role="columnheader" scope="col">{h}</th>)}</tr></thead>
      <tbody role="rowgroup">
        {rows.map(([name, ...values]) => <tr key={name} role="row"><th role="rowheader" scope="row">{name}</th>{values.map((v, i) => <td key={i} role="cell">{v}</td>)}</tr>)}
      </tbody>
    </table>
  )
}

function Picture({ picture, text }: { picture: NonNullable<Note['picture']>; text: Text }) {
  if ('screens' in picture) return <Swap screens={picture.screens} alts={text.alts} label={text.switch} options={text.options} caption={text.caption} />
  return (
    <Print caption={text.caption}>
      {'screen' in picture ? <Screen name={picture.screen} alt={text.alt} sizes={SIZES} className={picture.screen.startsWith('overlay') ? s.toTheRight : undefined} />
        : <Capture src={`/shots/${picture.shot}.webp`} alt={text.alt} w={picture.size} h={picture.size * 9 / 16} sizes={SIZES} className={s.toTheMiddle} />}
    </Print>
  )
}

function Group({ kind, n, children }: { kind: Kind; n: number; children: ReactNode }) {
  const t = useTranslations('page-news.filters')
  return (
    <section className={s.group} data-kind={kind}>
      <h3>{t(kind)}<span aria-hidden="true">{n}</span></h3>
      {children}
    </section>
  )
}

function Heading({ number, date, text }: { number: string; date: string; text: string[] }) {
  const t = useTranslations('page-news'), format = useFormatter()
  return (
    <header>
      <h2 id={number}><a href={`#${number}`}><span className="visually-hidden">{t('version')} </span>{number}</a></h2>
      <div>
        <p className={s.date}><time dateTime={date}>{format.dateTime(new Date(date), { dateStyle: 'long', timeZone: 'UTC' })}</time></p>
        {text.map((x) => <p key={x}>{x}</p>)}
        <a className="link" href={`${REPO}/releases/tag/v${number}`}>{t('release', { number })}</a>
      </div>
    </header>
  )
}

/** A version that is out but has no notes in this site yet. */
export function VersionLink({ number, date }: { number: string; date: string }) {
  const t = useTranslations('page-news')
  return <section className={s.version} aria-labelledby={number}><Heading number={number} date={date} text={[t('elsewhere')]} /></section>
}

/** Everything about one version: its number, which is also its address, and its notes. */
export function VersionNotes({ version: { number, key, date, ...notes } }: { version: Version }) {
  const t = useTranslations('page-news'), fixes = t.raw(`${key}.fixed`) as Fixes
  return (
    <section className={s.version} aria-labelledby={number}>
      <Heading number={number} date={date} text={t.raw(`${key}.text`) as string[]} />
      {(['new', 'changed'] as const).map((kind) => notes[kind].length > 0 && (
        <Group key={kind} kind={kind} n={notes[kind].length}>
          <div className={s.sheets}>
            {notes[kind].map(({ id, columns = 12, rows = 1, picture, hang }) => {
              const text = t.raw(`${key}.${kind}.${id}`) as Text
              return (
                <div key={id} className={s.place} data-hang={hang} style={{ '--columns': columns, '--rows': rows } as CSSProperties}>
                  <Sheet {...text} />
                  {picture && <Picture picture={picture} text={text} />}
                </div>
              )
            })}
          </div>
        </Group>
      ))}
      {fixes.length > 0 && (
        <Group kind="fixed" n={countFixes(fixes)}>
          <div className={`${s.slot} ${s.printout}`}>
            <div className={s.paper}>
              <p className={s.heads} aria-hidden="true"><span>{t('before')}</span><span>{t('now')}</span></p>
              {fixes.map((g) => (
                <div key={g.title} className={s.fixes}>
                  <h4>{g.title}</h4>
                  <ul>
                    {g.items.map(([before, now]) => (
                      <li key={before}><p><span className="visually-hidden">{t('before')}: </span>{before}</p><p><span className="visually-hidden">{t('now')}: </span>{now}</p></li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        </Group>
      )}
    </section>
  )
}

export const countFixes = (fixes: Fixes) => fixes.reduce((n, g) => n + g.items.length, 0)
