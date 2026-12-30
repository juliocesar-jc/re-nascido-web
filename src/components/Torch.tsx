'use client'

import { useMemo, useRef, type ReactNode } from 'react'
import { useTranslations } from 'next-intl'
import { gsap, useGSAP, useMotion, useMouse } from '@/motion'
import s from './Torch.module.css'

/* ---------- letters scratched by hand ---------- */
// strokes on a grid 4 wide and 6 tall, split by |. A ~ in front bends the stroke. Our own drawing, one line per letter.
const G: Record<string, string> = {
  a: '0,6 1.9,0 3.9,6.1|.7,4 3.3,3.8', b: '.2,0 .3,6|~.2,.1 2.8,.2 2.900,2.500 .4,2.900|~.4,2.900 3.700,3 3.500,5.900 .3,6', c: '~3.6,1 2.3,-.2 .3,1.5 .3,4.6 2,6.3 3.7,5', d: '.3,0 .3,6|~.2,0 3,.2 3.9,3 3,5.8 .2,6',
  e: '3.4,0 .3,.1 .4,6 3.6,5.9|.4,2.9 2.8,2.8', f: '3.4,0 .3,.1 .4,6.2|.4,2.9 2.7,2.8', g: '~3.6,1 2.2,-.2 .2,1.6 .3,4.6 2,6.2 3.6,5.2|3.6,5.6 3.6,3.4 2.2,3.4', h: '.3,0 .4,6.1|3.5,0 3.4,6|.3,3 3.5,2.9',
  i: '.6,0 .7,6', j: '~2.8,0 2.9,4.6 1.6,6.3 .2,5', k: '.3,0 .4,6|3.4,.1 .5,3.3 3.5,6', l: '.3,0 .4,6 3.3,5.9', m: '.1,6 .4,0 2.1,3.8 3.8,0 4.1,6', n: '.3,6 .3,0 3.5,6 3.5,-.1', o: '~2,-.1 .3,1.2 .2,4.6 2,6.1 3.7,4.700 3.800,1.300 2.100,-.1 1.6,.1',
  p: '.3,6.1 .3,0|~.2,.1 3.1,.2 3.300,2.900 .4,3.300', q: '~2,-.1 .3,1.2 .2,4.6 2,6.1 3.7,4.7 3.8,1.3 2,-.1|2.4,4.4 4,6.5', r: '.3,6.1 .3,0|~.2,.1 3.1,.2 3.300,2.700 .4,3.100|1.4,3.2 3.6,6.1', s: '~3.4,.8 2,-.3 .4,1 .9,2.600 3,3.400 3.600,4.900 2,6.300 .2,5.2', t: '0,.1 3.9,0|1.9,0 2,6.1',
  u: '~.3,0 .3,4.4 1.8,6.2 3.4,4.6 3.5,0', v: '.1,0 1.9,6 3.8,-.1', w: '0,0 1,6 2.1,1.8 3.2,6 4.2,0', x: '.2,0 3.6,6.1|3.500,0 .1,6', y: '.1,0 1.9,3|3.700,0 1.900,3 1.8,6.1', z: '.2,.1 3.5,0 .3,6 3.7,5.9',
  0: '~2,-.1 .4,1.4 .3,4.5 1.900,6.1 3.4,4.6 3.5,1.4 2,-.1 1.5,.2', 1: '.4,1.3 1.7,0 1.8,6.1', 5: '3.3,0 .7,.1 .5,2.6|~.5,2.6 2.6,2.100 3.700,3.900 2.700,6 .2,5.6', 7: '.2,.1 3.6,0 1.4,6.1', 9: '~3.4,1.500 2,-.1 .4,1.3 1.1,3.2 3.300,2.600 3.400,1.200|3.4,1.4 3,6.1', 3: '~.4,.6 2.2,-.2 3.300,1.300 1.500,2.800|~1.5,2.800 3.700,3.600 2.900,6 .2,5.4',
  ':': '.6,1.9 .7,2.4|.6,4.6 .7,5.1', '.': '.5,5.7 .6,6.1', ',': '.7,5.6 .3,6.9', '?': '~.4,1.2 1.6,-.3 3.300,.9 2,3 1.8,4.2|1.800,5.700 1.900,6.1', '¿': '~3,5 1.800,6.500 .2,5.200 1.500,3.200 1.700,2|1.7,.1 1.8,.5', '!': '.6,0 .7,4.1|.7,5.6 .8,6',
}
const WIDTH: Record<string, number> = { i: 1.5, ' ': 2.3, ':': 1.5, '.': 1.4, ',': 1.4, '!': 1.6, m: 4.5, w: 4.6, 1: 2.4, j: 3.3, l: 3.6 }
const MARKS: Record<string, string> = { '\u0301': '1.4,-.9 2.600,-1.900', '\u0300': '2.600,-.9 1.400,-1.900', '\u0302': '1,-.8 2,-1.700 3,-.8', '\u0303': '~.7,-1 1.500,-1.600 2.400,-.9 3.300,-1.500', '\u0327': '~2,6.2 2.600,7 1.600,7.500', '\u0308': '1.200,-1 1.300,-1.300|2.700,-1 2.800,-1.300' }

