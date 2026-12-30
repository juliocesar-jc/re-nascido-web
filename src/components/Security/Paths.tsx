'use client'

import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { useTranslations } from 'next-intl'
import { useDrag } from '@/drag'
import { useMotion } from '@/motion'
import { plans, type Box, type Place, type Plan, type Point } from './plans'
import s from './Paths.module.css'

/** In the order of the numbers: first what stays inside the PC, then what goes through the wall. */
const PATHS = ['steam', 'panel', 'memory', 'server', 'github', 'door', 'friends', 'remote'] as const
export type Path = (typeof PATHS)[number]

/** What carries something in each situation. The first path is the one that says the most about it. */
const SITUATIONS = {
  open: ['github'],
  bots: ['server', 'steam', 'panel', 'memory'],
  friends: ['friends', 'steam', 'panel', 'memory', 'server', 'door'],
  joined: ['remote', 'steam', 'panel', 'memory', 'door'],
  update: ['github'],
} as const satisfies Record<string, Path[]>
type Situation = keyof typeof SITUATIONS
const NAMES = Object.keys(SITUATIONS) as Situation[]
/** Doors to the network are shut; the other paths are only at rest. */
const NETWORK: Path[] = ['door', 'friends', 'remote']
/** Paths that answer on the way back. */
const BOTH: Path[] = ['memory', 'server', 'github', 'door', 'friends', 'remote']

const uses = (x: Situation, p: Path) => (SITUATIONS[x] as readonly Path[]).includes(p)
const stateOf = (x: Situation, p: Path) => uses(x, p) ? 'on' : NETWORK.includes(p) ? 'closed' : 'idle'
const lit = (on: boolean) => on || undefined

/**
 * The PC and what is around it, as a plan with doors. The situation lights the paths that carry something; the number on each
 * path explains it. Both choices are ordinary radio buttons, so arrows, touch and screen readers work by themselves.
 */
export function Paths() {
  const t = useTranslations('page-safety.paths')
  const [now, setNow] = useState<Situation>('open'), [path, setPath] = useState<Path>('github'), [narrow, setNarrow] = useState(false)
  const strip = useRef<HTMLDivElement>(null), motion = useMotion()
  useDrag(strip, narrow)
  useEffect(() => {
    const q = matchMedia('(max-width: 1000px)'), f = () => setNarrow(q.matches)
    f(); q.addEventListener('change', f)
    return () => q.removeEventListener('change', f)
  }, [])

  const say = (x: Situation, p: Path) => { const on = t.raw(`items.${p}.on`) as Record<string, string>; return uses(x, p) ? on[x] ?? on.all : t(`items.${p}.off`) }
  const text = (x: Situation) => t.raw(`situations.${x}`) as string[]
  const choose = (x: Situation, label: HTMLElement) => {
    setNow(x); setPath(SITUATIONS[x][0])
    if (narrow) strip.current!.scrollTo({ left: label.offsetLeft - (strip.current!.clientWidth - label.offsetWidth) / 2, behavior: motion ? 'smooth' : 'instant' })
  }
  const state = stateOf(now, path)

  return (
    <>
      <div className={s.board}>
        <div ref={strip} className={s.situations} role="radiogroup" aria-label={t('situation')}>
          {NAMES.map((x) => (
            <label key={x} className="row" data-on={lit(x === now)}>
              <input type="radio" name="situation" checked={x === now} onChange={(e) => choose(x, e.currentTarget.parentElement!)} />{text(x)[0]}
            </label>
          ))}
        </div>
        {/* unseen, the five texts share one place: the longest decides the height and the drawing never jumps */}
        <div className={s.now}>
          {NAMES.map((x) => <div key={x} aria-hidden="true"><p>{text(x)[1]}</p><p>{t('shut')}</p><p>{text(x)[2]}</p></div>)}
          <div aria-live="polite"><p>{text(now)[1]}</p><h3>{t('shut')}</h3><p>{text(now)[2]}</p></div>
        </div>
        <div className={s.plan}>
          {plans.map((p) => <Drawing key={p.name} plan={p} now={now} path={path} onPick={setPath} />)}
          <div role="radiogroup" aria-label={t('path')}>
            {PATHS.map((p, i) => (
              <label key={p} className={s.mark} data-state={stateOf(now, p)} data-chosen={lit(p === path)} style={Object.fromEntries(plans.flatMap(({ name, size, marks }) => [[`--${name}-x`, `${marks[p][0] / size[0] * 100}%`], [`--${name}-y`, `${marks[p][1] / size[1] * 100}%`]])) as CSSProperties}>
                <input type="radio" name="path" checked={p === path} onChange={() => setPath(p)} aria-label={`${i + 1}. ${t(`items.${p}.name`)}. ${t(`state.${stateOf(now, p)}`)}`} />
                <span aria-hidden="true">{i + 1}</span>
              </label>
            ))}
          </div>
        </div>
        <div className={s.read} data-state={state}>
          <div aria-live="polite">
            <h3><span className={s.number} data-state={state}>{PATHS.indexOf(path) + 1}</span>{t(`items.${path}.name`)}</h3>
            <p className={s.state}><Sample state={state} />{t(`state.${state}`)}</p>
            <p className={s.via}>{t(`items.${path}.via`)}</p>
            <p className={s.text}>{say(now, path)}</p>
          </div>
        </div>
      </div>
      <p className="caption">{t('note')}</p>
      {/* without JavaScript nothing can be chosen: every situation is written out */}
      <div className={s.written}>
        {NAMES.map((x) => (
          <section key={x}>
            <h3>{text(x)[0]}</h3>
            <p>{text(x)[1]} {t('shut')}: {text(x)[2]}</p>
            <ul>{PATHS.filter((p) => uses(x, p)).map((p) => <li key={p}><b>{PATHS.indexOf(p) + 1}. {t(`items.${p}.name`)}.</b> {t(`items.${p}.via`)}. {say(x, p)}</li>)}</ul>
          </section>
        ))}
      </div>
    </>
  )
}

