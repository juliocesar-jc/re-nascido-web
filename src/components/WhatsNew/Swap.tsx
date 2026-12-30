'use client'

import { useId, useState } from 'react'
import { Screen } from '../Screen'
import { Print } from './Print'
import s from './Board.module.css'

/** Two screens on the same pin, and the switch of the launcher that chooses which one is in front. */
export function Swap({ screens, alts, label, options, caption }: { screens: [string, string]; alts: string[]; label: string; options: string[]; caption?: string }) {
  const [front, setFront] = useState(0), id = useId()
  return (
    <div className={s.swap}>
      {screens.map((name, i) => (
        <Print key={name} caption={caption} front={i === front} onFocus={() => setFront(i)}><Screen name={name} alt={alts[i]} sizes="(max-width: 860px) 160vw, 60vw" /></Print>
      ))}
      <div className={s.switch} role="group" aria-labelledby={id}>
        <span id={id}>{label}</span>
        {options.map((o, i) => <button key={o} type="button" aria-pressed={i === front} onClick={() => setFront(i)}>{o}</button>)}
      </div>
    </div>
  )
}
