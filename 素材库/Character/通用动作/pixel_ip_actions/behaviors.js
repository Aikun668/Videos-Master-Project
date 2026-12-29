/* Pixel IP animation engine. No dependencies. Time is in seconds, coordinates in logical pixels. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.PixelIP=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
const SOURCE={"basketball":{"offset":[3,13],"cells":[[2,0,"#18181b"],[3,0,"#18181b"],[4,0,"#18181b"],[5,0,"#18181b"],[1,1,"#18181b"],[2,1,"#de813b"],[3,1,"#de813b"],[4,1,"#de813b"],[5,1,"#de813b"],[6,1,"#18181b"],[0,2,"#18181b"],[1,2,"#de813b"],[2,2,"#de813b"],[3,2,"#de813b"],[4,2,"#18181b"],[5,2,"#de813b"],[6,2,"#de813b"],[7,2,"#18181b"],[0,3,"#18181b"],[1,3,"#18181b"],[2,3,"#de813b"],[3,3,"#de813b"],[4,3,"#18181b"],[5,3,"#de813b"],[6,3,"#de813b"],[7,3,"#18181b"],[0,4,"#18181b"],[1,4,"#de813b"],[2,4,"#18181b"],[3,4,"#18181b"],[4,4,"#18181b"],[5,4,"#18181b"],[6,4,"#18181b"],[7,4,"#18181b"],[0,5,"#18181b"],[1,5,"#de813b"],[2,5,"#de813b"],[3,5,"#de813b"],[4,5,"#18181b"],[5,5,"#de813b"],[6,5,"#de813b"],[7,5,"#18181b"],[1,6,"#18181b"],[2,6,"#de813b"],[3,6,"#de813b"],[4,6,"#18181b"],[5,6,"#de813b"],[6,6,"#18181b"],[2,7,"#18181b"],[3,7,"#18181b"],[4,7,"#18181b"],[5,7,"#18181b"]]},"character":{"offset":[4,0],"cells":[[5,0,"#18181b"],[6,0,"#18181b"],[7,0,"#18181b"],[8,0,"#18181b"],[9,0,"#18181b"],[10,0,"#18181b"],[11,0,"#18181b"],[12,0,"#18181b"],[13,0,"#18181b"],[3,1,"#18181b"],[4,1,"#18181b"],[5,1,"#dedde1"],[6,1,"#dedde1"],[7,1,"#dedde1"],[8,1,"#dedde1"],[9,1,"#dedde1"],[10,1,"#dedde1"],[11,1,"#dedde1"],[12,1,"#dedde1"],[13,1,"#dedde1"],[14,1,"#18181b"],[15,1,"#18181b"],[16,1,"#18181b"],[3,2,"#18181b"],[4,2,"#18181b"],[5,2,"#dedde1"],[6,2,"#dedde1"],[7,2,"#dedde1"],[8,2,"#dedde1"],[9,2,"#dedde1"],[10,2,"#dedde1"],[11,2,"#dedde1"],[12,2,"#dedde1"],[13,2,"#dedde1"],[14,2,"#18181b"],[15,2,"#18181b"],[16,2,"#18181b"],[1,3,"#18181b"],[2,3,"#18181b"],[3,3,"#dedde1"],[4,3,"#dedde1"],[5,3,"#dedde1"],[6,3,"#dedde1"],[7,3,"#dedde1"],[8,3,"#dedde1"],[9,3,"#dedde1"],[10,3,"#dedde1"],[11,3,"#dedde1"],[12,3,"#dedde1"],[13,3,"#dedde1"],[14,3,"#dedde1"],[15,3,"#dedde1"],[16,3,"#dedde1"],[17,3,"#18181b"],[18,3,"#18181b"],[1,4,"#18181b"],[2,4,"#18181b"],[3,4,"#dedde1"],[4,4,"#dedde1"],[5,4,"#dedde1"],[6,4,"#dedde1"],[7,4,"#dedde1"],[8,4,"#dedde1"],[9,4,"#dedde1"],[10,4,"#dedde1"],[11,4,"#dedde1"],[12,4,"#dedde1"],[13,4,"#dedde1"],[14,4,"#dedde1"],[15,4,"#dedde1"],[16,4,"#dedde1"],[17,4,"#18181b"],[18,4,"#18181b"],[0,5,"#18181b"],[1,5,"#18181b"],[2,5,"#dedde1"],[3,5,"#dedde1"],[4,5,"#dedde1"],[5,5,"#dedde1"],[6,5,"#dedde1"],[7,5,"#dedde1"],[8,5,"#dedde1"],[9,5,"#dedde1"],[10,5,"#ffe078"],[11,5,"#ffe078"],[12,5,"#ffe078"],[13,5,"#ffe078"],[14,5,"#dedde1"],[15,5,"#dedde1"],[16,5,"#dedde1"],[17,5,"#dedde1"],[18,5,"#dedde1"],[19,5,"#18181b"],[0,6,"#18181b"],[1,6,"#18181b"],[2,6,"#dedde1"],[3,6,"#dedde1"],[4,6,"#dedde1"],[5,6,"#dedde1"],[6,6,"#dedde1"],[7,6,"#dedde1"],[8,6,"#dedde1"],[9,6,"#dedde1"],[10,6,"#ffe078"],[11,6,"#ffe078"],[12,6,"#ffe078"],[13,6,"#ffe078"],[14,6,"#dedde1"],[15,6,"#dedde1"],[16,6,"#dedde1"],[17,6,"#dedde1"],[18,6,"#dedde1"],[19,6,"#18181b"],[0,7,"#18181b"],[1,7,"#dedde1"],[2,7,"#dedde1"],[3,7,"#dedde1"],[4,7,"#dedde1"],[5,7,"#a6a5ae"],[6,7,"#a6a5ae"],[7,7,"#ffe078"],[8,7,"#ffe078"],[9,7,"#ffe078"],[10,7,"#ffe078"],[11,7,"#ffe078"],[12,7,"#ffe078"],[13,7,"#ffe078"],[14,7,"#dedde1"],[15,7,"#dedde1"],[16,7,"#dedde1"],[17,7,"#dedde1"],[18,7,"#dedde1"],[19,7,"#18181b"],[0,8,"#18181b"],[1,8,"#dedde1"],[2,8,"#dedde1"],[3,8,"#a6a5ae"],[4,8,"#a6a5ae"],[5,8,"#a6a5ae"],[6,8,"#a6a5ae"],[7,8,"#ffffff"],[8,8,"#ffffff"],[9,8,"#ffffff"],[10,8,"#ffe078"],[11,8,"#ffe078"],[12,8,"#ffe078"],[13,8,"#ffffff"],[14,8,"#ffffff"],[15,8,"#ffffff"],[16,8,"#dedde1"],[17,8,"#dedde1"],[18,8,"#dedde1"],[19,8,"#18181b"],[0,9,"#18181b"],[1,9,"#dedde1"],[2,9,"#dedde1"],[3,9,"#a6a5ae"],[4,9,"#a6a5ae"],[5,9,"#ffe078"],[6,9,"#ffe078"],[7,9,"#ffffff"],[8,9,"#ffffff"],[9,9,"#18181b"],[10,9,"#ffe078"],[11,9,"#ffe078"],[12,9,"#ffe078"],[13,9,"#ffffff"],[14,9,"#ffffff"],[15,9,"#18181b"],[16,9,"#dedde1"],[17,9,"#dedde1"],[18,9,"#dedde1"],[19,9,"#18181b"],[0,10,"#18181b"],[1,10,"#18181b"],[2,10,"#18181b"],[3,10,"#a6a5ae"],[4,10,"#a6a5ae"],[5,10,"#ffe078"],[6,10,"#ffe078"],[7,10,"#ffffff"],[8,10,"#ffffff"],[9,10,"#18181b"],[10,10,"#ffe078"],[11,10,"#ffe078"],[12,10,"#ffe078"],[13,10,"#ffffff"],[14,10,"#ffffff"],[15,10,"#18181b"],[16,10,"#ffe078"],[17,10,"#18181b"],[18,10,"#18181b"],[19,10,"#18181b"],[1,11,"#18181b"],[2,11,"#18181b"],[3,11,"#ffe078"],[4,11,"#ffe078"],[5,11,"#ffe078"],[6,11,"#f04438"],[7,11,"#ffffff"],[8,11,"#ffffff"],[9,11,"#ffffff"],[10,11,"#ffe078"],[11,11,"#ffe078"],[12,11,"#ffe078"],[13,11,"#ffffff"],[14,11,"#ffffff"],[15,11,"#ffffff"],[16,11,"#f04438"],[17,11,"#ffe078"],[18,11,"#18181b"],[1,12,"#18181b"],[2,12,"#18181b"],[3,12,"#ffe078"],[4,12,"#ffe078"],[5,12,"#ffe078"],[6,12,"#f04438"],[7,12,"#ffe078"],[8,12,"#ffe078"],[9,12,"#18181b"],[10,12,"#f4a33e"],[11,12,"#f4a33e"],[12,12,"#f4a33e"],[13,12,"#f4a33e"],[14,12,"#18181b"],[15,12,"#ffe078"],[16,12,"#f04438"],[17,12,"#ffe078"],[18,12,"#18181b"],[1,13,"#18181b"],[2,13,"#18181b"],[3,13,"#18181b"],[4,13,"#ffe078"],[5,13,"#ffe078"],[6,13,"#ffe078"],[7,13,"#ffe078"],[8,13,"#ffe078"],[9,13,"#18181b"],[10,13,"#18181b"],[11,13,"#18181b"],[12,13,"#18181b"],[13,13,"#18181b"],[14,13,"#18181b"],[15,13,"#ffe078"],[16,13,"#ffe078"],[17,13,"#18181b"],[18,13,"#18181b"],[3,14,"#18181b"],[4,14,"#ffe078"],[5,14,"#ffe078"],[6,14,"#ffe078"],[7,14,"#ffe078"],[8,14,"#ffe078"],[9,14,"#ffe078"],[10,14,"#ffe078"],[11,14,"#ffe078"],[12,14,"#ffe078"],[13,14,"#ffe078"],[14,14,"#ffe078"],[15,14,"#ffe078"],[16,14,"#18181b"],[3,15,"#18181b"],[4,15,"#18181b"],[5,15,"#18181b"],[6,15,"#18181b"],[7,15,"#18181b"],[8,15,"#18181b"],[9,15,"#18181b"],[10,15,"#18181b"],[11,15,"#18181b"],[12,15,"#18181b"],[13,15,"#18181b"],[14,15,"#18181b"],[15,15,"#18181b"],[16,15,"#18181b"],[17,15,"#18181b"],[2,16,"#18181b"],[3,16,"#18181b"],[4,16,"#18181b"],[5,16,"#18181b"],[6,16,"#39393f"],[7,16,"#dedde1"],[8,16,"#dedde1"],[9,16,"#39393f"],[10,16,"#39393f"],[11,16,"#39393f"],[12,16,"#39393f"],[13,16,"#dedde1"],[14,16,"#dedde1"],[15,16,"#39393f"],[16,16,"#18181b"],[17,16,"#18181b"],[18,16,"#18181b"],[19,16,"#18181b"],[2,17,"#18181b"],[3,17,"#39393f"],[4,17,"#39393f"],[5,17,"#18181b"],[6,17,"#39393f"],[7,17,"#39393f"],[8,17,"#dedde1"],[9,17,"#39393f"],[10,17,"#39393f"],[11,17,"#39393f"],[12,17,"#39393f"],[13,17,"#dedde1"],[14,17,"#39393f"],[15,17,"#39393f"],[16,17,"#18181b"],[17,17,"#39393f"],[18,17,"#39393f"],[19,17,"#18181b"],[2,18,"#18181b"],[3,18,"#39393f"],[4,18,"#39393f"],[5,18,"#18181b"],[6,18,"#39393f"],[7,18,"#39393f"],[8,18,"#dedde1"],[9,18,"#39393f"],[10,18,"#39393f"],[11,18,"#39393f"],[12,18,"#39393f"],[13,18,"#dedde1"],[14,18,"#39393f"],[15,18,"#39393f"],[16,18,"#18181b"],[17,18,"#39393f"],[18,18,"#39393f"],[19,18,"#18181b"],[2,19,"#18181b"],[3,19,"#39393f"],[4,19,"#39393f"],[5,19,"#18181b"],[6,19,"#39393f"],[7,19,"#39393f"],[8,19,"#dedde1"],[9,19,"#39393f"],[10,19,"#dedde1"],[11,19,"#dedde1"],[12,19,"#39393f"],[13,19,"#dedde1"],[14,19,"#39393f"],[15,19,"#39393f"],[16,19,"#18181b"],[17,19,"#39393f"],[18,19,"#39393f"],[19,19,"#18181b"],[2,20,"#18181b"],[3,20,"#ffe078"],[4,20,"#ffe078"],[5,20,"#18181b"],[6,20,"#39393f"],[7,20,"#39393f"],[8,20,"#39393f"],[9,20,"#39393f"],[10,20,"#39393f"],[11,20,"#39393f"],[12,20,"#39393f"],[13,20,"#39393f"],[14,20,"#39393f"],[15,20,"#39393f"],[16,20,"#18181b"],[17,20,"#ffe078"],[18,20,"#ffe078"],[19,20,"#18181b"],[5,21,"#18181b"],[6,21,"#18181b"],[7,21,"#18181b"],[8,21,"#18181b"],[9,21,"#18181b"],[12,21,"#18181b"],[13,21,"#18181b"],[14,21,"#18181b"],[15,21,"#18181b"],[16,21,"#18181b"],[5,22,"#18181b"],[6,22,"#39393f"],[7,22,"#39393f"],[8,22,"#39393f"],[9,22,"#18181b"],[12,22,"#18181b"],[13,22,"#39393f"],[14,22,"#39393f"],[15,22,"#39393f"],[16,22,"#18181b"]]}};
const K='#18181b',B='#39393f',Y='#ffe078',O='#f4a33e',W='#ffffff';
const WIDTH=36,HEIGHT=32,ORIGIN={x:10,y:4},GROUND=27;
const ACTIONS=Object.freeze({idle:{label:'待机',duration:3.2},talk:{label:'说话',duration:1.2},blink:{label:'眨眼',duration:2.4},nod:{label:'点头',duration:1.4},shake:{label:'摇头',duration:1.6},gesture:{label:'单手解释',duration:2.0},point:{label:'指向',duration:2.0},walk:{label:'走路（正面踏步）',duration:0.8},think:{label:'思考',duration:2.8},surprise:{label:'惊讶',duration:1.8}});
const WALK_SLEEVES = {
 forward: ['.####.', '.#BB##', '..#BB#', '..#YY#', '..####'],
 back:    ['.####.', '##BB#.', '#BB##.', '#BB##.', '#YY##.', '#####.'],
};
const SLEEVE_COLORS = {'#':K, B, Y};
const mod=(x,n)=>((x%n)+n)%n;
const key=(x,y)=>`${x},${y}`;

// Side views are pixel art on the same grid as the approved front view.
const HEAD_INK = {'#': K, h: '#dedde1', s: '#a6a5ae', y: Y, w: W, r: '#f04438', o: O};
const SHAKE_HEAD = {
 left: [
  '.##hhhhhhhhhhhhh##..',
  '.##hhhhhhhhhhhhh##..',
  '##hhhhhhhyyyyhhhhh#.',
  '##hhhhhhhyyyyhhhhh#.',
  '#hhhssyyyyyyyhhhhh#.',
  '#hhssswwwyyywwwhhh#.',
  '#hhsyyww#yyyww#hhh#.',
  '###syyww#yyyww#yy##.',
  '.##yyrwwwyyywwwry#..',
  '.##yyryy#oooo#yry#..',
  '.###yyyy######yy##..',
  '...#yyyyyyyyyyyy#...',
 ],
 right: [
  '..##hhhhhhhhhhhhh##.',
  '..##hhhhhhhhhhhhh##.',
  '.#hhhhhhhhhyyyyhhhh#',
  '.#hhhhhhhhhyyyyhhhh#',
  '.#hhhhssyyyyyyyhhhh#',
  '.#hssssswwwyyywwwhh#',
  '.#hsssyyww#yyyww#hh#',
  '.##sssyyww#yyyww#y##',
  '..##yyyrwwwyyywwwry#',
  '..##yyyryy#oooo#yry#',
  '..##yyyyyy######yy##',
  '...#yyyyyyyyyyyyy#..',
 ],
};

function shakeDirection(time) {
 // One turn each way, with a short front view between the two holds (8, 4, 8 ticks at 60 Hz).
 const tick = Math.floor(time * 60 + 1e-8);
 if (tick >= 14 && tick < 22) return -1;
 if (tick >= 26 && tick < 34) return 1;
 return 0;
}

function setShakePose(head, direction) {
 const rows = direction < 0 ? SHAKE_HEAD.left : SHAKE_HEAD.right;
 for (const [index, row] of rows.entries()) {
  for (let x = 0; x < row.length; x++) {
   const position = key(x, index + 3);
   if (row[x] === '.') head.delete(position);
   else head.set(position, HEAD_INK[row[x]]);
  }
 }
}

function orderedCells(pixels, dx = 0, dy = 0) {
 return Array.from(pixels, ([coordinate, color]) => {
  const [x, y] = coordinate.split(',').map(Number);
  return {x:x+dx, y:y+dy, color};
 }).sort((a, b) => a.y-b.y || a.x-b.x);
}

function drawSleeve(arm, outsideX, inward, pose) {
 for (const [row, pixels] of WALK_SLEEVES[pose].entries()) {
  for (const [column, pixel] of Array.from(pixels).entries()) {
   if (pixel !== '.') arm.set(key(outsideX + inward * column, 16 + row), SLEEVE_COLORS[pixel]);
  }
 }
}
function frame(action='idle',seconds=0,options={}){
 if(!ACTIONS[action])throw new RangeError('Unknown action: '+action);
 if(!Number.isFinite(seconds))throw new TypeError('seconds must be finite');
 const t=mod(seconds,ACTIONS[action].duration), m=new Map();
 const head=new Map(),torso=new Map(),legs=new Map(),arm=new Map();
 for(const [x,y,c] of SOURCE.character.cells){const target=y<=15?head:y>=21?legs:x>=16?arm:torso;target.set(key(x,y),c);}
 function paint(dst,x,y,w,h,c){for(let j=y;j<y+h;j++)for(let i=x;i<x+w;i++)dst.set(key(i,j),c);}
 function transfer(src,dx,dy){for(const [k,c] of src){const [x,y]=k.split(',').map(Number);m.set(key(x+dx,y+dy),c);}}
 let bob=0,hy=0,pose='down',mouth=false,blink=false;
 if(action==='idle'){bob=t>1.4&&t<1.7?-1:0;blink=t>2.65&&t<2.82;}
 if(action==='talk')mouth=[true,false,true,true,false,false][Math.floor(t*5)%6];
 if(action==='blink')blink=t>.78&&t<1.02;
 if(action==='nod')hy=t>.30&&t<.52?1:t>.76&&t<.98?1:0;
 if(action==='gesture')pose=t>.28&&t<1.55?'gesture':'down';
 if(action==='point')pose=t>.25&&t<1.65?'point':'down';
 if(action==='think'){pose=t>.3&&t<2.45?'think':'down';blink=t>1.6&&t<1.82;}
 if(action==='surprise'){const active=t>.2&&t<1.3;pose=active?'gesture':'down';mouth=active;bob=t>.2&&t<.42?-1:0;}
 if(options.talking===true)mouth=Math.floor(seconds*6)%2===0;
 if(options.blink===true)blink=true;
 if(options.neutral===true){bob=hy=0;pose='down';mouth=blink=false;}
 const turn = action === 'shake' && !options.neutral ? shakeDirection(t) : 0;
 if (turn) setShakePose(head, turn);
 if (blink) {
  for (const x of [7,13]) {
   paint(head,x+turn,8,3,4,Y);
   paint(head,x+turn,10,3,1,K);
  }
 }
 if (mouth) {
  paint(head,10+turn,12,4,1,O);
  paint(head,10+turn,13,4,1,K);
  paint(head,10+turn,14,4,1,O);
  paint(head,9+turn,14,1,1,K);
  paint(head,14+turn,14,1,1,K);
 }
 const stepping = action === 'walk' && !options.neutral;
 // Keep the ball behind the torso edge while the sleeves swing in front of it.
 for (const [x, y, color] of SOURCE.basketball.cells) {
  const behindSleeve = stepping && x >= 3 && y >= 3;
  m.set(key(x + 9, y + 17 + bob), behindSleeve ? K : color);
 }
 // Legs are kept on their original grid; front-facing stepping, not a side-view walk cycle.
 const phase=stepping?Math.floor(t*5)%4:0;
 if(!stepping)transfer(legs,ORIGIN.x,ORIGIN.y+bob);
 else for(const [k,c] of legs){const [x,y]=k.split(',').map(Number);const lift=x<11?(phase===1?-1:0):(phase===3?-1:0);m.set(key(x+ORIGIN.x,y+ORIGIN.y+lift),c);}
 if (stepping && (phase === 1 || phase === 3)) {
  // The neutral left sleeve is stored with the torso. Replace both sleeves for the walk cycle.
  for (let y = 16; y <= 20; y++) {
   for (let x = 2; x <= 4; x++) torso.delete(key(x, y));
  }
  arm.clear();
  const leftPose = phase === 1 ? 'back' : 'forward';
  const rightPose = phase === 1 ? 'forward' : 'back';
  drawSleeve(arm, 1, 1, leftPose);
  drawSleeve(arm, 20, -1, rightPose);
 }
 transfer(torso,ORIGIN.x,ORIGIN.y+bob);
 // Repaint a discrete silhouette rather than rotating a pixel arm.
 if(pose!=='down'){
  arm.clear();
  if(pose==='point'){
   paint(arm, 16, 16, 7, 3, K);
   paint(arm, 17, 17, 3, 1, B);
   paint(arm, 20, 17, 2, 1, Y);
  }else if(pose==='gesture'){
   paint(arm, 16, 16, 5, 4, K);
   paint(arm, 17, 17, 3, 2, B);
   paint(arm, 19, 15, 3, 3, K);
   paint(arm, 20, 16, 1, 1, Y);
   paint(arm, 20, 17, 1, 1, B);
  }else if(pose==='think'){
   paint(arm,16,16,4,4,K);paint(arm,17,17,2,2,B);paint(arm,18,14,3,4,K);paint(arm,19,15,1,2,Y);
  }
 }
 transfer(arm,ORIGIN.x,ORIGIN.y+bob);
 transfer(head,ORIGIN.x,ORIGIN.y+bob+hy);
 return {width:WIDTH,height:HEIGHT,ground:GROUND,action,time:t,cells:orderedCells(m)};
}

function svgCells(cells) {
 return cells.map(({x,y,color}) => `<rect x="${x}" y="${y}" width="1" height="1" fill="${color}"/>`).join('');
}

function toSVG(action='idle', seconds=0, options={}) {
 const f = frame(action, seconds, options);
 const scale = options.scale || 1;
 return `<svg xmlns="http://www.w3.org/2000/svg" width="${f.width*scale}" height="${f.height*scale}" viewBox="0 0 ${f.width} ${f.height}" shape-rendering="crispEdges">${svgCells(f.cells)}</svg>`;
}

function drawCells(ctx, cells, scale, x, y) {
 for (const cell of cells) {
  ctx.fillStyle = cell.color;
  ctx.fillRect(x + cell.x*scale, y + cell.y*scale, scale, scale);
 }
}

function draw(ctx, action='idle', seconds=0, options={}) {
 const f = frame(action, seconds, options);
 const scale = options.scale || 1;
 const x = options.x || 0;
 const y = options.y || 0;
 ctx.imageSmoothingEnabled = false;
 drawCells(ctx, f.cells, scale, x, y);
 return f;
}
return Object.freeze({ACTIONS,WIDTH,HEIGHT,GROUND,frame,toSVG,draw});
});
