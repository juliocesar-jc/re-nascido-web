import Image from 'next/image'
import { NextIntlClientProvider, useMessages, useTranslations } from 'next-intl'
import type { ReactNode } from 'react'
import { Reveal } from '@/motion'
import { Footer } from './Footer'
import { Bar } from './parts'
import { StationMap } from './StationMap'
import { common } from '@/i18n/common'
import s from './Page.module.css'

/**
 * Frame of every inner page: bar, a picture of our own set that sinks into the dark with the title over it, the contents, the plan
 * of the station with the other pages, and the footer. `still` = public/scene/<still>.webp (1920 x 1080) and <still>-tall.webp
 * (1080 x 1920). `mood` tints the page: see Page.module.css. `words` = file of the page in messages, for its parts that run in the browser.
 */
export function Page({ title, lead, words, still, mood, aside, children }: { title: string; lead: ReactNode; words: string; still: string; mood: 'precinct' | 'alert' | 'ward' | 'lantern' | 'board' | 'archive' | 'paper'; aside?: ReactNode; children: ReactNode }) {
  const t = useTranslations('nav'), all = useMessages() as Record<string, unknown>
  return (
    <NextIntlClientProvider messages={{ ...common(all), [`page-${words}`]: all[`page-${words}`] } as typeof all}>
    <div className={s.page} data-mood={mood}>
      <a className="skip" href="#content">{t('skipContent')}</a>
      <Bar inner />
      <header className={s.hero}>
        <div className={s.picture} aria-hidden="true">
          <Image src={`/scene/${still}.webp`} alt="" fill preload sizes="(max-aspect-ratio: 85/100) 1px, 100vw" quality={75} className={s.wide} />
          <Image src={`/scene/${still}-tall.webp`} alt="" fill preload sizes="(max-aspect-ratio: 85/100) 100vw, 1px" quality={75} className={s.tall} />
        </div>
        <div className={s.head}>
          <h1>{title}</h1>
          <div className={s.lead}>{lead}</div>
          {aside}
        </div>
      </header>
      <main id="content" className={s.main}>{children}</main>
      <StationMap />
      <Footer />
    </div>
    </NextIntlClientProvider>
  )
}

/** A block of the page with its own title, aligned to the grid of the site. `id` makes it a place to link to. */
export function Block({ id, title, intro, children, wide }: { id: string; title: string; intro?: ReactNode; children: ReactNode; wide?: boolean }) {
  return (
    <section className={s.block} data-wide={wide || undefined} aria-labelledby={id}>
      <div className={s.blockHead}>
        <Reveal lines><h2 className="h2" id={id}>{title}</h2></Reveal>
        {intro && <div className={s.intro}>{intro}</div>}
      </div>
      {children}
    </section>
  )
}
