import Image from 'next/image'
import { useTranslations } from 'next-intl'
import { Footer } from '@/components/Footer'
import { Bar } from '@/components/parts'
import { StationMap } from '@/components/StationMap'
import { Link } from '@/i18n/navigation'
import s from './not-found.module.css'

/** A door of the station that stays shut, and the plan of the station with every one that opens. */
export default function NotFound() {
  const t = useTranslations()
  return (
    <>
      <title>{`${t('error.title')} | RE:NASCIDO`}</title>
      <a className="skip" href="#content">{t('nav.skipContent')}</a>
      <Bar inner />
      <main id="content" className={s.door}>
        <Image src="/scene/still-door.webp" alt="" fill preload sizes="100vw" quality={75} />
        <div>
          <h1>{t('error.title')}</h1>
          <p>{t('error.text')}</p>
          <p className={s.ways}><Link className="link" href="/">{t('error.back')}</Link><Link className="link" href="/troubleshooting">{t('nav.troubleshooting')}</Link></p>
        </div>
      </main>
      <StationMap />
      <Footer />
    </>
  )
}
