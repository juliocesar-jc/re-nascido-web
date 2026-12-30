import * as THREE from 'three'
import type { Beam } from './air'
import { v3, type Kit, type View } from './stage'

/*
 * The bots in the galleries: a person in the dark who walks a few steps and searches the hall with a flashlight. The light is
 * real: it falls on the columns, the stairs and the statue, and the balusters throw their shadow on the walls.
 */

/**
 * Posts: feet x, y, z, then where the person looks (degrees around y, 0 = towards the visitor) and the height of what they
 * look at, and how far they walk along z. Chosen for the frame of the bots, where the pier and the statue hide a good part of
 * the hall: gallery on the right, foot of the ramp (close, so the outline is seen), stairs, far gallery, back gallery.
 */
type Post = [x: number, y: number, z: number, look: number, height: number, walk: number]
const WIDE: Post[] = [[6.42, 4.62, -4.1, -74, 1.5, .4], [4.7, .36, -3.8, -128, 4.4, .3], [4.5, 2.44, -12, -20, .8, 0], [6.42, 4.62, -13.1, -66, 2, .4], [5.7, 4.62, -18.2, -14, 1.2, 0]]
const TALL: Post[] = [[4.3, 2.94, -13, -20, .8, 0], [2.3, .62, -7.6, -30, 1.4, .3], [5.4, 4.62, -18.2, -14, 1.2, 0], [-2, .62, -8.2, 24, 1.6, .3], [6.42, 4.62, -17.9, -40, 1.5, .4]]
/** Seconds per sweep and width of the sweep in degrees, by difficulty. */
const PACE = [[9, 26], [7, 36], [5, 46], [3.5, 60]]

/** The pieces of the body as one mesh: they all wear the same dark material here. */
function one(body: THREE.Group) {
  const g = new THREE.BufferGeometry(), p: number[] = [], n: number[] = [], x: number[] = []
  for (const c of body.children) {
    const m = (c as THREE.Mesh).geometry, P = m.attributes.position, N = m.attributes.normal, I = m.index!, at = p.length / 3
    for (let i = 0; i < P.count; i++) { p.push(P.getX(i), P.getY(i), P.getZ(i)); n.push(N.getX(i), N.getY(i), N.getZ(i)) }
    for (let i = 0; i < I.count; i++) x.push(at + I.getX(i))
  }
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setIndex(x)
  return g
}

export async function createPatrol(kit: Kit, scene: THREE.Scene, body: THREE.Group | undefined, lens: number[]) {
  const halo = await kit.tex('/scene/halo.webp', {})
  // dark, with the moon along its edge: what matters is the outline
  const skin = new THREE.MeshStandardMaterial({ color: 0x0d0f12, roughness: .82 })
  skin.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'vec3 up_=normalize((viewMatrix*vec4(-.3,.8,-.5,0.)).xyz); outgoingLight+=vec3(.05,.10,.13)*pow(1.-clamp(dot(normalize(vViewPosition),normal),0.,1.),2.5)*max(0.,.25+dot(normal,up_)); outgoingLight+=vec3(.0025,.0035,.0045);\n#include <opaque_fragment>') }
  const shape = body && one(body)
  const people = WIDE.map((_, i) => {
    const person = new THREE.Group()
    if (shape) { const m = new THREE.Mesh(shape, skin); m.castShadow = false; person.add(m) }
    const flare = new THREE.Sprite(new THREE.SpriteMaterial({ map: halo, color: new THREE.Color(2.6, 2.5, 2.2), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true })); flare.scale.setScalar(.46)
    const lamp = new THREE.SpotLight(0xfff3da, 0, 30, .17, .5, 1.5); lamp.castShadow = true
    lamp.shadow.mapSize.set(512, 512); lamp.shadow.camera.near = .35; lamp.shadow.camera.far = 30; lamp.shadow.bias = -.0008; lamp.shadow.normalBias = .03; lamp.shadow.radius = 2; lamp.shadow.autoUpdate = false; lamp.shadow.needsUpdate = true
    scene.add(person, flare, lamp, lamp.target)
    return { person, lamp, flare, power: 0, phase: i * 1.7, step: i * 2.3 }
  })
  let all = 0, pace = 1 / PACE[1][0], reach = PACE[1][1], turn = 0
  const at = v3(0, 0, 0), aim = v3(0, 0, 0), head = v3(0, 0, 0), eyes = v3(0, 1.45, 0)

  return {
    objects: people.flatMap((b) => [b.person, b.flare]),
    /** for the light in the air (air.ts) */
    beams: () => people.map((b): Beam => ({ light: b.lamp, power: b.power })),
    /** on = how much of the patrol is out, 0 to 1. A change of difficulty bends the rhythm and never makes anybody jump. */
    frame(v: View, on: number) {
      all += (on - all) * (1 - Math.exp(-5 * v.dt))
      const [period, degrees] = PACE[v.data.difficulty] ?? PACE[1], ease = 1 - Math.exp(-2.5 * v.dt), where = v.tall ? TALL : WIDE
      pace += (1 / period - pace) * ease; reach += (degrees - reach) * ease
      people.forEach((b, i) => {
        b.power += ((i < v.data.bots ? all : 0) - b.power) * (1 - Math.exp(-9 * v.dt)); const p = b.power, seen = p > .004
        b.person.visible = b.flare.visible = seen; b.lamp.intensity = 420 * p
        if (!v.paused) { b.phase += v.dt * pace * Math.PI * 2; b.step += v.dt * pace * 3.4 }
        const [x, y, z, look, height, walk] = where[i], yaw = ((look + Math.sin(b.phase) * reach * .5) * Math.PI) / 180
        at.set(x, y + Math.abs(Math.sin(b.step * 2.2)) * .018 * Math.sign(walk), z + Math.sin(b.step * .5) * walk)
        aim.set(at.x + Math.sin(yaw) * 9, height + Math.cos(b.phase * .37 + i * 1.7) * 1.3, at.z + Math.cos(yaw) * 9)
        // the body leans a little with the beam, and the lamp goes with the hands
        b.person.position.copy(at); b.person.rotation.set(Math.max(-.14, Math.min(.16, Math.atan2(at.y + eyes.y - aim.y, 9))), yaw, 0, 'YXZ')
        head.set(lens[0], lens[1], lens[2]).applyEuler(b.person.rotation).add(at)
        b.flare.position.copy(head); b.lamp.position.copy(head); b.lamp.target.position.copy(aim); b.lamp.target.updateMatrixWorld()
        b.flare.material.opacity = p * .85
      })
      // the shadow of a lamp costs one more look at the hall: a few lamps on each frame, in turns
      const out = people.filter((b) => b.power > .004)
      for (let n = v.level === 'high' ? 2 : 1; n-- && out.length;) { turn = (turn + 1) % out.length; out[turn].lamp.shadow.needsUpdate = true }
    },
    get power() { return all },
  }
}
