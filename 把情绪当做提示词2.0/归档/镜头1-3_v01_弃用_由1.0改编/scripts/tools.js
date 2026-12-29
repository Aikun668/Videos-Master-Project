// Close-ups from overhead. All strokes sit on the active sheet, never on the margins of the frame.
function pencil(x,y,s=1,tip='#dc493c',dir=1){
 at(x,y,()=>{poly([0,0,5,-13,74,-82,83,-74,13,-5],'#e8aa69',INK,2);poly([6,-13,70,-77,78,-69,13,-6],tip,INK);
 L(9,-14,69,-74,'#ffc375',2);L(16,-10,77,-71,'#832f45',2);poly([0,0,2,-5,6,-2],K,K);
 poly([65,-73,72,-80,81,-71,74,-64],SMOKE,INK);L(66,-71,72,-77,IVORY,2);
 },s*dir,s)
}
function ruler(x,y,w=122,s=1){
 at(x,y,()=>{
  Box(1,2,w,18,'#573640','#4e3444',1,1);Box(0,0,w,18,'#edb766','#713d3f',2,1);
  R(1,1,w-2,2,'#ffe3a1');R(1,14,w-2,2,'#db8449');
  for(let k=0;k<(w-15)/4;k++)R(5+k*4,2,1,k%5===0?8:4,'#783f3a');
  E(w-7,10,3,3,'#9a5e53');E(w-7,10,1,1,'#5c3850')
 },s)
}
function clipPin(x,y,s=1){
 at(x,y,()=>{E(0,4,5,4,'#ab6b5d');E(0,0,5,5,INK);E(0,0,4,4,RED);R(-2,-2,3,2,'#ffc48a')},s)
}
function notebook(x,y,w,h){
 Box(x+3,y+5,w,h,'#511e3d',INK,5,2);B(x+2,y+1,w,h,'#f4cf91',4);Box(x,y,w,h-3,'#38737c',INK,4,2);
 R(x+7,y+2,2,h-7,'#28506b');R(x+10,y+2,2,h-8,'#67a187');R(x+w-12,y+1,4,h-4,'#f4a24f');
 Box(x+(w-33)/2,y+16,33,18,PAPER,'#293548',2,1);R(x+w/2-9,y+22,19,2,'#795060');R(x+w/2-4,y+27,10,1,'#795060')
}
function worktop(day=false,style='mat'){
 paste(memo('top'+day+style,()=>{
  for(let k=0;k<6;k++)plank(0,k*47-2,480,47,day,k);
  if(style==='mat'){
   Box(39,22,397,206,'#283f50',DARK,6,2);Box(39,18,397,206,day?'#417a79':'#325765','#20263e',6,2);
   const line=day?'#5f9390':'#426c76';
   for(let x=48;x<432;x+=12)R(x,25,1,192,line);
   for(let y=25;y<217;y+=12)R(46,y,383,1,line);
   for(let k=0;k<120;k++)R(43+k*3,20,1,k%4?2:4,'#98bea7');
   for(let x of [49,423])for(let y of [28,213]){R(x-4,y,9,1,'#96bcaa');R(x,y-4,1,9,'#96bcaa')}
  }
  if(style!=='none'){
   // Coffee seen from above, paperclips, binder, sticky tape and trimming scraps.
   E(22,35,33,34,'#6f3e4f');R(34,32,28,13,INK);R(42,36,16,5,'#f9ca90');E(19,30,27,27,INK);E(19,30,24,24,'#f9e3b7');E(19,30,20,20,'#703a42');E(19,30,17,17,'#482d3a');
   L(5,34,10,43,'#a36754',2);R(11,43,6,2,'#a36754');E(28,18,3,3,'#dda579');
   notebook(-42,112,70,104);
   pencil(431,152,.98,'#efb552');pencil(446,164,.94,'#dc5c55');
   E(461,205,25,25,INK);E(461,205,23,23,'#e69f54');E(461,204,19,19,'#ffcf79');E(461,205,14,14,'#ffebbc');E(461,205,12,12,'#895058');
   for(let i=0;i<4;i++){let x=335+i*25,y=238+rnd(i+3)*16;poly([x,y,x+9,y-4,x+14,y+9],i%2?'#ffe9b9':'#eb8f66')}
   ruler(87,-4,190,1);wad(54,249,1.5);wad(25,237,1.1);
   R(374,0,65,11,'#e29e6e');R(374,0,65,8,'#fff1bf');L(379,2,417,2,'#e58c75',2);
  }
  if(!day){halo(105,86,222,'#f4935a',.17);halo(409,193,142,'#61538e',.15)}
 }));
 if(day){layer(.07,()=>{poly([0,20,60,0,390,270,282,270],'#ffeab1');poly([84,0,132,0,469,270,424,270],'#ffeab1')})}
}
function glass(x,y,r,scale=1.6,handle=1,angle=.86){
 // Copy the pixels under the lens before drawing the rim or handle.
 x=rd(x);y=rd(y);r=rd(r);let source=g.canvas;
 const m=build(2*r+2,2*r+2,()=>{g.drawImage(source,x-r/scale,y-r/scale,2*r/scale,2*r/scale,0,0,2*r+1,2*r+1)});
 const bx=x+cos(angle)*r*handle,by=y+sin(angle)*r,ex=x+cos(angle)*(r+54)*handle,ey=y+sin(angle)*(r+54);
 shadow(x+6,y+8,r+5,r+5,.22);
 L(bx,by,ex,ey,INK,15);L(bx,by,ex,ey,'#9e5748',10);L(bx,by-3,ex,ey-3,'#f5ac63',2);
 L(bx,by,bx+11*handle,by+11,'#edb760',12);
 E(x,y,r+5,r+5,INK);E(x,y,r+3,r+3,'#e6a55d');ring(x,y,r+1,'#60394c',2);E(x,y,r,r,INK);
 g.save();g.beginPath();g.arc(x,y,r-2,0,TAU);g.clip();paste(m,x-r,y-r);
 layer(.11,()=>R(x-r,y-r,r*2+2,r*2+2,ICE));
 layer(.26,()=>poly([x-r,y-7,x-r*.45,y-r,x+3,y-r,x-r,y+r*.52],IVORY));g.restore();
 L(x-r*.72,y-r*.5,x-r*.5,y-r*.74,IVORY,2);R(x-r*.4,y-r*.8,r*.19,2,IVORY)
}
function target(x,y,rr,c=CORAL){
 ring(x,y,rr,c,2);ring(x,y,rr*.63,c,2);E(x,y,3,3,c);
 for(let i=0;i<4;i++){let a=i*PI/2;L(x+cos(a)*(rr-6),y+sin(a)*(rr-6),x+cos(a)*(rr+6),y+sin(a)*(rr+6),c,2)}
}
function rejectMark(x,y,s=1){
 group(x,y,s,()=>{
  ring(0,0,29,IVORY,5);ring(0,0,28,'#dc3439',4);ring(0,0,22,'#dc3439',1);
  L(-11,-11,11,11,'#e73538',6);L(-11,11,11,-11,'#e73538',6);
  for(let i=0;i<15;i++)E(cos(i*11)*(29+rnd(i)*5),sin(i*11)*(29+rnd(i)*5),1,1,RED)
 })
}
function stamp(x,y,s=1,press=0){
 at(x,y,()=>{
 shadow(1,2,40-6*press,6,.26);
 Box(-31,-16,62,18,'#8c283f',INK,4,3);R(-27,-5,54,4,'#ef5250');
 Box(-34,-25,68,16,'#a65b46',INK,4,3);R(-30,-21,59,4,'#ffae57');R(-25,-17,17,2,'#ed8353');
 Box(-12,-55,24,34,'#a05246',INK,3,3);R(-8,-48,6,24,'#fb9d52');
 E(0,-53,19,17,INK);E(0,-54,16,14,'#b75a49');E(-3,-57,12,10,'#e9844b');R(-10,-62,9,3,'#ffcb75');
 },s,s*(1-.1*press))
}
function officeCard(x,y,w,h,name,kind,bw,shift=0){
 postcard(x,y,w,h,kind,bw,shift);
 const col=kind==='liner'?'#ff9971':'#ffe392';
 Box(x+6,y-16,42,20,col,INK,2,1);txt(name,x+27,y-6,INK);
 tape(x+w*.68,y+1,w*.21)
}
function dashLine(x,y,xx,yy,col,step=6){
 let dist=Math.hypot(xx-x,yy-y);
 for(let a=0;a<dist;a+=step){let a2=min(a+step*.56,dist);
 L(mix(x,xx,a/dist),mix(y,yy,a/dist),mix(x,xx,a2/dist),mix(y,yy,a2/dist),col,1)}
}
function traceBoat(x,y,w,col,part=1){
 let points=[[-25,-13],[-14,-1],[14,-1],[25,-13],[9,-8],[1,-18],[-6,-8],[-25,-13]];
 for(let j=0;j<(points.length-1)*part;j++){
  let [a,b]=points[j],[c,d]=points[j+1];dashLine(x+a*w/50,y+b*w/50,x+c*w/50,y+d*w/50,col,5)
 }}
