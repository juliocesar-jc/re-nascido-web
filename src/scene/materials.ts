import * as THREE from 'three'

/** Values every material of the hall shares. Changing one here changes the whole room. */
export function uniforms() {
  return {
    uTop: { value: new THREE.Vector2(1, 1) },
    uStorm: { value: 1 },
    uLamps: { value: 1 },
    /** 0 to 1: the power comes back from the front doors to the back wall. */
    uWave: { value: 0 },
    uTime: { value: 0 },
    tDirt: { value: null as THREE.Texture | null },
    tReflection: { value: null as THREE.Texture | null },
    uReflection: { value: new THREE.Matrix4() },
    uReflectionStrength: { value: 0 },
  }
}
export type Uniforms = ReturnType<typeof uniforms>

export const WAVE = /* glsl */ `
  float wave(float z) { return smoothstep(0., 1., (uWave * 1.6 - (10. - z) / 30.) / .45); }`

const VERT_DECL = /* glsl */ `
  varying vec3 vWorld;
  #ifdef LIGHT_MAP
    attribute vec2 aLight; varying vec2 vLight;
  #endif
  #ifdef LIGHT_VERTEX
    attribute vec3 aStorm; attribute vec3 aLamps; varying vec3 vStorm; varying vec3 vLamps;
  #endif`

const FRAG_DECL = /* glsl */ `
  varying vec3 vWorld;
  uniform vec2 uTop; uniform float uStorm, uLamps, uWave;
  uniform sampler2D tDirt;
  #ifdef LIGHT_MAP
    varying vec2 vLight; uniform sampler2D tStorm, tLamps;
  #endif
  #ifdef LIGHT_VERTEX
    varying vec3 vStorm; varying vec3 vLamps;
  #endif
  #ifdef FLOOR
    uniform sampler2D tReflection; uniform mat4 uReflection; uniform float uReflectionStrength;
  #endif
  ${WAVE}`

export interface Textures { color: THREE.Texture; nr: THREE.Texture; metres: number }

