import * as THREE from 'three'
import { lamp, material, type Textures, type Uniforms } from './materials'
import { disposeScene, mix, rails, smooth, v3, type Key, type Kit, type Stage } from './stage'

/*
 * The end of the home page: the blue gate, rebuilt, in front of the ruined station, at night and in the rain.
 * The sign comes on, the camera comes down to the doors, the doors open, and the light of the hall runs down the wet steps.
 *
 * Everything here but the doors is lit by the bake (scene/gate.py). The light that comes out as the doors move is computed
 * below, by SPILL: a lamp just inside, seen from each point through the gap between the two leaves.
 */

const OPEN = 1.22, LEAF = 1.36, LAMP = [0, 4.6, -1.25]   // each leaf in radians and metres, and the lamp behind the doors
const WARM = 'vec3(1.,.66,.32)', COLD = 'vec3(.36,.62,.78)'

/** What the opening lets through, the ground of the set, and the light in the air. uLeaf = cosine and sine of the angle of the leaves. */
const SPILL = /* glsl */ `
  uniform float uSpill, uSign, uFlash; uniform vec2 uLeaf; uniform vec3 uMist;
  const vec3 LAMP = vec3(${LAMP.map((x) => x.toFixed(2)).join()});
  float opening(vec3 p) {
    if (uLeaf.y < .004) return 0.;
    float z = p.z + .16, tip = ${LEAF} * uLeaf.y, x = abs(p.x), far = p.z - LAMP.z, s = .012 + .012 * max(0., p.z);
    // between the leaves the point has to be on the inner side of them; further out, in sight of the lamp between their edges
    float side = z < tip ? smoothstep(.03, -.03, x - ${LEAF} * (1. - uLeaf.x * max(0., z) / tip)) : smoothstep(s, -s, x / far * (tip - .16 - LAMP.z) - ${LEAF} * (1. - uLeaf.x));
    return side * smoothstep(-s, s, (LAMP.y - p.y) / far - .32);
  }
  float ground(vec3 p) { return abs(p.x) > 5. ? 0. : p.z < 3.35 ? .9 : max(0., .9 - .15 * ceil((p.z - 3.35) / .37)); }
  // light of the lamps in the air around p: sign, two lanterns, doors
  vec3 air(vec3 p, float lamps) {
    vec3 a = vec3(p.x + .3 - clamp(p.x + .3, -3.4, 3.4), p.yz - vec2(9.63, 3.3)); float s = uSign / (.35 + dot(a, a));
    vec3 b = vec3(abs(p.x) - 5.48, p.yz - vec2(4.8, 4.97)); float l = lamps / (.25 + dot(b, b));
    vec3 c = p - LAMP; float d = opening(p) * uSpill / (2. + dot(c, c));
    return vec3(.8, .93, 1.) * s * .5 + ${WARM} * (l * .75 + d * .16);
  }`

