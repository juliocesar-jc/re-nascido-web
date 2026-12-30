import * as THREE from 'three'
import type { Beam } from './air'
import { beam, dust, glass, lamp, material, uniforms, type Textures, type Uniforms } from './materials'

/*
 * One renderer draws every set of the page. A set ("stage") owns its scene and camera and answers one question:
 * what does the frame look like at this point of the scroll? The director (director.ts) decides which set is on.
 */

export type Level = 'high' | 'medium'

/** What a stage gets on every frame. */
export interface View {
  /** a fixed camera, for the still pictures: position, target, field of view, and where the target falls in the frame */
  pose?: { at: THREE.Vector3Tuple; to: THREE.Vector3Tuple; fov: number; x?: number; y?: number }
  /** progress of the track that is on screen, 0 to 1, already smoothed */
  p: number
  /** which act of the stage this track asked for */
  act: string
  /** seconds since the stage was first shown, and since the last frame */
  t: number
  dt: number
  paused: boolean
  /** pointer from -1 to 1: slow, for the camera, and quick, for the flashlight */
  mx: number
  my: number
  lx: number
  ly: number
  w: number
  h: number
  tall: boolean
  level: Level
  /** choices made in the page, such as the number of bots */
  data: Record<string, number>
}

/** Finishing of the frame, done by the director. */
export interface Grade { sat: number; left: number; base: number; black: number; grain: number; bloom: number; lid: number; cold: number; /** contrast between a blue night and amber lamps */ duel: number }

export interface Stage {
  scene: THREE.Scene
  camera: THREE.PerspectiveCamera
  frame(v: View): Grade
  /** flashlights whose light is seen in the air, after frame() */
  beams?(): { list: Beam[]; dirt: THREE.Texture | null }
  dispose(): void
}
export type StageFactory = (kit: Kit) => Promise<Stage>

export interface Mirror { texture: THREE.Texture; render(scene: THREE.Scene, cam: THREE.PerspectiveCamera, u: Uniforms, hide: THREE.Object3D[]): void }

export interface Kit {
  gl: THREE.WebGLRenderer
  signal: AbortSignal
  tex(url: string, o: { color?: boolean; repeat?: boolean; mip?: boolean }): Promise<THREE.Texture>
  pair(name: string, metres: number): Promise<Textures>
  /** a set made by scene/*.py, with its materials already lit */
  load(name: string, o?: LoadOptions): Promise<Loaded>
  environment(scene: THREE.Scene, at: THREE.Vector3): THREE.Texture
  mirror: Mirror
}

interface Part { g: string; m: string; n: number; p: number[]; nr: number[]; uv: number[]; us: number; i: number[]; i32: boolean; lo?: number[]; hi?: number[]; uv1?: number[]; l?: number[][]; node?: string }
interface Header { lo: number[]; hi: number[]; top: Record<string, number>; nodes: Record<string, number[]>; parts: Part[] }

export interface LoadOptions {
  /** material of an emissive or special part, by name. Anything not listed gets the default one */
  special?: Record<string, (u: Uniforms, g: THREE.BufferGeometry) => THREE.Material>
  /** parts left out of the floor mirror */
  unreflected?: string[]
  /** name of the material that reflects like a wet floor */
  floor?: string
}
export interface Loaded {
  root: THREE.Group
  u: Uniforms
  /** pieces that can move, by name. Their origin is the pivot given in NODES */
  nodes: Record<string, THREE.Group>
  /** pivots and marks of the set, in metres */
  marks: Record<string, number[]>
  floor: THREE.Mesh | null
  unreflected: THREE.Object3D[]
}

