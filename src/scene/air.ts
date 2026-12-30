import * as THREE from 'three'
import { BlendFunction, Effect, EffectAttribute } from 'postprocessing'

/** A flashlight whose light is seen in the air. `power` from 0 to 1. */
export interface Beam { light: THREE.SpotLight; power: number }
export const BEAMS = 5

/*
 * Dust lit by the flashlights. For every pixel, the ray of the camera walks through the cone of each lamp and asks the shadow
 * map of that lamp, at every step, whether the light gets there. It stops at the surface that the camera sees. So a beam ends
 * where it hits something, and a column in the way cuts it.
 */
const each = <T>(f: (i: number) => T) => Array.from({ length: BEAMS }, (_, i) => f(i))

export class Air extends Effect {
  constructor() {
    const v = () => new THREE.Vector3()
    super('Air', /* glsl */ `
      uniform mat4 uBack; uniform vec3 uEye; uniform float uOn, uStep, uCone; uniform vec3 uAt[${BEAMS}], uAim[${BEAMS}]; uniform float uPower[${BEAMS}]; uniform mat4 uShade[${BEAMS}]; uniform sampler2D uDirt;
      ${each((i) => `uniform highp sampler2DShadow uMap${i};`).join(' ')}
      float beamThrough(highp sampler2DShadow map, mat4 shade, vec3 at, vec3 aim, float power, vec3 ray, float far, float j){
        // where the ray goes into the cone and out of it
        vec3 o=uEye-at; float k=uCone*uCone, da=dot(ray,aim), oa=dot(o,aim), a=da*da-k, b=2.*(da*oa-dot(ray,o)*k), c=oa*oa-dot(o,o)*k, q=b*b-4.*a*c; if(q<=0.) return 0.;
        q=sqrt(q); float t0=(-b-q)/(2.*a), t1=(-b+q)/(2.*a), lo=min(t0,t1), hi=max(t0,t1); if(a>0.){ if(da>0.) { lo=hi; hi=60.; } else { hi=lo; lo=0.; } }
        lo=max(lo,.05); hi=min(hi,far); if(hi<=lo||dot(uEye+ray*(lo+hi)*.5-at,aim)<0.) return 0.;
        float len=(hi-lo)/uStep, s=0.;
        for(float i=0.;i<uStep;i++){ vec3 p=uEye+ray*(lo+(i+j)*len), l=p-at; float d=length(l), edge=smoothstep(uCone,mix(uCone,1.,.55),dot(l,aim)/d);
          vec4 m=shade*vec4(p,1.); float lit=texture(map,vec3(m.xy/m.w,m.z/m.w-.0015));
          s+=lit*edge*(.35+1.1*textureLod(uDirt,p.xz*.11+p.y*vec2(.07,-.09)+vec2(time*.006,0.),2.).r)/(.55+d*d*.11)*smoothstep(26.,12.,d); }
        // dust throws most of the light forward: a beam that comes towards the visitor is brighter
        float g=da; return s*len*power*(.55+.9*pow(max(0.,-g),3.));
      }
      void mainImage(const in vec4 inputColor, const in vec2 uv, const in float depth, out vec4 outputColor){
        vec3 k=inputColor.rgb;
        if(uOn>.5){ vec4 h=uBack*vec4(vec3(uv,depth)*2.-1.,1.); vec3 ray=h.xyz/h.w-uEye; float far=length(ray); ray/=far; float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+floor(time*60.)*.61803399), s=0.;
          ${each((i) => `if(uPower[${i}]>.004) s+=beamThrough(uMap${i},uShade[${i}],uAt[${i}],uAim[${i}],uPower[${i}],ray,far,j);`).join(' ')}
          k+=vec3(1.,.93,.78)*s*.085; }
        outputColor=vec4(k,inputColor.a); }`, {
      blendFunction: BlendFunction.NORMAL, attributes: EffectAttribute.DEPTH,
      uniforms: new Map<string, THREE.Uniform<unknown>>([
        ['uBack', new THREE.Uniform(new THREE.Matrix4())], ['uEye', new THREE.Uniform(v())], ['uOn', new THREE.Uniform(0)], ['uStep', new THREE.Uniform(14)], ['uCone', new THREE.Uniform(.98)], ['uDirt', new THREE.Uniform(null)],
        ['uAt', new THREE.Uniform(each(v))], ['uAim', new THREE.Uniform(each(v))], ['uPower', new THREE.Uniform(each(() => 0))], ['uShade', new THREE.Uniform(each(() => new THREE.Matrix4()))],
        ...each((i) => [`uMap${i}`, new THREE.Uniform(null)] as [string, THREE.Uniform<unknown>]),
      ]),
    })
  }
  private at<T>(n: string) { return this.uniforms.get(n) as THREE.Uniform<T> }

  /** Called right after the set was drawn, or with no beams when there is nothing to light. */
  show(beams: Beam[] | undefined, cam: THREE.PerspectiveCamera, dirt: THREE.Texture | null, steps: number) {
    const on = beams?.some((b) => b.power > .004 && b.light.shadow.map); this.at<number>('uOn').value = on ? 1 : 0
    if (!on) return
    this.at<THREE.Matrix4>('uBack').value.copy(cam.matrixWorld).multiply(cam.projectionMatrixInverse); this.at<THREE.Vector3>('uEye').value.setFromMatrixPosition(cam.matrixWorld)
    this.at<number>('uStep').value = steps; this.at<THREE.Texture | null>('uDirt').value = dirt; this.at<number>('uCone').value = Math.cos(beams![0].light.angle)
    beams!.forEach(({ light, power }, i) => {
      const map = light.shadow.map?.depthTexture ?? null; this.at<THREE.Texture | null>(`uMap${i}`).value = map; this.at<number[]>('uPower').value[i] = map ? power : 0
      this.at<THREE.Vector3[]>('uAt').value[i].copy(light.position); this.at<THREE.Vector3[]>('uAim').value[i].copy(light.target.position).sub(light.position).normalize(); this.at<THREE.Matrix4[]>('uShade').value[i].copy(light.shadow.matrix)
    })
  }
}
