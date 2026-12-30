/** Ambience made in the browser: rain outside, the hum of the lamps and the wall clock. No audio file. */
let ctx: AudioContext | null = null
let master: GainNode | null = null
let clock: ReturnType<typeof setInterval> | null = null

function noise(c: AudioContext, seconds: number) {
  const b = c.createBuffer(1, c.sampleRate * seconds, c.sampleRate), d = b.getChannelData(0)
  let v = 0
  for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; v = v * .97 + w * .03; d[i] = w * .35 + v * 2.2 }
  return b
}

export function startSound() {
  if (!ctx) {
    ctx = new AudioContext()
    master = ctx.createGain(); master.gain.value = 0; master.connect(ctx.destination)
    const rain = ctx.createBufferSource(); rain.buffer = noise(ctx, 5); rain.loop = true
    const band = ctx.createBiquadFilter(); band.type = 'bandpass'; band.frequency.value = 900; band.Q.value = .35
    const gc = ctx.createGain(); gc.gain.value = .32; rain.connect(band).connect(gc).connect(master); rain.start()
    const wind = ctx.createBufferSource(); wind.buffer = rain.buffer; wind.loop = true; wind.playbackRate.value = .37
    const low = ctx.createBiquadFilter(); low.type = 'lowpass'; low.frequency.value = 170
    const gv = ctx.createGain(); gv.gain.value = .5
    const gust = ctx.createOscillator(), go = ctx.createGain(); gust.frequency.value = .07; go.gain.value = .28; gust.connect(go).connect(gv.gain); gust.start()
    wind.connect(low).connect(gv).connect(master); wind.start()
    for (const [f, v] of [[60, .035], [120, .022], [240, .006]]) {
      const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = f; g.gain.value = v; o.connect(g).connect(master); o.start()
    }
  }
  void ctx.resume()
  master!.gain.setTargetAtTime(.3, ctx.currentTime, .4)
  clock ??= setInterval(() => {
    if (!ctx || !master) return
    const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime
    o.type = 'square'; o.frequency.value = 1900; g.gain.setValueAtTime(.05, t); g.gain.exponentialRampToValueAtTime(.0001, t + .035); o.connect(g).connect(master); o.start(t); o.stop(t + .05)
  }, 1000)
}

export function stopSound() {
  if (clock) clearInterval(clock)
  clock = null
  if (!ctx || !master) return
  master.gain.setTargetAtTime(0, ctx.currentTime, .15)
  setTimeout(() => { if (!clock) void ctx?.suspend() }, 900)
}