/** The line of the drawing next to the name of its state: full, dashed, or stopped at a shut door. */
const Sample = ({ state }: { state: 'on' | 'idle' | 'closed' }) => (
  <svg viewBox="0 0 34 14" width="34" height="14" aria-hidden="true">
    {state === 'on' ? <path d="M0 7H33M28 3l5 4-5 4" /> : <path d={state === 'idle' ? 'M0 7H34' : 'M0 7H18'} strokeDasharray="4 4" />}
    {state === 'closed' && <path d="M22 0V14" strokeWidth="3.5" />}
  </svg>
)

const d = (lines: Point[][]) => lines.map((l) => `M${l.map((p) => p.join(' ')).join('L')}`).join('')
/** Arrow head at the end of a line, in its direction. */
const head = ([ax, ay]: Point, [bx, by]: Point) => {
  const n = Math.hypot(bx - ax, by - ay), x = (bx - ax) / n * 8, y = (by - ay) / n * 8
  return `M${bx - x - y * .6} ${by - y + x * .6}L${bx} ${by}L${bx - x + y * .6} ${by - y - x * .6}`
}
const heads = (p: Path, lines: Point[][]) => lines.map((l) => head(l.at(-2)!, l.at(-1)!) + (BOTH.includes(p) ? head(l[1], l[0]) : '')).join('')

/** The pulse of the server: it beats while the server runs. */
const beat = (x: number, y: number, w: number, k: number, on: boolean) => <path className={s.beat} data-on={lit(on)} transform={`translate(${x} ${y})`} d={on ? `M0 0H${w * .22}${[[4, -4], [4, 4], [5, 0], [3, 5], [5, -23], [5, 28], [4, -10], [5, 0], [5, -5], [5, 5]].map(([a, b]) => `l${a} ${b * k}`).join('')}H${w}` : `M0 0H${w}`} />

