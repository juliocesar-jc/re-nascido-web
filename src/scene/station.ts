import * as THREE from 'three'
import gsap from 'gsap'
import { beam } from './materials'
import { createPatrol } from './patrol'
import { disposeScene, dustCloud, flashlight, mix, rails, smooth, v3, type Key, type Kit, type Stage, type View } from './stage'
import { burning, rainfall } from './weather'

/*
 * The ruined hall. Two acts:
 *   walk    title, the server that was shut down, the bots in the arches, the computer of the front desk
 *   medals  the plate of the statue takes the three medals, and the passage opens
 */

const SKY = /* glsl */ `
  varying vec3 vD; uniform float uTime, uStorm; uniform sampler2D tDirt;
  void main(){
    vec3 d=normalize(vD); vec2 q=d.xz/max(.18,d.y+.32);
    float a=texture2D(tDirt,q*.11+vec2(uTime*.0016,0.)).r, b=texture2D(tDirt,q*.27-vec2(uTime*.0024,uTime*.001)).r, c=smoothstep(.28,.78,a*.65+b*.45);
    float m=max(0.,dot(d,normalize(vec3(-.3,.34,-1.))));
    vec3 k=mix(vec3(.018,.045,.062),vec3(.07,.15,.19),c)+vec3(.35,.62,.72)*(pow(m,14.)*.32+pow(m,90.)*.75)*(.35+.9*c);
    k*=mix(.5,1.,smoothstep(-.05,.3,d.y)); gl_FragColor=vec4(k*uStorm*1.15,1.);
  }`

