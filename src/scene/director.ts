import * as THREE from 'three'
import { BlendFunction, BloomEffect, Effect, EffectComposer, EffectPass, RenderPass, SMAAEffect, SMAAPreset, ToneMappingEffect, ToneMappingMode } from 'postprocessing'
import { Air } from './air'
import { createKit, type Grade, type Level, type Mirror, type Stage, type StageFactory, type View } from './stage'
import type { Uniforms } from './materials'

/**
 * A stretch of the page that shows a set. The canvas is fixed behind the page and the track is transparent.
 * `from`: it takes over from the track above without a cut. Its first window of scroll lies over the last one of that track.
 */
export interface Track { el: HTMLElement; stage: string; act: string; from?: 'focus' | 'dark' }

/** How far the change between two joined sets reaches to each side of the line where they meet, in windows of scroll. */
export const JOIN = .5

export interface DirectorOptions {
  level: Level | 'auto'
  stages: Record<string, () => Promise<StageFactory>>
  tracks: Track[]
  data: Record<string, number>
  paused: () => boolean
  signal: AbortSignal
  /** a set is ready to be seen in its tracks */
  onReady: (stage: string) => void
  /** this machine cannot run it: the page goes to the light version */
  onLost: () => void
}

/** Last pass: colour of the launcher, shadow behind the text, vignette, grain, and the eyelid of the opening. */
class Finish extends Effect {
  constructor() {
    const u = (v: number) => new THREE.Uniform(v)
    super('Finish', /* glsl */ `
      uniform float uSat, uLeft, uBase, uBlack, uGrain, uLid, uCold, uDuel, uT;
      float h(vec2 p){ p=fract(p*vec2(.1031,.1030)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x); }
      void mainImage(const in vec4 c, const in vec2 uv, out vec4 o){
        vec3 k=pow(max(c.rgb,0.),vec3(1./2.2)); float l=dot(k,vec3(.2126,.7152,.0722));
        k=mix(vec3(l),k,uSat); k=mix(k,k*k*(3.-2.*k),.5+.22*uDuel); k=max(k-.006,0.)*1.05;
        k*=mix(mix(vec3(1.),vec3(.8,1.03,1.12),uCold),vec3(1.03,1.,.96),smoothstep(.12,.7,l));
        // what is already warm gets warmer, what is already cold gets colder: greys stay where they are
        float t=(k.r-k.b)*2.2; k*=mix(vec3(1.),mix(vec3(.80,1.,1.17),vec3(1.13,1.01,.82),smoothstep(-.35,.35,t)),uDuel*smoothstep(.0,.18,abs(t))); k*=1.+uDuel*.06;
        float e=1.-smoothstep(0.,.62,uv.x); k*=1.-uLeft*e;
        k*=1.-uBase*smoothstep(.62,.28,uv.y);
        vec2 q=(uv-.5)*vec2(1.,.92); k*=1.-smoothstep(.34,.88,length(q))*.55;
        k+=(h(uv*resolution+floor(uT*12.)*37.)-.5)*uGrain*(.35+l);
        float lid=abs(uv.y-.5)+pow(abs(uv.x-.5),2.)*.55*(1.-uLid); k*=1.-smoothstep(uLid*.62-.05,uLid*.62+.02,lid)*step(uLid,.999);
        o=vec4(pow(max(k,0.),vec3(2.2))*(1.-uBlack),c.a); }`, {
      blendFunction: BlendFunction.NORMAL,
      uniforms: new Map<string, THREE.Uniform<number>>([['uSat', u(.8)], ['uLeft', u(0)], ['uBase', u(0)], ['uBlack', u(0)], ['uGrain', u(.06)], ['uLid', u(1)], ['uCold', u(0)], ['uDuel', u(0)], ['uT', u(0)]]),
    })
  }
  apply(g: Grade, t: number) {
    const s = (n: string, v: number) => { this.uniforms.get(n)!.value = v }
    s('uSat', g.sat); s('uLeft', g.left); s('uBase', g.base); s('uBlack', g.black); s('uGrain', g.grain); s('uLid', g.lid); s('uCold', g.cold); s('uDuel', g.duel); s('uT', t)
  }
}

