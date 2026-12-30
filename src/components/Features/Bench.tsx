'use client'

import { createContext, useContext, useEffect, useId, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from 'react'
import { useLocale, useTranslations } from 'next-intl'
import { gsap, useMotion } from '@/motion'
import { Capture } from '../parts'
import { useShort } from '../Screen'
import { GROUPS, place, preset, SETTINGS, show, type Group, type Numbers, type Setting } from './settings'
import s from './Bench.module.css'

const CUSTOM = 4, HARD = 2
const vars = (v: Record<string, number>) => v as CSSProperties

interface State { level: number; base: number; values: Numbers; choose: (level: number) => void; change: (id: string, v: number) => void; reset: () => void; back: () => void }
const Context = createContext<State | null>(null)
const useBench = () => useContext(Context)!

/** The numbers of the bots, shared by the bench and by the list of settings. It behaves as the launcher: Custom begins as a copy of the level in use and keeps its own numbers. */
export function BenchState({ children }: { children: ReactNode }) {
  const [level, setLevel] = useState(HARD), [base, setBase] = useState(HARD), [own, setOwn] = useState<Numbers | null>(null)
  const state = useMemo<State>(() => {
    const values = level < CUSTOM ? preset(level) : own ?? preset(base)
    return {
      level, base, values,
      choose: (to) => { if (to === CUSTOM && !own) setBase(level); setLevel(to) },
      change: (id, v) => {
        const next = { ...values, [id]: v }
        next.far = Math.max(next.far, next.near + 1)
        if (level < CUSTOM) setBase(level)
        setOwn(next); setLevel(CUSTOM)
      },
      reset: () => { setOwn(null); setLevel(base) },
      back: () => { setLevel(level); setBase(base); setOwn(own) },
    }
  }, [level, base, own])
  return <Context value={state}>{children}</Context>
}

function useTexts() {
  const t = useTranslations('page-features.bench'), locale = useLocale(), levels = t.raw('levels') as string[]
  return { t, levels, text: (x: Setting, v: number) => show(x, v, locale, levels) }
}

const SPAN = 6, MOST = 60
/** Moments of the shots in the first seconds, at the fastest pace that the numbers allow. */
function moments({ react, burst, fire, pause }: Numbers) {
  const all: number[] = []
  for (let from = react; from < SPAN; from += (burst - 1) / fire + Math.max(pause, 1 / fire)) for (let i = 0; i < burst; i++) if (from + i / fire < SPAN - .001) all.push(from + i / fire)
  return all
}

/** Scale of the launcher: the needle is on the number in use, the small marks below are the four ready-made levels. */
function Scale({ of, value }: { of: Setting; value: number }) {
  return <span className={s.scale} aria-hidden="true" style={vars({ '--p': place(of, value) })}>{of.from.map((v, i) => <i key={i} style={vars({ '--p': place(of, v) })} />)}<b /></span>
}

const SHOWN = ['miss', 'spread', 'track', 'range', 'memory', 'roll', 'evade', 'skill', 'grudge', 'arms', 'capsules', 'bowThink'].map((id) => SETTINGS.find((x) => x.id === id)!)

/** The levels, what a bot fires in the first seconds, and the numbers that move. */
export function Bench() {
  const { level, values, choose } = useBench(), { t, levels, text } = useTexts(), motion = useMotion(), locale = useLocale()
  const shots = moments(values), figure = useRef<HTMLSpanElement>(null), was = useRef(shots.length), name = useId()
  const n = (x: number) => x.toLocaleString(locale, { maximumFractionDigits: 2 })
  useEffect(() => {
    const e = figure.current!, c = { v: was.current }, to = shots.length
    was.current = to
    if (!motion || c.v === to) { e.textContent = String(to); return }
    const g = gsap.to(c, { v: to, duration: .7, ease: 'power2.out', onUpdate: () => { e.textContent = String(Math.round(c.v)) } })
    return () => { g.kill(); e.textContent = String(to) }
  }, [shots.length, motion])
  return (
    <>
      <fieldset className={s.levels}>
        <legend className="visually-hidden">{t('level')}</legend>
        {[...levels, t('custom')].map((x, i) => <label key={x}><input type="radio" name={name} checked={i === level} onChange={() => choose(i)} />{x}</label>)}
      </fieldset>
      <div className={s.top}>
        <p aria-live="polite">{t.rich('sentence', { react: n(values.react), burst: n(values.burst), fire: n(values.fire), pause: n(values.pause), total: shots.length, b: (c) => <b>{c}</b>, sr: (c) => <span className="visually-hidden">{c}</span> })}</p>
        <p className={s.figure} aria-hidden="true"><span ref={figure}>{shots.length}</span>{t('shots')}</p>
      </div>
      <div className={s.trace} aria-hidden="true">
        <div>{Array.from({ length: MOST }, (_, i) => <i key={i} data-on={i < shots.length || undefined} style={vars({ '--at': (shots[i] ?? SPAN) / SPAN, '--i': i })} />)}</div>
        <ol>{Array.from({ length: SPAN + 1 }, (_, i) => <li key={i}>{i === 0 ? t('sees') : `${i} s`}</li>)}</ol>
      </div>
      <ul className={s.needles}>
        {SHOWN.map((x) => <li key={x.id}><span>{t(x.id.startsWith('bow') ? 'ofCreature' : 'plain', { name: t(`names.${x.id}`) })}</span><Scale of={x} value={values[x.id]} /><span>{text(x, values[x.id])}</span></li>)}
      </ul>
    </>
  )
}

/** The 33 settings in their three lists. Moving one turns the bench to Custom, as in the launcher. */
export function Settings() {
  const state = useBench(), { level, base, values, change, reset } = state, { t, levels, text } = useTexts(), lang = useShort(), before = useRef<State | null>(null)
  const [group, setGroup] = useState<Group>('both'), keys = Object.keys(GROUPS) as Group[], id = useId()
  const onKey = (e: KeyboardEvent) => {
    const at = keys.indexOf(group), to = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: keys.length - 1 }[e.key]
    if (to === undefined) return
    e.preventDefault()
    const next = keys[(to + keys.length) % keys.length]
    setGroup(next); document.getElementById(`${id}-${next}`)?.focus({ preventScroll: true })
  }
  const slider = (x: Setting) => {
    const steps = Math.round((x.hi - x.lo) / x.step), v = values[x.id], key = `${id}-${x.id}`
    return (
      <li key={x.id}>
        <div><label htmlFor={key}>{t(`names.${x.id}`)}</label><p id={`${key}-text`}>{t(`about.${x.id}`)}</p></div>
        <div className={s.slide}>
          <Scale of={x} value={v} />
          <input id={key} type="range" min={0} max={steps} value={Math.round(place(x, v) * steps)} aria-valuetext={text(x, v)} aria-describedby={`${key}-text`}
            // a finger that only scrolls the page also touches the slider: the browser cancels the touch, and the numbers go back
            onPointerDown={() => { before.current = state }} onPointerCancel={() => before.current?.back()}
            onChange={(e) => change(x.id, Math.round((x.lo + +e.target.value * x.step) * 100) / 100)} />
        </div>
        <span aria-hidden="true">{text(x, v)}</span>
      </li>
    )
  }
  return (
    <>
      <div className={s.photo}>
        {(['options-bots', 'options-bots-bow'] as const).map((x, i) => <div key={x} data-on={(group === 'bow') === !!i || undefined} inert={(group === 'bow') !== !!i}><Capture src={`/screens/${x}-${lang}.webp`} alt={t(`alts.${i}`)} w={2560} h={1440} sizes="(max-width: 899px) 200vw, 1500px" /></div>)}
      </div>
      <div className={s.tabs} role="tablist" aria-label={t('lists')} onKeyDown={onKey}>
        {keys.map((k) => <button key={k} id={`${id}-${k}`} type="button" role="tab" aria-selected={k === group} aria-controls={`${id}-${k}-list`} tabIndex={k === group ? 0 : -1} onClick={() => setGroup(k)}>{t(`groups.${k}`)}<small>{GROUPS[k].length}</small></button>)}
      </div>
      <div className={s.state}>
        <p>{level < CUSTOM ? t('ready', { level: levels[level] }) : t('own', { level: levels[base] })}</p>
        {level === CUSTOM && <button type="button" onClick={() => { reset(); document.getElementById(`${id}-${group}`)?.focus({ preventScroll: true }) }}>{t('reset', { level: levels[base] })}</button>}
      </div>
      {keys.map((k) => (
        <div key={k} className={s.panel} id={`${id}-${k}-list`} role="tabpanel" aria-labelledby={`${id}-${k}`} data-on={k === group || undefined}>
          <h3>{t(`groups.${k}`)}</h3>
          <ul className={s.sliders}>{GROUPS[k].map(slider)}</ul>
        </div>
      ))}
    </>
  )
}