/** The same text always gets the same hand: size, tilt and wobble come from the letters themselves. */
export function scrawl(text: string) {
  let seed = 7, x = 0, d = ''
  const r = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 - .5 }
  for (const c of text.toLowerCase()) {
    seed = (seed * 31 + c.charCodeAt(0)) % 2147483646 + 1
    const [base, ...extra] = c.normalize('NFD'), sx = 1 + r() * .18, sy = 1 + r() * .16, dy = r() * .7, lean = r() * .16
    for (const stroke of [G[base], ...extra.map((e) => MARKS[e])].filter(Boolean).join('|').split('|')) {
      if (!stroke) continue
      const bend = stroke[0] === '~', p = stroke.slice(bend ? 1 : 0).split(' ').map((q) => { const [a, b] = q.split(',').map(Number); return [x + a * sx - (b - 3) * lean + r() * .22, b * sy + dy + r() * .22] })
      const f = (v: number[]) => `${v[0].toFixed(2)} ${v[1].toFixed(2)}`
      if (!bend) d += `M${p.map(f).join('L')}`
      else { d += `M${f(p[0])}`; for (let i = 1; i < p.length - 1; i++) d += `Q${f(p[i])} ${f(i === p.length - 2 ? p[i + 1] : [(p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2])}` }
    }
    x += (WIDTH[base] ?? 4.1) * sx + 1 + r() * .3
  }
  return { d, width: x }
}
export function Scrawl({ text, className }: { text: string; className?: string }) {
  const { d, width } = useMemo(() => scrawl(text), [text])
  return <svg className={className} viewBox={`-1.5 -2.6 ${(width + 2).toFixed(1)} 11`} aria-hidden="true" fill="none" stroke="currentColor" strokeWidth=".5" strokeLinecap="round" strokeLinejoin="round"><path d={d} />{/* the nail slipped and went over it again */}<path d={d} transform="translate(.16 .12)" strokeWidth=".2" opacity=".55" /></svg>
}

