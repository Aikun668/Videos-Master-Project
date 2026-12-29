'use strict';
// All spatial measurements below use logical pixels, all motion uses the narration clock.
const W=480,H=270,FPS=30,PI=Math.PI,TAU=PI*2,{round:rd,sin,cos,floor:fl,min,max,abs,sqrt,pow}=Math;
const K='#18181b',INK='#17162a',DARK='#252039',LINE='#362842',PAPER='#fff6d8',IVORY='#fff8e9',ICE='#b9f4ef',TEAL='#39babb',BLUE='#5083be',GOLD='#ffd368',AMBER='#ef863f',PEACH='#ffa874',CORAL='#f3564c',RED='#c93243',HAND='#ffe078',COAT='#39393f',SMOKE='#a6a5ae',HAIR='#dedde1';
function cnv(w=W,h=H){const a=document.createElement('canvas');a.width=w;a.height=h;return a}
const stage=cnv(), screen=cnv(1920,1080);
function c2(a){const g=a.getContext('2d',{willReadFrequently:true});g.imageSmoothingEnabled=false;return g}
let g=c2(stage),output=c2(screen),T=0,t=0,d=1,u=0,id=0,f=0,shot,q=[],cam,hot=0;
const bgCache=new Map(),fontCache=new Map(),spriteCache=new Map(),roles={};
const clamp=(x,a=0,b=1)=>max(a,min(b,x)), mix=(a,b,v)=>a+(b-a)*v,frac=x=>x-fl(x),mod=(a,b)=>a-b*fl(a/b);
const sat=(a,b,v=t)=>clamp((v-a)/(b-a)),smooth=x=>x*x*(3-2*x),S=(a,b,v=t)=>smooth(sat(a,b,v)),O=(a,b,v=t)=>1-(1-sat(a,b,v))**3,I=(a,b,v=t)=>sat(a,b,v)**3;
const tween=(a,b,k)=>mix(a,b,smooth(clamp(k))),beat=(a,win=.22,v=t)=>1-S(0,win,abs(v-a)),gate=(a,b,w=.16,v=t)=>S(a-w,a,v)*(1-S(b,b+w,v));
function punch(a,w=.25,v=t){let p=(v-a)/w;return p<-1?0:p<0?(1+p)**2:p>1?0:Math.cos(p*5)*(1-p)**2}
function bounce(a,w=.25,v=t){let p=sat(a-w,a,v)-1;return 1+2.6*p**3+1.6*p*p}
function rnd(n){let k=(n*31415927+805459861)|0;k=Math.imul(k^(k>>>16),0x7feb352d);k=Math.imul(k^(k>>>15),0x846ca68b);return ((k^(k>>>16))>>>0)/4294967296}
function rgb(c){let z=parseInt(c.slice(1),16);return [z>>16,(z>>8)&255,z&255]}
function tint(c,b,p){const m=rgb(c),n=rgb(b);return '#'+m.map((z,i)=>rd(mix(z,n[i],clamp(p))).toString(16).padStart(2,'0')).join('')}
function layer(a,fn){if(a<=0)return;g.save();g.globalAlpha*=clamp(a);fn();g.restore()}
function at(x,y,fn,sx=1,sy=sx){if(abs(sx)<.001||abs(sy)<.001)return;g.save();g.translate(rd(x),rd(y));g.scale(sx,sy);fn();g.restore()}
function crop(x,y,w,h,fn){if(w<.5||h<.5)return;g.save();g.beginPath();g.rect(rd(x),rd(y),rd(w),rd(h));g.clip();fn();g.restore()}
function build(w,h,fn){const s=cnv(w,h),old=g;g=c2(s);fn();g=old;return s}
function memo(key,fn,w=W,h=H){if(!bgCache.has(key))bgCache.set(key,build(w,h,fn));return bgCache.get(key)}
function paste(b,x=0,y=0,w=b.width,h=b.height){if(w>0&&h>0)g.drawImage(b,rd(x),rd(y),rd(w),rd(h))}
function R(x,y,w,h,c){if(w<=0||h<=0)return;g.fillStyle=c;g.fillRect(rd(x),rd(y),max(1,rd(w)),max(1,rd(h)))}
function px(x,y,c){g.fillStyle=c;g.fillRect(rd(x),rd(y),1,1)}
function L(x0,y0,x1,y1,c,w=1){
 x0=rd(x0);y0=rd(y0);x1=rd(x1);y1=rd(y1);w=max(1,rd(w));
 let dx=abs(x1-x0),sx=x0<x1?1:-1,dy=-abs(y1-y0),sy=y0<y1?1:-1,err=dx+dy,e2,b=fl(w/2);
 if(dx===0||dy===0){R(min(x0,x1)-b,min(y0,y1)-b,dx+w,-dy+w,c);return}
 g.fillStyle=c;for(let i=0;i<4000;i++){g.fillRect(x0-b,y0-b,w,w);if(x0===x1&&y0===y1)break;e2=2*err;if(e2>=dy){err+=dy;x0+=sx}if(e2<=dx){err+=dx;y0+=sy}}
}
function path(arr,c,w=1,closed=false){for(let i=2;i<arr.length;i+=2)L(arr[i-2],arr[i-1],arr[i],arr[i+1],c,w);if(closed)L(arr.at(-2),arr.at(-1),arr[0],arr[1],c,w)}
// Scanline fill without anti-alias fringes, including triangles and tapered shadows.
function poly(a,c,e=null,lw=1){
 let lo=1e6,hi=-1e6;for(let i=1;i<a.length;i+=2){lo=min(lo,a[i]);hi=max(hi,a[i])}
 g.fillStyle=c;
 for(let y=rd(lo);y<=rd(hi);y++){let cross=[];for(let i=0,j=a.length-2;i<a.length;j=i,i+=2){
 const ya=a[i+1],yb=a[j+1];if((ya<=y&&yb>y)||(yb<=y&&ya>y))cross.push(a[i]+(a[j]-a[i])*(y-ya)/(yb-ya))}
 cross.sort((x,y)=>x-y);for(let i=0;i+1<cross.length;i+=2)g.fillRect(rd(cross[i]),y,rd(cross[i+1])-rd(cross[i])+1,1)}
 if(e)path(a,e,lw,true)
}
function E(x,y,rx,ry,c){rx=rd(rx);ry=rd(ry);if(rx<0||ry<0)return;x=rd(x);y=rd(y);g.fillStyle=c;
 if(ry===0){g.fillRect(x-rx,y,rx*2+1,1);return}
 for(let i=-ry;i<=ry;i++){const b=rd(rx*sqrt(1-i*i/(ry*ry)));g.fillRect(x-b,y+i,2*b+1,1)}}
