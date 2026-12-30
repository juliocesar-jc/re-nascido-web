'use client'

import { useEffect, useRef } from 'react'

/** One beat of the launcher's heart monitor: P, Q, R, S and T waves. */
const beat = (t: number) => [[.18, .035, .13], [.285, .012, -.16], [.32, .013, 1], [.352, .014, -.34], [.55, .05, .22]].reduce((s, [a, w, h]) => s + h * Math.exp(-(((t - a) / w) ** 2)), 0)

/** Decoration. The dot walks with the scroll of the page: it never claims to know the state of a server. */
export function Ecg({ w = 216, h = 44, className }: { w?: number; h?: number; className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const c = ref.current!, g = c.getContext('2d')!, B = 13
    const draw = () => {
      const d = Math.min(2, devicePixelRatio), W = w, H = h
      c.width = (W + B * 2) * d; c.height = (H + B * 2) * d
      g.setTransform(d, 0, 0, d, B * d, B * d); g.clearRect(-B, -B, W + 2 * B, H + 2 * B)
      const total = Math.max(1, document.documentElement.scrollHeight - innerHeight), p = Math.min(1, Math.max(.24, scrollY / total))
      g.lineWidth = 1; g.strokeStyle = 'rgb(255 255 255/.13)'; g.beginPath()
      for (let i = 0; i <= 12; i++) { g.moveTo((W * i) / 12, 0); g.lineTo((W * i) / 12, H) }
      for (let i = 0; i <= 3; i++) { g.moveTo(0, (H * i) / 3); g.lineTo(W, (H * i) / 3) }
      g.stroke()
      g.strokeStyle = 'rgb(255 255 255/.3)'; g.beginPath(); g.moveTo(0, H * .66); g.lineTo(W, H * .66); g.stroke()
      const y = (q: number) => H * .66 - H * .62 * beat((q * 3) % 1)
      for (const [lw, a] of [[5, .16], [1.5, 1]]) {
        g.lineWidth = lw; g.strokeStyle = `rgb(214 220 224/${a})`; g.beginPath()
        for (let i = 0; i <= 220; i++) { const q = (i / 220) * p; if (i) g.lineTo(W * q, y(q)); else g.moveTo(0, y(0)) }
        g.stroke()
      }
      const x = W * p, r = g.createRadialGradient(x, y(p), 0, x, y(p), B)
      r.addColorStop(0, 'rgb(255 255 255/.55)'); r.addColorStop(.5, 'rgb(255 255 255/.14)'); r.addColorStop(1, 'rgb(255 255 255/0)')
      g.fillStyle = r; g.fillRect(x - B, y(p) - B, 2 * B, 2 * B); g.fillStyle = '#fff'; g.beginPath(); g.arc(x, y(p), 2, 0, 7); g.fill()
    }
    let id = 0
    const onScroll = () => { id ||= requestAnimationFrame(() => { id = 0; draw() }) }
    draw(); addEventListener('scroll', onScroll, { passive: true }); addEventListener('resize', onScroll)
    return () => { cancelAnimationFrame(id); removeEventListener('scroll', onScroll); removeEventListener('resize', onScroll) }
  }, [w, h])
  return <canvas ref={ref} className={className} aria-hidden="true" style={{ width: w + 26, height: h + 26, margin: -13, maxWidth: 'none' }} />
}
