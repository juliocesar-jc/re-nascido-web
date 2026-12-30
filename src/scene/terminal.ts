import * as THREE from 'three'
import { cone, material, type Uniforms } from './materials'
import { disposeScene, dustCloud, mix, smooth, v3, type Kit, type Stage, type View } from './stage'
import { SHOTS } from './terminal-spots'

/*
 * The computer of the front desk, close up. The scroll turns the camera around it, the lamp comes on, the tube warms up
 * and shows the launcher. Then the page chooses a detail and sends it here as numbers (see Explore.tsx):
 *   exploreOn 0..1 how close the camera is, exploreX exploreY exploreW exploreH the part of the capture that matters,
 *   exploreShot the capture, exploreLift how much the camera backs off between two details
 */

const RAD = Math.PI / 180
/** Glass of the monitor, as built by scene/terminal.py: centre of the frame, lean, width and height. */
const FRAME = v3(0, .3395, .055), LEAN = -.045, GLASS = [.338, .2535]
/** Picture on the tube, 4:3, and where the launcher's window shows the capture in it. */
const PW = 2048, PH = 1536, CLIENT = [26, 118, 1996, 1123]
/** Lit part of the web panoramas: how much of the sphere they keep around the horizon. */
const BAND = .36

/** One value along the scroll through its keys, without overshoot and without stopping at each key. */
function channel(x: number[], y: number[]) {
  const n = x.length, d = x.slice(1).map((v, i) => (y[i + 1] - y[i]) / (v - x[i]))
  const m = x.map((_, i) => (i === 0 || i === n - 1 || d[i - 1] * d[i] <= 0 ? 0 : (2 * d[i - 1] * d[i]) / (d[i - 1] + d[i])))
  return (p: number) => {
    const t = Math.min(x[n - 1], Math.max(x[0], p)); let i = 0
    while (i < n - 2 && t > x[i + 1]) i++
    const h = x[i + 1] - x[i], k = (t - x[i]) / h, k2 = k * k, k3 = k2 * k
    return y[i] * (2 * k3 - 3 * k2 + 1) + h * m[i] * (k3 - 2 * k2 + k) + y[i + 1] * (3 * k2 - 2 * k3) + h * m[i + 1] * (k3 - k2)
  }
}
/** Orbit around the computer. Each key: p, angle from the front, radius, height, target x y z, frame centre x y, field of view. */
function orbit(keys: number[][]) {
  const c = keys[0].slice(1).map((_, k) => channel(keys.map((q) => q[0]), keys.map((q) => q[k + 1])))
  return (p: number) => c.map((f) => f(p))
}
const WIDE = orbit([
  [0, 158, 1.78, .66, 0, .22, 0, .64, .53, 30], [.18, 122, 1.72, .56, .05, .21, 0, .62, .53, 30], [.36, 62, 1.62, .47, .06, .22, .04, .6, .52, 29],
  [.5, 14, 1.52, .43, .0, .235, .06, .6, .5, 28], [.62, -13, 1.5, .42, .0, .245, .06, .665, .5, 28], [1, -8, 1.4, .4, .0, .25, .06, .665, .5, 28],
])
const TALL = orbit([
  [0, 158, 2.1, .74, 0, .2, 0, .5, .4, 40], [.18, 122, 2.05, .62, .0, .2, 0, .5, .4, 40], [.36, 62, 1.95, .52, 0, .21, .04, .5, .4, 40],
  [.5, 14, 1.85, .48, 0, .22, .06, .5, .37, 40], [.62, -11, 1.72, .46, 0, .25, .06, .5, .3, 40], [1, -7, 1.62, .45, 0, .255, .06, .5, .3, 40],
])

