/**
 * The 33 settings of the Custom difficulty and what each ready-made level puts in them, copied from the source of 1.0.0
 * (panel/level.go and launcher/options_windows.go), in the order of the screen.
 */
export type Unit = 'level' | 'pct' | 'm' | 's' | 'mps' | ''
export interface Setting { id: string; unit: Unit; lo: number; hi: number; step: number; from: [number, number, number, number] }

const make = (id: string, unit: Unit, lo: number, hi: number, step: number, ...from: [number, number, number, number]): Setting => ({ id, unit, lo, hi, step, from })

export const GROUPS = {
  both: [
    make('brains', 'level', 0, 3, 1, 0, 1, 2, 3),
    make('hunt', 'm', -20, 30, 1, -2, 2, 5, 5),
    make('gang', '', 1, 5, 1, 1, 2, 2, 2),
    make('grudge', 'pct', 0, 1, .05, .1, .18, .3, .51),
  ],
  human: [
    make('miss', 'pct', 0, 1, .05, .58, .28, .07, .03),
    make('spread', 'm', 0, 3, .05, .9, .46, .24, .16),
    make('fire', '', 1, 12, .5, 4.5, 6.2, 8.2, 9.2),
    make('burst', '', 1, 12, 1, 5, 8, 10, 11),
    make('pause', 's', .3, 6, .1, 1.5, .8, .42, .25),
    make('reload', '', 0, 40, 1, 12, 12, 12, 12),
    make('range', 'm', 5, 50, 1, 24, 27, 29, 36),
    make('react', 's', .2, 3, .1, 1, .65, .33, .22),
    make('track', '', 1, 40, 1, 8, 16, 25, 34),
    make('lead', 's', 0, .5, .05, .07, .16, .23, .29),
    make('memory', 's', 0, 8, .5, 1, 2.2, 3.4, 4.8),
    make('speed', 'mps', 1.5, 5, .1, 3.9, 3.9, 3.9, 3.9),
    make('aim', 'mps', .5, 4, .1, 1.8, 1.8, 1.8, 1.8),
    make('near', 'm', 2, 25, 1, 7, 7, 7, 7),
    make('far', 'm', 4, 35, 1, 14, 14, 14, 14),
    make('roll', 'pct', 0, 1, .05, .18, .4, .65, .9),
    make('dodge', 's', .5, 10, .5, 1.5, 1.5, 1.5, 1.5),
    make('evade', 'pct', 0, 1, .05, .1, .4, .6, .94),
    make('skill', 'pct', 0, 1, .05, .15, .45, .75, 1),
    make('arms', 'pct', 0, 1, .05, .3, .4, .45, .5),
    make('capsules', 'pct', 0, 1, .05, .1, .4, .45, .75),
    make('items', 'm', 0, 80, 1, 22, 29, 36, 43),
  ],
  bow: [
    make('bowSkill', 'pct', 0, 1, .05, .15, .45, .75, 1),
    make('bowThink', 's', 0, 20, .5, 18, 5.5, 1.5, .2),
    make('bowCombo', '', 1, 8, 1, 2, 3, 4, 5),
    make('bowRest', 's', 0, 4, .1, 1.4, 1.2, .6, 0),
    make('bowSpeed', 'pct', .5, 1, .05, 1, 1, 1, 1),
    make('bowReact', 's', 0, 3, .1, 0, 0, 0, 0),
    make('bowMemory', 's', 0, 15, .5, 6, 6, 6, 6),
  ],
}
export type Group = keyof typeof GROUPS
export const SETTINGS = Object.values(GROUPS).flat()

/** Every number of the bots by the name of its setting. */
export type Numbers = Record<string, number>
export const preset = (level: number): Numbers => Object.fromEntries(SETTINGS.map((s) => [s.id, s.from[level]]))

/** Where a value stands in the scale of its setting, from 0 to 1. Nightmare has a pause below the end of the scale. */
export const place = (s: Setting, v: number) => Math.min(1, Math.max(0, (v - s.lo) / (s.hi - s.lo)))

/** Text of a value, with the unit. `levels` = names of the four ready-made levels. */
export function show(s: Setting, v: number, locale: string, levels: string[]) {
  const n = (x: number) => x.toLocaleString(locale, { maximumFractionDigits: 2 })
  if (s.unit === 'level') return levels[v]
  if (s.unit === 'pct') return `${Math.round(v * 100)}%`
  // each burst has from half to all of the chosen shots
  if (s.id === 'burst') return `${Math.max(1, Math.floor(v / 2))}–${v}`
  return n(v) + { m: ' m', s: ' s', mps: ' m/s', '': '' }[s.unit]
}