/** Changes the shared material of the site: rain on the old stone, no stains on the new one, and the light of the doors. */
function dress(m: THREE.MeshStandardMaterial, own: Record<string, THREE.IUniform>, o: { stain: [number, number]; rough?: [number, number]; mirror?: 'floor' | 'steps'; flag?: boolean }) {
  const base = m.onBeforeCompile
  m.onBeforeCompile = (s, r) => {
    base.call(m, s, r); Object.assign(s.uniforms, own)
    if (o.flag) s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uTime;').replace('#include <begin_vertex>', `#include <begin_vertex>
      float low = 1. - uv.y; transformed += vec3(.045, 0., .07) * low * sin(uTime * 1.25 + uv.x * 5. + position.y * 1.7 + position.x * 2.) + vec3(.02) * low * sin(uTime * 2.9 + uv.x * 11.);`)
    let f = s.fragmentShader
    f = f.replace('#include <common>', `#include <common>\nuniform float uTime;\n${SPILL}
      ${o.mirror === 'steps' ? 'uniform sampler2D tReflection; uniform mat4 uReflection; uniform float uReflectionStrength;' : ''}
      vec2 cell(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
      vec2 rings(vec2 p, float f) {   // drops that hit the water
        vec2 c = floor(p * f), h = cell(c), q = fract(p * f) - .5 - (h - .5) * .5; float t = fract(uTime * (.8 + h.x * .5) + h.y), d = length(q) + 1e-4;
        return q / d * sin(clamp((d - t * .42) * 60., -3.14, 3.14)) * (1. - t) * (1. - t) * smoothstep(.5, .3, d);
      }`)
    f = f.replace('mix(vec3(.4, .38, .35), vec3(1.), smoothstep(.28, .62, stain))', `mix(vec3(${o.stain[0].toFixed(2)}), vec3(${o.stain[1].toFixed(2)}), smoothstep(.28, .62, stain))`)
    if (o.rough) f = f.replace('#include <metalnessmap_fragment>', `roughnessFactor = mix(${o.rough[0].toFixed(3)}, ${o.rough[1].toFixed(3)}, roughnessFactor);\n#include <metalnessmap_fragment>`)
    if (o.mirror) f = f.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      if (vWorld.z > 3.3) { float wet = 1. - smoothstep(.05, .4, roughnessFactor); vec2 r = rings(vWorld.xz, 3.1) + rings(vWorld.xz + 7.3, 4.7) * .8 + rings(vWorld.xz * 1.1 + 3.1, 6.9) * .5;
        normal = normalize(normal + (viewMatrix * vec4(r.x, 0., r.y, 0.)).xyz * (.05 + .16 * wet)); }`)
    f = f.replace('irradiance += (light', /* glsl */ `vec3 toLamp = LAMP - vWorld; float dl = dot(toLamp, toLamp);
      float through = vWorld.z > -.2 ? opening(vWorld) : 0.;
      vec3 spill = ${WARM} * uSpill * through * max(0., dot(normal, (viewMatrix * vec4(toLamp / sqrt(dl), 0.)).xyz)) / (1.2 + dl);
      light += spill; light += vec3(.5, .75, 1.) * uFlash * max(0., .25 + .75 * dot(normal, (viewMatrix * vec4(-.45, .75, .5, 0.)).xyz)) * step(-.5, vWorld.z);
      irradiance += (light`)
    if (o.mirror === 'steps') f = f.replace('#include <opaque_fragment>', /* glsl */ `
      vec3 wn = inverseTransformDirection(normal, viewMatrix), ray = normalize(vWorld - cameraPosition);
      if (wn.y > .5) {   // no mirror of its own: the ray goes on to the front of the building, and the mirror of the street has seen that
        vec3 rf = reflect(ray, normalize(mix(vec3(0., 1., 0.), wn, .35))); float far = min(24., (vWorld.z + .1) / max(.03, -rf.z)); vec4 r4 = uReflection * vec4(vWorld + rf * far, 1.);
        float ro = clamp(roughnessFactor, 0., 1.), gz = pow(1. - clamp(-dot(ray, wn), 0., 1.), 3.); vec2 q = clamp(r4.xy / r4.w, 0., 1.);
        outgoingLight += (textureLod(tReflection, q, 1. + ro * 6.).rgb * .6 + textureLod(tReflection, q + vec2(0., .02), 2. + ro * 6.).rgb * .4) * uReflectionStrength * mix(.05, .75, gz) * mix(1., .3, smoothstep(.1, .5, ro));
      }
      #include <opaque_fragment>`)
    // mist outside, and the bright air of the hall behind the doors
    f = f.replace('#include <fog_fragment>', /* glsl */ `
      float far_ = length(vViewPosition); vec3 cam_ = cameraPosition;
      if (vWorld.z < -.3 && abs(vWorld.x) < 5.4 && vWorld.y < 8.8) {
        float in_ = far_ * (-.3 - vWorld.z) / max(.1, cam_.z - vWorld.z), g = exp(-dot(vWorld.xy - vec2(0., 4.4), vWorld.xy - vec2(0., 4.4)) * .06);
        gl_FragColor.rgb = mix(gl_FragColor.rgb, vec3(1., .72, .42) * (.26 + .66 * g) * uHall, 1. - exp(-in_ * .045)); far_ -= in_;
      }
      gl_FragColor.rgb = mix(gl_FragColor.rgb, uMist, 1. - exp(-far_ * .0085));`).replace('uniform vec3 uMist;', 'uniform vec3 uMist; uniform float uHall;')
    s.fragmentShader = f
  }
  const key = JSON.stringify(o), was = m.customProgramCacheKey
  m.customProgramCacheKey = () => `${was.call(m)}|gate|${key}`
  return m
}

const PASS = 'varying vec3 vWorld; varying vec3 vN; varying vec3 vV; void main(){ vWorld=(modelMatrix*vec4(position,1.)).xyz; vec4 p=modelViewMatrix*vec4(position,1.); vN=normalMatrix*normal; vV=-p.xyz; gl_Position=projectionMatrix*p; }'

/** Ribbed glass with a lit room behind it. */
const GLASS = /* glsl */ `varying vec3 vWorld; varying vec3 vN; varying vec3 vV; uniform float uTime, uLamps, uPower, uGlass; uniform sampler2D tDirt;
  void main(){ vec3 v=normalize(vV); vec2 p=vWorld.xy+vWorld.zy*vec2(1.,0.); float r=p.x*46.; vec2 s=p+v.xy*.35+vec2(sin(r)*.05,0.);
    float a=texture2D(tDirt,s*vec2(.21,.13)).r, b=texture2D(tDirt,s*.6+.3).b, glow=smoothstep(.25,.85,a*.75+b*.3);
    vec3 c=mix(vec3(.34,.13,.035),vec3(1.,.62,.27),glow)*(.62+.38*pow(abs(cos(r*.5)),.6)); float f=pow(1.-abs(dot(normalize(vN),v)),3.);
    gl_FragColor=vec4(c*uPower*uGlass+vec3(.02,.035,.045)*(1.+f*2.),1.); }`

const SKY = /* glsl */ `varying vec3 vD; uniform float uTime, uStorm, uFlash; uniform sampler2D tDirt;
  void main(){ vec3 d=normalize(vD); vec2 q=d.xz/max(.16,d.y+.26);
    float a=texture2D(tDirt,q*.085+vec2(uTime*.0018,0.)).r, b=texture2D(tDirt,q*.23-vec2(uTime*.003,uTime*.0012)).r, c=smoothstep(.3,.8,a*.68+b*.42);
    float m=max(0.,dot(d,normalize(vec3(.34,.62,-1.))));
    vec3 k=mix(vec3(.012,.03,.042),vec3(.055,.115,.145),c)+vec3(.35,.62,.74)*(pow(m,9.)*.2+pow(m,70.)*.4)*(.2+c);
    k+=vec3(.5,.7,.9)*uFlash*(.25+.9*c)*smoothstep(-.1,.5,d.y); k*=mix(.55,1.,smoothstep(-.05,.35,d.y)); gl_FragColor=vec4(k*uStorm,1.); }`

/** Fog in front of the doors: walks along the ray and adds what the opening lights. */
const SHAFT = (n: number) => /* glsl */ `varying vec3 vWorld; uniform float uTime; uniform sampler2D tDirt; ${SPILL}
  void main(){
    vec3 o=cameraPosition, d=normalize(vWorld-o), lo=vec3(-6.5,-.02,-.1), hi=vec3(6.5,5.8,9.5), a=(lo-o)/d, b=(hi-o)/d, n=min(a,b), f=max(a,b);
    float t0=max(.4,max(n.x,max(n.y,n.z))), t1=min(f.x,min(f.y,f.z)); if(t1<=t0||uLeaf.y<.004) discard;
    float dt=(t1-t0)/${n.toFixed(1)}, j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+uTime*3.7), s=0.;
    for(int i=0;i<${n};i++){ vec3 p=o+d*(t0+(float(i)+j)*dt); float g=p.y-ground(p); if(g<0.) break;
      float w=texture2D(tDirt,p.xz*.09+p.y*vec2(.05,-.11)+vec2(0.,uTime*.012)).r*.9+texture2D(tDirt,p.xy*.23+vec2(p.z*.13,-uTime*.02)).b*.6;
      vec3 c=p-LAMP; s+=opening(p)*(w*w*1.3+.12)*(.55+1.3*exp(-g*1.6))/(1.6+dot(c,c))*smoothstep(9.5,6.,p.z)*dt; }
    gl_FragColor=vec4(${WARM}*s*uSpill*.019,1.); }`

const RAIN = /* glsl */ `attribute vec4 aR; uniform float uTime, uPower, uThick, uEdge; varying vec3 vC; varying vec2 vU; ${SPILL}
  void main(){ float v=8.5+aR.w*3.; vec3 p;
    if(uEdge>.5){ p=vec3(mix(-5.,3.7,aR.x), 7.15-mod(uTime*(5.+aR.w*1.5)+aR.y*41., 14.), 3.27+aR.z*.03); }
    else { vec3 box=vec3(17.,12.,17.), q=aR.xyz*box; q.y-=uTime*v; q.x-=uTime*.7; p=mod(q-cameraPosition+box*.5+vec3(0.,0.,5.),box)-box*.5-vec3(0.,0.,5.)+cameraPosition; }
    float g=ground(p), dry=(1.-uEdge)*step(p.z,3.4)*step(p.y,8.7)*step(abs(p.x),5.)+step(p.z,.05)*step(abs(p.x),7.6)*(1.-uEdge)*step(p.y,19.);
    vec3 axis=normalize(vec3(.075,1.,0.)), look=normalize(p-cameraPosition), side=normalize(cross(look,axis)); float far=distance(p,cameraPosition), L=uEdge>.5?.07+.09*aR.w:.2+.26*aR.w;
    vec3 w=p+axis*(position.y*L)+side*position.x*max(uThick*far,uEdge>.5?.0035:.0016);
    vC=(${COLD}*(.05+uFlash*.6)*(uEdge>.5?1.6:1.)+air(p,uPower)*(uEdge>.5?.65:.55))*step(g,p.y)*(1.-min(1.,dry))*smoothstep(.5,2.2,far)*(.45+.55*aR.w); vU=vec2(position.x,position.y);
    gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`

const SPLASH = /* glsl */ `attribute vec4 aR; uniform float uTime, uPower; varying vec3 vC; varying vec3 vU; ${SPILL}
  float h(float x){ return fract(sin(x*91.7)*43758.5453); }
  void main(){ float t=uTime*(1.9+aR.w)+aR.w*37., c=floor(t), k=fract(t); vec3 p=vec3(mix(-7.5,7.5,h(aR.x*17.+c)),0.,mix(3.45,12.5,pow(h(aR.y*23.+c*1.3),1.35)));
    p.y=ground(p)+.004; float far=distance(p,cameraPosition), s=(.035+.05*aR.z)*(.5+k); vec3 r=normalize(vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]));
    vC=(${COLD}*(.09+uFlash*.6)+air(p+vec3(0.,.15,0.),uPower)*1.15)*(1.-k)*smoothstep(1.,3.,far); vU=vec3(position.xy,k);
    gl_Position=projectionMatrix*viewMatrix*vec4(p+r*position.x*s+vec3(0.,(position.y+.5)*s*1.1,0.),1.); }`

export async function createGate(kit: Kit): Promise<Stage> {
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(40, 1, .1, 160)
  scene.background = new THREE.Color('#040709'); scene.fog = new THREE.FogExp2(0x0a151b, .008)   // the materials below draw their own mist
  const names: [string, number][] = [['gatepaint', 1.6], ['gatenew', 2.4], ['gateold', 2.4], ['gatepave', 4], ['gatestep', 2.4], ['gatebadge', 0], ['stone', 2.4], ['tile', 1.6], ['mahogany', 1.4], ['oak', 1.2], ['flag', 0], ['sheet', 3.7]]
  const [storm, lamps, halo, ...sets] = await Promise.all([kit.tex('/scene/gate-storm.webp', { mip: false }), kit.tex('/scene/gate-lamps.webp', { mip: false }), kit.tex('/scene/halo.webp', {}), ...names.map(([n, m]) => kit.pair(n, m))])
  const tex: Record<string, Textures> = Object.fromEntries(names.map(([n], i) => [n, sets[i]]))
  const own = { uLeaf: { value: new THREE.Vector2(1, 0) }, uSpill: { value: 0 }, uSign: { value: 0 }, uFlash: { value: 0 }, uHall: { value: 1 }, uPower: { value: 0 }, uGlass: { value: 1 }, uMist: { value: new THREE.Color('#0b171d') }, uThick: { value: .0012 } }

  type Dress = Parameters<typeof dress>[2] & { color?: number; metal?: number; rough0?: number; relief?: number; double?: boolean; coat?: boolean }
  const OLD: [number, number] = [.34, .86]
  const looks: Record<string, Dress> = {
    'stone': { stain: OLD, rough: [.32, .85] }, 'gateold': { stain: OLD, rough: [.3, .8] }, 'gatepave': { stain: [.5, .95], rough: [.02, .55], mirror: 'floor' }, 'gatestep': { stain: [.5, .95], rough: [.02, .5], mirror: 'steps' },
    'gatenew': { stain: [.9, 1], rough: [.1, .9] }, 'gatepaint': { stain: [.92, 1], rough: [.1, 1] }, 'gatebadge': { stain: [1, 1] }, 'tile': { stain: [.95, 1] }, 'mahogany': { stain: [.8, 1] }, 'oak': { stain: [.5, .9], rough: [.3, .8] },
    'flag': { stain: [.8, 1], color: 0xaab0b6, double: true, flag: true, relief: .5 }, 'sheet': { stain: [.45, .8], color: 0x9c9a92, double: true, relief: .5 },
    'brass': { stain: [.92, 1], color: 0xc49348, rough0: .26, metal: .92 }, 'gold': { stain: [1, 1], color: 0xe0ac52, rough0: .24, metal: .92 }, 'iron': { stain: [.8, 1], color: 0x2a2d30, rough0: .38, metal: .5 }, 'steel': { stain: [.6, .9], color: 0x85898c, rough0: .34, metal: .7 },
    'rust': { stain: [.6, 1], color: 0x4a3226, rough0: .7, metal: .1 }, 'leaf': { stain: [.55, 1], color: 0x2b4a2a, rough0: .38, double: true }, 'black': { stain: [1, 1], color: 0x121314, rough0: .4 }, 'white': { stain: [.5, .9], color: 0xa5a69f, rough0: .5 },
    'navy': { stain: [1, 1], color: 0x15305a, rough0: .8 }, 'beige': { stain: [.6, .9], color: 0xa8a598, rough0: .45 }, 'red': { stain: [.6, .9], color: 0x86191f, rough0: .45 },
  }
  const plain = (fragmentShader: string, extra: Partial<THREE.ShaderMaterialParameters> = {}) => (u: Uniforms) => new THREE.ShaderMaterial({ uniforms: { ...u, ...own }, vertexShader: PASS, fragmentShader, ...extra })
  const special = Object.fromEntries(Object.entries(looks).map(([n, o]) => [n, (u: Uniforms, g: THREE.BufferGeometry) => {
    const map = !!g.getAttribute('aLight'), m = material(u, { light: map ? 'map' : 'vertex', maps: map ? { storm, lamps } : undefined, tex: tex[n], color: o.color, rough: o.rough0, metal: o.metal, relief: o.relief, floor: o.mirror === 'floor' })
    if (o.double) m.side = THREE.DoubleSide
    if (o.flag) m.color.setRGB(2.2, 2.3, 2.5)   // dark cloth in weak light: without this it is only a black shape
    return dress(m, { ...own, uTime: u.uTime, tReflection: u.tReflection, uReflection: u.uReflection, uReflectionStrength: u.uReflectionStrength }, { stain: o.stain, rough: o.rough, mirror: o.mirror, flag: o.flag })
  }]))
  const set = await kit.load('gate', {
    floor: 'gatepave', unreflected: ['void'],
    special: {
      ...special, lamp: (u) => lamp(u, new THREE.Color(1, .68, .38)), warm: plain(GLASS, { side: THREE.DoubleSide }),
      window: plain('varying vec3 vWorld; uniform float uPower; uniform sampler2D tDirt; void main(){ float n=texture2D(tDirt,vWorld.xy*.3).r; gl_FragColor=vec4(mix(vec3(.5,.2,.06),vec3(1.,.55,.22),n)*uPower*1.5+.01,1.); }'),
      hall: plain('varying vec3 vWorld; uniform float uHall; uniform sampler2D tDirt; void main(){ float n=texture2D(tDirt,vWorld.xy*.12).r, y=smoothstep(2.6,7.4,vWorld.y); gl_FragColor=vec4(mix(vec3(1.,.72,.4),vec3(1.,.88,.7),y)*(1.5+1.3*n)*uHall,1.); }'),
      void: plain('varying vec3 vWorld; varying vec3 vV; uniform vec3 uMist; void main(){ gl_FragColor=vec4(mix(vec3(.003,.005,.007),uMist,1.-exp(-length(vV)*.013)),1.); }'),
      // each letter comes on by itself, not in order
      sign: plain('varying vec3 vWorld; uniform float uSign; void main(){ float i=floor((vWorld.x+4.)/7.4*10.), h=fract(sin(i*12.9898+4.)*43758.5453), on=smoothstep(h*.7,h*.7+.22,uSign); gl_FragColor=vec4(mix(vec3(.02,.024,.028),vec3(.86,.95,1.)*3.1,on),1.); }'),
      sky: (u) => new THREE.ShaderMaterial({ uniforms: { ...u, ...own }, side: THREE.DoubleSide, depthWrite: false, vertexShader: 'varying vec3 vD; void main(){ vD=position-vec3(0.,1.6,10.); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: SKY }),
    },
  })
  const { u, nodes, marks } = set
  scene.add(set.root)
  const hide: THREE.Object3D[] = [...set.unreflected]; if (set.floor) hide.push(set.floor)

  // ---- the air: rain near the camera, water off the edge of the porch, splashes, light in the fog, halos
  const add = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending } as const, shared = { ...u, ...own }
  const many = (n: number, shader: { vertexShader: string; fragmentShader: string }, extra: Record<string, THREE.IUniform> = {}) => {
    const g = new THREE.InstancedBufferGeometry(), a = new Float32Array(n * 4); for (let i = 0; i < a.length; i++) a[i] = Math.random()
    g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('aR', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = n
    const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: { ...shared, ...extra }, ...shader, ...add, side: THREE.DoubleSide })); o.frustumCulled = false; o.userData.n = n; scene.add(o); hide.push(o)
    return { o, amount: (k: number) => { g.instanceCount = Math.round(n * k) } }
  }
  const streak = 'varying vec3 vC; varying vec2 vU; void main(){ float a=smoothstep(.5,.0,abs(vU.x))*smoothstep(-.5,-.2,vU.y)*smoothstep(.5,.1,vU.y); gl_FragColor=vec4(vC*a,1.); }'
  const rain = many(2600, { vertexShader: RAIN, fragmentShader: streak }, { uEdge: { value: 0 } })
  many(150, { vertexShader: RAIN, fragmentShader: streak }, { uEdge: { value: 1 } })   // water off the edge of the porch
  const splash = many(420, { vertexShader: SPLASH, fragmentShader: /* glsl */ `varying vec3 vC; varying vec3 vU; void main(){ vec2 p=vU.xy*2.; p.y+=1.; float k=vU.z, r=length(p*vec2(1.,.8)), ring=smoothstep(.16,.0,abs(r-.25-k*.6))*smoothstep(0.,.25,p.y)*(.5+.5*sin(atan(p.y,p.x)*9.)); gl_FragColor=vec4(vC*(ring+smoothstep(.25,.0,length(p-vec2(0.,.35+k*.6)))*.6),1.); }` })
  const box = new THREE.BoxGeometry(13, 5.82, 9.6); box.translate(0, 2.89, 4.7)
  const shaftAt = (n: number) => new THREE.ShaderMaterial({ uniforms: shared, vertexShader: 'varying vec3 vWorld; void main(){ vWorld=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*vec4(vWorld,1.); }', fragmentShader: SHAFT(n), ...add, side: THREE.BackSide, depthTest: false })
  const shaft = new THREE.Mesh(box, shaftAt(14)); shaft.renderOrder = 5; scene.add(shaft); hide.push(shaft)
  const [lx, ly, lz] = marks.lantern
  const halos = ([[-lx, ly, lz, 3.4, 0], [lx, ly, lz, 3.4, 0], [marks.sign[0], marks.sign[1], 3.5, 9.5, 1], [0, 3, .6, 6.5, 2]] as const).map(([x, y, z, s, kind]) => {
    const m = new THREE.SpriteMaterial({ map: halo, color: kind === 1 ? new THREE.Color(.5, .66, .78) : new THREE.Color(1, .6, .28), ...add, opacity: 0 }), o = new THREE.Sprite(m)
    o.position.set(x, y, z); o.scale.set(s, kind === 1 ? s * .42 : s, 1); scene.add(o); hide.push(o)
    return { m, kind }
  })

  // reflections of brass and paint: the street itself, with every lamp on
  u.uWave.value = 1; u.uLamps.value = 1.4; own.uPower.value = own.uSign.value = 1; hide.forEach((o) => { o.visible = false })
  scene.environment = kit.environment(scene, v3(0, 2.6, 6.4)); scene.environmentIntensity = 1; hide.forEach((o) => { o.visible = true })

  // ---- cameras
  const S = v3(-.3, 9.2, 3), D = v3(0, 3.2, 0), E = v3(0, 2.95, 0)
  const WIDE: Key[] = [
    [0, v3(-3.1, 1.15, 13.6), S, .57, .47, 38], [.28, v3(-2.5, 1.25, 13.1), v3(-.3, 8.7, 3), .56, .48, 39], [.44, v3(-.5, 1.55, 11.2), D, .5, .5, 40],
    [.52, v3(0, 1.65, 9.5), v3(0, 3.0, 0), .5, .5, 38], [.8, v3(-.25, 1.62, 9.3), E, .64, .5, 36], [1, v3(-.45, 1.6, 9.7), E, .7, .5, 36],
  ]
  const TALL: Key[] = [
    [0, v3(-2.4, 1.2, 15.5), S, .5, .42, 58], [.28, v3(-2, 1.3, 15), v3(-.3, 8.6, 3), .5, .43, 58], [.44, v3(-.3, 1.6, 13.4), D, .5, .46, 54],
    [.52, v3(0, 1.65, 11.4), v3(0, 3.1, 0), .5, .44, 52], [.8, v3(0, 1.65, 12), E, .5, .3, 54], [1, v3(0, 1.65, 12.4), E, .5, .26, 54],
  ]
  const track = rails(cam)
  let flash = 0, next = 5, level = ''

  return {
    scene, camera: cam,
    frame(v) {
      const on = smooth(.12, .27, v.p), open = smooth(.45, .8, v.p), end = smooth(.72, .95, v.p)
      // the heavy leaves start slowly, and settle
      const a = OPEN * (open < 1 ? open * open * (3 - 2 * open) * .35 + open * .65 : 1); nodes.leafL.rotation.y = -a; nodes.leafR.rotation.y = a; own.uLeaf.value.set(Math.cos(a), Math.sin(a))
      own.uSpill.value = 46 * smooth(0, .3, open) * mix(1, 1.12, end)
      if (!v.paused && v.t > next) { next = v.t + 9 + Math.random() * 8; flash = 1 }
      flash = v.paused ? 0 : flash * Math.exp(-3.2 * v.dt)
      own.uFlash.value = .1 * Math.min(flash, (1 - flash) * 5) * (1 - open)
      own.uSign.value = smooth(.17, .28, v.p); own.uPower.value = on; own.uHall.value = mix(.72, 1.05, open); own.uGlass.value = mix(1.7, 1.35, open)
      u.uTime.value = v.t; u.uWave.value = on; u.uLamps.value = 1.5; u.uStorm.value = mix(1.5, 1.15, on); u.uReflectionStrength.value = 1
      own.uMist.value.setRGB(.0085, .0185, .025).lerp(new THREE.Color(.02, .019, .0165), open * .7)
      own.uThick.value = 1.15 / v.h * (cam.fov / 40)
      halos.forEach(({ m, kind }) => { m.opacity = kind === 0 ? .36 * on : kind === 1 ? .34 * own.uSign.value : .2 * smooth(.2, 1, open) })
      if (level !== v.level) { level = v.level; const k = v.level === 'high' ? 1 : .6; rain.amount(k); splash.amount(k); (shaft.material as THREE.Material).dispose(); shaft.material = shaftAt(v.level === 'high' ? 18 : 9) }
      shaft.visible = open > 0
      track(v.tall ? TALL : WIDE, v, mix(1.3, .7, open))
      kit.mirror.render(scene, cam, u, hide)
      return { sat: mix(.86, .98, open), left: v.tall ? 0 : .78 * end, base: v.tall ? .92 * end : .1, black: 0, grain: mix(.065, .045, open), bloom: mix(.75, .62, open), lid: 1, cold: mix(.9, .25, open), duel: 0 }
    },
    dispose: () => disposeScene(scene),
  }
}
