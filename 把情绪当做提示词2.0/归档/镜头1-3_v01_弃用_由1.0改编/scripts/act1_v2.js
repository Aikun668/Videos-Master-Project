// 别把情绪当成提示词 2.0 · 镜头1-3 专属表演。
// 结构/运镜手法（camTo/shake/bounce/rays/pulse、studio() 调用方式）改编自旧项目 scripts/act1.js 的
// roles.hope / roles.storm / roles.burn，仅替换锚点时间、气泡内容为 v2 镜头1-3 的内容。
// kun 专用姿态（sit_desk/type/angry_point/slump_tired）在素材库里还没有新姿态关键帧，
// 这里用现有 studio()/drawKun 的参数化系统（mood/lean/bob/force/press/typing）去近似：
//  - kun.type          -> studio({typing, bob, press}) 驱动的 deskHands() 打字手部动画
//  - 情绪绷紧           -> lean 线性爬升 + mood 在临近镜头尾声切到 angry
//  - kun.angry_point    -> 用 force 的 kfPhase 脉冲（windup/contact/land）模拟每次甩手砸击的蓄力-接触-停住，
//                         这与旧项目 roles.storm 处理同一叙事节拍（三连爆发）用的是完全相同的近似手法
//  - kun.slump_tired     -> mood:'tired' + bob 正向位移（身体下沉）+ lean 回收
// 气泡文字：愤怒气泡用标点符号（?! / !!!）和涂鸦线团代替完整长句，
// 因为 480x270 的小气泡在这套位图字体下放不下一整句台词——这正是旧项目自己对同类镜头（三连喊话）的处理方式，
// 这里延续同样的视觉约定，不是偷懒，在交付报告里会如实说明。

roles.shot1=()=>{
 // cues: q[0]=好想法气泡弹出(全局1.76s) q[1]=绷紧到最大(全局4.20s)
 let [bubbleCue,tenseCue]=q;
 let rampStart=2.00, angryStart=3.80, smileA=1.55, smileB=1.90;
 let prog=S(rampStart,4.00,t);
 let mood=t>=angryStart?'angry':(t>smileA&&t<smileB?'smile':'normal');
 let typing=gate(0,2.00,.12);
 let writeLen=rd(40*S(.05,1.90,t));
 studio({mood,kind:'blank',write:writeLen,typing,
  lean:rd(4*prog),bob:rd(2*sin(t*16))*typing,
  press:typing>.3?7:-1,time:22*60+5});
 if(t>=bubbleCue-.05&&t<3.4){
  let k=bounce(bubbleCue,.22);
  let fadeOut=1-S(2.6,3.4,t); // 在情绪转紧吞没画面前，念头气泡先淡出，避免和后面的生气表情同屏打架
  layer(fadeOut,()=>{
   group(150,54,k,()=>{
    bubble(0,0,70,42,-16,28,'#fff6de',INK,'thought');
    // “好想法”——用一个小灯泡涂鸦代表念头，而不是把整句文字塞进气泡
    E(0,-3,9,11,'#ffe078');R(-3,8,6,5,'#9aa0ad');R(-2,13,4,2,'#6d7280');
    for(let r=0;r<6;r++){let a=r/6*TAU;L(cos(a)*14,-3+sin(a)*14,cos(a)*18,-3+sin(a)*18,'#ffd368',1)}
   });
   sparkles(150,50,30,6,(t-bubbleCue)/.6,'#ffd368');
  });
 }
 camTo(1.02+.06*S(0,4.36,t),240,131);
};

roles.shot2=()=>{
 // q[0..2]=三次甩手接触瞬间(全局5.24/7.16/8.12s)
 let [s1,s2,s3]=q;
 let hitPhase=0;
 for(const tt of q){ if(t>=tt-.26&&t<tt+.18) hitPhase=kfPhase(t,{windup:tt-.26,contact:tt-.02,land:tt+.18}) }
 let overshoot=t>=s3-.02&&t<s3+.2;
 studio({kind:'blank',mood:t>=s3-.08?'shout':'angry',talk:true,typing:.7,
  force:hitPhase===1?.4:hitPhase===2?1:0,
  press:hitPhase?7:-1,
  lean:hitPhase?0:rd(3+2*sin(t*25)),
  bob:hitPhase===1?-3:hitPhase===2?(overshoot?7:5):0,
  jump:hitPhase===2?3:0,write:40,time:22*60+20});
 anger(169,86,1.25+.15*sin(t*20));
 if(t>=s1&&t<s2){
  let k=bounce(s1,.2);
  group(158,56,k,()=>{bubble(0,0,105,55,-14,34,'#ffbe71',INK,'shout');titleTxt('?!',0,-2,CORAL,3,INK)});
 } else if(t>=s2&&t<s3){
  let k=bounce(s2,.2);
  group(158,56,k,()=>{bubble(0,0,105,55,-14,34,'#f4a33e',INK,'shout');tangle(0,0,24,CORAL,3)});
 } else if(t>=s3){
  let k=bounce(s3,.16+(overshoot?.02:0));
  group(158,56,k,()=>{bubble(0,0,105,55,-14,34,'#ed4848',INK,'shout');titleTxt('!!!',0,-3,IVORY,3,INK);glint(-52,-8,4,GOLD)});
 }
 for(let tt of q){rays(169,86,34,(t-tt)/.3,GOLD,9);pulse(tt,IVORY,.14,.14)}
 camTo(1.28,232,126);
 shake(s1,2.4);shake(s2,2.4);shake(s3,3.2)
};

roles.shot3=()=>{
 // q[0]=叹气(全局10.12s)
 let [sighCue]=q;
 let slumpEnd=1.40; // 9.20->10.60s, 对应局部 0->1.40s
 let k=S(0,slumpEnd,t);
 let dim=S(0,7.09,t)*.12;
 studio({kind:'blank',mood:t<slumpEnd?'angry':'tired',typing:0,force:0,hands:true,
  lean:mix(4,-2,k),bob:mix(0,5,k),write:40,time:23*60+45});
 layer(dim,()=>R(0,0,W,H,K));
 if(t>=sighCue-.05&&t<slumpEnd+.35){
  let p=O(sighCue,slumpEnd+.3);
  vapor(150,95,.72,.85*(1-p*.25),t-sighCue+.15);
 }
 // z 用 1.0 而不是 <1：引擎的 cam.z<1（画面比输出画布小）这条路径在旧项目里从没被实际用过，
 // 之前试过 0.92 会在画面四周露出黑边（哪怕清空重影后观感也不理想），这里改成贴满画布的构图，
 // 仍然比镜头2的 1.28 更远，足够体现“拉远到全景”的对比。
 camTo(1.0,245,138);
};
