import type { ReactNode } from 'react'
import s from './Curtain.module.css'

/**
 * Ordinary sections between two 3D scenes. The page rises over the scene as a soft dark edge, so the scene sinks into the black
 * instead of being cut, and the next one comes out of it the same way.
 */
export function Curtain({ children, last }: { children: ReactNode; last?: boolean }) {
  return <div className={s.curtain} data-last={last || undefined}>{children}</div>
}