/** A desktop of 1998, drawn by hand: chunky window with the launcher in it. The capture itself goes on top in the shader. */
export function drawDesktop(c: CanvasRenderingContext2D, ui: string) {
  const bevel = (x: number, y: number, w: number, h: number, face: string, up = true, t = 4) => {
    c.fillStyle = face; c.fillRect(x, y, w, h)
    const [a, b] = up ? ['#dcd7c9', '#3b3a37'] : ['#4a4844', '#dcd7c9']
    c.fillStyle = a; c.fillRect(x, y, w, t); c.fillRect(x, y, t, h); c.fillStyle = b; c.fillRect(x, y + h - t, w, t); c.fillRect(x + w - t, y, t, h)
  }
  const FACE = '#a8a396', g = c.createLinearGradient(0, 0, 0, PH)
  g.addColorStop(0, '#1d2f33'); g.addColorStop(1, '#16252a'); c.fillStyle = g; c.fillRect(0, 0, PW, PH)
  c.fillStyle = 'rgb(255 255 255 / .028)'; for (let y = 0; y < PH; y += 8) for (let x = (y / 8) % 2 ? 4 : 0; x < PW; x += 8) c.fillRect(x, y, 4, 4)
  // the window: frame, title bar, three buttons, sunken border around the launcher
  const [X, Y, W, H] = CLIENT
  bevel(X - 16, Y - 88, W + 32, H + 104, FACE, true, 5)
  const t = c.createLinearGradient(X, 0, X + W, 0); t.addColorStop(0, '#122c4a'); t.addColorStop(1, '#4b7295'); c.fillStyle = t; c.fillRect(X - 6, Y - 78, W + 12, 66)
  c.fillStyle = '#c6002b'; c.fillRect(X + 6, Y - 67, 44, 44); c.strokeStyle = '#fff'; c.lineWidth = 5; c.lineJoin = 'round'; c.beginPath(); for (const [i, [a, b]] of [[10, 24], [18, 24], [22, 10], [28, 36], [32, 24], [40, 24]].entries()) c[i ? 'lineTo' : 'moveTo'](X + 4 + a, Y - 68 + b); c.stroke()
  c.fillStyle = '#f2efe6'; c.font = `500 42px ${ui}, sans-serif`; c.textBaseline = 'middle'; c.fillText('RE:NASCIDO', X + 66, Y - 43)
  for (let i = 0; i < 3; i++) {
    const x = X + W - 58 - (2 - i) * 58 - (i < 2 ? 8 : 0), y = Y - 70; bevel(x, y, 52, 50, FACE); c.strokeStyle = '#17181a'; c.lineWidth = 6; c.beginPath()
    if (i === 0) { c.moveTo(x + 13, y + 35); c.lineTo(x + 33, y + 35) } else if (i === 1) { c.rect(x + 13, y + 13, 25, 22); c.moveTo(x + 13, y + 17); c.lineTo(x + 38, y + 17) } else { c.moveTo(x + 15, y + 14); c.lineTo(x + 37, y + 35); c.moveTo(x + 37, y + 14); c.lineTo(x + 15, y + 35) }
    c.stroke()
  }
  bevel(X - 6, Y - 6, W + 12, H + 12, '#000', false, 6); c.fillStyle = '#000'; c.fillRect(X, Y, W, H)
  // task bar, and two icons on the strip of desktop that is left
  bevel(0, PH - 104, PW, 110, FACE); bevel(56, PH - 88, 74, 64, FACE)
  c.save(); c.translate(93, PH - 56); c.fillStyle = '#16314f'; c.beginPath(); for (let i = 0; i < 16; i++) { const r = i % 2 ? 9 : 24, a = (i * Math.PI) / 8; c[i ? 'lineTo' : 'moveTo'](r * Math.sin(a), -r * Math.cos(a)) } c.fill(); c.restore()
  bevel(150, PH - 88, 420, 64, '#c2bdb0', false); c.fillStyle = '#c6002b'; c.fillRect(168, PH - 72, 32, 32); c.fillStyle = '#17181a'; c.font = `500 36px ${ui}, sans-serif`; c.fillText('RE:NASCIDO', 216, PH - 55)
  bevel(PW - 250, PH - 88, 194, 64, FACE, false); c.textAlign = 'center'; c.fillText('19:98', PW - 153, PH - 55); c.textAlign = 'left'
  const folder = (x: number, y: number) => { c.fillStyle = '#8c7434'; c.fillRect(x, y, 40, 14); c.fillStyle = '#c9ab58'; c.fillRect(x, y + 10, 92, 58); c.fillStyle = '#e2c876'; c.fillRect(x, y + 10, 92, 7); c.fillStyle = '#5c4b20'; c.fillRect(x, y + 64, 92, 5) }
  const pc = (x: number, y: number) => { bevel(x, y, 84, 58, FACE); c.fillStyle = '#16314f'; c.fillRect(x + 11, y + 10, 62, 36); bevel(x - 6, y + 60, 96, 16, FACE, true, 3) }
  pc(92, 1316); folder(236, 1322)
}