/* ---------- what the wall hides ---------- */
const SOLE = 'M-5-20c4-5 9-4 11 1 2 6 0 12-2 18-1 4-1 7-6 7s-7-3-7-8c0-7 1-13 4-18ZM-7 14c4 2 9 2 12 0 1 6-1 12-6 12s-7-6-6-12Z'
const Steps = ({ n, className }: { n: number; className?: string }) => (
  <svg className={className} viewBox={`0 0 ${n * 62 + 40} 150`} aria-hidden="true" fill="currentColor">
    {Array.from({ length: n }, (_, i) => <path key={i} d={SOLE} opacity={1 - i / n * .75} transform={`translate(${30 + i * 62} ${(i % 2 ? 44 : 96) + Math.sin(i * .8) * 12}) rotate(${82 + Math.sin(i * 1.7) * 9}) scale(${i % 2 ? 1 : -1} 1)`} />)}
  </svg>
)
const Pulse = ({ className }: { className?: string }) => <svg className={className} viewBox="0 0 640 120" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinejoin="round"><path d="M0 70 62 69 78 60 92 71 118 70 128 78 141 8 153 108 166 70 206 68 224 52 246 71 300 70 316 61 330 71 352 70 361 79 374 14 387 104 399 71 438 70 455 57 474 71 520 70 640 71" /></svg>
const Tally = ({ className }: { className?: string }) => <svg className={className} viewBox="0 0 220 60" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round"><path d="M10 8 12 50M22 6 23 52M35 9 33 50M46 7 48 51M2 38 58 18M82 8 83 51M95 9 93 50M107 6 109 52M119 9 118 49M72 40 130 17M154 7 156 50M168 9 166 51" /></svg>
const Arrow = ({ className }: { className?: string }) => <svg className={className} viewBox="0 0 90 150" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d="M46 6C40 44 50 88 43 138M14 104 43 142 76 100M49 10C46 48 54 90 47 134" /></svg>

/**
 * Dark stretch of the page with a flashlight in the hand of the visitor. The light follows the pointer and shows notes, footprints and
 * heartbeats left on the wall. Only for a mouse and only with movement on; nothing that has to be read lives here.
 * `notes` = which two sentences of statement.notes appear. `side` mirrors the drawings, so two stretches do not look alike.
 */
export function Torch({ children, notes = [0, 3], side = 'left', className }: { children: ReactNode; notes?: number[]; side?: 'left' | 'right'; className?: string }) {
  const t = useTranslations('statement'), motion = useMotion(), mouse = useMouse(), on = motion && mouse, texts = t.raw('notes') as string[]
  const root = useRef<HTMLDivElement>(null), hole = useRef<HTMLDivElement>(null), wall = useRef<HTMLDivElement>(null)
  useGSAP(() => {
    if (!on) return
    const el = root.current!, o = { duration: .55, ease: 'power3.out' }
    const hx = gsap.quickTo(hole.current, 'x', o), hy = gsap.quickTo(hole.current, 'y', o), wx = gsap.quickTo(wall.current, 'x', o), wy = gsap.quickTo(wall.current, 'y', o)
    let px = innerWidth / 2, py = innerHeight / 2, lit = false
    const aim = (jump?: boolean) => {
      const b = el.getBoundingClientRect(), x = px - b.left, y = py - b.top, inside = x >= 0 && y >= 0 && x <= b.width && y <= b.height
      if (inside !== lit) { lit = inside; el.toggleAttribute('data-lit', lit); jump = lit }
      if (!lit) return
      if (jump) { gsap.set(hole.current, { x, y }); gsap.set(wall.current, { x: -x, y: -y }) }
      hx(x); hy(y); wx(-x); wy(-y)
    }
    const onMove = (e: PointerEvent) => { px = e.clientX; py = e.clientY; aim() }, onScroll = () => aim()
    addEventListener('pointermove', onMove, { passive: true }); addEventListener('scroll', onScroll, { passive: true })
    return () => { removeEventListener('pointermove', onMove); removeEventListener('scroll', onScroll); el.removeAttribute('data-lit') }
  }, { dependencies: [on], revertOnUpdate: true })
  return (
    <div ref={root} className={`${s.dark} ${className ?? ''}`} data-side={side}>
      {on && (
        <div className={s.layer} aria-hidden="true">
          <div ref={hole} className={s.hole}>
            <div ref={wall} className={s.wall}>
              <Scrawl text={texts[notes[0]]} className={s.first} /><Scrawl text={texts[notes[1]]} className={s.second} />
              <Pulse className={s.pulse} /><Steps n={7} className={s.steps} /><Tally className={s.tally} /><Arrow className={s.arrow} />
            </div>
          </div>
        </div>
      )}
      <div className={s.contents}>{children}</div>
    </div>
  )
}
