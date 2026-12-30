'use client'

import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { Capture } from '../parts'
import s from './Path.module.css'

/**
 * What stands beside a step: a picture, or a drawing of ours. `lit` is the place to look at, in the units of `size` (x, y, width,
 * height), and `near` how many times larger than the stage the picture gets. Without `near` the picture is seen whole.
 */
export type View = { src: string; alt: string; size?: [number, number]; lit?: [number, number, number, number]; near?: number } | { drawing: ReactNode }
export interface Step { id: string; title: ReactNode; text: ReactNode; view: View }

/** Shape of the stage. The style sheet has the same number. */
const STAGE = 4 / 3
const clamp = (v: number, min: number, max: number) => Math.min(max, Math.max(min, v))

/** Puts the camera over the lit place, without ever showing what is beyond the edge of the picture. */
function camera({ size: [w, h] = [1280, 720], lit, near = 1 }: Extract<View, { src: string }>, hand?: boolean) {
  // height of the stage, measured in heights of the picture when both have the same width
  const tall = w / h / STAGE
  // on a phone a row goes from edge to edge, and a whole screen would be too small to read: its left side has the text
  const z = !hand ? near : lit ? near * 1.03 : Math.max(near, tall)
  const [x, y] = lit ? [(lit[0] + lit[2] / 2) / w, (lit[1] + lit[3] / 2) / h] : [hand && near === 1 ? 0 : .5, .5]
  const tx = clamp(.5 - x * z, 1 - z, 0), ty = z > tall ? clamp(tall / 2 - y * z, tall - z, 0) : (tall - z) / 2
  return { transform: `translate(${(tx * 100).toFixed(2)}%, ${(ty * 100).toFixed(2)}%) scale(${z.toFixed(3)})`, '--z': z, '--shape': w / h } as CSSProperties
}

/** One picture under the camera. When it is not its turn the camera steps back and the light goes out. */
function Shot({ view, on, hand }: { view: Extract<View, { src: string }>; on: boolean; hand?: boolean }) {
  const { src, alt, size: [w, h] = [1280, 720], lit } = view
  return (
    <div className={s.camera} style={camera(on || hand ? view : { ...view, lit: undefined, near: 1 }, hand)}>
      <Capture src={src} alt={alt} w={w * 2} h={h * 2} sizes={hand ? '230vw' : '(max-width: 860px) 10px, 100vw'} />
      {lit && <i className={s.light} data-on={on || undefined} style={{ left: `${lit[0] / w * 100}%`, top: `${lit[1] / h * 100}%`, width: `${lit[2] / w * 100}%`, height: `${lit[3] / h * 100}%` }} />}
    </div>
  )
}

/**
 * Numbered steps. On a wide window one stage stays beside them, and its camera goes to the exact place of the step being read, which
 * is the one in the middle of the window. On a phone, and without JavaScript, every step has its own picture.
 */
export function Path({ steps, caption, drawing }: { steps: Step[]; caption: string; drawing: string }) {
  const list = useRef<HTMLOListElement>(null), stage = useRef<HTMLDivElement>(null), held = useRef(false), [now, setNow] = useState(0)
  useEffect(() => {
    const all = [...list.current!.children]
    // asks every step, because a jump (a link, the End key) goes over some of them; a closed path goes back to the start
    const o = new IntersectionObserver(() => {
      held.current = !!stage.current?.contains(document.activeElement)
      setNow(list.current?.offsetParent ? Math.max(0, all.findLastIndex((li) => li.getBoundingClientRect().top < innerHeight / 2)) : 0)
    }, { rootMargin: '-50% 0px -50% 0px' })
    all.forEach((li) => o.observe(li))
    return () => o.disconnect()
  }, [])
  // the keyboard may be on the picture that goes away: it stays on the stage
  useLayoutEffect(() => { if (held.current) stage.current?.querySelector<HTMLElement>(':scope > [data-on] button')?.focus({ preventScroll: true }) }, [now])
  const seen = steps[now].view, lastPicture = steps.findLastIndex(({ view }) => 'src' in view)
  // steps on the same screen share one picture, so the camera slides from row to row
  const pictures = [...new Map(steps.flatMap(({ view }) => 'src' in view ? [[view.src, view] as const] : []))].map(([src, v]) => 'src' in seen && seen.src === src ? seen : v)
  return (
    <div className={s.path}>
      <ol className={s.steps} ref={list}>
        {steps.map(({ id, title, text, view }, i) => (
          <li key={id} data-on={i === now || undefined} data-past={i < now || undefined}>
            <span className={s.number}>{i + 1}</span>
            <h3>{title}</h3>
            <div className={s.text}>{text}</div>
            <figure className={s.own}>
              <div className={s.stage}>{'src' in view ? <Shot view={view} on={i <= now} hand /> : <div className={s.drawing} data-on={i <= now || undefined}>{view.drawing}</div>}</div>
              {('drawing' in view || i === lastPicture) && <figcaption className="caption">{'src' in view ? caption : drawing}</figcaption>}
            </figure>
          </li>
        ))}
      </ol>
      <figure className={s.shared}>
        <div ref={stage} className={s.stage}>
          {pictures.map((v) => <div key={v.src} className={s.layer} data-on={v === seen || undefined} inert={v !== seen}><Shot view={v} on={v === seen} /></div>)}
          {steps.map(({ id, view }, i) => 'drawing' in view && <div key={id} className={s.layer} data-on={i === now || undefined} inert={i !== now}><div className={s.drawing} data-on={i === now || undefined}>{view.drawing}</div></div>)}
        </div>
        <figcaption className="caption">{'src' in seen ? caption : drawing}</figcaption>
      </figure>
    </div>
  )
}