/**
 * Change from one set to the next in one take, with no cut and no black: the first one goes out of focus while the camera
 * pushes in, and the second one comes into focus from the same blur. 'dark' also goes through the dark on the way, like eyes
 * that leave a lit corridor and get used to the night.
 */
function createJoin(gl: THREE.WebGLRenderer, trash: { dispose(): void }[]) {
  const target = () => { const t = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); trash.push(t); return t }
  const a = target(), b = target(), u = { tA: { value: a.texture }, tB: { value: b.texture }, uK: { value: 0 }, uDark: { value: 0 }, uSize: { value: new THREE.Vector2(1, 1) } }
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
    uniforms: u, depthTest: false, depthWrite: false, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }',
    fragmentShader: /* glsl */ `varying vec2 vUv; uniform sampler2D tA, tB; uniform float uK, uDark; uniform vec2 uSize;
      // round aperture, in linear light: every lamp opens into a disc
      vec3 lens(sampler2D t, vec2 uv, float r){
        r=max(r,1e-5); float lod=max(0.,log2(r*uSize.y/4.)), turn=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.2831853; vec3 s=vec3(0.);
        for(int i=0;i<32;i++){ float q=sqrt((float(i)+.5)/32.), n=float(i)*2.39996323+turn; s+=min(textureLod(t,clamp(uv+vec2(cos(n)*uSize.y/uSize.x,sin(n))*q*r,.001,.999),lod).rgb,vec3(30.)); }
        return s/32.; }
      void main(){ vec2 c=vUv-.5; float out_=smoothstep(0.,.62,uK), in_=1.-smoothstep(.38,1.,uK), m=smoothstep(.32,.68,uK);
        vec3 a=lens(tA,c/(1.+.16*uK*uK)+.5,out_*out_*.055), b=lens(tB,c/(1.+.09*in_)+.5,in_*in_*.055);
        vec3 k=mix(a,b,m)*(1.-uDark*.955*smoothstep(0.,.46,uK)*smoothstep(1.,.56,uK));
        gl_FragColor=vec4(k,1.); }`,
  })); quad.frustumCulled = false
  const scene = new THREE.Scene(); scene.add(quad); trash.push(quad.geometry, quad.material)
  return { a, b, u, scene, camera: new THREE.PerspectiveCamera() }
}

/** Reflection of the wet floor at y = 0: the scene seen from below, clipped at the floor. */
function createMirror(gl: THREE.WebGLRenderer, trash: { dispose(): void }[]) {
  const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); trash.push(target)
  const mc = new THREE.PerspectiveCamera(), plane = new THREE.Plane(), q = new THREE.Vector4(), clip = new THREE.Vector4(), flip = new THREE.Matrix4().makeScale(1, -1, 1), up = new THREE.Vector3(0, 1, 0)
  mc.matrixAutoUpdate = false
  const m: Mirror = {
    texture: target.texture,
    render(scene, cam, u: Uniforms, hide) {
      mc.matrixWorld.copy(cam.matrixWorld).premultiply(flip); mc.matrixWorldInverse.copy(mc.matrixWorld).invert(); mc.projectionMatrix.copy(cam.projectionMatrix)
      u.uReflection.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(mc.projectionMatrix).multiply(mc.matrixWorldInverse)
      plane.set(up, -.002).applyMatrix4(mc.matrixWorldInverse); clip.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant)
      const p = mc.projectionMatrix.elements
      q.set((Math.sign(clip.x) + p[8]) / p[0], (Math.sign(clip.y) + p[9]) / p[5], -1, (1 + p[10]) / p[14])
      clip.multiplyScalar(2 / clip.dot(q)); p[2] = clip.x; p[6] = clip.y; p[10] = clip.z + 1; p[14] = clip.w
      mc.projectionMatrixInverse.copy(mc.projectionMatrix).invert()
      const seen = hide.map((o) => o.visible); hide.forEach((o) => { o.visible = false })
      // what is drawn into the mirror cannot read it at the same time (the wet steps of the gate do)
      u.tReflection.value = null
      gl.setRenderTarget(target); gl.clear()
      // a mirrored view turns the triangles around
      gl.state.setCullFace(THREE.CullFaceFront); gl.render(scene, mc); gl.state.setCullFace(THREE.CullFaceBack)
      gl.setRenderTarget(null); u.tReflection.value = target.texture; hide.forEach((o, i) => { o.visible = seen[i] })
    },
  }
  return { m, target }
}

