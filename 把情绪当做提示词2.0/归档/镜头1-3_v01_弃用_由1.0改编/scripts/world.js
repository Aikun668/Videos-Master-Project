// A small paper boat is the same object on the desk, in the postcard and out at sea.
function boat(x,y,w,kind='paper',o={}){
 if(w<2)return;const red=o.color||'#ffad3f',hi=o.hi||'#ffef9a',ink=o.ink||'#4a2942';
 const b=memo('boat'+kind+red+hi+ink+o.notch,()=>at(26,37,()=>{
  if(kind==='paper'){
    poly([-25,-13,-6,-8,1,-18,9,-8,25,-13,14,-1,-14,-1],ink,ink,2);
    poly([-3,-9,1,-17,7,-8,2,-5],hi);poly([1,-17,7,-8,2,-5],red);
    poly([-23,-12,4,-4,0,-2,-14,-2],red);poly([-23,-12,0,-6,-4,-5,-20,-9],hi);
    poly([-12,-2,23,-12,13,-2],hi);poly([5,-2,21,-10,13,-2],red);
    L(-12,-2,14,-2,'#d66b35',1);R(-13,-3,8,1,'#fff7ce');
    if(o.notch)poly([13,-12,26,-14,15,-4,11,-5],o.notch)
  }else if(kind==='liner'){
    // Navy keel, staggered decks, rails, twin funnels and a wire mast.
    R(-13,-36,2,15,ink);L(-12,-34,8,-24,ink);R(-12,-35,7,3,'#ff8a5c');
    for(let xx of [-5,5]){R(xx-2,-32,7,13,ink);R(xx-1,-30,5,9,CORAL);R(xx-1,-26,5,2,'#fddcab');R(xx-1,-31,5,2,'#392f48')}
    Box(-11,-24,24,7,'#ffecca',ink,1,1);
    Box(-16,-20,33,6,'#fcf0d6',ink,1,1);
    Box(-20,-16,40,9,'#efe4cf',ink,1,1);
    R(-18,-12,36,2,'#cc9184');
    for(let k=0;k<3;k++)for(let i=0;i<k*2+5;i++)R(-9-k*4+i*4,-22+k*4,2,2,k===1?'#414965':'#546882');
    poly([-25,-10,14,-10,25,-13,19,-3,13,0,-19,0],'#293655',ink,1.3);
    poly([-23,-7,20,-7,18,-3,-20,-3],'#ba4455');R(-20,-6,38,1,'#f27661');R(-18,-2,34,2,'#1d1c35');
    for(let k=0;k<9;k++)R(-18+k*4,-9,2,1,'#ffda82')
  }else if(kind==='sail'){
    L(-1,0,-1,-33,ink,2);poly([1,-28,18,-10,1,-10],PAPER,ink);poly([-3,-25,-19,-10,-3,-10],GOLD,ink);
    poly([-25,-7,25,-7,14,0,-17,0],CORAL,ink,2);R(0,-32,9,4,CORAL)
  }else if(kind==='duck'){
    E(0,-7,21,9,ink);E(0,-7,20,8,GOLD);E(10,-19,10,10,ink);E(10,-19,9,9,GOLD);
    R(12,-22,3,4,K);R(19,-19,6,5,INK);R(19,-18,5,3,AMBER);E(-5,-7,9,5,AMBER);L(-12,-9,1,-9,hi)
  }
 }),53,39);paste(b,x-w*26/50,y-w*37/50,w*53/50,w*39/50)
}
function ripples(x,y,r,p,c=ICE){
 if(p<0||p>=1)return;
 layer((1-p)**.6,()=>{for(let i=0;i<2;i++){let w=(O(0,1,p)-i*.25)*r;if(w<3)continue;ring(x,y+1,rd(w),c,1,max(2,rd(w*.14)))}})
}
function starfield(x,y,w,h,n=65,seed=14,c=IVORY){
 for(let i=0;i<n;i++){
  const px0=x+rd(w*rnd(i+seed)),py0=y+rd(h*rnd(i*511+seed+5)),l=sin(T*1.7+i*33);
  if(i%11===0&&l>.36)glint(px0,py0,l*2,c);else if(l>-.6||i%3)px(px0,py0,i%4?c:'#7eb8d8');
 }}