function sticky(x,y,w,type,k=1){
 group(x,y,k,()=>{
 let col=['#ffe097','#a8dad7','#ffb48b'][type],a=-w/2;
 B(a+3,a+4,w,w,'#35293d',2);
 poly([a,a,-a,a,-a,-a-14,-a-14,-a,a,-a],col,INK,2);
 poly([-a-14,-a,-a-14,-a-14,-a,-a-14],'#fff4ce',INK);
 R(a+2,a+2,w-4,8,'#ffedc4');tape(0,a,28);
 if(type===0){E(0,0,21,21,'#f4a451');E(-2,-2,19,19,'#fff3bb');glint(17,-16,4,IVORY);glint(-24,6,3,'#f88c49')}
 if(type===1){for(let i=0;i<3;i++){let x=-14+i*13,m=-6-i*5;poly([x-17,14,x,m,x+17,14],i===1?'#38617b':'#54778e',INK);poly([x-6,m+8,x,m+1,x+6,m+8],PAPER)}R(-25,18,45,2,TEAL)}
 if(type===2){boat(0,10,58);R(-18,13,38,2,'#ffe6c2')}
 })
}
function paperDust(x,y,life){
 if(life<0||life>1)return;for(let k=0;k<14;k++){let m=9+k*31,xx=x+(rnd(m)-.5)*165*O(0,1,life),yy=y-(.5+rnd(m+4))*53*sin(life*PI)+life*life*45;
 layer(1-S(.6,1,life),()=>R(xx,yy,2+abs(cos(life*15+m))*5,3,k%2?PAPER:GOLD))}
}