function Drawing({ plan, now, path, onPick }: { plan: Plan; now: Situation; path: Path; onPick: (p: Path) => void }) {
  const t = useTranslations('page-safety.paths.places'), { size, at, program, net, pcs, cables, doors, wall, upright, words } = plan
  const playing = uses(now, 'steam'), serving = uses(now, 'server'), online = uses(now, 'door')
  const on: Record<Place, boolean> = { launcher: true, panel: uses(now, 'panel'), server: serving, steam: playing, game: playing, github: uses(now, 'github') }
  const box = ([x, y, w, h]: Box, lit_: boolean, key?: string) => <rect key={key} className={s.box} data-on={lit(lit_)} x={x} y={y} width={w} height={h} />
  const word = (x: number, y: number, text: string, lit_: boolean, anchor?: 'middle' | 'end') => <text className={s.word} data-on={lit(lit_)} x={x} y={y} textAnchor={anchor}>{text}</text>
  const { launcher: l, panel: f, server: v, steam: m, game: g, github: h } = at
  // the match seen from above, inside the box of the game
  const k = Math.min(g[2] - 28, (g[3] - 74) * .9) / 100, map = `translate(${g[0] + (g[2] - 100 * k) / 2} ${g[1] + 48}) scale(${k})`
  return (
    <svg className={s.drawing} data-plan={plan.name} viewBox={`0 0 ${size.join(' ')}`} aria-hidden="true">
      <path className={s.room} d={plan.room} />
      <path className={s.wall} d={wall} />
      {word(...words.pc, t('pc'), true)}
      <text className={s.small} x={words.firewall[0]} y={words.firewall[1]}>{t('firewall')}</text>

      <rect className={s.program} x={program[0]} y={program[1]} width={program[2]} height={program[3]} />
      <text className={s.small} x={program[0] + 12} y={program[1] + 20}>RE:NASCIDO</text>
      {box(l, true)}{word(l[0] + 14, l[1] + 23, t('launcher'), true)}
      <path className={s.menu} d={Array.from({ length: Math.floor((l[3] - 34) / 11) }, (_, i) => `M${l[0] + 14} ${l[1] + 36 + i * 11}h${[46, 72, 58, 40, 64][i]}`).join('')} />
      {box(f, on.panel)}
      <rect className={s.key} data-on={lit(on.panel)} x={f[0] + 14} y={f[1] + f[3] / 2 - 12} width="28" height="24" /><text className={s.keyWord} x={f[0] + 28} y={f[1] + f[3] / 2 + 5.5} textAnchor="middle">F8</text>
      {word(f[0] + 52, f[1] + f[3] / 2 + 6, t('panel'), on.panel)}
      {box(v, serving)}{word(v[0] + 14, v[1] + 25, t('server'), serving)}{beat(v[0] + 14, v[1] + v[3] - (upright ? 24 : 15), v[2] - 28, upright ? 1 : .6, serving)}

      {box(m, playing)}{word(m[0] + m[2] / 2, m[1] + m[3] / 2 + 6, 'Steam', playing, 'middle')}
      {box(g, playing)}{word(g[0] + 14, g[1] + 27, t('game'), playing)}
      <g className={s.match} data-on={lit(playing)} transform={map}>
        <path d="M6 4H60V30H96V104H40V72H6ZM60 30V46M60 60V72M40 72V58M40 44V30M6 38H22M34 38H40M60 88H76M88 88H96" />
        {[[22, 20], [50, 16], [78, 44], [50, 52], [20, 58], [72, 98]].map(([x, y], i) => <circle key={x + y} cx={x} cy={y} r="3.6" data-you={lit(i === 0)} />)}
      </g>

      {box(h, on.github)}{word(h[0] + h[2] / 2, h[1] + h[3] / 2 + 6, 'GitHub', on.github, 'middle')}
      {box(net, online)}
      <text className={s.word} data-on={lit(online)} textAnchor="middle" transform={upright ? `translate(${net[0] + net[2] / 2 + 5} ${net[1] + net[3] / 2}) rotate(-90)` : `translate(${net[0] + net[2] / 2} ${net[1] + net[3] / 2 + 6})`}>{t('network')}</text>
      <text className={s.small} x={words.friends[0]} y={words.friends[1]} textAnchor={upright ? 'end' : 'middle'}>{t('friends')}</text>
      {pcs.map((b, i) => {
        // on a friend's server only the PC of the host matters
        const here = online && (now !== 'joined' || i === 0), hosts = now === 'joined' && i === 0
        return (
          <g key={b.join()}>
            <path className={s.link} data-on={lit(here)} d={upright ? `M${net[0] + net[2]} ${b[1] + b[3] / 2}H${b[0]}` : `M${b[0] + b[2] / 2} ${net[1] + net[3]}V${b[1]}`} />
            {box(b, here)}{word(b[0] + b[2] / 2, b[1] + (hosts ? (upright ? 23 : 18) : b[3] / 2 + 6), ['Ana', 'Beto', 'Caio'][i], here, 'middle')}
            {hosts && beat(b[0] + 10, b[1] + b[3] - (upright ? 18 : 9), b[2] - 20, upright ? .8 : .45, true)}
          </g>
        )
      })}

      {/* the holes of the doors go under every cable */}
      <path className={s.gap} d={Object.values(doors).map(([x, y]) => upright ? `M${x} ${y - 15}V${y + 15}` : `M${x - 10} ${y}H${x + 10}`).join('')} />
      {PATHS.map((p) => {
        const line = d(cables[p]), state = stateOf(now, p), door = doors[p]
        return (
          <g key={p} className={s.cable} data-state={state} data-chosen={lit(p === path)} onClick={() => onPick(p)}>
            <path className={s.hit} d={line} />
            <path className={s.halo} d={line} />
            <path className={s.off} d={line} />
            <path className={s.on} d={line} pathLength="1" />
            <path className={s.heads} d={heads(p, cables[p])} />
            {/* goes along the path once, each time the situation or the choice changes */}
            {state === 'on' && <path key={`${now}${p === path}`} className={s.pulse} data-both={lit(BOTH.includes(p))} d={line} pathLength="1" />}
            {door && <g transform={`translate(${door.join(' ')})${upright ? '' : ' rotate(90) scale(.68)'}`}><path className={s.swing} d="M0-15A30 30 0 0 1 29.5 9.8" /><path className={s.leaf} d="M0 15V-15" /></g>}
          </g>
        )
      })}
      {plan.ports.map(([p, x, y, text, anchor]) => <text key={`${p}${text}`} className={s.port} data-on={lit(uses(now, p))} x={x} y={y} textAnchor={anchor}>{text}</text>)}
    </svg>
  )
}
