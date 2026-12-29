// Kun and 小克. Keep the original pixel matrix, change only face expressions and contact poses.
const actorItems=Object.fromEntries(DATA.kun.items.map(a=>[a.id,a]));
const actorPalette=DATA.kun.palette;
function fromRows(rows,pal,modify=null){
 return build(36,32,()=>{rows.forEach((r,y)=>{for(let x=0;x<r.length;x++)if(pal[r[x]])px(x,y,pal[r[x]])});if(modify)modify()})
}
function figurine(x,y,s=1,jump=0){
 const b=memo('xiaoke',()=>DATA.ke.rows.forEach((r,i)=>{for(let k=0;k<20;k++)if(r[k]!=='.')px(k,i,DATA.ke.palette[r[k]].hex)}),20,15);
 shadow(x,y,8*s,max(1,s),.35);paste(b,x-s*10,y-s*15-jump,20*s,15*s)
}
function facePose(view,mood='normal',blink=false,talk=false,look=0,desk=false){
 let key=[view,mood,blink,talk,look,desk].join('|');
 if(spriteCache.has(key))return spriteCache.get(key);
 let rows=actorItems['view-'+view].rows;
 const table={'front':[[17,3],[23,3],19,16],'right-quarter':[[20,3],[26,2],22,18],'right':[[24,3],null,26,21]};
 let b=fromRows(rows,actorPalette,()=>{
 let def=table[view];if(!def)return;
 for(let entry of def.slice(0,2)){
  if(!entry)continue;let [a,w]=entry;
  const outer=entry===def[0]?0:1;
  if(blink||mood==='closed'||mood==='smile'){
   R(a,12,w,4,HAND);R(a,14,w,1,K);
   if(mood==='smile'&&!blink){R(a,14,w,1,HAND);R(a+1,13,max(1,w-2),1,K);px(a,14,K);px(a+w-1,14,K)}
  }else{
   if(look!==0){R(a,12,w,4,'#ffffff');R(a+clamp(w-1+look,0,w-1),13,1,2,K)}
   if(mood==='angry'||mood==='shout'){
    R(a,12,w,1,HAND);R(a,12,w,1,K);px(a+(outer?0:w-1),13,K);
    if(!outer)px(a-1,11,K);else px(a+w-1,11,K);
    if(outer===0){R(a-1,15,1,2,'#f04438');px(a-2,16,'#f27043')}
   }else if(mood==='tired'||mood==='worry'){
    R(a,12,w,1,HAND);R(a,13,w,1,K);if(mood==='worry')px(a+(outer?0:w-1),12,K);
    R(a,15,w,1,'#f9eabd');
   }else if(mood==='wow'){R(a,12,w,4,'#ffffff');px(a+fl(w/2),14,K)}
  }
 }
 let mx=def[2];
 if(mood==='angry'||mood==='tired'||mood==='worry'||mood==='closed'){
   if(view!=='right'){R(mx,16,6,2,HAND);R(mx+1,17,4,1,K);if(mood==='angry'){px(mx+2,16,K);px(mx+3,16,K)}}
 }else if(mood==='wow'&&view!=='right'){R(mx,16,6,2,HAND);B(mx+1,16,4,3,K,1);R(mx+2,17,2,1,AMBER)}
 if(talk&&view!=='right'){B(mx,16,6,3,K,1);R(mx+1,16,4,1,AMBER);R(mx+2,18,2,1,CORAL)}
 if(desk&&view==='right-quarter'){
  R(16,20,4,4,COAT);R(20,21,1,3,SMOKE);
 }
 });
 spriteCache.set(key,b);return b
}
function drawKun(x,y,s=3,view='front',mood='normal',o={}){
 let phase=o.phase??T;let talk=o.talk&&sin(phase*22)>.1;
 const blink=o.blink??(mod(phase+.75,3.37)<.12||mod(phase+.27,8.67)<.09);
 const flip=o.flip??false;
 if(o.shadow!==false)shadow(x+2,y,s*10,s*1.45,o.sa??.31);
 at(x,y,()=>{
  if(view.startsWith('act-')){let name=view.slice(4);PixelIP.draw(g,name,phase,{scale:s,x:-20*s,y:-27*s,talking:!!talk,blink});return}
  let b;
  if(view.startsWith('seq-')){
    const seq=actorItems[view.slice(4)].frames,frame=o.frame??fl(mod(phase*6,seq.length)),k=view+frame;
    if(!spriteCache.has(k))spriteCache.set(k,fromRows(seq[frame].rows,actorPalette));
    b=spriteCache.get(k)
  }else b=facePose(view,mood,!!blink,!!talk,o.look||0,!!o.desk);
  let ty=rd(o.bob??(view.startsWith('seq-')?0:sin(phase*3.3)*s*.24)),tx=rd(o.lean||0),ay=-27*s;
  // Feet and shoulder anchor stay fixed during a nod or when leaning over a keyboard.
  if(!view.startsWith('seq-')&&(ty||tx)){
   g.drawImage(b,0,18,36,14,-20*s,ay+18*s,36*s,14*s);
   if(ty<0)R(-5*s,ay+19*s+ty,12*s,-ty,K);
   g.drawImage(b,0,0,36,20,-20*s+tx,ay+ty,36*s,20*s)
  }else paste(b,-20*s,ay,36*s,32*s);
 },flip?-1:1,1)
}
function stride(x,y,s=2,dir=1,phase=t){drawKun(x,y,s,dir>0?'seq-walk-right':'seq-walk-left','normal',{frame:fl(mod(phase/.145,4))})}
function chair(x,y,day=false){
 const side=day?'#574964':'#2b253d';
 B(x-52,y-94,95,91,INK,12);B(x-49,y-91,89,87,side,10);B(x-43,y-84,78,81,day?'#796579':'#423753',9);
 B(x-38,y-80,65,76,day?'#55465d':'#342d48',7);
 R(x-46,y-77,2,56,'#986579');L(x-44,y-81,x-39,y-86,'#986579',2);
 for(let i=0;i<5;i++)R(x-43,y-72+i*8,3,4,'#402e44')
}
function keyboard(x,y,s=1,press=-1,day=false){
 at(x,y,()=>{
  shadow(50,12,62,8);Box(0,0,107,21,'#4e4a67',INK,3,2);B(2,2,103,15,'#74738d',1);R(4,18,98,1,'#aea8b0');
  for(let j=0;j<3;j++)for(let i=0;i<14;i++){
   if(j===2&&i>3&&i<10)continue;
   let a=4+i*7+(j%2)*2,b=3+j*5,len=j===2&&i===3?48:6;
   R(a,b,len,4,'#312f49');R(a,b+((press===i&&j===1)?1:0),len,3,i===13&&j===1?AMBER:(i+j)%5===0?'#87829e':day?'#f6e4c8':'#d6cbd1')
  }
 },s)
}
function mitten(x,y,s=4,dir=0){
 at(x,y,()=>{
  B(-2*s,-s,4*s,6*s,K,s);R(-s,0,2*s,5*s,COAT);R(-s,s,2*s,1,'#685f72');
  B(-2*s,-3*s,4*s,4*s,K,s);R(-s,-2*s,2*s,2*s,HAND);
 },dir===-1?-1:1,1)
}
function deskHands(x,y,s,activity,force=0,clock=T){
 // The shoulder is one short sleeve from the upper row of keys; the hands never stretch to the monitor.
 for(let k=0;k<2;k++){
  const a=x+(-3+k*9)*s,hx=a+(2+k)*s,hy=y-3*s,up=rd((k===0?force:force*.44)*s*2.6+activity*(1+sin(clock*25+k*PI))*s*.65);
  let baseY=y-5*s,top=hy-up;
  path([a,baseY,a+s,top-s,hx,top],K,4*s);
  path([a,baseY,a+s,top-s,hx,top],COAT,2*s);
  B(hx-2*s,top-2*s,4*s,4*s,K,s);R(hx-s,top-s,2*s,2*s,HAND);
  if(activity>.2&&up<2)R(hx-s,top+s,s*2,1,AMBER)
 }
}
function armFromBelow(x,y,size=1,flip=false,kind='single'){
 const wide=kind==='palm';
 at(x,y,()=>{
  const w=wide?21:14;
  // A foreground sleeve leaves the bottom of the frame diagonally. The wrist meets its cuff.
  poly([-w+2,16,w-2,19,w+1,51,w-26,96,-89,190,-176,190,-94,78,-w-4,37],COAT,INK,4);
  poly([-w+2,25,-w+6,39,-113,170,-167,185,-85,78,-w,35],'#4f4e5b');
  path([-w-8,53,-w-5,61,-w+10,65],'#272838',4);
  path([-w-14,67,-w-8,73,-w,74],'#64616c',4);
  B(-w-5,15,2*w+10,22,INK,4);B(-w-2,18,2*w+4,16,'#53515f',3);
  for(let j=-w+3;j<w;j+=8)R(j,21,3,10,'#403d4e');
  B(-w-1,0,2*w+3,23,K,5);B(-w+3,4,2*w-5,16,HAND,3);R(-w+5,15,2*w-9,4,'#f4a34c');
  if(wide){B(w-4,9,13,13,K,3);B(w-6,12,12,7,HAND,2)}
 },size*(flip?-1:1),size)
}
function eyeDrop(x,y,s=1){at(x,y,()=>{poly([0,-7,5,1,5,5,2,8,-2,8,-5,5,-5,1],'#76d5fa',INK,2);R(-3,2,2,3,'#f1ffff')},s)}