function ring(x,y,r,c,w=1,ry=r){for(let i=0;i<=ry;i++){const b=rd(r*sqrt(max(0,1-i*i/(ry*ry)))),a=i>ry-w?0:rd((r-w)*sqrt(max(0,1-i*i/((ry-w)**2))));
 for(let s of [-1,1]){R(x-b,y+s*i,b-a+1,1,c);R(x+a,y+s*i,b-a+1,1,c)}}}
function B(x,y,w,h,c,b=0){w=rd(w);h=rd(h);b=clamp(rd(b),0,fl(min(h,w)/2));if(b<1){R(x,y,w,h,c);return}
 R(x+b,y,w-2*b,h,c);R(x,y+b,w,h-2*b,c);for(let j=1;j<b;j++)R(x+b-j,y+j,w-2*b+2*j,h-2*j,c)}
function Box(x,y,w,h,c,e=INK,b=2,n=2){B(x,y,w,h,e,b);B(x+n,y+n,w-2*n,h-2*n,c,max(0,b-n+1))}
function grad(x,y,w,h,cols,steps=24){for(let i=0;i<steps;i++){let p=(cols.length-1)*i/(steps-1),k=min(fl(p),cols.length-2);R(x,y+fl(i*h/steps),w,fl((i+1)*h/steps)-fl(i*h/steps),tint(cols[k],cols[k+1],p-k))}}
function halo(x,y,r,c,a=.25,aspect=1){
 const name='glow'+c;let ball=memo(name,()=>{let g0=g.createRadialGradient(96,96,0,96,96,96);g0.addColorStop(0,c);g0.addColorStop(.35,c+'92');g0.addColorStop(1,c+'00');g.fillStyle=g0;g.fillRect(0,0,192,192)},192,192);
 layer(a,()=>paste(ball,x-r,y-r*aspect,2*r,2*r*aspect))}
