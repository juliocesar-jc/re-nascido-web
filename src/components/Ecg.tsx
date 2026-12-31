'use client'

import { useEffect, useRef } from 'react'
import { useMotion } from '@/motion'

/** One beat of the launcher's heart monitor: P, Q, R, S and T waves. */
const beat = (t: number) => [[.18, .035, .13], [.285, .012, -.16], [.32, .013, 1], [.352, .014, -.34], [.55, .05, .22]].reduce((s, [a, w, h]) => s + h * Math.exp(-(((t - a) / w) ** 2)), 0)

/** Seconds that the pen takes from one side to the other. */
const SWEEP = 3.4, BEATS = 3, B = 13

/**
 * Decoration. A monitor that runs all the time: the pen goes from left to right over the older trace. The heart beats up to where
 * the visitor is in the page, and from there on the line is flat. It never claims to know the state of a server.
 */
export function Ecg({ w = 216, h = 44, className }: { w?: number; h?: number; className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null), motion = useMotion()
  useEffect(() => {
    const c = ref.current!, g = c.getContext('2d')!, start = performance.now()
    let id = 0, seen = false, last = 0, place = 0, ratio = 0
    // one whole beat even at the top of the page: a flat monitor would say something else
    const where = () => { const total = document.documentElement.scrollHeight - innerHeight; place = Math.min(1, Math.max(1 / BEATS, total > 0 ? scrollY / total : 0)) }
    const y = (q: number) => h * .66 - (q <= place ? h * .62 * beat((q * BEATS) % 1) : 0)
    const line = (from: number, to: number, light: number) => {
      if (to <= from) return
      for (const [lw, a] of [[5, .16], [1.5, 1]]) {
        g.lineWidth = lw; g.strokeStyle = `rgb(214 220 224/${a * light})`; g.beginPath(); g.moveTo(w * from, y(from))
        for (let q = from; q < to; q += 1 / 220) g.lineTo(w * q, y(q))
        g.lineTo(w * to, y(to)); g.stroke()
      }
    }
    const draw = (now: number) => {
      const d = Math.min(2, devicePixelRatio)
      if (ratio !== d) { ratio = d; c.width = (w + B * 2) * d; c.height = (h + B * 2) * d }
      g.setTransform(d, 0, 0, d, B * d, B * d); g.clearRect(-B, -B, w + 2 * B, h + 2 * B)
      g.lineWidth = 1; g.strokeStyle = 'rgb(255 255 255/.13)'; g.beginPath()
      for (let i = 0; i <= 12; i++) { g.moveTo((w * i) / 12, 0); g.lineTo((w * i) / 12, h) }
      for (let i = 0; i <= 3; i++) { g.moveTo(0, (h * i) / 3); g.lineTo(w, (h * i) / 3) }
      g.stroke()
      const pen = motion ? ((now - start) / 1000 / SWEEP) % 1 : place
      if (motion) {
        // the older the trace, the darker, down to a third of its light; in front of the pen there is a gap
        for (let i = 0; i < 6; i++) line(pen * i / 6, pen * (i + 1) / 6, 1 - .55 * (1 - (i + 1) / 6) * pen)
        line(Math.min(1, pen + .07), 1, .42)
      } else line(0, 1, 1)
      const x = w * pen, r = g.createRadialGradient(x, y(pen), 0, x, y(pen), B)
      r.addColorStop(0, 'rgb(255 255 255/.55)'); r.addColorStop(.5, 'rgb(255 255 255/.14)'); r.addColorStop(1, 'rgb(255 255 255/0)')
      g.fillStyle = r; g.fillRect(x - B, y(pen) - B, 2 * B, 2 * B); g.fillStyle = '#fff'; g.beginPath(); g.arc(x, y(pen), 2, 0, 7); g.fill()
    }
    // 30 pictures a second are enough for a pen this slow, and none is drawn out of sight
    const run = (now: number) => { id = requestAnimationFrame(run); if (now - last > 30) { last = now; draw(now) } }
    const onScroll = () => { where(); if (!motion && seen) draw(0) }
    const look = new IntersectionObserver(([e]) => { seen = e.isIntersecting; cancelAnimationFrame(id); where(); if (seen) { draw(performance.now()); if (motion) id = requestAnimationFrame(run) } })
    where(); draw(start); look.observe(c); addEventListener('scroll', onScroll, { passive: true }); addEventListener('resize', onScroll)
    return () => { cancelAnimationFrame(id); look.disconnect(); removeEventListener('scroll', onScroll); removeEventListener('resize', onScroll) }
  }, [w, h, motion])
  return <canvas ref={ref} className={className} aria-hidden="true" style={{ width: w + 26, height: h + 26, margin: -13, maxWidth: 'none' }} />
}
