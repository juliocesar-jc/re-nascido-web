import { SHEETS } from './sheets'

/** Lower case, no accents, only letters and figures. */
const fold = (s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()

interface Entry { id: string; said: string[]; fields: [weight: number, words: string[]][] }

/** What can be found in each sheet: its name first, then what people call it, the messages of the program and the text itself. */
export function makeIndex(name: (id: string) => string, text: (id: string) => string): Entry[] {
  return SHEETS.map(({ id, says = [], also = [], words }) => {
    const said = [...says, ...also].flat().map(fold)
    return { id, said, fields: [[6, fold(name(id)).split(' ')], [5, fold(words).split(' ')], [3, said.join(' ').split(' ')], [1, fold(text(id)).split(' ')]] }
  })
}

/** 1 for the beginning of a word, less for the same word with another ending ("conectar" finds "conecta"), 0 for no relation. */
function likeness(words: string[], typed: string) {
  if (words.some((x) => x.startsWith(typed))) return 1
  const stem = typed.slice(0, Math.max(4, typed.length - 2))
  return typed.length > 4 && words.some((x) => x.startsWith(stem)) ? .6 : 0
}

/**
 * Sheets for what was typed or pasted, best first. Rare words count more than common ones, and words that no sheet has (names,
 * folders) do not get in the way. A whole message of the program wins over everything.
 */
export function find(index: Entry[], query: string): string[] {
  const all = fold(query), words = [...new Set(all.split(' '))], long = words.filter((w) => w.length > 1), typed = long.length ? long : words
  if (!all) return []
  const pasted = (x: string) => x === all || (typed.length > 2 && (x.includes(all) || (x.includes(' ') && all.includes(x))))
  const score = index.map(({ said }) => (said.some(pasted) ? 100 : 0))
  for (const w of typed) {
    const found = index.map(({ fields }) => Math.max(...fields.map(([weight, list]) => weight * likeness(list, w)))), rare = Math.log(1 + index.length / found.filter(Boolean).length)
    found.forEach((weight, i) => { if (weight) score[i] += weight * rare })
  }
  const best = Math.max(...score)
  return index.map((e, i) => ({ id: e.id, n: score[i] })).filter((x) => x.n > 0 && x.n >= best * .55).sort((a, b) => b.n - a.n).map((x) => x.id)
}