function shadow(x,y,rx=20,ry=3,a=.28){layer(a,()=>E(x,y,rx,ry,'#120e23'))}
function camTo(z,x=240,y=135,dx=0,dy=0){cam={z,x,y,dx,dy}}
function shake(a,width=3,life=.27){let tt=t-a;if(tt<0||tt>life)return;let s=width*(1-tt/life)**1.6;cam.dx+=s*cos(tt*110);cam.dy+=s*sin(tt*99+1)}
function pulse(a,c=IVORY,width=.17,alpha=.26){if(t>=a&&t<=a+width)layer((1-(t-a)/width)**2*alpha,()=>R(0,0,W,H,c))}
function textBitmap(str,c=K){
 let k=c+str;if(!fontCache.has(k)){let letters=[...str].map(x=>DATA.font[x]||DATA.font['?']),width=letters.reduce((n,x)=>n+x[0],0);
 let b=build(width,12,()=>{let dx=0;for(let [w,rows] of letters){for(let y=0;y<rows.length;y++)for(let x=0;x<w;x++)if(rows[y]&(1<<x))px(x+dx,y,c);dx+=w}});
 fontCache.set(k,b)}return fontCache.get(k)
}
function txt(str,x,y,c=K,s=1,align='center'){const b=textBitmap(str,c);paste(b,x-(align==='center'?b.width*s/2:align==='right'?b.width*s:0),y-b.height*s/2,b.width*s,b.height*s)}
function titleTxt(str,x,y,c,s,edge){for(let side of [[1,0],[-1,0],[0,-1],[0,1],[0,2]])txt(str,x+side[0],y+side[1],edge,s);txt(str,x,y,c,s)}
function glint(x,y,s=4,c=IVORY){s=rd(s);if(s<1)return;R(x-s,y,s*2+1,1,c);R(x,y-s,1,s*2+1,c);if(s>=3)R(x-1,y-1,3,3,c)}
function sparkles(x,y,rad,n,life,col=GOLD,seed=1){if(life<0||life>=1)return;for(let k=0;k<n;k++){let a=TAU*(k+.2+rnd(k+seed)*.55)/n,r=rad*(.6+.5*rnd(k+177))*(.1+.9*O(0,1,life));glint(x+cos(a)*r,y+sin(a)*r+15*life*life,(1-life)*(2+4*rnd(k+77)),k%3?col:IVORY)}}
function rays(x,y,r,a,c=GOLD,count=12){if(a<0||a>=1)return;for(let i=0;i<count;i++){let theta=TAU*i/count,l=(.74+rnd(22+i)*.4)*r,ri=l*(.4+.6*O(0,1,a)),ro=ri+(1-a)*l*.31;L(x+cos(theta)*ri,y+sin(theta)*ri,x+cos(theta)*ro,y+sin(theta)*ro,c,rd(1+(1-a)*2))}}
function dust(seed=0,n=55,c=PAPER){layer(.45,()=>{for(let i=0;i<n;i++){let x=mod(580*rnd(i*21+seed)+T*(1+1.7*rnd(i+19)),510)-15,y=mod(270*rnd(i*51+seed+3)-T*(.4+3*rnd(i*3+1))+sin(T*.7+i)*5,280)-5;if(sin(T*1.7+i*12)>.05)R(x,y,i%8?1:2,1,c)}})}
function vapor(x,y,scale=1,amt=1,clock=T,col='#fff7df'){for(let k=0;k<3;k++){let m=frac(clock*.51+k/3);layer(amt*.59*sin(m*PI),()=>{let h=12*scale,prev;for(let a=0;a<=9;a++){let yy=y-(m*23+a*.83)*scale,xx=x+(sin(m*5+a*.52+clock*2+k)*2+k*3-3)*scale;if(prev)L(...prev,xx,yy,col,max(1,rd(scale)));prev=[xx,yy]}})}}
function tangle(x,y,r,c=RED,w=2,time=T){if(r<1)return;let points=[];for(let i=0;i<=72;i++){let v=i/72*TAU;points.push(x+r*(.82*sin(4*v+time*1.85)+.19*sin(v*11+1)),y+r*(.62*cos(v*7+sin(time*5))+.1*sin(3*v+time*3)))}path(points,c,w)}
function anger(x,y,s=1){at(x,y,()=>{for(let k of [-1,1])for(let m of [-1,1])path([k*2,m*9,k*3,m*5,k*5,m*3,k*9,m*2],INK,4);for(let k of [-1,1])for(let m of [-1,1])path([k*2,m*9,k*3,m*5,k*5,m*3,k*9,m*2],CORAL,2)},s)}
function cross(x,y,r,w=5,c=CORAL){if(r<1)return;for(let m of [-1,1])L(x-r,y-m*r,x+r,y+m*r,INK,w+3);for(let m of [-1,1])L(x-r,y-m*r,x+r,y+m*r,c,w)}
function cursor(x,y,press=0){at(x,y,()=>{poly([0,0,0,17,5,13,9,21,13,19,9,11,16,11],IVORY,K,2)},1-.2*press)}
function heart(x,y,s=1){at(x,y,()=>{poly([-9,-3,-6,-6,-3,-6,0,-3,3,-6,6,-6,9,-3,9,0,0,9,-9,0],CORAL,INK);R(-6,-4,3,2,IVORY)},s)}
function bubble(x,y,w,h,x0,y0,c=IVORY,line=INK,style='thought'){
 w=rd(w);h=rd(h);let r=fl(h/2);
 if(style==='thought'){
  for(let i=1;i<=2;i++){let k=i/3.8,bx=mix(x0,x,k),by=mix(y0,y,k),rad=max(2,rd(r*(.065+.052*i)));E(bx,by,rad+1,rad+1,line);E(bx,by,rad,rad,c)}
  let circles=[[-.34,.04,.32],[-.18,-.15,.32],[.02,-.15,.39],[.23,-.07,.38],[.36,.05,.28],[.20,.19,.29],[-.02,.20,.30],[-.23,.18,.27]];
  for(let m of [2,0]){let fc=m?line:c;for(let [dx,dy,size] of circles)E(x+dx*w,y+dy*h,size*h*.99+m,size*h+m,fc);B(x-w*.33,y-h*.25,w*.66,h*.56,fc,5)}
 }else if(style==='shout'){
  let a=[];for(let k=0;k<32;k++){let theta=k*PI/16,rr=k%2?.81:1.03+.12*rnd(k+5);a.push(x+cos(theta)*rr*w*.5,y+sin(theta)*rr*h*.5)}
  poly([x0,y0,x-w*.23,y+h*.17,x,y+h*.19],c,line,3);poly(a,c,line,3)
 }else{
  Box(x-w/2,y-h/2,w,h,c,line,7,2);poly([x0,y0,x-11,y+h*.35,x+6,y+h*.35],c,line,2);R(x-12,y+h*.32,19,h*.11,c)
 }}
