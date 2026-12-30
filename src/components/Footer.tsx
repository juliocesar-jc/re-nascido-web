import Image from 'next/image'
import { useLocale, useTranslations } from 'next-intl'
import { Link } from '@/i18n/navigation'
import type { Route } from '@/i18n/routing'
import { ISSUES, REPO } from '@/project'
import { Languages } from './parts'
import s from './Footer.module.css'

const PAGES: [string, Route][] = [['home', '/'], ['features', '/features'], ['download', '/download'], ['troubleshooting', '/troubleshooting'], ['faq', '/faq'], ['whatsNew', '/whats-new'], ['security', '/security'], ['legal', '/legal']]

/** End of every page: who owns what, how to ask for a removal, and every door of the site. */
export function Footer() {
  const t = useTranslations(), lang = useLocale().slice(0, 2)
  return (
    <footer className={s.footer}>
      <div>
        <div>
          <Image src="/logo.webp" alt="RE:NASCIDO" width={1200} height={321} sizes="180px" />
          <p>{t('footer.trademarks')}</p>
          <p>{t('footer.scenery')}</p>
          <p>{t.rich('footer.removal', { a: (c) => <a href={ISSUES}>{c}</a>, g: (c) => <a href={`https://docs.github.com/${lang}/site-policy/content-removal-policies/guide-to-submitting-a-dmca-takedown-notice`}>{c}</a>, v: (c) => <a href="https://vercel.com/legal/dmca-policy">{c}</a> })}</p>
        </div>
        <nav aria-label={t('nav.footer')}>
          <ul>
            {PAGES.map(([k, r]) => <li key={k}><Link href={r}>{t(`nav.${k}`)}</Link></li>)}
            <li><a href={REPO}>{t('nav.github')}</a></li>
            <li><a href={ISSUES}>{t('nav.bug')}</a></li>
          </ul>
          <Languages />
        </nav>
      </div>
    </footer>
  )
}
