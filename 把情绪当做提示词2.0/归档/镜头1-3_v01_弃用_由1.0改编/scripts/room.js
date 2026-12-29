// Small studio. The same window, train line, desk, lamp and monitor persist in the morning.
function cityStrip(w,base,day,layerNo=0,seed=1){
 const x0=-10,back=layerNo===0;
 const walls=day?(back?['#7db6be','#74a6bb','#94c1bf']:['#65849e','#728da2','#91abc0']):(back?['#433966','#504773','#64537f']:['#282951','#30315c','#37315e']);
 let x=x0,j=0;
 while(x<w){
  let name=seed+173*j, ww=rd(15+rnd(name)*21),h=rd((back?25:16)+(back?65:39)*rnd(name+19)),yy=base-h;
  const c=walls[j%3],c2=tint(c,day?'#455779':'#10172f',.42);
  R(x,yy,ww,h,c);R(x+ww-6,yy,6,h,c2);R(x-1,yy,ww+2,2,day?'#c3dad1':'#5f588c');
  if(rnd(name+4)>.4){
    R(x+3,yy-5,ww*.45,5,c);R(x+4,yy-5,ww*.45,1,c2);R(x+6,yy-14,1,10,c2);
    R(x+5,yy-14,2,2,day?'#bf6375':'#fd7063')
  }
  for(let m=yy+5;m<base-3;m+=7)for(let k=x+3;k<x+ww-6;k+=5){
   let r=rnd(m*87+k*22+seed);if(r<.19&&back)continue;
   R(k,m,3,back?2:3,day?(r>.85?'#ffe4bc':c2):(r>.80?'#ffbd89':r>.66?'#b986a2':r>.57?'#999ad0':c2));
   if(r>.85&&!back)R(k,m,2,1,'#ffe5aa')
  }
  x+=ww+2;j++
 }}