function cloud(x,y,s,c,shade){
 at(x,y,()=>{
 B(-35,-4,75,7,shade,3);R(-42,0,85,2,shade);R(-29,-7,48,5,shade);
 B(-25,-12,16,9,shade,4);B(-14,-17,23,13,shade,5);B(4,-9,21,8,shade,3);
 B(-33,-5,40,4,c,2);B(-23,-12,15,9,c,3);B(-14,-17,20,12,c,5);R(-14,-10,12,7,c);B(6,-9,16,5,c,2);
 R(-10,-17,10,1,IVORY);R(-26,5,25,1,c);R(21,4,8,1,shade);R(31,4,4,1,shade)
 },s)
}
function gull(x,y,s=1,wing=T){
 let a=rd((sin(wing*5)*3-2)*s);
 path([x-6*s,y+a+1,x-3*s,y+a,x,y+2*s,x+3*s,y+a,x+6*s,y+a+1],DARK,max(1,s));
}
function sun(x,y,r,day=false){
 halo(x,y,r*2.7,day?'#ffe581':'#f3c88c',.21);
 E(x,y,r,r,day?'#fff6c4':'#fff3c5');
 if(r>=12){
  crop(x-r,y-r,2*r,2*r,()=>{
  layer(day?.3:.38,()=>{for(let i=0;i<4;i++){
   let h=rd(r*(.32+i*.15)),w=rd(sqrt(r*r-h*h));R(x-w,y+h,2*w,rd(r*.072),'#f7be7e')
  }})});
  if(!day){E(x-r*.42,y-r*.24,r*.16,r*.16,'#ffe8b1');E(x-r*.21,y-r*.46,r*.08,r*.08,'#ffe8b1')}
 }
}
function ridge(x,y,w,h,c,n=20,seed=10){
 let last=0;for(let i=0;i<w;i++){
  let base=i/(w-1),a=rd(h*(.13+.49*abs(cos(PI*base))+.13*sin(seed+base*13)+.09*sin(seed*7+base*27)+.03*sin(base*71)+rnd(seed*500+i)*.025));
  R(x+i,y-a,1,a+1,c);last=a
 }}
function oceanLines(x,y,w,h,col,seed=1,n=45){
 for(let i=1;i<=n;i++){
  let k=rnd(i*21+seed),a=rnd(i*41+311),z=k*k,xx=x+mod(a*w+(1+2*z)*T*(i%2?-1:1),w);
  let size=(1.1+z*13)*(.7+.4*cos(T*2.3+i));
  if(size>1)R(xx,y+rd(z*h),min(size,x+w-xx),1,col[i%col.length])
 }}
function moonPath(x,y,h,r=20,day=false){
 for(let i=1;i<=28;i++){
  let v=i/30,w=(.4+rnd(i+92))*(r*(1-v*.59))*(.65+.27*sin(i*2+T*3.7));
  let xx=x+(rnd(i+92)-.49)*r*(1+v)+sin(T*1.8+i*25)*r*.43;
  R(xx-w*.5,y+v*h,w,i%5===0?2:1,day?['#fff9b7','#fff6e3','#b5eddc'][i%3]:['#ffd68e','#f3b77f','#ffe9c4','#ca958d'][i%4])
 }}
