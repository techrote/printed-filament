'use strict';
const $ = id => document.getElementById(id);
const form=$('settings');
const fields=['od','id','diameter','flat','gap','ear_od','ear_id','ear_height'];
let requestBusy=false, current=null;
const fixed=(n,k=2)=>n.toFixed(k);
function solve(p){
 const {od,id,diameter:d,flat:f,gap:g,ear_od:eo,ear_id:ei,ear_height:eh,ears}=p;
 if(!fields.every(k=>Number.isFinite(p[k])))return {error:'Fill in all the numbers.'};
 if(!(5<=id&&id<od&&od<=420))return {error:'Use 5 ≤ ID < OD ≤ 420 mm.'};
 if(!(d>=.6&&d<=4&&f>=0&&f<d))return {error:'Strand diameter must be 0.6–4 mm, and the flat must be narrower.'};
 if(!(g>=.15&&g<=8))return {error:'Use a turn gap between 0.15 and 8 mm.'};
 const r=d/2,a=Math.sqrt(r*r-f*f/4),height=a+r,w=(eo-ei)/2;
 const start=id/2+r,end=od/2-r,b=(d+g)/(2*Math.PI),stop=(end-start)/b,turns=stop/(2*Math.PI);
 if(!(turns>=.5&&turns<=60))return {error:'Use a radial span giving 0.5–60 turns.'};
 if(ears&&!(eo>=1.5&&eo<=12&&ei>=.4&&w>=.35&&w<=2.5&&eh>=.2&&eh<=height&&id>=eo*2+d))
   return {error:'Check ear size, bore and height. Radial wall must be 0.35–2.5 mm; ear height cannot exceed strand height.'};
 const area=Math.PI*r*r-r*r*Math.acos(Math.min(1,a/r))+a*f/2, ratio=area/(Math.PI*(1.75/2)**2);
 const arc=q=>(q*Math.hypot(q,b)+b*b*Math.asinh(q/b))/(2*b);
 const length=arc(end)-arc(start), n=Math.ceil(turns*96);
 function at(t){
  const R=start+b*t,c=Math.cos(t),s=Math.sin(t),vx=b*c-R*s,vy=b*s+R*c,h=Math.hypot(vx,vy);
  return [R*c,R*s,vx/h,vy/h];
 }
 const points=Array.from({length:n+1},(_,i)=>at(stop*i/n));
 const centers=ears?[[0,-1],[stop,1]].map(([t,sign])=>{
  const [x,y,tx,ty]=at(t),a=sign*(eo/2-w/2),k=sign*Math.min(.28,w*.42);
  return [x+ty*a+tx*k,y-tx*a+ty*k];
 }):[];
 const bounds=[0,1].map(k=>Math.max(...points.map(v=>Math.abs(v[k])+r),...centers.map(v=>Math.abs(v[k])+eo/2)));
 return {r,a,height,w,area,ratio,length,points,centers,bounds};
}
function plan(p,s){
 const el=$('plan');
 const frame=Math.max(134,...s.bounds.map(a=>a+9));
 el.setAttribute('viewBox',[-frame,-frame,2*frame,2*frame].join(' '));
 const path=s.points.map(([x,y],i)=>(i?'L':'M')+fixed(x,3)+' '+fixed(-y,3)).join('');
 const ears=s.centers.map(([x,y])=>'<circle cx="'+x+'" cy="'+(-y)+'" r="'+((p.ear_od+p.ear_id)/4)+'" fill="none" stroke="#edab70" stroke-width="'+s.w+'"/>').join('');
 el.innerHTML='<rect x="-128" y="-128" width="256" height="256" rx="3" fill="#141919" stroke="#687769"/><rect x="-118" y="-118" width="236" height="236" rx="1" fill="none" stroke="#687769" stroke-dasharray="3 3"/><path d="M-128 0H128M0 -128V128" stroke="#394540"/><path d="'+path+'" fill="none" stroke="#cee994" stroke-width="'+p.diameter+'" stroke-linecap="butt"/>'+ears;
}
function profile(p,s){
 const {r,a}=s,k=34/r, start=-Math.asin(a/r),end=Math.PI-start;
 const arc=Array.from({length:97},(_,i)=>{const q=start+(end-start)*i/96;return (i?'L':'M')+fixed(k*r*Math.cos(q),3)+' '+fixed(-k*(a+r*Math.sin(q)),3);}).join('');
 $('profile').innerHTML='<path d="M-58 0H58" stroke="#edab70" stroke-width="1"/><path d="'+arc+'Z" fill="#8eaa60" stroke="#d5ee96" stroke-width="1"/>';
}
function read(){
 const p=Object.fromEntries(fields.map(k=>[k,$(k).valueAsNumber]));
 p.ears=$('ears').checked;
 if(!p.ears)Object.assign(p,{ear_od:4,ear_id:2.7,ear_height:1});
 for(const k of ['ear_od','ear_id','ear_height'])$(k).disabled=!p.ears;
 return p;
}
function refresh(){
 const p=read(),s=solve(p);current=s.error?null:p;
 $('export').disabled=!current||requestBusy;
 if(s.error){
  for(const k of ['area','ratio','flow','mass','height','fit'])$(k).textContent='—';
  for(const k of ['plan','profile'])$(k).replaceChildren();
  if(!requestBusy)$('feedback').textContent=s.error;
  return;
 }
 $('area').textContent=fixed(s.area,3)+' mm²';
 $('ratio').textContent=fixed(s.ratio,4)+'×';
 $('flow').textContent=fixed(100/s.ratio,1)+'%';
 $('mass').textContent=fixed(s.length/1000,2)+' m / '+fixed(s.length*s.area*.00124,1)+' g';
 $('height').textContent=fixed(s.height,3)+' mm tall · '+fixed(p.flat,2)+' mm chord';
 const fit=Math.max(...s.bounds);
 $('fit').textContent=fit>128?'Exceeds a centred 256 mm bed':fit>118?'Inside bed, outside 10 mm margin':'Centred 256 mm bed · 10 mm keep-out';
 $('fit').classList.toggle('warn',fit>118);
 $('ear-note').textContent=p.ears?'Radial ear wall: '+fixed(s.w,2)+' mm. Confirm continuous lines and zero solid-fill pockets in the slicer.':'Ears omitted.';
 if(!requestBusy)$('feedback').textContent=fit>128?'Model is larger than the reference bed. Export is still possible.':'';
 plan(p,s);profile(p,s);
}
form.addEventListener('input',refresh);
form.addEventListener('reset',()=>setTimeout(refresh,0));
form.addEventListener('submit',async e=>{
 e.preventDefault();if(!current||requestBusy)return;
 requestBusy=true;$('export').disabled=true;$('feedback').textContent='Building the CAD solid…';
 try{
  const r=await fetch('/api/step',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(current)});
  if(!r.ok)throw Error((await r.json()).error||'STEP export failed.');
  const blob=await r.blob(),u=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=u;a.download='printed-filament-coil.step';a.click();
  setTimeout(()=>URL.revokeObjectURL(u),10000);
  requestBusy=false;refresh();$('feedback').textContent='STEP downloaded ('+fixed(blob.size/1024,0)+' KiB). Preview the paths before printing.';
 }catch(err){requestBusy=false;refresh();$('feedback').textContent=err.message;}
});
refresh();