/** Metres per repeat of each tiled texture. 0: the mesh has its own UV. */
const TILED: Record<string, number> = { tile: 1.6, marble: 2.4, stone: 2.4, pale: 2.8, plaster: 3, mahogany: 1.4, oak: 1.2, dado: 1.2, concrete: 2, sheet: 3.7, bluepaint: 1.6, asphalt: 3, crest: 0, flag: 0, banner: 0, medallion: 0, plaque: 0, savedeco: 0, lawdeco: 0, halldeco: 0, helideco: 0, goddess: 0 }
/** Plain surfaces: colour, roughness, metal. */
const PLAIN: Record<string, [number, number, number?]> = {
  brass: [0xb98a45, .3, .9], bronze: [0x8a5a38, .36, .85], gold: [0xd2a24e, .28, .9], iron: [0x2f3031, .5, .4], steel: [0x9a9c9e, .36, .7], rust: [0x5b3c2b, .85, .1], paper: [0xb5ae9c, .92], folder: [0x5c4530, .85],
  cardboard: [0x6d5b45, .92], divider: [0x8f918b, .95], green: [0x35594a, .42], leather: [0x3a261c, .5], black: [0x161617, .45], leaf: [0x32502f, .6], beige: [0x8b8c86, .5], white: [0xbcbcb6, .6], navy: [0x182c48, .55], red: [0x842022, .45],
  yellow: [0xac8729, .5], chrome: [0xbabcbe, .16, .9], paint: [0x848886, .5, .1], rope: [0x867452, .9], soot: [0x1c1b1a, .95],
}
/** Painted metals: the picture gives the colour. */
const METAL: Record<string, number> = { medallion: .85, plaque: .85, helideco: .2 }
const TINT: Record<string, number> = { sheet: 0xc4c2ba, flag: 0x9aa0a4, banner: 0x8a8885 }
const TWO_SIDED = new Set(['paper', 'divider', 'sheet', 'flag', 'banner', 'leaf'])

/** Address with the version of the scenery: see next.config.ts. */
const versioned = (url: string) => `${url}?v=${process.env.NEXT_PUBLIC_SCENE}`

async function read(url: string, signal: AbortSignal) {
  const r = await fetch(versioned(url), { signal })
  if (!r.ok || !r.body) throw new Error(`scene: ${r.status}`)
  let b = await r.arrayBuffer()
  const m = new Uint8Array(b, 0, 2)
  if (m[0] === 0x1f && m[1] === 0x8b) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
  const n = new DataView(b).getUint32(0, true)
  return { b, o: 4 + n, h: JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))) as Header }
}

