'use client'

import { useState, type CSSProperties } from 'react'
import { useTranslations } from 'next-intl'
import { Link, usePathname } from '@/i18n/navigation'
import type { Route } from '@/i18n/routing'
import { Reveal, useVisits } from '@/motion'
import { Scrawl } from './Torch'
import s from './StationMap.module.css'

/* Our own floor plan, on a sheet of 1840 by 1160. `wall` = outline of the room, `at` = where its label is glued, `ink` = what stands in it. */
interface Room { id: string; route: Route; wall: string; at: [number, number]; ink: string }
const desk = (x: number, y: number, w = 84, h = 46) => `M${x} ${y}h${w}v${h}h${-w}ZM${x + 12} ${y + 10}h30v18h-30ZM${x + w - 34} ${y + h + 7}h20v14h-20Z`
const shelf = (x: number, y: number, w: number, h: number) => `M${x} ${y}h${w}v${h}h${-w}Z` + Array.from({ length: Math.round(w / 21) - 1 }, (_, i) => `M${x + (i + 1) * 21} ${y}v${h}`).join('')
const ring = (x: number, y: number, r: number) => `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`
const steps = (x: number, y: number, w: number, h: number, n: number) => `M${x} ${y}h${w}v${h}h${-w}Z` + Array.from({ length: n - 1 }, (_, i) => `M${x} ${y + (h / n) * (i + 1)}h${w}`).join('')

const ROOMS: Room[] = [
  { id: 'home', route: '/', at: [920, 742], wall: 'M762 352H1078L1140 414V798L1078 860H762L700 798V414Z',
    ink: ring(920, 532, 62) + ring(920, 532, 44) + 'M892 508h56v48h-56ZM906 556v14h28v-14' + steps(728, 440, 70, 150, 9) + steps(1042, 440, 70, 150, 9) + 'M763 582V456m-9 13 9-14 9 14M1077 582V456m-9 13 9-14 9 14' + 'M828 656q92-46 184 0v26q-92-44-184 0Z' },
  { id: 'features', route: '/features', at: [398, 470], wall: 'M170 366H664V664H434V712H170Z',
    ink: desk(206, 392) + desk(318, 392) + desk(430, 392) + desk(542, 392) + desk(206, 540) + desk(318, 540) + desk(520, 560) + shelf(206, 682, 189, 20) },
  { id: 'faq', route: '/faq', at: [330, 868], wall: 'M170 748H470V700H664V1004H170Z',
    ink: 'M500 770h26v150h-150v-26h124ZM548 800h20v20h-20ZM548 850h20v20h-20Z' + ring(612, 742, 15) + ring(612, 742, 8) + 'M206 778h96v24h-96ZM206 962h96v20h-96ZM330 962h96v20h-96ZM206 790h96' },
  { id: 'whatsNew', route: '/whats-new', at: [560, 208], wall: 'M322 104H874V312H700L664 330H322Z',
    ink: 'M346 116h148v11h-148ZM520 116h148v11h-148ZM694 116h148v11h-148Z' + desk(360, 252, 120, 44) + ring(782, 238, 30) + ring(782, 238, 22) + 'M734 206h18v18h-18ZM812 252h18v18h-18ZM560 272h84v36h-84Z' },
  { id: 'legal', route: '/legal', at: [1084, 208], wall: 'M910 104H1302V330H1176L1140 312H910Z',
    ink: shelf(934, 122, 147, 24) + shelf(1118, 122, 147, 24) + shelf(934, 266, 126, 24) + 'M1194 262h72v44h-72ZM1206 272h22v14h-22Z' },
  { id: 'security', route: '/security', at: [1520, 262], wall: 'M1338 158H1682V506H1512V452H1338Z',
    ink: 'M1362 182H1658V482H1536V428H1362Z' + ring(1604, 402, 44) + ring(1604, 402, 34) + ring(1604, 402, 8) + 'M1604 358v88M1560 402h88M1573 371l62 62M1635 371l-62 62' + shelf(1382, 196, 105, 20) + shelf(1530, 196, 105, 20) },
  { id: 'troubleshooting', route: '/troubleshooting', at: [1432, 690], wall: 'M1176 366H1302V488H1476V542H1682V934H1176Z',
    ink: ring(1246, 590, 38) + ring(1246, 590, 13) + ring(1246, 846, 38) + ring(1246, 846, 13) + 'M1284 590h50v256h-50M1334 640h260v-60h52M1334 800h200v80h110' + 'M1206 392h66v34h-66ZM1206 440h66v34h-66ZM1560 760h92v60h-92ZM1576 776h20v28h-20ZM1612 776h20v28h-20Z' + ring(1390, 846, 26) + ring(1454, 846, 26) },
  { id: 'download', route: '/download', at: [920, 962], wall: 'M790 896H1050V990L1004 1056H836L790 990Z',
    ink: 'M812 912h44v16h-44ZM984 912h44v16h-44Z' },
]
/** Doors: a cut in the walls and the leaf standing open. */
const DOORS: [number, number, number, string][] = [
  [682, 610, 0, 'M664 584h-50a50 50 0 0 0 50 50'], [682, 800, 0, 'M664 776h-46a46 46 0 0 0 46 46'], [1158, 610, 0, 'M1176 584h50a50 50 0 0 1-50 50'],
  [606, 348, 90, 'M582 330v-46a46 46 0 0 1 46 46'], [1236, 348, 90, 'M1212 330v-46a46 46 0 0 1 46 46'], [1412, 470, 90, 'M1388 452v-46a46 46 0 0 1 46 46'], [892, 208, 0, 'M874 184h-44a44 44 0 0 0 44 44'],
  [920, 878, 91, 'M870 860v-48a48 48 0 0 1 48 48M970 860v-48a48 48 0 0 0-48 48'], [920, 1056, 92, 'M856 1056v46a62 62 0 0 0 62-46M984 1056v46a62 62 0 0 1-62-46'], [290, 730, 90, 'M266 748v44a44 44 0 0 0 44-44'],
]
const COLUMNS = [[742, 396], [1074, 396], [728, 628], [1088, 628], [776, 810], [1040, 810]]

