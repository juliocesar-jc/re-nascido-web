'use client'

import { useTranslations } from 'next-intl'
import { Link } from '@/i18n/navigation'
import s from './error.module.css'

/** Shown when a part of a page breaks in the browser: say it, offer to try again, and keep the way out open. */
export default function Broken({ retry }: { error: unknown; retry: () => void }) {
  const t = useTranslations()
  return (
    <main className={s.broken}>
      <h1 className="h2">{t('broken.title')}</h1>
      <p>{t('broken.text')}</p>
      <div><button type="button" onClick={() => retry()}>{t('broken.retry')}</button><Link className="link" href="/">{t('error.back')}</Link><Link className="link" href="/troubleshooting">{t('nav.troubleshooting')}</Link></div>
    </main>
  )
}
