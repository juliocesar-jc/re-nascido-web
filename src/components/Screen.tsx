'use client'

import { useLocale } from 'next-intl'
import { Capture } from './parts'

/** Language of the pictures: pt, en or es. */
export const useShort = () => useLocale().slice(0, 2)

/**
 * A screen of the launcher in the language of the visitor (public/screens/<name>-<pt|en|es>.webp, 2560 x 1440). Click to see it whole.
 * Names: setup, menu, play-with-bots, host, request, join, friends, options-game, achievements, options-bots, options-bots-bow,
 * options-system, advanced, test-everything, overlay-friends, overlay-bots (the F8 panel over a match).
 */
export function Screen({ name, alt, sizes = '(max-width: 900px) 160vw, 900px', className, preload }: { name: string; alt: string; sizes?: string; className?: string; preload?: boolean }) {
  return <Capture src={`/screens/${name}-${useShort()}.webp`} alt={alt} w={2560} h={1440} sizes={sizes} className={className} preload={preload} />
}