export function createKit(gl: THREE.WebGLRenderer, signal: AbortSignal, trash: { dispose(): void }[], mirror: Mirror): Kit {
  const tl = new THREE.TextureLoader(), aniso = Math.min(8, gl.capabilities.getMaxAnisotropy()), cache = new Map<string, Promise<THREE.Texture>>()
  const tex: Kit['tex'] = (url, { color = false, repeat = false, mip = true }) => {
    let t = cache.get(url)
    if (!t) cache.set(url, t = tl.loadAsync(versioned(url)).then((x) => {
      trash.push(x); x.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace; x.anisotropy = aniso
      if (repeat) x.wrapS = x.wrapT = THREE.RepeatWrapping
      if (!mip) { x.generateMipmaps = false; x.minFilter = THREE.LinearFilter }
      return x
    }))
    return t
  }
  const pair: Kit['pair'] = async (name, metres) => {
    const [color, nr] = await Promise.all([tex(`/scene/${name}-color.webp`, { color: true, repeat: metres > 0 }), tex(`/scene/${name}-nr.webp`, { repeat: metres > 0 })])
    if (metres) { color.repeat.setScalar(1 / metres); nr.repeat.setScalar(1 / (name === 'sheet' ? 1 : metres)) }
    return { color, nr, metres }
  }

  async function load(name: string, o: LoadOptions = {}): Promise<Loaded> {
    const { b, o: at, h } = await read(`/scene/${name}.bin.gz`, signal), u = uniforms()
    u.uTop.value.set(h.top.storm, h.top.lamps)
    const names = [...new Set(h.parts.map((p) => p.m))], shell = h.parts.some((p) => p.g === 'shell')
    const [dirt, storm, lamps, ...pairs] = await Promise.all([
      tex('/scene/dirt.webp', { repeat: true }), shell ? tex(`/scene/${name}-storm.webp`, { mip: false }) : null, shell ? tex(`/scene/${name}-lamps.webp`, { mip: false }) : null,
      ...names.filter((n) => n in TILED).map(async (n) => [n, await pair(n, TILED[n])] as const),
    ])
    u.tDirt.value = dirt; u.tReflection.value = mirror.texture
    const textured = Object.fromEntries(pairs as (readonly [string, Textures])[]), mats = new Map<string, THREE.Material>()
    const root = new THREE.Group(), nodes: Loaded['nodes'] = {}, unreflected: THREE.Object3D[] = []
    let floor: THREE.Mesh | null = null
    for (const e of h.parts) {
      const g = new THREE.BufferGeometry(), pivot = e.node ? h.nodes[e.node] : [0, 0, 0], lo = e.lo ?? h.lo, hi = e.hi ?? h.hi
      const q = new Uint16Array(b, at + e.p[0], e.p[1]), pos = new Float32Array(e.n * 3)
      for (let i = 0; i < e.n; i++) for (let k = 0; k < 3; k++) pos[i * 3 + k] = lo[k] + (q[i * 4 + k] / 65535) * (hi[k] - lo[k]) - pivot[k]
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3))
      g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(b, at + e.nr[0], e.nr[1]), 4, true))
      const uq = new Int16Array(b, at + e.uv[0], e.uv[1]), uv = new Float32Array(uq.length)
      for (let i = 0; i < uq.length; i++) uv[i] = uq[i] / e.us
      g.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
      g.setIndex(new THREE.BufferAttribute(e.i32 ? new Uint32Array(b, at + e.i[0], e.i[1]) : new Uint16Array(b, at + e.i[0], e.i[1]), 1))
      if (e.uv1) g.setAttribute('aLight', new THREE.BufferAttribute(new Uint16Array(b, at + e.uv1[0], e.uv1[1]), 2, true))
      if (e.l) {
        g.setAttribute('aStorm', new THREE.BufferAttribute(new Uint8Array(b, at + e.l[0][0], e.l[0][1]), 4, true))
        g.setAttribute('aLamps', new THREE.BufferAttribute(new Uint8Array(b, at + e.l[1][0], e.l[1][1]), 4, true))
      }
      const key = `${e.g}|${e.m}`
      let m = mats.get(key)
      if (!m) {
        const special = o.special?.[e.m], plain = PLAIN[e.m]
        if (special) m = special(u, g)
        else if (e.g === 'light') m = e.m === 'glass' ? glass(u) : lamp(u)
        else {
          m = material(u, {
            light: e.g === 'shell' ? 'map' : 'vertex', maps: e.g === 'shell' ? { storm: storm!, lamps: lamps! } : undefined, tex: textured[e.m], floor: e.m === (o.floor ?? 'tile') && e.g === 'shell',
            relief: e.m === 'sheet' ? .5 : .95, color: plain?.[0] ?? TINT[e.m] ?? 0xffffff, rough: plain?.[1], metal: plain?.[2] ?? METAL[e.m],
          })
          if (TWO_SIDED.has(e.m)) m.side = THREE.DoubleSide
        }
        mats.set(key, m)
      }
      const mesh = new THREE.Mesh(g, m)
      if (e.node) { const n = nodes[e.node] ??= new THREE.Group(); n.position.set(pivot[0], pivot[1], pivot[2]); n.add(mesh); if (!n.parent) root.add(n) } else { mesh.matrixAutoUpdate = false; root.add(mesh) }
      if (e.g === 'shell' && e.m === (o.floor ?? 'tile')) floor = mesh
      if (e.m === 'paper' || o.unreflected?.includes(e.m)) unreflected.push(mesh)
    }
    return { root, u, nodes, marks: h.nodes, floor, unreflected }
  }

  const environment: Kit['environment'] = (scene, at) => {
    const pm = new THREE.PMREMGenerator(gl), r = pm.fromScene(scene, 0, .1, 100, { position: at })
    trash.push(r); pm.dispose()
    return r.texture
  }
  return { gl, signal, tex, pair, load, environment, mirror }
}