function seascape(x,y,w,h,kind='paper',size=null,shift=0,options={}){
 w=rd(w);h=rd(h);const day=options.day;
 const sky=memo('pic'+w+'/'+h+(day?'d':''),()=>{
  grad(0,0,w,h*.60,day?['#4eafc1','#a6e6d7','#ffe4b0']:['#202251','#3b467d','#a56c9c','#f79772'],22);
  sun(w*.62,h*.32,rd(h*.198),day);
  ridge(0,rd(h*.55),w,h*.21,day?'#609a96':'#675282',17,4);
  ridge(0,rd(h*.61),w,h*.23,day?'#447479':'#35345e',17,17);
  grad(0,rd(h*.59),w,rd(h*.42)+1,day?['#88cbc3','#579ba9','#376488']:['#8272a2','#3b5386','#232549'],16);
  R(0,h*.59,w,1,day?'#ffe9c2':'#da91a4');
 },w,h);
 at(x,y,()=>crop(0,0,w,h,()=>{
   paste(sky);
   if(!day)starfield(2,1,w*.49,h*.37,rd(w*.095),93,'#efdbde');
   let horiz=rd(h*.6);
   moonPath(w*.62,horiz,h*.39,h*.19,day);
   oceanLines(0,horiz,w,h*.36,day?['#95d5d0','#d9e9da','#446b94']:['#4e6e9e','#ad8fac','#2c3363'],10,rd(w*.34));
   if(options.blank)return;
   if(kind!=='none'){
    let bw=size??(kind==='liner'?w*.56:w*.245),bx=w*(kind==='liner'?.52:.62)+shift,by=h*.81+sin(T*2.6)*h*.012;
    layer(.44,()=>E(bx,by+1,bw*.50,1,'#211938'));
    boat(bx,by,bw,kind);
    R(bx-bw*.45,by+1,bw*.86,1,day?PAPER:ICE);R(bx-bw*.25,by+3,bw*.42,1,day?ICE:'#896290')
   }
 }))
}
function postcard(x,y,w,h,kind='paper',bw=null,offset=0,options={}){
 const pad=max(2,rd(h*.055));
 B(x+3,y+4,w,h,'#4c384b',1);Box(x,y,w,h,options.edge||'#fff0ca','#31243b',2,1);
 seascape(x+pad,y+pad,w-pad*2,h-pad*2,kind,bw,offset,options);
 R(x+1,y+h-2,w-2,1,'#d69c71');
}
function tape(x,y,w=38,color='#f1c66d'){
 let a=[x-w/2,y-2,x-w/2+3,y-4,x+w/2,y-6,x+w/2-2,y-3,x+w/2,y,x+w/2-2,y+2,x+w/2,y+4,x-w/2,y+6,x-w/2+2,y+3];
 layer(.9,()=>poly(a,color));
 for(let i=0;i<w/7;i++)L(x-w/2+3+7*i,y+2,x-w/2+6+7*i,y-2,'#fce2af',1)
}
function beacon(x,y,s=1,day=false,on=1){
 at(x,y,()=>{
  if(on){layer(.105*on,()=>{let k=sin(T*1.4)*30;poly([0,-47,140,-58+k,140,-27+k,0,-45],'#fff3a4')})}
  poly([-3,-40,3,-40,8,0,-8,0],day?'#ffedcf':'#e4c1ad',INK,2);
  poly([-4,-31,4,-31,6,-20,-6,-20],'#d65354');
  poly([-7,-9,7,-9,8,0,-8,0],'#c13e55');
  for(let j=0;j<3;j++)R(-1,-34+j*10,2,4,'#332a46');
  Box(-6,-51,12,11,day?'#e5a772':'#fab771',INK,1,1);R(-1,-51,2,9,INK);
  R(-8,-42,16,3,INK);poly([-8,-51,0,-58,8,-51],CORAL,INK);R(-1,-61,2,4,INK);
  if(on){halo(0,-46,21,GOLD,on*.73);glint(-1,-46,rd(4*on),IVORY)}
 },s)
}
function coast(day=false,opts={}){
 const y=opts.horizon||141,sky=opts.sky||0,par=opts.par||0;
 const dawn=day===2;
 paste(memo('coast'+day+y,()=>{
  grad(0,0,480,y+1,day?(dawn?['#656795','#bb86a1','#ffa480','#ffdc93']:['#509fb6','#83cfda','#ffe8b6']):['#151840','#333b7b','#714f8e','#e87c78','#ffb680'],40);
  ridge(0,y-7,W,39,day?(dawn?'#92647d':'#71a6a8'):'#594476',19,3);
  ridge(0,y,W,33,day?(dawn?'#654c70':'#467b8c'):'#302856',21,14);
  grad(0,y,W,H-y,day?(dawn?['#f7a973','#9c7093','#3d4674']:['#9ed9cf','#498f9f','#244465']):['#c77889','#455591','#162752','#171836'],30);
  R(0,y,W,1,day?'#ffedca':'#ffd793')
 }));
 if(!day||dawn)starfield(0,0,480,80,dawn?23:104,73,'#fff1b6');
 let sunx=opts.sunx??(day?333:361),suny=opts.suny??(day?80:65);
 if(opts.sun!==false)sun(sunx,suny,opts.rad??27,day);
 for(let i=0;i<4;i++){let xx=mod(i*138+43+T*(i%2?.65:1.44)-par*.12,620)-70;
  layer(day?.86:.46,()=>cloud(xx,46+20*i+sin(i*12)*15,.82+(i%2)*.46,day?(dawn?'#ffcb93':'#fff5cc'):'#dd8c97',day?(dawn?'#ce8191':'#f7d2aa'):'#81689c'))}
 if(day){for(let i=0;i<4;i++)gull(mod(T*12+i*24-par*.28,560)-38,38+i*6+sin(T+i)*5,.76+i*.07,T+i*.56)}
 if(opts.tower)beacon(opts.tower-par*.32,y-4,.95,day,opts.on??1);
 oceanLines(0,y,480,269-y,day?(dawn?['#fbc087','#c18a9a','#ef9a85','#6e6090']:['#d9f3d9','#7cc7ce','#77bbbe','#446885']):['#8c719b','#6272ac','#43406b','#ce92a1'],31,226);
 if(opts.sun!==false)moonPath(sunx,y+1,110,52,day);
 for(let k=0;k<4;k++){let xx=mod(k*137+43-par*.44+T*1.36,536)-25;let yy=y+5+rd(rnd(k+21)*10);
 R(xx-5,yy,11,1,day?'#48849a':'#283152');L(xx,yy-7,xx,yy,day?'#775668':'#272144');poly([xx+1,yy-6,xx+5,yy-1,xx+1,yy-1],day?'#fff3e2':'#ea8c77')}
}
function dock(x,y,w,h=28,day=false,offset=0,pilings=true){
 const p=day?['#633d47','#915452','#ba7560','#e89a70','#ffd190']:['#251c3b','#3d2946','#593752','#974960','#d97860'];
 if(pilings)for(let i=0;i+28<w;i+=74){let xx=x+16+i;
 R(xx,y+h,12,90,p[0]);R(xx+2,y+h,4,90,p[1]);R(xx-2,y+h+4,16,6,p[0]);R(xx,y+h+5,13,2,p[2])}
 R(x,y,w,h,p[0]);R(x,y+3,w,h*.46,p[2]);R(x,y+rd(h*.56),w,2,p[0]);R(x,y+h-6,w,2,p[1]);R(x,y,w,2,p[4]);
 crop(x,y,w,h,()=>{for(let i=-1;i<w/26+2;i++){let a=x+i*26-mod(offset,26);
  L(a,y,a+rd((a-240)*.035),y+h*.55,p[0],2);R(a+5,y+4,2,2,p[0]);R(a+5,y+6,2,1,p[4]);R(a+9,y+5+i%3,11,1,p[3]);R(a+7,y+h*.74,14,1,p[2])}})
}