const SCREEN = /* glsl */ `
  varying vec2 vUv; varying vec3 vN, vP;
  uniform sampler2D tFrame, tA, tB, tLamps; uniform float uMix, uOn, uGain, uFocus, uNear, uLit, uTime, uSharp; uniform vec4 uArea; uniform vec3 uLamp;
  const vec4 C = vec4(${CLIENT[0] / PW}, ${1 - (CLIENT[1] + CLIENT[3]) / PH}, ${CLIENT[2] / PW}, ${CLIENT[3] / PH});
  // bicubic in five reads: small text stays crisp when the camera is close
  vec3 crisp(sampler2D t, vec2 uv, float k){
    vec3 soft=texture2D(t,uv).rgb; if(k<=0.) return soft;
    const vec2 S=vec2(2560.,1440.); vec2 p=uv*S, c=floor(p-.5)+.5, f=p-c;
    vec2 w0=f*(-.5+f*(1.-.5*f)), w1=1.+f*f*(-2.5+1.5*f), w2=f*(.5+f*(2.-1.5*f)), w3=f*f*(-.5+.5*f), w=w1+w2, a=(c-1.)/S, b=(c+w2/w)/S, d=(c+2.)/S;
    vec4 r=vec4(0.);
    r+=vec4(textureLod(t,vec2(b.x,a.y),0.).rgb,1.)*w.x*w0.y; r+=vec4(textureLod(t,vec2(a.x,b.y),0.).rgb,1.)*w0.x*w.y; r+=vec4(textureLod(t,b,0.).rgb,1.)*w.x*w.y;
    r+=vec4(textureLod(t,vec2(d.x,b.y),0.).rgb,1.)*w3.x*w.y; r+=vec4(textureLod(t,vec2(b.x,d.y),0.).rgb,1.)*w.x*w3.y;
    return mix(soft,max(r.rgb/r.a,0.),k);
  }
  void main(){
    // the tube: the picture swells a little, and opens from the middle while it warms up
    vec2 q=vUv-.5; q*=1.+dot(q,q)*.03; float open=smoothstep(.12,.55,uOn); vec2 z=q/vec2(mix(.7,1.,open),mix(.02,1.,open)); vec2 uv=z+.5;
    vec2 e=abs(z)-vec2(.5-.03,.5-.04); float inside=1.-smoothstep(-.004,.004,length(max(e,0.))-.03+min(max(e.x,e.y),0.));
    vec3 k=texture2D(tFrame,uv).rgb; vec2 l=(uv-C.xy)/C.zw;
    float in1=step(0.,l.x)*step(l.x,1.)*step(0.,l.y)*step(l.y,1.);
    vec2 lc=clamp(l,0.,1.); vec3 shot=mix(crisp(tA,lc,uSharp),crisp(tB,lc,uSharp),smoothstep(.25,.75,uMix)); shot*=1.-.28*sin(uMix*3.14159);
    k=mix(k*(1.-.35*uNear),shot,in1);
    // the detail that was chosen stays lit, the rest steps back
    vec2 f=max(uArea.xy-l,l-uArea.zw); float out1=smoothstep(0.,.05,max(f.x*1.78,f.y)); k*=1.-.62*uFocus*mix(1.,out1,in1);
    // lines of the tube: they fade when they would be finer than the pixels of the visitor
    float lines=uv.y*540., fine=1.-smoothstep(.22,.5,fwidth(lines)); k*=1.-fine*.13*(.5+.5*cos(lines*6.28318));
    float d=dot(q,q); k*=1.-d*.55; k*=1.+.012*sin(uv.y*5.-uTime*1.1);
    float warm=smoothstep(.42,1.,uOn); k=k*warm+vec3(.10,.13,.15)*smoothstep(0.,.35,uOn)*(1.-warm)*(1.-1.4*d);
    k=(k*uGain+vec3(.006,.008,.0095)*uOn)*inside;
    // what the glass reflects: the hall, and the lamp beside it
    vec3 n=normalize(vN), v=normalize(vP-cameraPosition), r=reflect(v,n); float fr=.035+.6*pow(1.-max(0.,dot(-v,n)),5.);
    vec2 h=vec2(atan(r.z,r.x)*.15915494+.5,(asin(clamp(r.y,-1.,1.))*.31830989)/${BAND}+.5); vec3 room=texture2D(tLamps,clamp(h,0.,1.)).rgb; room*=room;
    vec3 toLamp=normalize(uLamp-vP); float s=max(0.,dot(r,toLamp));
    k+=fr*uLit*(room*2.2+vec3(1.,.62,.3)*(pow(s,900.)*30.+pow(s,60.)*.8))*(1.-.75*uNear);
    k+=vec3(.0022,.0028,.0032);
    gl_FragColor=vec4(k,1.);
  }`