function group(x,y,scale,fn){
 if(scale<=.025)return;
 if(abs(scale-1)<.001){at(x,y,fn);return}
 let stamp=build(580,360,()=>at(290,180,fn));paste(stamp,x-rd(290*scale),y-rd(180*scale),2*rd(290*scale),2*rd(180*scale))
}
function fogWipe(p,col,reverse=false){if(p<=0)return;layer(p,()=>R(0,0,W,H,col))}
function beginFrame(frame){
 f=frame;T=f/FPS;shot=DATA.board.shots.find(b=>frame>=b.start&&frame<b.end);if(!shot)throw Error('No shot '+frame);
 id=shot.id;t=(frame-shot.start)/FPS;d=(shot.end-shot.start)/FPS;u=t/d;q=shot.cues.map(x=>(x.f-shot.start)/FPS);camTo(1);
 g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.imageSmoothingEnabled=false;R(0,0,W,H,INK);
}
function frameAt(frame,sc=4){
 beginFrame(frame);let fn=roles[shot.key];if(!fn)throw Error('No scene '+shot.key);
 g.save();fn();g.restore();
 if(screen.width!==W*sc){screen.width=W*sc;screen.height=H*sc;output=c2(screen)}
 let {z,x,y,dx,dy}=cam;
 let destW=rd(W*sc*z),destH=rd(H*sc*z);
 let ox=clamp(rd(sc*(240-z*x+dx)),W*sc-destW,0),oy=clamp(rd(sc*(135-z*y+dy)),H*sc-destH,0);
 // v2 修复：z<1（镜头3拉远）或偏移变化时，destW/destH 比输出画布小，
 // 不清空上一帧残留像素会在画面边缘留下重影（旧项目这里没清，这次补上）。
 output.clearRect(0,0,screen.width,screen.height);
 if(destW<W*sc||destH<H*sc){output.fillStyle=INK;output.fillRect(0,0,screen.width,screen.height)}
 output.drawImage(stage,ox,oy,destW,destH);return screen
}
function pngFrame(frame,scale){return frameAt(frame,scale).toDataURL('image/png').split(',')[1]}

