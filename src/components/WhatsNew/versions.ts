/**
 * Every version on the notice board, the newest first. To add one: put it at the top of the list and write its texts in
 * messages/<locale>/news.json, under the same `key` (next-intl does not take dots in a key).
 * The fixes have no place here: they are one long print-out, and it comes whole from the texts.
 */
export const KINDS = ['new', 'changed', 'fixed'] as const
export type Kind = (typeof KINDS)[number]

export type Note = {
  /** Name of its texts: <key>.<kind>.<id>, with title, text and what the picture needs. */
  id: string
  /** How many of the 12 columns of the board the sheet takes on a desktop. A sheet with a picture beside it always takes the 12. */
  columns?: 3 | 4 | 5 | 6 | 7 | 8 | 12
  /** 2 for a tall sheet, with two smaller ones beside it. */
  rows?: 2
  /** A picture of a match (public/shots), a screen of the launcher in the visitor's language, or two screens to swap. */
  picture?: { shot: string; size: number } | { screen: string } | { screens: [string, string] }
  /** Where the picture hangs: the sheet covers the other side of it. */
  hang?: 'left' | 'right'
}

export type Version = { number: string; key: string; date: string } & Record<Exclude<Kind, 'fixed'>, Note[]>

export const VERSIONS: Version[] = [
  {
    number: '1.0.0', key: 'v1-0-0', date: '2026-12-30',
    new: [
      { id: 'weapons', picture: { shot: 'rocket-large', size: 2560 }, hang: 'left' },
      { id: 'custom', picture: { screens: ['options-bots', 'options-bots-bow'] }, hang: 'right' },
      { id: 'training', columns: 7 },
      { id: 'pass', columns: 5 },
      { id: 'duration', picture: { screen: 'host' }, hang: 'left' },
      { id: 'panel', picture: { screen: 'overlay-bots' }, hang: 'right' },
    ],
    changed: [
      { id: 'levels', columns: 8, rows: 2 },
      { id: 'countdown', columns: 4 },
      { id: 'size', columns: 4 },
      { id: 'look', picture: { shot: 'results', size: 1280 }, hang: 'left' },
      { id: 'maps', columns: 4 },
      { id: 'less', columns: 5 },
      { id: 'finals', columns: 3 },
      { id: 'plain', columns: 7 },
      { id: 'library', columns: 5 },
    ],
  },
]