export const v3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z)
export const smooth = (a: number, b: number, v: number) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t) }
export const mix = (a: number, b: number, t: number) => a + (b - a) * t

/** Key of a camera path: p, position, target, frame centre (where the target sits, in fractions of the frame), vertical field of view. */
export type Key = [p: number, pos: THREE.Vector3, target: THREE.Vector3, cx: number, cy: number, fov: number]

/** Camera on rails: one curve through all the keys, eased between them, with the pointer parallax on top. */
export function rails(cam: THREE.PerspectiveCamera) {
  const curve = new THREE.CatmullRomCurve3(), pos = v3(0, 0, 0), target = v3(0, 0, 0)
  curve.curveType = 'centripetal'
  return (keys: Key[], v: View, sway = 1) => {
    if (v.pose) {
      const { at, to, fov, x = .5, y = .5 } = v.pose; cam.position.set(...at); cam.up.set(0, 1, 0); cam.lookAt(...to); cam.fov = fov; cam.aspect = v.w / v.h
      cam.setViewOffset(v.w, v.h, -(x - .5) * v.w, -(y - .5) * v.h, v.w, v.h); return cam.updateMatrixWorld()
    }
    let i = 0
    while (i < keys.length - 2 && v.p > keys[i + 1][0]) i++
    const a = keys[i], b = keys[i + 1], k = smooth(a[0], b[0], v.p)
    curve.points = keys.map((x) => x[1]); curve.getPoint((i + k) / (keys.length - 1), pos); target.lerpVectors(a[2], b[2], k)
    const s = v.paused ? 0 : 1
    cam.position.copy(pos)
    cam.position.x += (-v.mx * .16 + Math.sin(v.t * .7) * .012 * s) * sway; cam.position.y += (v.my * .08 + Math.sin(v.t * .9 + 1) * .01 * s) * sway
    cam.up.set(0, 1, 0); cam.lookAt(target)
    cam.fov = mix(a[5], b[5], k); cam.aspect = v.w / v.h
    cam.setViewOffset(v.w, v.h, -(mix(a[3], b[3], k) - .5) * v.w, -(mix(a[4], b[4], k) - .5) * v.h, v.w, v.h)
    cam.updateMatrixWorld()
  }
}

/** Light of the visitor: aims where the pointer is. */
export function flashlight(scene: THREE.Scene, cam: THREE.PerspectiveCamera) {
  const s = new THREE.SpotLight(0xf2f4ff, 0, 34, .24, .75, 1.6); scene.add(s, s.target)
  return (power: number, v: View) => {
    s.intensity = power; s.position.copy(cam.position).add(v3(.25, -.25, 0))
    const d = v3(v.lx, -v.ly, .5).unproject(cam).sub(cam.position).normalize()
    s.target.position.copy(cam.position).addScaledVector(d, 12); s.target.updateMatrixWorld()
  }
}

export function dustCloud(u: Uniforms, n: number, box: [number, number, number, number, number, number]) {
  const g = new THREE.BufferGeometry(), p = new Float32Array(n * 3), s = new Float32Array(n), m = dust(u)
  for (let i = 0; i < n; i++) { p.set([0, 1, 2].map((k) => box[k * 2] + Math.random() * (box[k * 2 + 1] - box[k * 2])), i * 3); s[i] = Math.random() }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('aS', new THREE.BufferAttribute(s, 1))
  const o = new THREE.Points(g, m); o.frustumCulled = false
  return { points: o, scale: (v: number) => { m.uniforms.uScale.value = v } }
}

export function disposeScene(scene: THREE.Scene) {
  scene.traverse((o) => { const m = o as THREE.Mesh; m.geometry?.dispose?.(); (Array.isArray(m.material) ? m.material : [m.material]).forEach((x) => x?.dispose?.()) })
}
export { beam }
