// Brush stroke, rail and dashes of the launcher menu, drawn by the same formulas as the program.
// node scripts/ink.mjs <folder of the launcher repository>
import sharp from 'sharp'

const cl=v=>Math.max(0,Math.min(1,v)),sm=t=>t*t*(3-2*t),lerp=(a,b,t)=>a+(b-a)*t;
export const step=(lo,hi,v)=>sm(cl((v-lo)/(hi-lo)));
const hash=(x,y,s)=>{let h=(Math.imul(x,374761393)+Math.imul(y,668265263)+Math.imul(s,2246822519))>>>0;
 h=Math.imul(h^(h>>>13),1274126177)>>>0;return((h^(h>>>16))>>>0)/4294967295};
export const noise=(x,y,s)=>{const i=Math.floor(x),j=Math.floor(y),u=sm(x-i),v=sm(y-j);
 return lerp(lerp(hash(i,j,s),hash(i+1,j,s),u),lerp(hash(i,j+1,s),hash(i+1,j+1,s),u),v)};
// each returns alpha 0..1 for pixel centre (x+.5, y+.5)
export const stroke=(W,H,worn,q)=>(x,y)=>{const v=y/H,r=(a,z,n)=>(noise(a/z,n,q)-.5)*H*.05;
 const top=H*.03+r(x,9,1)+r(x,60,2)*1.6,bot=H*.97+r(x,9,3)+r(x,70,4)*1.6;
 const L=(v>.2?H*.45*((v-.2)/.8)**1.8:H*.1*(1-v/.2))+H*.03+r(y,7,5)+r(y,2,6);
 const R=W-H*(.04+.43*v)+r(y,7,7)*1.5+r(y,2,8);
 const a=step(top-1,top+1,y)*(1-step(bot-1,bot+1,y))*step(L-1.2,L+1.2,x)*(1-step(R-1.2,R+1.2,x));
 const thin=worn*step(.42,.65,x/W)*(.4+.9*noise(x/60,y/22,q+3));
 return a*(1-.28*thin*step(.52,.8,.6*noise(x/2.6,y/1.9,q+9)+.4*noise(x/9,y/3.2,q+10)))};
export const rail=(W,H,q)=>(x,y)=>{const v=y/H,k=H/680,l=W*.22+(noise(y/160,0,q)-.5)*k,r=l+6.4*k;
 const hair=(at,h,g,n)=>step(g,g+.08,.6*noise(y/(16*k),n,q)+.4*noise(y/(2.4*k),n+3,q))*(1-step(h,h+.8,Math.abs(x-at)));
 const band=step(.15,.23,v)*(1-step(.66,.8,v)),low=step(.62,.78,v);
 let a=Math.max(hair(l,(.35-.17*low)*k,.24+.5*low,1),hair(r,.5*k,.16+.34*low,2));
 const inn=step(l-(.6+1.2*noise(y/(4*k),9,q))*k,l,x)*(1-step(r,r+(.6+1.6*noise(y/(5*k),10,q))*k,x));
 const holes=.55*noise(x/(1.1*k),y/(1.5*k),q+5)+.45*noise(x/(3*k),y/(8*k),q+6);
 a=Math.max(a,inn*band*step(.28+.16*v,.42+.2*v,holes))*(1-.4*step(.76,.84,v));
 const loose=.5*step(.62,.72,v)*(1-step(.93,.97,v))*(1-step(r+2*k,r+9*k,x))*step(r,r+1,x);
 const splash=(1-step(5*k,17*k,Math.abs(y-262*k)))*step(r,r+2*k,x)*(1-step(r+22*k,r+30*k,x));
 const s=noise(x/(1.3*k),y/(1.3*k),q+7);
 return Math.max(a,step(.74,.84,s*(.55+loose))*step(.1,.2,loose),splash*step(.8,.88,s))};
export const dashes=(W,H,q)=>(x,y)=>{const m=H*.45;let a=0;
 [[0,1.1,.58,1],[-3.4,.7,.74,.8],[3.2,.7,.7,.85],[-7,.6,.84,.6],[7.5,.6,.82,.7]].forEach(([at,hf,g,d],i)=>{
  const t=step(.93,.95,x/W);g+=.13*t;d*=1-.5*t;
  const on=step(g,g+.06,.7*noise(x/46,i,q)+.3*noise(x/6,i+9,q)),h=hf*(.5+.9*noise(x/12,i+20,q));
  a=Math.max(a,d*on*(1-step(h,h+.9,Math.abs(y-m-at-(noise(x/80,i+30,q)-.5)*2))))});
 const dx=x-W*.905,dy=y-m;
 if(Math.abs(dx)<H){const an=Math.atan2(dy,dx),R=H*(.2+.06*noise(an*2+9,1,q+2)+.035*noise(an*6+30,2,q+2));
  a=Math.max(a,1-step(R-.8,R+.8,Math.hypot(dx,dy*1.05)),1-step(.5,1.6,Math.abs(dx-1)+20*step(H*.42,H*.46,dy)+20*step(0,1,-dy)));
  const tl=H*.1*(1+(dx+H*.18)/(H*.35));
  if(dx<-H*.12&&dx>-H*.48)a=Math.max(a,(1-step(tl-1,tl+.6,Math.abs(dy+dx*.32+H*.02)))*step(.3,.45,noise(dx/4,3,q)+.25))}
 return a*step(0,W*.02,x)};
// stroke(760,88,1,11)  paper: stroke(760,110,.35,4)  rail(92,1360,3)  dashes(1000,44,8)

const repo = process.argv[2]
async function draw(name, w, h, f, k = 1) {
  const W = Math.round(w * k), H = Math.round(h * k), px = Buffer.alloc(W * H * 4, 255)
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) px[(y * W + x) * 4 + 3] = Math.round(255 * Math.max(0, Math.min(1, f((x + .5) / k, (y + .5) / k))))
  await sharp(px, { raw: { width: W, height: H, channels: 4 } }).webp({ quality: 88, alphaQuality: 88 }).toFile(`public/ink/${name}.webp`)
}
await draw('brush', 760, 88, stroke(760, 88, 1, 11))
await draw('paper', 760, 110, stroke(760, 110, .35, 4))
await draw('rail', 92, 1360, rail(92, 1360, 3))
await draw('dashes', 1000, 44, dashes(1000, 44, 8))
await sharp(`${repo}/logo/RE-NASCIDO-logo-white.png`).resize(1200).webp({ quality: 90 }).toFile('public/logo.webp')
await sharp(`${repo}/logo/RE-NASCIDO-icon.png`).resize(256).png().toFile('src/app/icon.png')
// screen of the 3D monitor: only the list, without the game art of the right side
await sharp(`${repo}/docs/media/request.jpg`).extract({ left: 0, top: 98, width: 700, height: 394 }).webp({ quality: 90 }).toFile('public/scene/screen.webp')
