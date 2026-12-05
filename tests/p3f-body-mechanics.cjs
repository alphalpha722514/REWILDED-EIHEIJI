// pose-capture.py と同じ仮の質量、足幅・接地閾値。--frames は丸める前の各コマを出す。
// --report [--reference 旧本体.html]。旧本体での切り分けには同じ脚の診断スイッチが必要。
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {measure,three}=require('./p3f-nata-pose.cjs');
const {metrics,flat}=require('./p3f-nata-control.cjs');
const V=p=>new three.Vector3().fromArray(p);
const mass=[['body','chest',.20],['chest','head',.22],['head','head',.12]];
for(const s of ['L','R']) for(const [a,b,w] of [['arm','fore',.025],['fore','hand',.02],['leg','shin',.09],['shin','foot',.05],['foot','foot',.02]]) mass.push([a+s,b+s,w]);
const totalMass=mass.reduce((n,p)=>n+p[2],0);
const cross=(a,b,c)=>(b.x-a.x)*(c.z-a.z)-(b.z-a.z)*(c.x-a.x);
function hull(points){
  const half=ordered=>{
    const h=[];
    for(const p of ordered){
      while(h.length>1&&cross(h.at(-2),h.at(-1),p)<=0) h.pop();
      h.push(p);
    }
    return h.slice(0,-1);
  };
  const sorted=points.sort((a,b)=>a.x-b.x||a.z-b.z);
  return [...half(sorted),...half(sorted.reverse())];
}
function margin(p,poly){
  if(!poly.length) return null;
  let inside=true,d=Infinity;
  for(let i=0;i<poly.length;i++){
    const a=poly[i],b=poly[(i+1)%poly.length],edge=b.clone().sub(a);
    const u=three.MathUtils.clamp(p.clone().sub(a).dot(edge)/edge.lengthSq(),0,1);
    d=Math.min(d,p.distanceTo(edge.multiplyScalar(u).add(a)));
    if(cross(a,b,p)<0) inside=false;
  }
  return inside?d:-d;
}
function inspect(rows,hz){
  let prev,feet={};
  return rows.map((r,i)=>{
    const j=r.joints,com=new three.Vector3(),knee=[],sole=[],support=[],drift={};
    for(const [a,b,w] of mass) com.addScaledVector(V(j[a]).lerp(V(j[b]),.5),w/totalMass);
    for(const s of ['L','R']){
      const shin=V(j['shin'+s]);
      knee.push(180-V(j['leg'+s]).sub(shin).angleTo(V(j['foot'+s]).sub(shin))*180/Math.PI);
      const heel=V(r[s==='L'?'heel':'heelR']),toe=V(r[s==='L'?'toe':'toeR']);
      if(Math.min(heel.y,toe.y)>.02){delete feet[s];continue;}
      support.push(s);
      heel.y=toe.y=0;
      feet[s]??=[heel,toe];
      drift[s]=Math.max(feet[s][0].distanceTo(heel),feet[s][1].distanceTo(toe));
      const w=new three.Vector3(heel.z-toe.z,0,toe.x-heel.x).setLength(.05);
      for(const p of [heel,toe]) sole.push(p.clone().add(w),p.clone().sub(w));
    }
    const poly=hull(sole),c=com.clone();c.y=0;
    const xcom=prev&&c.clone().addScaledVector(c.clone().sub(prev),hz*Math.sqrt(Math.max(.3,com.y)/9.81));
    prev=c;
    const head=new three.Vector3(0,0,1).applyQuaternion(new three.Quaternion().fromArray(j.head,3));
    return {frame:r.frame,id:r.id,t:r.t,hip:r.hip,knee,com:com.toArray(),support:support.join(''),margin:margin(c,poly),xMargin:xcom&&margin(xcom,poly),drift,
      toeL:r.toe,toeR:r.toeR,headDeg:Math.atan2(head.x,head.z)*180/Math.PI,grip:V(r.hand).distanceTo(V(r.grip)),
      bladeStep:i?V(r.tip).distanceTo(V(rows[i-1].tip)):0,tip:r.tip,hitWindow:!!r.id&&r.t>=r.a0&&r.t<=r.a1+.02,
      baseError:r.curve&&V(r.base).distanceTo(V(r.curve[1])),tipError:r.curve&&V(r.tip).distanceTo(V(r.curve[2])),
      metalError:r.curve&&V(r.metalTip).distanceTo(V(r.curve[2])),hits:r.contact};
  });
}
function span(xs){return [Math.min(...xs),xs.reduce((a,b)=>a+b,0)/xs.length,Math.max(...xs)];}
function summary(frames){
  const present=frames.map(f=>f.margin).filter(m=>m!=null);
  return {hip:span(frames.map(f=>f.hip[1])),knee:span(frames.flatMap(f=>f.knee)),margin:present.length?span(present):null,
    outside:present.filter(m=>m<0).length,air:frames.length-present.length,xmin:Math.min(...frames.map(f=>f.xMargin).filter(m=>m!=null))};
}
// 腰の移動を「主要ポーズ」「握りの到達補正後」「脚IK後」で測る。描画本体には計測コードを足さない。
function layers(){
  const stages={};
  const rows=measure(true,true,{glb:true,audit:true,prepare:({context,P,pm})=>{
    context.recordHip=stage=>{
      if(P.atk?.id!=='N1') return;
      const row=stages[P.atk.t]??={};
      row[stage]=pm.legs[0].getWorldPosition(new three.Vector3()).lerp(pm.legs[1].getWorldPosition(new three.Vector3()),.5).toArray();
    };
    vm.runInContext(`const clearBlade=nataBladeClearance,solveFeet=nataFeet;
      nataBladeClearance=function(...args){recordHip('pose');return clearBlade(...args)};
      nataFeet=function(...args){recordHip('grip');solveFeet(...args);recordHip('ik')}`,context);
  }});
  const samples=Object.values(stages);
  const max=(a,b)=>Math.max(...samples.map(r=>V(r[a]).distanceTo(V(r[b]))));
  return {atContact:stages[rows.at(-1).contact[0]],reachShift:max('pose','grip'),legShift:max('grip','ik')};
}
function transitions(hz){
  const dt=1/hz;
  const running=measure(true,true,{glb:true,audit:true,frameDt:dt,prepare:({context})=>{
    context.inputWorld=()=>({x:0,z:1,mag:1});
  }});
  assert(running.slice(1,5).every(r=>Math.min(r.toe[1],r.toeR[1],r.heel[1],r.heelR[1])<.025),'走りからの初段を支持');
  let exited=false;
  measure(true,true,{frameDt:dt,interrupt:({i,P,S,pm,sim,context})=>{
    if(i!==2) return false;
    vm.runInContext('tryDodge(false)',context);
    assert(P.dodge&&!P.atk,'初段から回避');
    context.noise=()=>{};
    for(let j=0;j<hz/2;j++) sim(dt);
    assert(!P.dodge&&S.mode==='playing'&&pm.motion47.feet,'回避から構え');
    context.inputWorld=()=>({x:0,z:1,mag:1});
    for(let j=0;j<Math.ceil(.12*hz);j++) sim(dt);
    assert(!pm.motion47.feet,'構えから歩行へ');
    context.inputWorld=()=>({x:0,z:0,mag:0});
    for(let j=0;j<hz;j++) sim(dt);
    assert(pm.motion47.feet,'歩行から構えへ');
    context.enemies[0].state='dead';
    for(let j=0;j<hz;j++) sim(dt);
    assert(!pm.motion47.feet,'敵のいない待機へ');
    context.enemies[0].state='stun';
    for(let j=0;j<hz;j++) sim(dt);
    assert(pm.motion47.feet,'敵が戻り再び構える');
    exited=true;return true;
  }});
  assert(exited);
  for(const queueOffset of [-.06,.01]){
    const r=measure(true,true,{frameDt:dt,combo:{N1:'light'},queueOffset,glb:true,audit:true});
    const i=r.findIndex(p=>p.id==='N2'),j=r.findIndex(p=>p.id==='N2'&&p.t>0);
    assert.equal(r[i].t,0);
    if(queueOffset<0) assert(r[i-1].contact.length===0&&r[i].contact.length===1,'命中と連携が同じ更新');
    for(const key of ['hip','chest','tip']){
      const before=V(r[i-1][key]).sub(V(r[i-2][key])),after=V(r[j][key]).sub(V(r[i][key]));
      assert(before.dot(after)>0,'連携直後の進行方向 '+key+' '+hz+' Hz');
    }
  }
}
if(require.main===module&&process.argv.includes('--layers')){console.log(JSON.stringify(layers()));return;}
const report=process.argv.includes('--report'), verbose=process.argv.includes('--frames');
if(require.main===module) for(const hz of [60,30]){
  for(const [name,opts] of Object.entries({idle:{stance:true,opponent:'none'},stance:{stance:true},single:{},chain:{combo:true},heavy:{kind:'heavy'}})){
    const modes=name==='stance'||name==='single'?[[true,true],[false,true],[true,false],[false,false]]:[[true,true]];
    for(const [lock,ik] of modes){
      const rows=measure(true,true,{...opts,frameDt:1/hz,glb:true,audit:true,lock,ik}), frames=inspect(rows.slice(1),hz);
      const body=summary(frames),m=metrics(rows,flat);
      if(verbose||report){
        const data=verbose?frames:{...body,frames:frames.length,drift:[m.L.largest,m.R.largest],head:m.head,headStep:m.headStep,grip:m.grip,blade:m.blade,final:m.final,baseError:m.baseError,tipError:m.tipError,metalError:m.metalTipError,hits:m.hits};
        console.log(JSON.stringify({name,hz,lock,ik,data}));continue;
      }
      if(lock&&ik&&name==='stance'){
        assert(body.hip[1]>.73&&body.knee[1]<48,'構えの腰と膝');
        assert.equal(body.outside+body.air,0,'構えの両足支持');
      }
      if(lock&&ik&&name==='chain'){
        assert.equal(frames.at(-1).support,'LR','3段目から構えに戻った両足');
      }
      if(lock&&ik&&name==='single'){
        assert(body.margin[0]>-.20&&body.outside<frames.length/2&&body.air===0,'初段の荷重');
        assert(Math.max(m.R.largest,m.L.largest)<.002,'支持点のずれ');
        assert(m.grip<.008&&m.baseError<1e-8&&m.hits.length===1,'握りと命中');
      }
    }
  }
}
// 敵の残る平地。攻撃ごとの終端が選んだ構えの支持位置に戻るかを世界座標で比べる。
function guardRecovery(){
  for(const stance of ['A','B','C']) for(const hz of [30,60]){
    const options={glb:true,audit:true,frameDt:1/hz,prepare:({context})=>{context.ATK_PROTO.stance=stance;}};
    for(const sequence of [{kind:'heavy'},{combo:{N1:'light'}}]){
      const rows=measure(true,true,{...options,...sequence});
      const first=rows[0],last=rows.at(-1),prev=rows.at(-2);
      for(const foot of ['toe','toeR']){
        const local=r=>V(r[foot]).sub(V(r.player));
        assert(local(last).distanceTo(local(first))<.02,stance+' の支持位置へ復帰 '+foot);
        assert(last[foot][1]<.021,stance+' の着地 '+foot);
      }
      for(const arm of ['elbow','elbowL']) assert(V(last[arm]).distanceTo(V(prev[arm]))<.008,'持ち直しの肘 '+arm);
    }
    if(hz===60){
      const r=measure(true,true,options).find(r=>r.id==='N1'&&Math.abs(r.t-.05)<1e-8);
      const chestAxis=new three.Line3(V(r.hip),V(r.shoulder).lerp(V(r.shoulderL),.5));
      const fore=new three.Line3(V(r.elbow),V(r.hand)),p=new three.Vector3(),q=new three.Vector3();
      for(let i=0;i<=32;i++){
        fore.at(i/32,p);chestAxis.closestPointToPoint(p,true,q);
        assert(p.distanceTo(q)>.18,'引きで前腕が胴を横切る '+stance);
      }
    }
  }
}
if(require.main===module&&!report&&!verbose){
  for(const hz of [30,60]) transitions(hz);
  guardRecovery();
  assert(layers().legShift<1e-10);
  console.log('合格　構え・初段の支持、接地、握りと命中を30/60 Hzで照合。待機・移動・回避の遷移と連携直後の速度方向を確認');
}
module.exports={inspect,summary};