/**
 * The other pages of the site as rooms of a station. Red = not visited in this tab, blue = visited. The links are one ordinary list:
 * on a wide window each one is glued over its room, on a phone the same list stands below the plan.
 */
export function StationMap({ id = 'map' }: { id?: string }) {
  const t = useTranslations('map'), tn = useTranslations('nav'), route = usePathname() as Route, visits = useVisits()
  const [on, setOn] = useState<string | null>(null), current = ROOMS.find((r) => r.route === route) ?? ROOMS[0], shown = ROOMS.find((r) => r.id === on) ?? current
  const done = (r: Room) => r.id === current.id || visits.includes(r.route)
  const state = (r: Room) => t(r.id === current.id ? 'here' : done(r) ? 'done' : 'todo')
  return (
    <section className={s.section} aria-labelledby={id}>
      <div className={s.head}>
        <Reveal lines><h2 id={id}>{t('title')}</h2></Reveal>
        <p>{t('text')}</p>
      </div>
      <div className={s.desk}>
        <div className={s.sheet} style={{ '--sx': `${shown.at[0] / 18.4}%`, '--sy': `${shown.at[1] / 11.6}%` } as CSSProperties}>
          <svg viewBox="0 0 1840 1160" aria-hidden="true">
            <defs>
              <filter id="map-hand" x="-2%" y="-2%" width="104%" height="104%"><feTurbulence type="fractalNoise" baseFrequency=".022" numOctaves="2" seed="4" /><feDisplacementMap in="SourceGraphic" scale="5" /></filter>
              <filter id="map-wash" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".012 .02" numOctaves="4" seed="9" result="n" /><feColorMatrix in="n" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.5 .5 0 0 -.12" result="a" /><feComposite in="SourceGraphic" in2="a" operator="in" result="p" /><feDisplacementMap in="p" in2="n" scale="16" /></filter>
              <pattern id="map-lines" width="11" height="11" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><path d="M0 0V11" stroke="#6d1a12" strokeWidth="2.4" strokeOpacity=".5" /></pattern>
              <mask id="map-doors"><path d="M0 0H1840V1160H0Z" fill="#fff" />{DOORS.map(([x, y, a]) => <rect key={`${x}-${y}`} x={x - 30} y={y - (a > 90 ? (a === 92 ? 64 : 50) : 23)} width="60" height={a > 90 ? (a === 92 ? 128 : 100) : 46} fill="#000" transform={a ? `rotate(90 ${x} ${y})` : undefined} />)}</mask>
            </defs>
            <g className={s.wash} filter="url(#map-wash)">{ROOMS.map((r) => <path key={r.id} d={r.wall} data-done={done(r) || undefined} data-on={r === shown || undefined} />)}</g>
            <g filter="url(#map-hand)">
              <g className={s.hatch}>{ROOMS.map((r) => <path key={r.id} d={r.wall} data-done={done(r) || undefined} />)}</g>
              <g className={s.grid}><path d={Array.from({ length: 9 }, (_, i) => `M${200 + i * 180} 70V84M${200 + i * 180} 1076V1090`).join('') + Array.from({ length: 5 }, (_, i) => `M96 ${200 + i * 190}h14M1730 ${200 + i * 190}h14`).join('')} /></g>
              <g mask="url(#map-doors)">{ROOMS.map((r) => <g key={r.id} className={s.wall}><path d={r.wall} /><path d={r.wall} /></g>)}</g>
              <g className={s.ink}>{ROOMS.map((r) => <path key={r.id} d={r.ink} />)}<path d={DOORS.map((d) => d[3]).join('')} /></g>
              <g className={s.solid}>{COLUMNS.map(([x, y]) => <path key={`${x}-${y}`} d={`M${x} ${y}h24v24h-24Z`} />)}</g>
              <g className={s.ink}><path d="M1180 1010v-22M1180 999H1420M1240 994v10M1300 988v22M1360 994v10M1420 1010v-22" /><path d="M1688 1062l15-40 15 40-15-11ZM1703 1022v-12" /></g>
            </g>
          </svg>
          <p className={s.plate} aria-hidden="true">RE:NASCIDO<span>{t('ground')}</span></p>
          <div className={s.pencil} aria-hidden="true"><svg viewBox="0 0 330 240"><path d="M168 14C70 8 14 58 16 122c3 70 78 104 164 100 84-4 140-44 136-112C312 44 236 8 128 22M150 26C82 34 36 66 34 120" /></svg><Scrawl text={t('pencil')} /></div>
          <i className={s.you} style={{ left: `${current.at[0] / 18.4}%`, top: `${(current.at[1] - 74) / 11.6}%` }} />
        </div>
        <ul className={s.rooms} onPointerLeave={() => setOn(null)}>
          {ROOMS.map((r) => (
            <li key={r.id} style={{ '--x': `${r.at[0] / 18.4}%`, '--y': `${r.at[1] / 11.6}%` } as CSSProperties} data-done={done(r) || undefined} data-on={r === shown || undefined}>
              <Link href={r.route} aria-current={r === current ? 'page' : undefined} onPointerEnter={() => setOn(r.id)} onFocus={() => setOn(r.id)} onBlur={() => setOn(null)}>
                <b>{tn(r.id)}</b><small>{t(`rooms.${r.id}`)}</small><em>{state(r)}</em>
              </Link>
            </li>
          ))}
        </ul>
        {/* a copy for the eyes: the links already say the same */}
        <div className={s.info} aria-hidden="true" data-done={done(shown) || undefined}>
          <div key={shown.id}><p className={s.state}>{state(shown)}</p><p className={s.name}>{tn(shown.id)}</p><p>{t(`rooms.${shown.id}`)}</p>{shown !== current && <p className={s.enter}>{t('enter')}</p>}</div>
        </div>
        <div className={s.legend}><p data-key="todo">{t('todo')}</p><p data-key="done">{t('done')}</p><small>{t('note')}</small></div>
      </div>
    </section>
  )
}
