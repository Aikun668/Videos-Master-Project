// 由 B 版样片 preview.html 自动抽取：poses 与街景绘制函数（仅把窗光透明度改为随 GLOW 缩放，其余不改）
const poses={"sit":["","","","","","","","..............#########","...........###hhhhhhhhh##","..........##hhhhhhhhhhhhh#","..........#hhhhhhhhhhhhhhh#",".........#hhhhhhhhhhhhhhhh#","........##hhhhhhhhhhhhyyyy#","........#hhhhhhhhhhhyyyyyy#","........#hhhhhhhhhssyyyyyy#","........#hhhhhhhsssyyywwwy#","........#hhhhhsssyyyyyww#y#","........##hhhssyyyyyyyww#y#",".........##hssyyyyyryywwwy###","........#####yyyyyyryyyy#ooo#",".......#aaa#ayyyyyyyyyyy####",".......##aa#a#yyyyyyyyyyy####",".......#a#################bb##",".......#aaa###bb#bbbhbb##bbyb##","........#aa###bb#bbbhbb##bbbb####",".........#####bbbbbbbbb####bbb#b#","..............###########.#######","","","","",""],"reach":["","","","","","..............#########","............##hhhhhhhhh###","...........#hhhhhhhhhhhhh##","..........#hhhhhhhhhhhhhhh#","..........#hhhhhhhhhhhhhhhh#","..........#yyyyhhhhhhhhhhhh##","..........#yyyyyyhhhhhhhhhhh#","..........#yyyyyysshhhhhhhhh#","..........#ywwwyyyssshhhhhhh#","..........#y#wwyyyyyssshhhhh#","..........#y#wwyyyyyyysshhh##","........###ywwwyyryyyyyssh##","........#ooo#yyyyryyyyyy#####a#",".........####yyyyyyyyyyy#.aa#aa#","...........#y########yy##.aa#aa#","...........###bbbbbb#####b######",".........###bbbb#####bb#bb#a#aa#","........#yybbb###b#bbbb#bb#a#a#","........#######bbb#bbbb#bb####","..............############","..............#####..#####","..............#bbb#..#bbb#","","","","",""],"stand":["","","","","...............#########",".............##hhhhhhhhh###","............#hhhhhhhhhhhhh##","...........#hhhhhhhhhhhhhhh#","...........#hhhhhhhhhhhhhhhh#","...........#yyyyhhhhhhhhhhhh##","...........#yyyyyyhhhhhhhhhhh#","...........#yyyyyysshhhhhhhhh#","...........#ywwwyyyssshhhhhhh#","...........#y#wwyyyyyssshhhhh#","...........#y#wwyyyyyyysshhh##",".........###ywwwyyryyyyyssh##",".........#ooo#yyyyryyyyyy#####","..........####yyyyyyyyyyy##aaa#","............#yyyyyyyyyyy##aa#aa#",".............#############aa#aa#",".............#hbbbb#bb#bbb######",".............#hbbbb#bb#bbb#a#aa#",".............#hbbbb#bb#bbb#a#a#",".............#bbbbb#yy#bbb####","..............############","..............#####..#####","..............#bbb#..#bbb#","","","","",""],"colors":{"#":"#18181b","h":"#dedde1","s":"#a6a5ae","y":"#ffe078","w":"#ffffff","r":"#f04438","o":"#f4a33e","a":"#de813b","b":"#39393f"}};
function tiles(x,y,w,h,cellW,cellH,colors,stagger=false) {
 ctx.save();ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
 for(let row=0;row*cellH<h;row++){
  const yy=y+row*cellH;
  for(let xx=x-(stagger&&row%2?cellW/2:0);xx<x+w;xx+=cellW){
   rect(xx,yy,cellW,cellH,colors[Math.floor(rand()*colors.length)]);
   rect(xx+1,yy+1,cellW-2,1,'#fff0df12');
   rect(xx,yy+cellH-1,cellW,1,'#2b1c3750');
   rect(xx+cellW-1,yy,1,cellH,'#352b4260');
   if(rand()>.45)rect(xx+2,yy+cellH-3,Math.ceil(rand()*7),1,'#e7d8c311');
  }
 }
 ctx.restore();
}
function distantWindow(x,y,w,h) {
 rect(x,y,w,h,'#312d3d');
 rect(x+2,y+2,w-4,h-4,'#56505e');
 rect(x+3,y+3,w-6,2,'#696677');
 rect(x+3,y+h-5,w-6,2,'#454359');
 rect(x+Math.floor(w/2),y+2,1,h-4,'#363340');
 rect(x+1,y+h,w-2,1,'#735561');
}
function grass(x,y,w,h,colors) {
 const [base,mark,highlight]=colors;
 rect(x,y,w,h,base);
 ctx.save();ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
 for(let i=0;i<Math.floor(w*h/31);i++){
  const xx=x+Math.floor(rand()*w),yy=y+Math.floor(rand()*h);
  rect(xx,yy,2+Math.floor(rand()*8),1,mark);
  if(i%11===0)rect(xx,yy-1,2,1,highlight);
 }
 ctx.restore();
}
function tree(x,y,u,tones) {
 ctx.save();ctx.translate(x,y);ctx.scale(u,u);
 const [outline,dark,mid,light]=tones;
 polygon([[-4,1],[-5,-15],[-12,-24],[-10,-29],[-2,-24],[3,-32],[7,-30],[6,-13],[5,0]],'#352a32');
 rect(-2,-20,3,20,'#614239');
 rect(1,-14,3,10,'#523a37');
 const canopy=[[-9,-53],[3,-53],[3,-50],[11,-50],[11,-46],[17,-46],[17,-42],[22,-42],[22,-36],[26,-36],[26,-28],[23,-28],[23,-23],[17,-23],[17,-20],[8,-20],[8,-17],[-10,-17],[-10,-20],[-17,-20],[-17,-23],[-22,-23],[-22,-29],[-25,-29],[-25,-37],[-22,-37],[-22,-43],[-17,-43],[-17,-47],[-13,-47],[-13,-50],[-9,-50]];
 polygon(canopy,outline);
 ctx.save();ctx.clip();
 rect(-23,-50,48,32,dark);
 polygon([[-24,-42],[-17,-42],[-17,-47],[-9,-47],[-9,-51],[5,-51],[5,-47],[14,-47],[14,-41],[19,-41],[19,-35],[14,-35],[14,-30],[4,-30],[4,-27],[-7,-27],[-7,-30],[-17,-30],[-17,-34],[-24,-34]],mid);
 polygon([[-17,-45],[-10,-45],[-10,-49],[4,-49],[4,-45],[10,-45],[10,-40],[4,-40],[4,-36],[-5,-36],[-5,-39],[-13,-39],[-13,-41],[-17,-41]],light);
 for(let i=0;i<18;i++){
  const xx=-20+Math.floor(rand()*42),yy=-48+Math.floor(rand()*30);
  rect(xx,yy,1+Math.floor(rand()*3),1,i%3===0?'#d5b27128':'#232d3028');
 }
 ctx.restore();ctx.restore();
}
function shrub(x,y,u=1) {
 ctx.save();ctx.translate(x,y);ctx.scale(u,u);
 polygon([[-10,0],[-10,-5],[-8,-5],[-8,-8],[-3,-8],[-3,-10],[4,-10],[4,-8],[8,-8],[8,-6],[11,-6],[11,0]],'#2a3030');
 rect(-8,-5,17,4,'#464b3c');
 rect(-6,-7,8,4,'#5a5d40');
 rect(0,-8,4,3,'#696748');
 rect(4,-5,5,2,'#53583d');
 ctx.restore();
}
function garden() {
 rect(0,0,320,106,gradient(0,0,0,106,[[0,'#594450'],[1,'#3c3e38']]));
 // The distant row is softened into the dusk. The nearer cottage has its own grid.
 rect(0,0,84,41,'#76565f');
 rect(0,24,84,3,'#4d3d4c');
 tiles(0,29,84,14,13,5,['#635062','#6b5462','#634e59'],true);
 distantWindow(9,4,17,14);distantWindow(41,5,19,13);
 rect(82,0,54,39,'#594453');
 rect(87,0,4,39,'#403746');
 rect(96,5,32,23,'#715560');
 rect(97,21,30,1,'#473c4d');
 rect(135,0,88,43,'#6a505e');
 distantWindow(159,4,17,16);distantWindow(194,4,17,16);
 tiles(135,28,88,12,14,5,['#594856','#624d5b','#6a505b'],true);
 rect(224,0,96,49,'#594855');
 rect(224,12,96,3,'#423a48');
 distantWindow(257,4,20,15);distantWindow(297,3,19,16);
 grass(0,41,320,36,['#45473a','#353b3565','#77725744']);
 rect(89,34,48,9,'#72646a');rect(89,38,48,2,'#504452');
 grass(76,30,16,15,['#42453a','#373b37','#6a674b']);
 shrub(90,46,.8);shrub(109,45,.78);shrub(182,60,.85);shrub(212,53,.76);
 tree(57,82,1,['#303031','#3e4840','#565746','#6a6445']);
 tree(126,82,1.12,['#2e3030','#404840','#595b41','#6c6946']);
 shrub(18,81,.9);shrub(164,79,.95);shrub(193,80,.8);
 // Low wall and iron rail.
 rect(0,77,320,30,'#342b36');
 tiles(0,86,320,19,16,6,['#57444e','#604b53','#5c4853','#67515a'],true);
 rect(0,84,320,2,'#89717a');rect(0,87,320,1,'#473947');
 rect(0,77,320,2,'#302830');
 for(let x=5;x<320;x+=7)rect(x,79,2,5,'#342b36');
 for(const x of [19,88,162,215]){
  rect(x,75,15,31,'#392d39');
  rect(x+2,84,11,20,'#6d555e');
  rect(x+4,86,7,12,'#574450');
  rect(x+5,87,5,9,'#675260');
  rect(x-1,75,17,8,'#3d303b');
  rect(x+1,76,13,4,'#89727a');
  rect(x+3,77,9,2,'#70606a');
  rect(x+1,81,13,1,'#69535d');
 }
}
function paving() {
 rect(0,105,320,47,'#71606a');
 tiles(0,108,320,36,21,18,['#7d6b71','#76666b','#78666e','#806b71','#736469']);
 rect(0,105,320,2,'#51414f');rect(0,107,320,1,'#a2858b');
 rect(0,144,320,2,'#564651');rect(0,146,320,2,'#9a7d80');
 tiles(0,148,320,5,25,5,['#745c60','#70585c','#785f65'],true);
 rect(0,153,320,2,'#332b36');
 grass(0,155,320,25,['#42463d','#30373572','#66634855']);
 shrub(24,169,.8);shrub(43,172,.62);shrub(205,177,1.1);shrub(312,173,.65);
 rect(260,153,34,27,'#302733');
 rect(263,155,28,25,'#584952');
 for(let y=158;y<180;y+=5){rect(263,y,28,2,'#3e333f');rect(264,y-1,26,1,'#79636a');}
}
function cottage() {
 const {x,y,width,height}=door;
 rect(227,56,82,50,'#2e2630');
 rect(230,60,76,43,'#977563');
 rect(230,60,76,7,'#684b4b');
 rect(230,99,76,4,'#775856');
 rect(230,64,3,38,'#5c4646');
 rect(302,64,4,39,'#574148');
 rect(234,68,1,31,'#a88773');
 rect(260,68,1,31,'#866350');
 for(let yy=71;yy<98;yy+=4)rect(235,yy,67,1,'#29203114');

 const roof=[[222,62],[222,57],[226,57],[226,50],[230,50],[230,44],[233,44],[233,38],[236,38],[236,32],[300,32],[300,38],[303,38],[303,44],[307,44],[307,50],[310,50],[310,57],[314,57],[314,64],[222,64]];
 polygon(roof,'#322430');
 ctx.save();ctx.clip();
 tiles(229,34,81,25,12,6,['#744b53','#82505a','#8a545b','#78494f','#764a53'],true);
 rect(228,35,84,1,'#ad7573');
 rect(228,54,84,3,'#5f3a43');
 ctx.restore();
 rect(223,59,90,4,'#563743');
 rect(225,59,86,1,'#bd8272');
 rect(230,63,76,2,'#372931');
 rect(244,27,10,6,'#392c34');rect(245,27,7,5,'#76535b');rect(243,27,12,2,'#98687a');

 const glow=ctx.createRadialGradient(250,78,2,250,78,24);
 glow.addColorStop(0,alphaHex('#ed9a54',0x6b*GLOW));glow.addColorStop(1,'#ed9a5400');
 rect(231,65,45,38,glow);
 rect(240,69,20,21,'#463030');rect(241,70,18,18,'#a26740');
 rect(242,71,16,16,'#d88e4e');
 rect(243,72,14,14,gradient(0,72,0,86,[[0,'#ffe1a0'],[1,'#f0ae59']]));
 rect(249,72,2,14,'#8e4e36');rect(243,78,14,1,'#8e4e36');
 rect(241,89,19,2,'#d29968');rect(240,91,20,1,'#694743');

 // One leaf. Frame, sill, porch and roof all share the same scale.
 rect(x-3,y-3,width+6,height+5,'#4b3435');
 rect(x-2,y-2,width+4,height+3,'#c08f67');
 rect(x,y,width,height,'#53414c');
 rect(x+2,y+2,width-4,height-4,'#664c51');
 rect(x+3,y+3,width-6,10,'#4b3b4a');
 rect(x+3,y+15,width-6,11,'#59464e');
 rect(x+4,y+4,width-8,1,'#78616a');
 rect(x+4,y+16,width-8,1,'#796169');
 rect(x+17,y+15,2,2,'#e4ae6a');
 rect(x+16,y+16,1,1,'#ae784a');
 rect(x-4,y-8,width+8,4,'#523635');
 rect(x-4,y-9,width+8,2,'#a37057');
 rect(x-3,100,width+6,3,'#8a6a60');rect(x-4,103,width+8,3,'#664e4d');
 rect(x-4,105,width+8,1,'#ae8a78');rect(x-5,106,width+10,2,'#534251');
 shrub(232,101,.55);shrub(305,103,.55);
 rect(240,97,18,6,'#563e3b');rect(242,98,14,4,'#95634b');shrub(248,98,.66);

 // Warm light is motivated by the window and softened along the pavers.
 polygon([[242,103],[255,103],[269,122],[220,122]],gradient(0,103,0,123,[[0,alphaHex('#eab16b',0x42*GLOW)],[1,'#f4cb8000']]));
 rect(239,107,18,1,alphaHex('#ffc979',0x26*GLOW));
}
function overlay() {
 const edge=ctx.createRadialGradient(155,112,35,155,104,180);
 edge.addColorStop(0,'#21152200');
 edge.addColorStop(.65,'#21152216');
 edge.addColorStop(1,'#21152277');
 rect(0,0,320,180,edge);
}
function shadow(center,y,width) {
 rect(center-width/2+2,y-1,width-4,3,'#3a2b3a4c');
 rect(center-width/2,y,width,1,'#32273380');
}
