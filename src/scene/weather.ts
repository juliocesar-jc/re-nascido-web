import * as THREE from 'three'
import type { Uniforms } from './materials'

/*
 * Rain that comes in through the open roof. A drop has no colour of its own: it is a thin lens that shows the light behind it.
 * So the streaks are one pixel wide, almost invisible in front of a wall, and only catch light when the moon is behind them.
 */

/** Where the roof is open: x from and to, z from and to. `raised`: from this z towards the back the floor is .6 m higher. */
const HOLE = [-4.5, 4.4, -18.4, -2.4], RAISED = -5.5

const RAIN = /* glsl */ `attribute vec4 aR; uniform float uTime, uStorm, uThick; varying vec3 vC; varying vec2 vU;
  void main(){
    float big=step(.93,aR.w), v=mix(9.+aR.w*3.,6.5,big); vec3 p=vec3(mix(${HOLE[0].toFixed(1)},${HOLE[1].toFixed(1)},aR.x),0.,mix(${HOLE[2].toFixed(1)},${HOLE[3].toFixed(1)},aR.z));
    p.y=13.6-mod(uTime*v+aR.y*47.,14.); p.x+=(13.6-p.y)*.05;
    vec3 axis=normalize(vec3(-.05,1.,0.)), look=normalize(p-cameraPosition), side=normalize(cross(look,axis)); float far=distance(p,cameraPosition), L=mix(.34+.34*aR.w,.05,big);
    vec3 w=p+axis*(position.y*L)+side*position.x*max(uThick*far,mix(.0011,.0024,big));
    float behind=pow(max(0.,dot(look,normalize(vec3(.26,.46,-.85)))),4.), ground=p.z<${RAISED.toFixed(1)}?.6:0.;
    vC=vec3(.40,.66,.80)*(.016+.105*behind)*uStorm*step(ground,p.y)*smoothstep(1.,3.2,far)*(.35+.65*aR.x*aR.w+.6*big); vU=position.xy;
    gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`
const STREAK = 'varying vec3 vC; varying vec2 vU; void main(){ float a=smoothstep(.5,.0,abs(vU.x))*smoothstep(-.5,-.1,vU.y)*smoothstep(.5,.25,vU.y); gl_FragColor=vec4(vC*a,1.); }'

/** Crown of water where a drop lands, and the ring that runs on the floor after it. */
const SPLASH = /* glsl */ `attribute vec4 aR; uniform float uTime, uStorm; varying vec3 vC; varying vec3 vU;
  float h(float x){ return fract(sin(x*91.7)*43758.5453); }
  void main(){ float t=uTime*(1.7+aR.w)+aR.w*37., c=floor(t), k=fract(t); vec3 p=vec3(mix(${HOLE[0].toFixed(1)},${HOLE[1].toFixed(1)},h(aR.x*17.+c)),0.,mix(-10.2,${HOLE[3].toFixed(1)},h(aR.y*23.+c*1.3)));
    p.y=(p.z<${RAISED.toFixed(1)}?.6:abs(p.x)>3.?max(0.,(-1.6-p.z)/3.9*.6):0.)+.004; float far=distance(p,cameraPosition), s=(.03+.05*aR.z)*(.5+k); vec3 r=normalize(vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]));
    vC=vec3(.42,.68,.82)*.13*uStorm*(1.-k)*smoothstep(1.,3.,far); vU=vec3(position.xy,k);
    gl_Position=projectionMatrix*viewMatrix*vec4(p+r*position.x*s+vec3(0.,(position.y+.5)*s,0.),1.); }`
const CROWN = 'varying vec3 vC; varying vec3 vU; void main(){ vec2 p=vU.xy*2.; p.y+=1.; float k=vU.z, r=length(p*vec2(1.,.8)), ring=smoothstep(.15,.0,abs(r-.25-k*.6))*smoothstep(0.,.25,p.y)*(.5+.5*sin(atan(p.y,p.x)*9.)); gl_FragColor=vec4(vC*(ring+smoothstep(.22,.0,length(p-vec2(0.,.35+k*.6)))*.6),1.); }'