export function material(u: Uniforms, o: {
  light: 'map' | 'vertex'
  maps?: { storm: THREE.Texture; lamps: THREE.Texture }
  tex?: Textures; color?: THREE.ColorRepresentation; rough?: number; metal?: number; floor?: boolean; relief?: number
}) {
  const m = new THREE.MeshStandardMaterial({ color: o.color ?? 0xffffff, roughness: o.rough ?? 1, metalness: o.metal ?? 0 })
  if (o.tex) {
    m.map = o.tex.color
    m.normalMap = m.roughnessMap = o.tex.nr
    m.normalScale.setScalar(o.relief ?? 1)
  }
  m.defines = { ...m.defines, [o.light === 'map' ? 'LIGHT_MAP' : 'LIGHT_VERTEX']: '', ...(o.floor ? { FLOOR: '' } : {}) }
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u)
    if (o.maps) { s.uniforms.tStorm = { value: o.maps.storm }; s.uniforms.tLamps = { value: o.maps.lamps } }
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\n${VERT_DECL}`)
      .replace('#include <project_vertex>', /* glsl */ `#include <project_vertex>
        vWorld = (modelMatrix * vec4(transformed, 1.)).xyz;
        #ifdef LIGHT_MAP
          vLight = aLight;
        #endif
        #ifdef LIGHT_VERTEX
          vStorm = aStorm * aStorm; vLamps = aLamps * aLamps;
        #endif`)
    let f = s.fragmentShader.replace('#include <common>', `#include <common>\n${FRAG_DECL}`)
    // large stains in world space, so that no wall looks tiled
    f = f.replace('#include <map_fragment>', /* glsl */ `#include <map_fragment>
      float stain = texture2D(tDirt, vWorld.xz * .055 + vWorld.y * vec2(.043, .061)).r;
      diffuseColor.rgb *= mix(vec3(.4, .38, .35), vec3(1.), smoothstep(.28, .62, stain));`)
    // one texture holds the relief (red, green) and the roughness (blue)
    f = f.replace('#include <roughnessmap_fragment>', THREE.ShaderChunk.roughnessmap_fragment.replace('texelRoughness.g', 'texelRoughness.b'))
    f = f.replace('#include <normal_fragment_maps>', THREE.ShaderChunk.normal_fragment_maps.replace(
      'vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;',
      'vec3 mapN; mapN.xy = texture2D( normalMap, vNormalMapUv ).xy * 2.0 - 1.0; mapN.z = sqrt(max(.05, 1. - dot(mapN.xy, mapN.xy)));',
    ))
    f = f.replace('#include <lights_fragment_maps>', /* glsl */ `#include <lights_fragment_maps>
      #ifdef LIGHT_MAP
        vec3 lightA = texture2D(tStorm, vLight).rgb; lightA *= lightA;
        vec3 lightB = texture2D(tLamps, vLight).rgb; lightB *= lightB;
      #else
        vec3 lightA = vStorm; vec3 lightB = vLamps;
      #endif
      vec3 light = lightA * uTop.x * uStorm + lightB * uTop.y * uLamps * wave(vWorld.z);
      // the baked light has no relief: let the bumps shade it a little
      float relief = clamp(.55 + .45 * dot(normal, normalize(vNormal)) * 1.0 + dot(normal - normalize(vNormal), vec3(.25, .9, .2)) * .9, .2, 1.6);
      irradiance += (light + vec3(.011, .0125, .015)) * PI * relief;
      #ifdef USE_ENVMAP
        iblIrradiance = vec3(0.);
        radiance *= clamp(dot(light, vec3(.6)), 0., 1.4);
      #endif`)
    if (o.floor) {
      f = f.replace('#include <opaque_fragment>', /* glsl */ `
        vec4 r4 = uReflection * vec4(vWorld, 1.);
        vec2 ruv = r4.xy / r4.w + (normal.xy - normalize(vNormal).xy) * .05;
        float rough = clamp(roughnessFactor, 0., 1.);
        vec3 refl = textureLod(tReflection, ruv, rough * 6.).rgb * .5
          + textureLod(tReflection, ruv + vec2(0., .012) * rough, rough * 7.).rgb * .3 + textureLod(tReflection, ruv - vec2(0., .02) * rough, rough * 7.5).rgb * .2;
        float graz = pow(1. - clamp(dot(normalize(vViewPosition), normal), 0., 1.), 4.);
        outgoingLight += refl * uReflectionStrength * mix(.1, 1., graz) * mix(1., .25, smoothstep(.15, .7, rough));
        #include <opaque_fragment>`)
    }
    s.fragmentShader = f
  }
  m.customProgramCacheKey = () => `${o.light}|${!!o.floor}|${!!o.tex}`
  return m
}

/** Lamp bowls: they light up as the wave passes. */
export function lamp(u: Uniforms, color = new THREE.Color(1, .56, .24)) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { ...u, uColor: { value: color } },
    vertexShader: 'varying vec3 vWorld; varying vec3 vN; varying vec3 vV; void main(){ vWorld=(modelMatrix*vec4(position,1.)).xyz; vec4 p=modelViewMatrix*vec4(position,1.); vN=normalMatrix*normal; vV=-p.xyz; gl_Position=projectionMatrix*p; }',
    fragmentShader: `varying vec3 vWorld; varying vec3 vN; varying vec3 vV; uniform float uWave,uLamps; uniform vec3 uColor; ${WAVE}
      void main(){ float f=abs(dot(normalize(vN),normalize(vV))); float l=wave(vWorld.z)*min(1.,uLamps*2.); gl_FragColor=vec4(mix(vec3(.02,.022,.025), uColor*(1.6+4.2*f*f), l),1.); }`,
  })
}

