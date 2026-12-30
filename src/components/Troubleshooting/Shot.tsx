import type { CSSProperties } from 'react'
import { useTranslations } from 'next-intl'
import { Screen } from '@/components/Screen'
import type { Shot as Part } from './sheets'
import s from './Troubleshooting.module.css'

/** The part of a screen of the launcher that matters, large enough to be read. Click to see the whole screen. */
export function Shot({ part: [name, x, y, w, h], sizes }: { part: Part; sizes: string }) {
  const t = useTranslations('page-troubleshooting.shots')
  return <div className={s.shot} style={{ '--x': x, '--y': y, '--w': w, '--h': h } as CSSProperties}><Screen name={name} alt={t(name)} sizes={sizes} /></div>
}
