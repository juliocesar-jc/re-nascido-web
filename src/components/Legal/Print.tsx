'use client'

import type { ReactNode } from 'react'
import s from './Legal.module.css'

export function Print({ children }: { children: ReactNode }) {
  return <button type="button" className={s.print} onClick={() => print()}>{children}</button>
}