export async function createTerminal(kit: Kit): Promise<Stage> {
  const { gl } = kit, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(28, 1, .04, 30), trash: THREE.Texture[] = []
  const lang = document.documentElement.lang.slice(0, 2), file = (n: string) => `/screens/${n}-${lang}.webp`
  const ui = getComputedStyle(document.documentElement).getPropertyValue('--f-saira').trim() || 'sans-serif'
  const pic = document.createElement('canvas'); pic.width = PW; pic.height = PH
  await document.fonts.load(`500 40px ${ui.split(',')[0]}`).catch(() => {})
  drawDesktop(pic.getContext('2d')!, ui)
  const frame = new THREE.CanvasTexture(pic); frame.colorSpace = THREE.SRGBColorSpace; frame.anisotropy = 8; trash.push(frame)

  const [menu, hallStorm, hallLamps, storm, lamps, plastic, dark, print, wood] = await Promise.all([
    kit.tex(file('menu'), { color: true }), kit.tex('/scene/terminal-hall-storm.webp', { mip: false }), kit.tex('/scene/terminal-hall-lamps.webp', { mip: false }), kit.tex('/scene/terminal-storm.webp', { mip: false }), kit.tex('/scene/terminal-lamps.webp', { mip: false }),
    kit.pair('plastic', .32), kit.pair('plasticdark', .32), kit.pair('print', 0), kit.pair('mahogany', 1.4),
  ])
  for (const t of [hallStorm, hallLamps]) { t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true }

  const lit = { value: 0 }, s = {
    tFrame: { value: frame as THREE.Texture }, tA: { value: menu }, tB: { value: menu }, tLamps: { value: hallLamps }, uMix: { value: 0 }, uOn: { value: 0 }, uGain: { value: 1.6 }, uFocus: { value: 0 }, uNear: { value: 0 }, uLit: lit, uTime: { value: 0 }, uSharp: { value: 0 },
    uArea: { value: new THREE.Vector4(0, 0, 1, 1) }, uLamp: { value: v3(0, 0, 0) },
  }
  /** Same materials as the hall, with stains the size of a desk, and metal that also shines where the baked light is weak. */
  const near = (u: Uniforms, g: THREE.BufferGeometry, o: Omit<Parameters<typeof material>[1], 'light' | 'maps'>, shine = 0) => {
    const map = !!g.attributes.aLight, m = material(u, { ...o, light: map ? 'map' : 'vertex', maps: map ? { storm, lamps } : undefined }), before = m.onBeforeCompile, key = m.customProgramCacheKey()
    m.onBeforeCompile = (p, r) => {
      before.call(m, p, r); p.uniforms.uShine = { value: shine }
      p.fragmentShader = `uniform float uShine;\n${p.fragmentShader}`.replace('vWorld.xz * .055 + vWorld.y * vec2(.043, .061)', 'vWorld.xz * .9 + vWorld.y * vec2(.8, 1.1) + .37').replace('vec3(.4, .38, .35), vec3(1.)', 'vec3(.74, .71, .66), vec3(1.)')
        .replace('radiance *= clamp(dot(light, vec3(.6)), 0., 1.4)', 'radiance *= clamp(dot(light, vec3(.6)) + uShine, 0., 1.4)')
    }
    m.customProgramCacheKey = () => `${key}|near`
    return m
  }
  const plain = (color: number, rough: number, metal = 0, shine = 0) => (u: Uniforms, g: THREE.BufferGeometry) => near(u, g, { color, rough, metal }, shine)
  const light = (r: number, g: number, b: number) => () => { const m = new THREE.MeshBasicMaterial(); m.userData.full = new THREE.Color(r, g, b); return m }
  const set = await kit.load('terminal', {
    floor: 'top', unreflected: ['trim'],
    special: {
      case: (u, g) => near(u, g, { tex: plastic, relief: .5 }), case2: (u, g) => near(u, g, { tex: dark, relief: .5 }), decal: (u, g) => near(u, g, { tex: print, relief: .6 }), top: (u, g) => near(u, g, { tex: wood, floor: true, relief: .8 }), trim: (u, g) => near(u, g, { tex: wood, relief: .8 }, .05),
      rubber: plain(0x1b1b1c, .6), enamel: plain(0xcfcabf, .25), ceramic: plain(0xbdb7a8, .2), manila: plain(0xae9668, .85), coffee: plain(0x140a06, .08), brass: plain(0xc4934c, .26, .92, .22), gold: plain(0xd6a650, .26, .9, .1), steel: plain(0x9a9c9e, .34, .75, .05),
      lamp: light(9, 5.2, 2.3), led: light(.25, 2.6, .7), amber: light(2.8, 1.3, .2),
      screen: () => new THREE.ShaderMaterial({ uniforms: s, vertexShader: 'varying vec2 vUv; varying vec3 vN, vP; void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=mat3(modelMatrix)*normal; gl_Position=projectionMatrix*viewMatrix*w; }', fragmentShader: SCREEN }),
    },
  })
  const { u, marks } = set
  scene.add(set.root); s.uLamp.value.fromArray(marks.lamp)
  const bulbs: THREE.MeshBasicMaterial[] = [], leds: THREE.MeshBasicMaterial[] = []
  set.root.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshBasicMaterial | undefined; if (m?.userData?.full) (m.userData.full.r > 8 ? bulbs : leds).push(m) })

  // ---- the ruined hall around the desk, out of focus
  const dome = new THREE.Mesh(new THREE.SphereGeometry(9, 32, 20), new THREE.ShaderMaterial({
    side: THREE.DoubleSide, depthWrite: false, uniforms: { tStorm: { value: hallStorm }, tLamps: { value: hallLamps }, uA: { value: 1 }, uB: { value: 1 } },
    vertexShader: 'varying vec3 vP; void main(){ vP=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }',
    fragmentShader: `varying vec3 vP; uniform sampler2D tStorm, tLamps; uniform float uA, uB;
      void main(){ vec3 d=normalize(vP-cameraPosition); float y=(asin(clamp(d.y,-1.,1.))*.31830989)/${BAND}+.5; float x=atan(d.z,d.x)*.15915494+.5; vec2 c=vec2(x,clamp(y,.004,.996)); vec2 gx=vec2(0.);
        vec3 a=textureGrad(tStorm,c,gx,gx).rgb, b=textureGrad(tLamps,c,gx,gx).rgb; float edge=smoothstep(-.35,.12,y)*smoothstep(1.5,.9,y); gl_FragColor=vec4((a*a*uA+b*b*uB)*edge,1.); }`,
  })); dome.renderOrder = -1; dome.frustumCulled = false
  const du = dome.material.uniforms as Record<string, { value: number }>
  // what metal and polish reflect: the same hall, with the lamp where it really is
  const env = new THREE.Scene(), ball = new THREE.Mesh(new THREE.SphereGeometry(.42, 16, 12), new THREE.MeshBasicMaterial()); ball.material.color.setRGB(16, 9, 4); ball.position.fromArray(marks.lamp).sub(v3(0, .15, .1)).normalize().multiplyScalar(3)
  env.add(dome, ball); du.uA.value = .9; du.uB.value = 1.7; scene.environment = kit.environment(env, v3(0, 0, 0)); ball.geometry.dispose(); ball.material.dispose()
  scene.add(dome)

  // ---- light of the tube on the keys, haze and dust under the lamp
  const tube = new THREE.PointLight(0xbfd4ff, 0, 1.5, 2); tube.position.set(0, .3, .3); scene.add(tube)
  // it starts at the mouth of the shade and goes where the shade looks
  const cg = new THREE.CylinderGeometry(.071, .34, .46, 48, 1, true); cg.translate(0, -.262, 0)
  const haze = { value: 0 }, beam = new THREE.Mesh(cg, cone(u, haze, new THREE.Color(1, .7, .4))); beam.position.fromArray(marks.lamp); beam.quaternion.setFromUnitVectors(v3(0, -1, 0), v3(0, 0, 0).fromArray(marks.aim ?? [.3, -.8, -.5])); scene.add(beam)
  const dust = dustCloud(u, 90, [-.9, 1, .02, .85, -.7, .8]); scene.add(dust.points)
  const hide: THREE.Object3D[] = [...set.unreflected, beam, dust.points]; if (set.floor) hide.push(set.floor)

  // ---- captures: read ahead, one at a time, so that a choice never waits
  const shots: (THREE.Texture | undefined)[] = [menu]
  let next = 0, now = 0
  void (async () => { for (let i = 1; i < SHOTS.length && !kit.signal.aborted; i++) { const t = await kit.tex(file(SHOTS[i]), { color: true }).catch(() => undefined); if (kit.signal.aborted) return; if (t) gl.initTexture(t); shots[i] = t } })()

  const pos = v3(0, 0, 0), at = v3(0, 0, 0), a = v3(0, 0, 0), b = v3(0, 0, 0), lean = new THREE.Matrix4().makeRotationX(LEAN).setPosition(FRAME), out = v3(0, -Math.sin(LEAN), Math.cos(LEAN))
  /** Point of the capture (0 to 1 from the top left) on the glass, in the world. */
  const onGlass = (x: number, y: number, o: THREE.Vector3) => o.set(((CLIENT[0] + x * CLIENT[2]) / PW - .5) * GLASS[0], (.5 - (CLIENT[1] + y * CLIENT[3]) / PH) * GLASS[1], .006).applyMatrix4(lean)

  function camera(v: View, on: number) {
    const [angle, r, h, tx, ty, tz, cx, cy, fov] = (v.tall ? TALL : WIDE)(v.p), t = Math.tan((fov * RAD) / 2) * 2, ratio = v.w / v.h, sway = (1 - on * .72) * (v.tall ? .4 : 1), still = v.paused ? 0 : 1
    // a narrow window: go back until the monitor fits
    const back = v.tall ? Math.max(1, .5 / ratio / 1.02) : Math.max(1, 1.5 / ratio)
    a.set(Math.sin(angle * RAD) * r * back, h * (1 + (back - 1) * .5), Math.cos(angle * RAD) * r * back); b.set(tx, ty, tz)
    let fx = cx, fy = cy
    if (on > 0) {
      const d = v.data, w = d.exploreW ?? 1, ah = d.exploreH ?? 1, room = v.tall ? [.94, .4] : [.54, .74]
      const dist = Math.max((w * GLASS[0] * .975) / (t * ratio * room[0]), (ah * GLASS[1] * .731) / (t * room[1])) * (1 + .16 * (d.exploreLift ?? 0)) + .02
      onGlass(d.exploreX ?? .5, d.exploreY ?? .5, at)
      pos.copy(at).addScaledVector(out, dist); pos.x -= dist * (v.tall ? .03 : .13); pos.y += dist * .05
      a.lerp(pos, on); b.lerp(at, on); fx = mix(cx, v.tall ? .5 : .665, on); fy = mix(cy, v.tall ? .3 : .5, on)
    }
    cam.position.copy(a); cam.position.x += (-v.mx * .07 + Math.sin(v.t * .5) * .006 * still) * sway * r * .6; cam.position.y += (v.my * .04 + Math.sin(v.t * .64 + 1) * .005 * still) * sway * r * .6
    cam.lookAt(b); cam.fov = fov; cam.aspect = ratio; cam.setViewOffset(v.w, v.h, -(fx - .5) * v.w, -(fy - .5) * v.h, v.w, v.h); cam.updateMatrixWorld()
  }

  return {
    scene, camera: cam,
    frame(v) {
      const lampOn = smooth(.05, .2, v.p), tubeOn = smooth(.4, .58, v.p), on = (v.data.exploreOn ?? 0) * smooth(.52, .62, v.p), tall = v.tall
      u.uTime.value = s.uTime.value = v.t; u.uWave.value = 1; u.uStorm.value = mix(1.5, .95, lampOn); u.uLamps.value = lampOn * 1.12; lit.value = lampOn
      du.uA.value = mix(.75, .5, lampOn); du.uB.value = lampOn * 1.5; scene.environmentIntensity = mix(.25, 1, lampOn); u.uReflectionStrength.value = 1.15; haze.value = lampOn * .11; dust.scale((v.h / 720) * .55)
      for (const m of bulbs) m.color.copy(m.userData.full).multiplyScalar(Math.max(.004, lampOn))
      for (const m of leds) m.color.copy(m.userData.full).multiplyScalar(.06 + .94 * smooth(.36, .42, v.p))

      // one soft change at a time, never quicker than half a second: at most a small dip of light
      const want = tubeOn > .5 ? Math.round(v.data.exploreShot ?? 0) : now
      if (s.uMix.value === 0 && want !== now && shots[want]) { next = want; s.tB.value = shots[next]!; s.uMix.value = 1e-4 }
      if (s.uMix.value > 0) { s.uMix.value = Math.min(1, s.uMix.value + v.dt / .55); if (s.uMix.value === 1) { now = next; s.tA.value = s.tB.value; s.uMix.value = 0 } }

      s.uOn.value = tubeOn; s.uNear.value = on; s.uFocus.value = on * (1 - (v.data.exploreLift ?? 0) * .6); s.uGain.value = mix(1.75, 2.1, on); s.uSharp.value = on
      const d = v.data, x = d.exploreX ?? .5, y = d.exploreY ?? .5, w = (d.exploreW ?? 1) / 2, h = (d.exploreH ?? 1) / 2; s.uArea.value.set(x - w, 1 - y - h, x + w, 1 - y + h)
      tube.intensity = tubeOn * .16
      camera(v, on); kit.mirror.render(scene, cam, u, hide)
      const words = 1 - smooth(.24, .32, v.p) + smooth(.56, .64, v.p)
      return { sat: .9, left: tall ? 0 : .8 * words, base: tall ? .92 * words : .12, black: 0, grain: .05, bloom: mix(.62, .3, on), lid: 1, cold: 1 - lampOn * .55, duel: 0 }
    },
    dispose() { disposeScene(scene); trash.forEach((x) => x.dispose()) },
  }
}