export async function createStation(kit: Kit): Promise<Stage> {
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(31, 1, .05, 140)
  const cold = new THREE.Color('#0c1a20'), warm = new THREE.Color('#1a1510'), fog = new THREE.FogExp2(cold.getHex(), .0125)
  scene.background = new THREE.Color('#05090b'); scene.fog = fog
  const screenMap = await kit.tex('/scene/screen.webp', { color: true })
  const glow = { value: 0 }, screenOn = { value: 1 }
  const set = await kit.load('station', {
    unreflected: ['sky', 'fog'],
    special: {
      sky: (u) => new THREE.ShaderMaterial({ uniforms: u, side: THREE.DoubleSide, depthWrite: false, vertexShader: 'varying vec3 vD; void main(){ vD=position-vec3(0.,1.7,-2.); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: SKY }),
      screen: () => { const m = new THREE.MeshBasicMaterial({ map: screenMap }); m.color.setRGB(1.1, 1.15, 1.25); m.userData.on = screenOn; return m },
      // the bottom of the passage: steps that go down to a light far below, with mist over them
      fog: (u) => new THREE.ShaderMaterial({ uniforms: { ...u, uGlow: glow }, side: THREE.DoubleSide, vertexShader: 'varying vec3 vP; void main(){ vP=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: /* glsl */ `varying vec3 vP; uniform float uGlow, uTime; uniform sampler2D tDirt; void main(){
        float d=clamp((.95-vP.y)/2.7,0.,1.), s=vP.y/mix(.21,.1,d), f=fract(s), n=texture2D(tDirt,vec2(vP.x*.5,floor(s)*.137)).r;
        float tread=smoothstep(.0,.06,f)*smoothstep(.34,.2,f), riser=.16+.22*n, side=smoothstep(.62,.3,abs(vP.x));
        float mist=texture2D(tDirt,vP.xy*vec2(.35,.22)+vec2(uTime*.01,-uTime*.017)).r*texture2D(tDirt,vP.xy*.7+vec2(-uTime*.013,uTime*.01)).b;
        vec3 k=vec3(1.,.6,.28)*(mix(riser,1.,tread)*d*d*1.5+mist*d*1.1+pow(d,6.)*1.6); gl_FragColor=vec4(k*uGlow*side,1.); }` }),
    },
  })
  const { u, nodes, marks } = set
  scene.add(set.root)
  const unlit = new Set<THREE.Object3D>(set.unreflected), hide = [...set.unreflected]
  if (set.floor) hide.push(set.floor)

  // ---- moonlight through the open roof, in slices that face the camera
  const sun = v3(6.8, -13.8, 15.5).normalize().multiplyScalar(19), fp: number[] = [], fu: number[] = [], fi: number[] = []
  for (let i = 0; i < 15; i++) {
    const z = -18.5 + i * .78, w = 3.9 - Math.abs(i - 7) * .17, k = fp.length / 3
    for (const [a, s] of [[0, 0], [0, 1], [1, 1], [1, 0]]) { fp.push((s - .5) * 2 * w - .2 + sun.x * a, 13 + sun.y * a, z + sun.z * a); fu.push(a, s) }
    fi.push(k, k + 1, k + 2, k, k + 2, k + 3)
  }
  const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.Float32BufferAttribute(fp, 3)); fg.setAttribute('uv', new THREE.Float32BufferAttribute(fu, 2)); fg.setIndex(fi)
  const beams = new THREE.Mesh(fg, beam(u)); beams.frustumCulled = false

  // ---- weather, and what still burns where the helicopter came in
  const rain = rainfall(u), fire = burning(u, [marks.fire1, marks.fire2, marks.fire3].filter(Boolean), marks.smoke)
  const dust = dustCloud(u, 320, [-6, 6, .3, 8.5, -14, 7])
  scene.add(beams, dust.points, ...rain.objects, ...fire.objects); hide.push(beams, dust.points, ...rain.objects, ...fire.objects)

  // ---- each bot is a person with a flashlight in the galleries
  if (nodes.bot) nodes.bot.visible = false
  const patrol = await createPatrol(kit, scene, nodes.bot, marks.botlamp ? marks.botlamp.map((x, i) => x - marks.bot[i]) : [0, 1.45, .4])
  hide.push(...patrol.objects)
  // the building stops their light: everything solid throws a shadow and takes one
  set.root.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && m.material instanceof THREE.MeshStandardMaterial) { m.receiveShadow = true; m.castShadow = m !== set.floor && !unlit.has(m) } })

  // ---- live lights. Their number never changes, or every material would be compiled again
  const torch = flashlight(scene, cam)
  const fill = new THREE.PointLight(0xffa860, 0, 7, 2); fill.position.set(0, 2.5, -.4)          // front of the desk
  const near = new THREE.PointLight(0xffc48a, 0, 4.5, 2), rim = new THREE.PointLight(0x8fd8f0, 0, 6, 2); near.position.set(-1.1, 3.35, -8.7); rim.position.set(1.7, 3.6, -9.2)
  scene.add(fill, near, rim)

  // reflections of the metals come from the room itself, lit
  u.uWave.value = 1; u.uLamps.value = 1.6; hide.forEach((o) => { o.visible = false })
  scene.environment = kit.environment(scene, v3(0, 3.2, -4)); scene.environmentIntensity = 1; hide.forEach((o) => { o.visible = true })

  // ---- cameras
  const T = v3(marks.terminal[0], marks.terminal[1], marks.terminal[2]), TA = -.11, TN = v3(Math.sin(TA), .05, Math.cos(TA))
  const END = T.clone().addScaledVector(TN, 1.25).add(v3(.16, .08, 0))   // close to the monitor, where the change to the desk takes over
  const WIDE: Key[] = [
    [0, v3(0, 1.7, 10.8), v3(0, 1.7, -20), .64, .66, 31], [.24, v3(-1.1, 1.7, 8.4), v3(.2, 2.9, -14), .64, .62, 32], [.43, v3(-3.5, 1.65, 5.4), v3(3.3, 5.1, -9), .62, .56, 38],
    [.66, v3(-2.7, 1.62, 4.1), v3(3.3, 5.1, -9), .62, .56, 38], [.8, v3(-1.7, 1.75, 5.2), v3(.1, 2.35, -8), .62, .5, 34], [1, END, T, .54, .5, 32],
  ]
  const TALL: Key[] = [
    [0, v3(0, 1.7, 12.2), v3(0, 1.7, -20), .5, .56, 50], [.24, v3(-.4, 1.7, 8.6), v3(0, 3.4, -14), .5, .46, 50], [.43, v3(-1.2, 1.65, 4.6), v3(1.2, 5.4, -14), .5, .34, 54],
    [.66, v3(-.8, 1.62, 3.6), v3(1.2, 5.4, -14), .5, .34, 54], [.8, v3(-.7, 1.7, 5.4), v3(0, 2.6, -8), .5, .42, 50], [1, END, T, .5, .5, 44],
  ]
  const PL = v3(0, 2.33, -10.13)
  const MW: Key[] = [
    [0, v3(-2.6, 2.1, -4.6), v3(.1, 6.3, -12.2), .6, .46, 48], [.09, v3(-2.2, 2.9, -5.1), v3(.1, 5.7, -12.2), .62, .48, 46], [.22, v3(-.75, 4.35, -7.75), PL, .69, .5, 33], [.67, v3(.35, 4.45, -7.8), PL, .69, .5, 32],
    [.82, v3(0, 2.15, -6.9), v3(0, 1.25, -10.4), .69, .52, 38], [1, v3(0, 1.3, -9.7), v3(0, .5, -11.9), .5, .5, 46],
  ]
  const MT: Key[] = [
    [0, v3(-1.4, 2.2, -4.6), v3(0, 6.2, -12.2), .5, .4, 60], [.09, v3(-1.2, 2.9, -5.2), v3(0, 5.6, -12.2), .5, .4, 60], [.22, v3(-.4, 4.5, -7.6), PL, .5, .3, 56], [.67, v3(.3, 4.5, -7.6), PL, .5, .3, 55],
    [.82, v3(0, 1.75, -6.6), v3(0, 1.55, -10.4), .5, .42, 54], [1, v3(0, 1.3, -9.7), v3(0, .5, -11.9), .5, .5, 60],
  ]
  const track = rails(cam)

  // ---- opening: the lid opens on the dark, the flashlight finds the statue, and the lamps come on
  const intro = { lid: 0, torch: 0, aim: 0, wave: 0 }
  const opening = gsap.timeline({ paused: true })
    .to(intro, { lid: 1, duration: 1.7, ease: 'power3.inOut' }, .1).to(intro, { torch: 1, duration: .5, ease: 'power2.out' }, .7)
    .to(intro, { aim: 1, duration: 1.9, ease: 'power2.inOut' }, .8).to(intro, { wave: 1, duration: 2.1, ease: 'power1.inOut' }, 2)
  if (scrollY > innerHeight * .2 || performance.now() > 9000) opening.progress(1)

  let shown = 0
  const medals = ['lion', 'unicorn', 'maiden'].map((n) => ({ g: nodes[n], home: nodes[n].position.clone() })), slab = nodes.passage, slabY = slab.position.y

  function walk(v: View) {
    if (!v.paused || shown < 1) opening.time(Math.max(opening.time(), v.t))
    if (v.p > .03 && opening.progress() < 1) opening.time(opening.time() + v.dt * 3)
    // The light tells the story: it goes out when the text says that the official server was shut down, and comes back
    // when RE:NASCIDO starts one. It moves along the hall and never flickers.
    const power = 1 - smooth(.08, .17, v.p) * (1 - smooth(.7, .79, v.p)), lit = intro.wave * power, bot = smooth(.35, .45, v.p) * (1 - smooth(.68, .75, v.p))
    u.uWave.value = lit; u.uLamps.value = 2.3; u.uStorm.value = mix(1.25, 1.55, 1 - lit); glow.value = 0
    fog.color.copy(cold).lerp(warm, lit * .35)
    patrol.frame(v, bot)
    track(v.tall ? TALL : WIDE, v, 1 - .6 * smooth(.86, 1, v.p))
    if (intro.aim < 1) { v.lx = mix(-.9, .32, intro.aim); v.ly = mix(.7, -.12, intro.aim) }
    torch(260 * intro.torch * (1 - lit * .75) * (1 - smooth(.76, .84, v.p)), v)
    fill.position.set(0, 2.5, -.4); fill.intensity = 95 * lit; near.intensity = rim.intensity = 0
    medals.forEach((m) => { m.g.visible = false }); slab.position.y = slabY
    const text = smooth(.06, .16, v.p) * (1 - smooth(.88, .96, v.p)), home = 1 - smooth(.05, .14, v.p)
    return { sat: mix(.92, .8, text), left: v.tall ? 0 : .5 * Math.max(home * intro.wave, text * 1.55), base: v.tall ? .9 : .16, black: 0, grain: .06, bloom: .75, lid: intro.lid, cold: 1 - lit * .5, duel: .85 }
  }

  // The plate leans: this is the way out of it, and the way up its slope.
  const X = v3(1, 0, 0), lean = marks.lion[3], OUT = v3(0, 0, 1).applyAxisAngle(X, lean), UP = v3(0, 1, 0).applyAxisAngle(X, lean)
  const from = v3(0, 0, 0), over = v3(0, 0, 0), bend = v3(0, 0, 0), spin = new THREE.Quaternion(), tip = new THREE.Quaternion()
  /** Where each medal enters: beside, above and below the frame, in units of half a frame. */
  const DOORS = [[1, .3], [.45, 1], [1, -.7]]
  /**
   * The medals come one by one from outside of the frame, close to the camera, turn in the air, stop over their sockets
   * and drop. Returns how hard one of them is hitting the plate right now.
   */
  function fly(v: View) {
    const near = .8, half = Math.tan((cam.fov * Math.PI) / 360) * near, wide = half * cam.aspect; let knock = 0
    medals.forEach((m, i) => {
      const k = Math.min(1, Math.max(0, (v.p - .2 - i * .13) / .17)), a = Math.min(1, k / .76), e = 1 - (1 - a) ** 3, drop = smooth(.8, .97, k) ** 2
      m.g.visible = k > 0
      if (!m.g.visible) return
      // just outside of the frame, whatever its shape: the medal is .17 m from its centre to its rim
      const [x, y] = DOORS[i], nx = x === 1 ? 1.06 + .17 / wide : x, ny = y === 1 ? 1.06 + .17 / half : y
      from.set(nx, ny, .5).unproject(cam).sub(cam.position).normalize(); from.multiplyScalar(near / from.dot(cam.getWorldDirection(bend))).add(cam.position)
      over.copy(m.home).addScaledVector(OUT, .15).addScaledVector(UP, .012); bend.copy(over).addScaledVector(OUT, .55).lerp(from, .25)
      const b = 1 - e; m.g.position.set(0, 0, 0).addScaledVector(from, b * b).addScaledVector(bend, 2 * b * e).addScaledVector(over, e * e).lerp(m.home, drop)
      spin.setFromAxisAngle(UP, (i % 2 ? -1 : 1) * Math.PI * 3 * (1 - e) + Math.sin(a * Math.PI) * .25); tip.setFromAxisAngle(X, (1 - e) * (i === 1 ? 1 : -.8)); m.g.quaternion.copy(tip).multiply(spin)
      knock = Math.max(knock, Math.exp(-(((k - .97) / .05) ** 2)))
    })
    return knock
  }

  function plate(v: View) {
    opening.progress(1); u.uWave.value = 1; u.uLamps.value = 1.4; u.uStorm.value = 1.35; patrol.frame(v, 0)
    const open = smooth(.68, .84, v.p)
    slab.position.y = slabY - open * 1.55; glow.value = open * (1 + .06 * Math.sin(v.t * 1.3))
    track(v.tall ? MT : MW, v, .6 * (1 - smooth(.8, 1, v.p)))
    const knock = fly(v)
    torch(30 * (1 - open), v); fill.position.set(.9, 3.7, -7.9); fill.intensity = 9 * smooth(.02, .14, v.p) * (1 - open * .35) + 7 * knock;   // warm, on the brass of the plate
     near.position.set(...(open < .5 ? [-1.1, 3.35, -8.7] : [0, -.4, -12.4]) as [number, number, number]); near.intensity = open < .5 ? 9 * smooth(.05, .2, v.p) * (1 - smooth(0, .5, open)) : 16 * smooth(.5, 1, open); rim.intensity = 6 * smooth(.05, .2, v.p) * (1 - open * .9)
    fog.color.copy(cold).lerp(warm, open * .4)
    return { sat: .92, left: v.tall ? 0 : .8 * (1 - smooth(.93, .985, v.p)), base: v.tall ? .9 : .1, black: 0, grain: .06, bloom: .8, lid: 1, cold: .7 - open * .4, duel: .75 }
  }

  return {
    scene, camera: cam,
    frame(v) {
      u.uTime.value = v.t; u.uReflectionStrength.value = 1; dust.scale((v.h / 720) * (v.level === 'high' ? 1.4 : 1)); rain.frame(v.h, cam.fov, v.level === 'high' ? 1 : .6); fire.frame(v.h, cam.fov); shown++
      const g = v.act === 'medals' ? plate(v) : walk(v)
      kit.mirror.render(scene, cam, u, hide)
      return g
    },
    beams: () => ({ list: patrol.beams(), dirt: u.tDirt.value }),
    dispose: () => { opening.kill(); disposeScene(scene) },
  }
}