/** n copies of one small quad, each with four random numbers of its own. */
export function many(n: number, vertexShader: string, fragmentShader: string, uniforms: Record<string, THREE.IUniform>, blending: THREE.Blending = THREE.AdditiveBlending) {
  const g = new THREE.InstancedBufferGeometry(), a = new Float32Array(n * 4); for (let i = 0; i < a.length; i++) a[i] = Math.random()
  g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('aR', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = n
  const o = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader, transparent: true, depthWrite: false, blending, side: THREE.DoubleSide })); o.frustumCulled = false
  return { o, amount: (k: number) => { g.instanceCount = Math.round(n * k) } }
}

export function rainfall(u: Uniforms) {
  const thick = { value: .001 }, drops = many(2400, RAIN, STREAK, { ...u, uThick: thick }), splashes = many(260, SPLASH, CROWN, { ...u })
  return {
    objects: [drops.o, splashes.o],
    /** h = height of the window in pixels: a streak is never wider than about one of them. */
    frame(h: number, fov: number, amount: number) { thick.value = 1.05 / h * (fov / 38) * .69; drops.amount(amount); splashes.amount(amount) },
  }
}

// ---------------------------------------------------------------- what still burns
const FLAME = /* glsl */ `varying vec2 vU; varying float vS; uniform float uTime; uniform sampler2D tDirt;
  // value noise made here: the dirt texture is too coarse, and its lumps made flames that looked cut out of paper
  float h2(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
  float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1.,0.)),f.x),mix(h2(i+vec2(0.,1.)),h2(i+vec2(1.,1.)),f.x),f.y); }
  float fb(vec2 p){ float a=.5, s=0.; for(int i=0;i<4;i++){ s+=a*vn(p); p=p*2.03+vec2(1.7,9.2); a*=.5; } return s; }
  void main(){
    float t=uTime*1.15+vS*17., y=vU.y+.5; vec2 q=vec2(vU.x*3.1+vS*5.,y*2.1);
    // the air drags the flame: slow swirls bend it as a whole, quick ones tear its tips
    float sway=(fb(vec2(vS*3.,y*1.7-t*.8))-.47)*y*2.1, w=fb(q*.9+vec2(0.,-t*1.25)), n=fb(vec2(q.x+w*1.35+sway*2.,q.y*1.05-t*1.9)+w*.5);
    float x=vU.x+sway*.4+(w-.47)*.34*y, wide=.47*pow(max(1.-y,0.),.95)*smoothstep(-.1,.12,y)+.03;
    // heat: full in the body, eaten by the noise more and more towards the tip and the edge
    float body=1.-smoothstep(0.,1.,abs(x)/wide), heat=body*.95+n*1.9-.92-y*.62;
    heat*=smoothstep(0.,.09,y)*smoothstep(1.,.72,y)*smoothstep(.5,.38,abs(vU.x)); heat=clamp(heat,0.,1.);
    float a=smoothstep(.02,.42,heat), thin=smoothstep(.16,.78,fb(vec2(q.x*2.8+w*2.6,q.y*1.9-t*2.7)));
    // deep red at the edge, orange, yellow, and almost white where it is thick; a little blue at the root
    vec3 k=mix(vec3(.62,.07,.01),vec3(1.,.31,.045),smoothstep(.04,.34,heat)); k=mix(k,vec3(1.,.62,.17),smoothstep(.3,.62,heat)); k=mix(k,vec3(1.,.86,.52),smoothstep(.62,1.,heat));
    k+=vec3(.02,.05,.2)*smoothstep(.16,.02,y)*body;
    // where it is thin it is not grey: only the red of the hot gas is left
    gl_FragColor=vec4(k*a*(vec3(.3,.075,.012)*(1.-thin)+thin*(.95+.95*heat)),1.); }`
const SMOKE = /* glsl */ `attribute vec4 aR; uniform float uTime, uHigh; uniform vec3 uFoot; varying vec2 vU; varying float vK, vS;
  void main(){ float k=fract(uTime*.035*(.8+aR.w*.4)+aR.y); vK=k; vS=aR.x; vU=position.xy; float s=mix(.7,3.4,pow(k,.7));
    vec3 p=uFoot+vec3((aR.x-.5)*.5-k*k*1.7+sin(uTime*.2+aR.x*20.)*.18*k,k*uHigh,(aR.z-.5)*.6);
    vec3 r=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]), up=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]); float a=aR.w*6.28+uTime*.05*(aR.x-.5); vec2 q=mat2(cos(a),-sin(a),sin(a),cos(a))*position.xy;
    gl_Position=projectionMatrix*viewMatrix*vec4(p+(r*q.x+up*q.y)*s,1.); }`
