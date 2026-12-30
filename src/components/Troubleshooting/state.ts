import { useMemo, useSyncExternalStore } from 'react'
import { useTranslations } from 'next-intl'
import { find, makeIndex } from './search'
import { SHEETS } from './sheets'

const readers = new Set<() => void>(), tell = () => readers.forEach((f) => f())
const subscribe = (f: () => void) => { readers.add(f); addEventListener('popstate', f); return () => { readers.delete(f); removeEventListener('popstate', f) } }

let typed = ''
export const type = (s: string) => { typed = s; tell() }

export const isSheet = (id: string) => SHEETS.some((x) => x.id === id)
let last = ''
/** The open sheet is the #id of the address: whoever copies the address copies the sheet. A link to another part of the page leaves it open. */
export const useOpen = () => useSyncExternalStore(subscribe, () => { const id = location.hash.slice(1); if (!id || isSheet(id)) last = id; return last }, () => '')
export function open(id: string, leaveMark?: boolean) {
  history[leaveMark ? 'pushState' : 'replaceState'](null, '', id ? `#${id}` : location.pathname + location.search)
  tell()
}

/** What is in the search field (the one at the top of the page and the one over the list are the same) and what it finds. */
export function useFound() {
  const t = useTranslations('page-troubleshooting.sheets'), text = useSyncExternalStore(subscribe, () => typed, () => '')
  const index = useMemo(() => makeIndex((id) => t(`${id}.name`), (id) => Object.values(t.raw(id) as Record<string, string | string[]>).flat().join(' ').replace(/<[^>]+>/g, '')), [t])
  return { typed: text, found: useMemo(() => (text.trim() ? find(index, text) : null), [index, text]) }
}