function cityWindow(x,y,w,h,day=false,clock=T,opts={}){
 const sky=memo('city'+w+'-'+h+day,()=>{
   grad(0,0,w,h,day?['#59aacf','#94d9e7','#fee7bb','#feeaba']:['#181831','#34366e','#79477c','#ed8577','#f68a60'],36);
   cityStrip(w,h+11,day,0,69);cityStrip(w,h-2,day,1,21)
 },w,h);
 at(x,y,()=>crop(0,0,w,h,()=>{
  paste(sky);
  if(day){for(let i=0;i<3;i++)cloud(mod(85+i*90+clock*1.8,w+120)-55,33+17*i,.74+i*.1,'#fff8d2','#e5e8c7')}
  else{
   starfield(0,0,w,58,34,181,'#ffe7b8');if(!opts.nomoon)sun(w*.27,h*.26,13,false);
   layer(.5,()=>{cloud(w*.17+mod(clock*.89,18),h*.34,.47,'#a879a4','#9e729a');cloud(w*.62+mod(clock*.56,14),h*.21,.74,'#786090','#67558a')})
  }
  if(day){gull(mod(clock*13+39,340),38+6*sin(clock*1.6),.86,clock);gull(mod(clock*13+56,340),42+4*sin(clock*1.24),.72,clock+.54)}
  for(let i=0;i<13;i++){
   let xx=rd(rnd(i*157+1)*w),yy=h-20-rd(rnd(i*139+5)*35);
   if(!day&&sin(clock*1.3+i*2.35)>.75)R(xx,yy,2,2,'#ffc481')
  }
  const track=day?'#546982':'#20213b';
  if(!opts.noRail){
   R(0,h-15,w,3,track);R(0,h-9,w,10,track);
   for(let xx=-1;xx<w;xx+=36){R(xx,h-29,2,32,track);R(xx-4,h-29,10,2,track)}
   R(0,h-26,w,1,track);
   const tx=rd(mod(clock*34,w+230))-174;
   for(let m=0;m<4;m++){
    let xx=tx+m*40;B(xx,h-24,39,9,day?'#edf3df':'#d0afba',2);R(xx,h-18,39,2,day?'#c3615f':'#d9545b');
    for(let k=1;k<37;k+=6)R(xx+k,h-22,4,3,day?'#667d94':'#ffe5a3')
   }
   R(tx+157,h-21,2,2,'#ffef92')
  }
  let c=day?'#546780':'#1c1b37';
  for(let z=0;z<2;z++)for(let a=0;a<w;a++)px(a,5+z*5+rd(h*.13*sin(PI*a/w)+a*.08),c);
  layer(.13,()=>{poly([19,0,31,0,81,h,68,h],'#bdf6ff');poly([36,0,41,0,93,h,88,h],'#bdf6ff')})
 }))
}
function books(x,y,n,day=false,s=1){
 at(x,y,()=>{
 const colors=['#a04c63','#f5ab6f','#463c66','#65968c','#c38577','#4a597a','#e4c177','#477b8c','#ad5b62'];
 let a=0;for(let i=0;i<n;i++){let h=rd(13+18*rnd(i+35)),w=rd(4+5*rnd(i+32));R(a,-h,w,h,INK);
 let c=day?colors[i%9]:tint(colors[i%9],'#221537',.32);
 R(a+1,1-h,w-1,h-1,c);R(a+2,2-h,w-3,2,tint(c,IVORY,.35));R(a+1,-5,w-1,1,tint(c,IVORY,.35));if(i%4===1)R(a+1,-7,w-1,1,PAPER);a+=w}
 },s)
}
function plant(x,y,s=1,day=false){
 at(x,y,()=>{
 const a=day?'#366665':'#233551',b=day?'#52a577':'#357171',c=day?'#a2d571':'#67a181',e=day?'#f0a66f':'#9c5262';
 for(let i=0;i<10;i++){
  let h=21+rd(rnd(i*31)*27),w=(i%2?1:-1)*(6+rd(rnd(i*7+11)*15)),sy=-13;
  path([0,sy,w*.4,-h+7,w,-h],a,2);
  let u=i%2?1:-1;poly([w*.27,-h+9,w*.21,-h+3,w,-h-3,w+5*u,-h-1,w+3*u,-h+4,w*.6,-h+9],i%3?b:a,a);
  L(w*.44,-h+5,w+2*u,-h-1,c,1)
 }
 shadow(0,0,16,3);poly([-11,-15,11,-15,8,0,-8,0],e,INK,2);
 R(-7,-11,3,10,'#e5916e');R(4,-12,3,11,'#764258');Box(-13,-17,26,6,day?'#fbc98a':'#d2785c',INK,1,1)
 },s)
}
function analog(x,y,r,time,day=false){
 E(x+2,y+3,r+1,r+1,'#342337');E(x,y,r,r,INK);E(x,y,r-2,r-2,day?'#ffe5aa':'#c38570');E(x,y,r-4,r-4,'#f5e2bc');
 for(let j=0;j<12;j++){let a=j*PI/6;L(x+cos(a)*(r-6),y+sin(a)*(r-6),x+cos(a)*(r-(j%3?7:10)),y+sin(a)*(r-(j%3?7:10)),DARK,j%3?1:2)}
 for(let [angle,len,c,w] of [[time/720,.49,INK,3],[time/60,.74,INK,2],[time,.78,RED,1]]){
  let a=angle*TAU-PI/2;L(x,y,x+cos(a)*r*len,y+sin(a)*r*len,c,w)
 }E(x,y,2,2,RED)
}
function wall(day){
 const a=day?'#f3d3a0':'#544063',b=day?'#c2846a':'#322644',c=day?'#e1ae81':'#473152';
 grad(0,0,W,182,day?['#e6bf99','#ffdfa4','#e3ac83']:['#27213c','#463055','#704263','#61405b'],26);
 R(225,0,11,181,b);R(236,0,3,181,a);
 for(let i=0;i<4;i++){let x=240+i*67;R(x,0,1,183,c);R(x+1,0,1,183,b)}
 // Shelves in different planes: stacked titles, a little radio, a box of pencils.
 R(249,42,236,16,day?'#b37764':'#251f3a');
 Box(244,39,241,12,day?'#c78158':'#563554',b,1,2);R(246,41,234,2,day?'#ffe5a2':'#b76b64');
 for(let x of [260,450]){R(x,50,6,22,b);L(x,67,x+15,51,b,4)}
 books(253,39,10,day);books(389,39,6,day);
 Box(329,13,50,26,day?'#b3634e':'#845067',INK,3,2);Box(332,16,44,20,day?'#ffdd91':'#cca87c',INK,3,1);
 E(344,26,8,8,INK);E(344,26,5,5,'#52445d');R(355,19,17,5,INK);R(358,21,8,1,GOLD);
 E(360,30,3,3,'#77475a');E(369,30,3,3,'#77475a');L(336,14,350,-1,INK,2);
 plant(456,39,.85,day);
 // Two taped studies related to the project.
 Box(247,65,28,36,day?'#e6c7a1':'#b78380',INK,1,1);R(251,70,20,14,day?'#5ab0ab':'#504376');
 E(263,75,4,4,GOLD);R(251,80,20,4,'#354368');R(252,89,12,2,b);R(252,93,18,1,b);tape(261,65,14);
 Box(283,68,18,17,day?'#db9f5e':'#b9715b',b,1,1);L(287,75,291,79,b,2);L(291,79,297,71,b,2);
 analog(391,69,15,day?514:1367,day);
 let wc=day?'#655263':'#1e1932',edge=day?'#efb573':'#664364';
 for(let x of [96,209]){R(x,0,9,138,wc);R(x,0,2,136,edge);R(x+8,0,2,137,day?'#ffebbc':'#a57182')}
 R(0,62,217,7,wc);R(0,62,217,1,edge);R(0,69,217,1,day?'#fbd997':'#b87e85');
 R(0,128,228,13,wc);R(0,127,228,3,edge);R(0,131,227,1,day?'#ffc672':'#a96670');
 R(0,141,227,40,c);R(0,144,226,5,b);R(0,148,226,2,a);
 for(let j=0;j<6;j++)R(6+j*36,150,2,34,b);
 // Cut out the windows after drawing the mullions.
 for(let x of [0,105])for(let y of [0,70])g.clearRect(x,y,x===0?96:104,y===0?62:57);
 for(let j=0;j<3;j++){
  let x=j*11+2;poly([x,0,x+20,0,x+15,58,x+6,106,x+9,152,x-15,154],day?['#c6775d','#e79767','#fac478'][j]:['#382440','#573454','#7d4962'][j],wc,1)
 }
 // Striped sill and a small cactus.
 plant(57,127,.63,day);
 layer(.12,()=>{for(let i=0;i<80;i++)R(241+230*rnd(i+24),55+117*rnd(i*88),4,1,IVORY)})
}
function apartment(day=false,opts={}){
 cityWindow(0,0,216,129,day,opts.clock??T);
 paste(memo('roomwall'+day,()=>wall(day)));
 if(day){
  layer(.12,()=>{poly([38,0,82,0,307,194,176,196],'#fffbd0');poly([92,0,116,0,392,193,331,193],'#fff7c8')});
  halo(76,80,178,'#ffeca0',.2)
 }else{halo(120,105,117,'#7daadc',.18);halo(424,151,136,'#ff985b',.26)}
}
function plank(x,y,w,h,day=false,seed=0){
 const a=day?'#ce8257':'#72415a',b=day?'#f8bd76':'#ad6260',c=day?'#914b48':'#452842';
 grad(x,y,w,h,[a,b,tint(b,'#652536',.22)],8);
 for(let i=1;i<13+w*h/410;i++){
 let k=i+seed*221;let xx=x+rd(rnd(k+1561)*w),yy=y+rd(rnd(k+8860)*h);
 R(xx,yy,min(1+fl(rnd(k+231)*41),w+x-xx),1,i%3===0?tint(c,b,.53):tint(PAPER,b,.79))
 }R(x,y,w,1,c);R(x,y+1,w,1,tint(b,PAPER,.32))
}
function desktop(day){
 plank(0,177,480,55,day,8);
 R(0,232,480,38,day?'#9e574e':'#4a2d46');R(0,235,480,27,day?'#bd6b4c':'#60344a');R(0,233,480,2,day?'#f3ae69':'#cc735e');
 for(let i=0;i<4;i++){Box(i*137-41,240,133,32,day?'#a45a49':'#573048',day?'#713e43':'#32233b',1,2);Box(i*137+10,249,31,7,'#a86a58',INK,2,1)}
 R(0,226,480,3,day?'#fcc788':'#b86f60');R(0,229,480,3,day?'#69353a':'#312037')
}
function cup(x,y,s=1,day=false,steam=1,clock=T){
 at(x,y,()=>{
 shadow(2,0,22,4);B(-17,-5,36,7,INK,2);B(-14,-5,30,5,day?'#cf704f':'#60516c',2);
 Box(8,-20,14,14,'#e29e64',INK,3,2);B(12,-16,6,6,day?'#ad634f':'#874650',1);
 const c=day?'#f6cc9b':'#d59280';Box(-13,-25,27,24,c,INK,3,2);
 R(-9,-20,4,15,day?'#ffffd7':'#fcd6a4');R(7,-19,4,14,'#ad5e5f');
 E(0,-24,12,4,INK);E(0,-24,10,3,'#fff3bf');E(0,-23,9,2,'#643e44');R(-6,-24,8,1,'#a3624d');
 heart(1,-12,.45);vapor(0,-29,.98,steam,clock)
 },s)
}
function lamp(x,y,day=false){
 const a=day?'#a95740':'#74324b',c=day?'#eb8550':'#d54a49',hi=day?'#ffc87a':'#ff9b56';
 shadow(x,y+2,32,5);
 Box(x-21,y-5,42,8,a,INK,3,2);B(x-14,y-9,28,5,c,2);
 path([x,y-7,x+13,y-62,x-13,y-102],INK,8);path([x,y-7,x+13,y-62,x-13,y-102],a,4);
 path([x+1,y-6,x+14,y-62,x-12,y-101],hi,1);
 for(let [xx,yy] of [[x+12,y-62],[x,y-8],[x-13,y-102]]){E(xx,yy,6,6,INK);E(xx,yy,4,4,c);E(xx,yy,2,2,DARK)}
 let xx=x-28,yy=y-99;
 if(!day){
  layer(.15,()=>poly([xx-13,yy+16,xx+16,yy+8,x+16,y+6,x-134,y+14],'#ffcb70'));
  halo(xx-11,yy+44,94,'#ffb65a',.33);halo(x-58,y,102,'#ffca66',.31,.4)
 }
 E(xx,yy+12,10,10,INK);E(xx,yy+12,8,8,day?'#f4c878':'#fffbaa');
 poly([xx-22,yy+21,xx-18,yy-2,xx-8,yy-12,xx+6,yy-15,xx+19,yy-6,xx+25,yy+5],c,INK,3);
 poly([xx-20,yy+18,xx-17,yy-1,xx-6,yy-11,xx,yy-12,xx-7,yy-4,xx-13,yy+15],hi);
 L(xx-20,yy+19,xx+22,yy+5,day?'#a85641':'#ffca64',3);L(xx-16,yy+20,xx+20,yy+8,INK,2);
 if(!day)halo(xx,yy+15,50,'#ffd468',.48)
}
function clockBox(x,y,time=1320){
 let minutes=fl(mod(time,1440)),hr=fl(minutes/60),mm=minutes%60;
 Box(x,y,46,22,'#46304b',INK,3,2);Box(x+3,y+3,40,16,'#231b34','#8a5b68',1,1);
 txt(String(hr).padStart(2,'0')+(fl(T*2)%2?':':' ')+String(mm).padStart(2,'0'),x+23,y+10,'#ffac75',1);
 R(x+7,y-2,13,3,INK);R(x+32,y-2,7,3,INK);R(x+6,y+22,6,2,INK);R(x+34,y+22,6,2,INK)
}
function wad(x,y,s=1){
 at(x,y,()=>{shadow(0,0,11,2);poly([-9,-3,-7,-11,-3,-14,4,-13,9,-8,8,-3,3,0,-6,-1],'#e7bfa0',INK,2);
 poly([-7,-9,-3,-13,4,-12,0,-9,1,-6,-3,-8,-6,-4],IVORY);path([-4,-3,0,-7,5,-6,5,-10],'#996768',1);L(-6,-11,-3,-9,'#9c7066')},s)
}
function mouse(x,y){
 shadow(x+1,y+1,12,4);Box(x-9,y-16,18,19,'#b9aec0',INK,5,2);B(x-5,y-14,9,14,'#e4d4ce',3);R(x-1,y-15,2,6,'#56425a');R(x-6,y-10,13,1,'#776682')
}
function monitor(x,y,w,h,inside,opts={}){
 let base=rd(w*.22),cx=x+w*.5;
 if(opts.stand!==false){
  shadow(cx,y+h+15,w*.42,6);B(cx-base,y+h+10,base*2,7,INK,2);R(cx-base+4,y+h+11,base*2-8,2,'#746376');
  Box(cx-11,y+h-4,22,18,'#433952',INK,1,2);R(cx+5,y+h,3,11,'#66536a')
 }
 Box(x,y,w,h,'#3e374f',INK,5,3);R(x+6,y+2,w-12,2,'#736482');R(x+2,y+6,2,h-12,'#796072');
 Box(x+5,y+5,w-10,h-14,'#172039','#140f25',1,2);
 crop(x+7,y+7,w-14,h-18,()=>at(x+7,y+7,()=>inside(w-14,h-18)));
 R(cx-4,y+h-7,8,2,'#998495');R(x+w-15,y+h-7,5,2,opts.off?'#e8755d':'#6af7cf');
 if(opts.ke!==false)figurine(opts.kx||x+w*.64,y+1,opts.ks||2,opts.jump||0)
}
function monitorArt(w,h,kind,opts={}){
 R(0,0,w,h,'#15243c');R(0,0,w,8,'#415074');
 for(let i=0;i<3;i++)B(4+5*i,3,3,3,[CORAL,GOLD,'#64d6b0'][i],1);
 R(w-18,3,13,2,'#cfceda');
 if(kind==='blank'){
  B(45,13,w-51,15,'#567ca6',3);R(58,19,w-73,2,IVORY);R(6,33,10,10,'#51bebb');glint(11,37,3,IVORY);
  B(20,30,43,15,'#39516f',3);for(let i=0;i<3;i++)E(32+i*9,37+2*sin(T*7+i*2),2,2,ICE);
  B(5,h-21,w-10,18,'#283756',2);let n=rd(opts.write??18);R(11,h-12,n,2,ICE);if(fl(T*2)%2)R(14+n,h-15,1,8,ICE);
  poly([w-20,h-17,w-10,h-12,w-20,h-8,w-18,h-12],GOLD);return}
 seascape(3,10,w-6,h-22,kind,opts.size,opts.shift||0,{...opts,day:false});
 B(4,h-9,w-8,7,'#3e496b',2);let len=rd(opts.write??16);R(9,h-6,min(len,w-30),1,ICE);
 if(fl(T*2)%2)R(min(12+len,w-17),h-8,1,5,IVORY);
 poly([w-12,h-8,w-7,h-6,w-12,h-4],GOLD);
 if(opts.cursor)cursor(opts.cursor[0],opts.cursor[1],opts.press||0)
}
function studio(o={}){
 let day=!!o.day,kx=o.x??161,ky=o.y??205,s=5,clock=o.clock??T;
 apartment(day,{clock});
 const wallY=179;
 if(o.person!==false)chair(kx-6,ky-4,day);
 paste(memo('desktop'+day,()=>desktop(day)));
 if(day)layer(.18,()=>poly([12,178,114,178,277,232,116,232],'#fff6b0'));
 if(o.person!==false){
   crop(0,0,W,187,()=>drawKun(kx,ky,s,'right-quarter',o.mood||'normal',{desk:true,shadow:false,look:o.look||0,lean:o.lean||0,bob:o.bob,blink:o.blink,talk:o.talk,phase:clock}));
 }
 plant(25,193,1.45,day);
 lamp(449,200,day);
 clockBox(49,160,o.time??(day?8*60+36:22*60+47));
 let mx=262,my=87,mw=143,mh=94;
 path([320,183,307,190,290,190,284,199,264,204],'#352640',3);
 monitor(mx,my,mw,mh,(w,h)=>monitorArt(w,h,o.kind??'liner',o),{jump:o.jump||0,kx:346,ks:2});
 if(!day)halo(mx+19,my+21,88,'#97b4fe',.11);
 // personal clutter: a note under the mouse, a pencil, a folded prototype and a taped swatch
 R(355,202,51,19,'#5e3645');R(354,200,51,19,'#f5db91');R(354,217,51,2,'#db9563');
 for(let a=0;a<3;a++)R(360,205+a*4,15+(a*5)%9,1,'#9d6e60');
 L(407,204,382,222,INK,5);L(406,204,382,221,'#f2a853',3);L(405,205,401,208,'#e24b57',3);L(383,221,378,224,PAPER,2);
 mouse(269,211);keyboard(142,187,1,o.press??-1,day);
 if(o.person!==false&&o.hands!==false)deskHands(kx,ky,s,o.typing||0,o.force||0,clock);
 cup(96,216,1.14,day,o.steam??1,clock);
 // v2 说明：旧项目这里会摆一只装饰性纸船（boat()），是旧项目专属的意象，
 // 分镜文档的 v2 素材清单里没有这个道具，这里不画，避免画面出现没有解释的纸船。
 const wads=[[433,217,1.1],[455,207,.88],[417,212,.82],[123,224,.72],[38,218,1]];
 for(let k=0;k<min(o.wads||0,wads.length);k++)wad(...wads[k]);
 if(o.print){
   postcard(35,188,84,48,'paper',22,14);tape(76,188,22);
 }
 dust(181,day?45:25,day?'#fff6ca':'#ffd2a1');
}