/** Window glass: storm light behind running water. */
export function glass(u: Uniforms) {
  return new THREE.ShaderMaterial({
    uniforms: u, side: THREE.DoubleSide,
    vertexShader: 'varying vec3 vWorld; void main(){ vWorld=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: /* glsl */ `varying vec3 vWorld; uniform float uTime,uStorm; uniform sampler2D tDirt;
      float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
      float drops(vec2 p, float n, float v){ p.x*=n; float c=floor(p.x); float s=h(vec2(c,n)); float y=p.y*.35+uTime*v*(.5+s)+s*7.; float k=fract(y); float x=fract(p.x)-.5+sin(p.y*5.+s*30.)*.18;
        return smoothstep(.16,.0,abs(x))*smoothstep(.0,.03,k)*smoothstep(.45,.03,k)*step(.45,s); }
      void main(){ vec2 p=abs(vWorld.x)>8.9 ? vWorld.zy : vWorld.xy;
        float n=texture2D(tDirt,p*vec2(.05,.035)+vec2(uTime*.004,0.)).r; float n2=texture2D(tDirt,p*.21).b;
        float g=drops(p,9.,.16)+drops(p+3.1,17.,.23)*.7+drops(p+7.7,31.,.3)*.4;
        vec3 c=mix(vec3(.17,.26,.38),vec3(.62,.78,.95),smoothstep(.2,.85,n)*.75+(p.y-5.6)*.05);
        c*=.55+.5*n2; c+=g*vec3(.35,.45,.55); gl_FragColor=vec4(c*(.35+.75*uStorm),1.); }`,
  })
}

/** Slices of light coming through the back windows. */
export function beam(u: Uniforms) {
  return new THREE.ShaderMaterial({
    uniforms: u, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vUv; varying vec3 vWorld; void main(){ vUv=uv; vWorld=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: /* glsl */ `varying vec2 vUv; varying vec3 vWorld; uniform float uTime,uStorm; uniform sampler2D tDirt;
      void main(){ float n=textureLod(tDirt,vWorld.xy*.05+vec2(uTime*.006,-uTime*.003),4.).r*.5;   // smooth: the slices are seen edge on, and fine noise would draw lines on the sky
        float bars=.86+.28*texture2D(tDirt,vec2(vUv.y*.22,.31)).r;   // the edge of the hole is uneven, and so is the light
        float a=smoothstep(0.,.08,vUv.y)*smoothstep(1.,.8,vUv.y)*smoothstep(0.,.3,vUv.x)*pow(max(1.-vUv.x,0.),1.5)*1.25*bars*(.25+1.6*n)*smoothstep(0.,1.2,vWorld.y);
        gl_FragColor=vec4(vec3(.42,.7,.82)*a*.036*uStorm,1.); }`,
  })
}

/** Beam of a flashlight, open cone along +z of its own group. */
export function cone(u: Uniforms, strength: { value: number }, color = new THREE.Color(.78, .88, 1)) {
  return new THREE.ShaderMaterial({
    uniforms: { ...u, uStrength: strength, uColor: { value: color } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    vertexShader: 'varying float vL; varying vec3 vN; varying vec3 vV; varying vec3 vP; void main(){ vL=uv.y; vP=(modelMatrix*vec4(position,1.)).xyz; vec4 p=modelViewMatrix*vec4(position,1.); vN=normalMatrix*normal; vV=-p.xyz; gl_Position=projectionMatrix*p; }',
    fragmentShader: /* glsl */ `varying float vL; varying vec3 vN; varying vec3 vV; varying vec3 vP; uniform float uStrength,uTime; uniform vec3 uColor; uniform sampler2D tDirt;
      void main(){ float f=abs(dot(normalize(vN),normalize(vV))); float n=texture2D(tDirt,vP.xy*.12+uTime*.01).b;
        float a=pow(f,1.7)*pow(max(vL,0.),1.5)*(.45+n)*uStrength; gl_FragColor=vec4(uColor*a*1.05,1.); }`,
  })
}

/** Dust in the air. */
export function dust(u: Uniforms) {
  return new THREE.ShaderMaterial({
    uniforms: { ...u, uScale: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `attribute float aS; uniform float uTime,uScale; varying float vA;
      void main(){ vec3 p=position; p.x+=sin(uTime*.07+aS*40.)*.8+uTime*.02*(aS-.5); p.y+=sin(uTime*.11+aS*70.)*.4; p.z+=cos(uTime*.05+aS*20.)*.6;
        vec4 v=modelViewMatrix*vec4(p,1.); vA=(.35+.65*sin(uTime*(.4+aS)+aS*90.))*smoothstep(.6,2.5,-v.z); gl_PointSize=uScale*(1.2+aS*2.2)*(6./max(1.,-v.z))+.8; gl_Position=projectionMatrix*v; }`,
    fragmentShader: 'varying float vA; void main(){ float d=length(gl_PointCoord-.5); gl_FragColor=vec4(vec3(.8,.82,.85)*smoothstep(.5,.0,d)*max(0.,vA)*.38,1.); }',
  })
}