interface Slot { stage: Stage | null; t: number; /** seconds since it could be drawn */ born: number }
interface Spot { track: Track; top: number; cover: number; p: number }

export function createDirector(canvas: HTMLCanvasElement, op: DirectorOptions) {
  const gl = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, depth: false }); gl.toneMapping = THREE.NoToneMapping
  gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap   // only the lights that ask for it, and each one says when
  const trash: { dispose(): void }[] = [], events = new AbortController(), { m: mirror, target } = createMirror(gl, trash)
  const kit = createKit(gl, op.signal, trash, mirror)
  const comp = new EffectComposer(gl, { frameBufferType: THREE.HalfFloatType, multisampling: 0 }); trash.push(comp)
  const join = createJoin(gl, trash), blank = new THREE.Scene(), pass = new RenderPass(blank, new THREE.PerspectiveCamera())
  const bloom = new BloomEffect({ mipmapBlur: true, luminanceThreshold: 1, luminanceSmoothing: .3, intensity: .7, radius: .74 }), finish = new Finish(), air = new Air(), first = new THREE.PerspectiveCamera()
  comp.addPass(pass); comp.addPass(new EffectPass(first, air, bloom, new ToneMappingEffect({ mode: ToneMappingMode.AGX }), finish)); comp.addPass(new EffectPass(first, new SMAAEffect({ preset: SMAAPreset.MEDIUM })))

  const stages = new Map<string, Slot>()
  const v: View = { p: 0, act: '', t: 0, dt: 0, paused: false, mx: 0, my: 0, lx: 0, ly: 0, w: 1, h: 1, tall: false, level: op.level === 'auto' ? 'medium' : op.level, data: op.data }
  const va: View = { ...v }, vb: View = { ...v }, ga = {} as Grade
  let id = 0, last = 0, avg = 16, slow = 0, alive = true, dprMax = 1, probed = op.level !== 'auto', px = 0, py = 0, y = scrollY, still = false

  function measure() {
    v.w = canvas.clientWidth || 1; v.h = canvas.clientHeight || 1; v.tall = v.w / v.h < .85
    const dpr = Math.min(window.devicePixelRatio || 1, dprMax), k = v.level === 'high' ? .5 : .3
    gl.setPixelRatio(dpr); comp.setSize(v.w, v.h, false)
    target.setSize(Math.max(64, Math.round(v.w * dpr * k)), Math.max(64, Math.round(v.h * dpr * k)))
    // the two sets of a change are seen out of focus most of the time: they do not need every pixel
    const w = Math.round(v.w * dpr * .78), h = Math.round(v.h * dpr * .78); join.a.setSize(w, h); join.b.setSize(w, h); join.u.uSize.value.set(w, h)
  }
  function apply(l: Level) { v.level = l; dprMax = l === 'high' ? 1.5 : 1; measure() }

  async function prepare(name: string) {
    if (stages.has(name)) return
    const s: Slot = { stage: null, t: 0, born: 0 }; stages.set(name, s)
    try {
      const make = await op.stages[name]()
      if (op.signal.aborted) return
      const stage = await make(kit)
      if (op.signal.aborted) return stage.dispose()
      // compiled for a render target, which is where the frames are drawn
      gl.setRenderTarget(target); const ready = gl.compileAsync(stage.scene, stage.camera); gl.setRenderTarget(null); await ready
      if (op.signal.aborted) return stage.dispose()
      s.stage = stage
      if (!probed) { probed = true; if (!(await probe(stage))) return op.onLost() }
      op.onReady(name)
    } catch (e) {
      if (op.signal.aborted) return
      if (process.env.NODE_ENV !== 'production') console.warn(e)
      op.onLost()
    }
  }

  /** Draws a few real frames, out of sight, and times them to the last pixel. */
  async function probe(stage: Stage) {
    const c = gl.getContext(), one = new Uint8Array(4), ms: number[] = []
    for (let i = 0; i < 10; i++) {
      const a = performance.now(); solo(stage, 0); c.readPixels(0, 0, 1, 1, c.RGBA, c.UNSIGNED_BYTE, one)
      if (i > 3) ms.push(performance.now() - a)
      await new Promise((r) => requestAnimationFrame(r))
      if (op.signal.aborted) return true
    }
    const m = ms.sort((a, b) => a - b)[ms.length >> 1]
    if (m > 26) return false
    if (m < 9) apply('high')
    return true
  }

  function point(dt: number) {
    v.dt = dt; v.paused = op.paused()
    v.mx += (px - v.mx) * (1 - Math.exp(-4 * dt)); v.my += (py - v.my) * (1 - Math.exp(-4 * dt)); v.lx += (px - v.lx) * (1 - Math.exp(-8 * dt)); v.ly += (py - v.ly) * (1 - Math.exp(-8 * dt))
  }
  const finishWith = (g: Grade, dt: number) => { bloom.intensity = g.bloom; finish.apply(g, v.paused ? 0 : v.t); comp.render(dt) }

  /** One set fills the frame. */
  function solo(stage: Stage, dt: number) {
    point(dt); const g = stage.frame(v), b = stage.beams?.(); air.show(b?.list, stage.camera, b?.dirt ?? null, v.level === 'high' ? 26 : 13)
    pass.mainScene = stage.scene; pass.mainCamera = stage.camera; finishWith(g, dt)
  }

  /** Two sets in the same frame, k of the way from the first to the second. */
  function two(a: Slot, at: Spot, b: Slot, bt: Spot, k: number, dt: number) {
    point(dt)
    Object.assign(Object.assign(va, v), { p: at.p, act: at.track.act, t: a.t }); Object.assign(Object.assign(vb, v), { p: bt.p, act: bt.track.act, t: b.t })
    const shoot = (x: Slot, w: View, t: THREE.WebGLRenderTarget) => { const g = x.stage!.frame(w); gl.setRenderTarget(t); gl.clear(); gl.render(x.stage!.scene, x.stage!.camera); gl.setRenderTarget(null); return g }
    // the grade of the first one is copied, because both may come from the same set
    Object.assign(ga, shoot(a, va, join.a)); const gb = shoot(b, vb, join.b), m = Math.min(1, Math.max(0, (k - .3) / .4))
    for (const n of Object.keys(ga) as (keyof Grade)[]) ga[n] += (gb[n] - ga[n]) * m
    join.u.uK.value = k; join.u.uDark.value = bt.track.from === 'dark' ? 1 : 0
    pass.mainScene = join.scene; pass.mainCamera = join.camera; air.show(undefined, join.camera, null, 0); finishWith(ga, dt)
  }

  /** Every track that is near, from the top of the page down, and how far the smoothed scroll is into it. */
  function look() {
    const h = innerHeight, seen: Spot[] = []
    for (const t of op.tracks) {
      const b = t.el.getBoundingClientRect(), top = b.top + scrollY
      if (b.top < h * 2.2 && b.bottom > -h) void prepare(t.stage)
      const cover = Math.min(top + b.height, y + h) - Math.max(top, y)
      if (cover > 0) seen.push({ track: t, top, cover, p: Math.min(1, Math.max(0, (y - top) / Math.max(1, b.height - h))) })
    }
    return seen.sort((a, b) => a.top - b.top)
  }

  function tick(dt: number) {
    // the camera follows the wheel with a little weight. A jump across the page is not travelled
    const h = innerHeight, far = scrollY - y; y = Math.abs(far) > h * 1.8 || still ? scrollY : y + far * (1 - Math.exp(-7 * dt)); still = false
    const seen = look()
    canvas.style.visibility = seen.length ? 'visible' : 'hidden'
    if (!seen.length) { still = true; return false }
    let i = 0; seen.forEach((s, n) => { if (s.cover >= seen[i].cover - 1) i = n })
    // near the line where two joined tracks meet, both are drawn
    let a = seen[i], b: Spot | undefined = seen[i + 1], k = 0
    if (b?.track.from && b.top - y < h * JOIN) k = JOIN - (b.top - y) / h
    else if (a.track.from && i && y - a.top < h * JOIN) { b = a; a = seen[i - 1]; k = JOIN + (y - b.top) / h }
    else b = undefined
    k /= JOIN * 2
    const A = stages.get(a.track.stage), B = b && stages.get(b.track.stage)
    if (!v.paused) for (const s of new Set([A, B])) if (s?.stage) { s.t += dt; s.born += dt }
    if (b && B?.stage && A?.stage) { two(A, a, B, b, Math.min(k, B.born / .8), dt); v.act = b.track.act; v.t = B.t; return true }
    // one of them is still on its way: stay with the one that is here
    const s = b && k > .5 && B?.stage ? B : A, spot = s === A ? a : b!
    if (!s?.stage) { gl.setRenderTarget(null); gl.setClearColor(0x050607, 1); gl.clear(); return false }
    v.p = spot.p; v.act = spot.track.act; v.t = s.t; solo(s.stage, dt)
    return true
  }

  function loop(a: number) {
    id = requestAnimationFrame(loop)
    const ms = last ? a - last : 16; last = a
    if (!tick(Math.min(.05, ms / 1000))) return
    // weaker machine than it looked: give up resolution first, then the 3D
    // (a covered window gets one frame now and then: that says nothing about the machine)
    if (ms > 250) return
    avg += (ms - avg) * .04; slow = avg > 40 ? slow + 1 : 0
    if (op.level === 'auto' && slow > 70) {
      slow = 0; avg = 16
      // a new size clears the canvas: draw at once, or it blinks
      if (v.level === 'high') { apply('medium'); tick(0) } else if (dprMax > .7) { dprMax -= .3; measure(); tick(0) } else op.onLost()
    }
  }

  const ro = new ResizeObserver(() => { measure(); tick(0) }); ro.observe(canvas)
  const o = { signal: events.signal }
  addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') { px = (e.clientX / innerWidth) * 2 - 1; py = (e.clientY / innerHeight) * 2 - 1 } }, { ...o, passive: true })
  canvas.addEventListener('webglcontextlost', () => op.onLost(), o)
  document.addEventListener('visibilitychange', () => run(!document.hidden), o)
  function run(yes: boolean) { if (yes && !id && alive) { last = 0; id = requestAnimationFrame(loop) } else if (!yes && id) { cancelAnimationFrame(id); id = 0 } }
  function destroy() {
    if (!alive) return
    alive = false; run(false); events.abort(); ro.disconnect()
    stages.forEach((s) => s.stage?.dispose()); trash.forEach((x) => x.dispose()); gl.dispose()
  }
  op.signal.addEventListener('abort', destroy)
  if (op.level !== 'auto') apply(op.level); else measure()
  run(!document.hidden)
  return { destroy, run, /** draws one frame now, for tests and stills */ frame: tick, view: v, stages, gl, target, get level() { return v.level } }
}
export type Director = ReturnType<typeof createDirector>
