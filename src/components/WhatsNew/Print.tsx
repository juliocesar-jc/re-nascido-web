import type { ReactNode } from 'react'
import s from './Board.module.css'

/** A picture on photographic paper, pinned to the board. `front` is only for two prints on the same pin: the one that gets the focus comes forward. */
export function Print({ caption, front, onFocus, children }: { caption?: string; front?: boolean; onFocus?: () => void; children: ReactNode }) {
  return (
    <figure className={`${s.slot} ${s.print}`} data-front={front} onFocus={onFocus}>
      <div className={s.paper}>{children}{caption && <figcaption>{caption}</figcaption>}</div>
      <i className={s.pin} aria-hidden="true" />
    </figure>
  )
}