const PUFF = /* glsl */ `varying vec2 vU; varying float vK, vS; uniform sampler2D tDirt; uniform float uTime, uStorm;
  void main(){ float d=length(vU)*2., n=texture2D(tDirt,vU*.35+vS*3.+vec2(0.,-uTime*.008)).r, a=smoothstep(1.,.15,d)*smoothstep(.25,.75,n)*smoothstep(0.,.12,vK)*smoothstep(1.,.45,vK)*.34;
    // lit from below by the fire, and by the moon once it is up in the open
    vec3 c=mix(vec3(.16,.06,.02),vec3(.045,.07,.085)*uStorm,smoothstep(.02,.3,vK))*(.6+n); gl_FragColor=vec4(c,a); }`
const EMBER = /* glsl */ `attribute vec4 aR; uniform float uTime, uThick; uniform vec3 uFoot; varying vec2 vU; varying float vA;
  void main(){ float k=fract(uTime*(.1+aR.w*.12)+aR.y); vec3 p=uFoot+vec3((aR.x-.5)*1.1+sin(uTime*.9+aR.x*40.)*.35*k-k*.8,k*(1.6+aR.z*2.6),(aR.z-.5)*.9+cos(uTime*.7+aR.y*30.)*.3*k);
    vA=smoothstep(0.,.06,k)*smoothstep(1.,.35,k)*(.55+.45*sin(uTime*3.+aR.x*60.)); vU=position.xy; vec4 v=viewMatrix*vec4(p,1.); v.xy+=position.xy*max(.018,uThick*3.2*-v.z); gl_Position=projectionMatrix*v; }`

/** feet = [x, y, z, size] of each flame, smoke = [x, y, z, height] of the column. */
export function burning(u: Uniforms, feet: number[][], smoke?: number[]) {
  const objects: THREE.Object3D[] = [], thick = { value: .001 }
  for (const [x, y, z, s] of feet) for (let i = 0; i < 3; i++) {
    // three crossed sheets that turn with the camera around the vertical
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({
      uniforms: { ...u, uAt: { value: new THREE.Vector4(x + (i - 1) * s * .42, y, z + (i % 2) * .08, s * [.8, 1.15, .7][i]) }, uSeed: { value: i * .37 + x } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      vertexShader: 'varying vec2 vU; varying float vS; uniform vec4 uAt; uniform float uSeed; void main(){ vU=position.xy; vS=uSeed; vec3 r=normalize(vec3(viewMatrix[0][0],0.,viewMatrix[2][0])); gl_Position=projectionMatrix*viewMatrix*vec4(uAt.xyz+r*position.x*uAt.w+vec3(0.,(position.y+.5)*uAt.w*1.7,0.),1.); }', fragmentShader: FLAME,
    })); m.frustumCulled = false; m.renderOrder = 2; objects.push(m)
  }
  if (smoke) {
    const foot = { value: new THREE.Vector3(smoke[0], smoke[1], smoke[2]) }, s = many(26, SMOKE, PUFF, { ...u, uFoot: foot, uHigh: { value: smoke[3] } }, THREE.NormalBlending); s.o.renderOrder = 1; objects.push(s.o)
  }
  if (feet[0]) objects.push(many(46, EMBER, 'varying vec2 vU; varying float vA; void main(){ float d=length(vU)*2.; gl_FragColor=vec4(vec3(1.,.42,.1)*3.*smoothstep(1.,.1,d)*max(0.,vA),1.); }', { ...u, uThick: thick, uFoot: { value: new THREE.Vector3(feet[0][0], feet[0][1], feet[0][2]) } }).o)
  return { objects, frame(h: number, fov: number) { thick.value = 1.05 / h * (fov / 38) * .69 } }
}