// ---- Discrete keyframe action vocabulary layer (docs/refactor_plan_action_vocabulary.md §1) ----
// Maps in-shot time to a discrete stage index with no interpolation between stages: 0 idle/prep, 1 windup, 2 contact/peak, 3 land/settle.
function kfPhase(t,{windup,contact,land}){
 if(t<windup)return 0;
 if(t<contact)return 1;
 if(t<land)return 2;
 return 3
}
// Discrete walk cycle on actorItems['walk-left'/'walk-right'].frames; with today's 4-frame sequences this is stride()-equivalent, richer once art extends the sequence.
// Convention: even frame index = contact/plant frame, odd = lift/transition frame.
function walkCycle(x,y,s=2,dir=1,o={}){
 const seqName='walk-'+(dir>0?'right':'left'),frames=actorItems[seqName].frames,n=frames.length;
 const period=o.stepPeriod??.145,origin=o.originTime??0,phase=o.phase??t;
 let frame,atRest=false;
 if(o.stopAt!==undefined&&phase>=o.stopAt){atRest=true;frame=mod(rd((o.stopAt-origin)/period/2)*2,n)}
 else frame=fl(mod((phase-origin)/period,n));
 drawKun(x,y,s,'seq-'+seqName,o.mood??'normal',{frame,flip:o.flip??false,phase,bob:0,lean:0,shadow:o.shadow,sa:o.sa});
 return {atRest,contactFrame:frame%2===0,frame}
}
// Discrete impact/jump beat via kfPhase. Meant for a dedicated 4-frame [idle,windup,contact,land] sequence,
// but clamps to whatever frame count actorItems[seqName] has today (e.g. borrowed from 'offer') so it never throws or draws blank.
function impactAction(x,y,s=2,seqName,o={}){
 const frames=actorItems[seqName].frames,phase=o.phase??t,stage=kfPhase(phase,o),frame=min(stage,frames.length-1);
 drawKun(x,y,s,'seq-'+seqName,o.mood??'normal',{frame,flip:o.flip,phase,bob:0,lean:0,shadow:o.shadow,sa:o.sa});
 return stage
}
// Hard ownership switch for a handed-off prop: owned by exactly one anchor at a time, flipping at contactTime with no mid-air interpolation.
function handoff(t,o){
 const owner=t<o.contactTime?'from':'to',[x,y]=owner==='from'?o.fromAnchor(t):o.toAnchor(t);
 return {x,y,owner}
}
// Composites an overlay's rows onto a base frame's rows (e.g. an 'offer' upper body over a walk-cycle lower body) and caches it like any other sprite.
// Returns a canvas for the caller to paste() -- it doesn't draw itself, since the composed pose has no single 'seq-' name drawKun could look up.
function compositePose(baseFrames,baseFrame,overlayFrames,overlayFrame,rowRange){
 const key='composite/'+baseFrame+'/'+overlayFrame+'/'+rowRange.join('-');
 if(!spriteCache.has(key)){
  let rows=baseFrames[baseFrame].rows.slice();
  const overlay=overlayFrames[overlayFrame].rows;
  for(let r=rowRange[0];r<=rowRange[1];r++)rows[r]=overlay[r];
  spriteCache.set(key,fromRows(rows,actorPalette))
 }
 return spriteCache.get(key)
}

