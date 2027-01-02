#!/usr/bin/env python3
"""CF-1-H：故意に壊した部品を、judge.py の判定が見つけるか。使い方：python3 -B tools/par-cf1h/broken.py [番号の始め 終わり] [--n=2]"""
import asyncio, sys
from pathlib import Path
sys.dont_write_bytecode = True; ARGV = [a for a in sys.argv if not a.startswith('--')]; N = int(next((a[4:] for a in sys.argv if a.startswith('--n=')), 2)); sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.argv = ['x', 'x', 'x', '--mesh=1']; import judge as C, lab as L
PICK = [('受付', 'NH0・ふつう'), ('受付', 'NH1・ふつう'), ('受付', 'NH2・ふつう'), ('受付', 'Z→NH0・ふつう'), ('敵', 'NH0・前1.7m'), ('敵', 'NH1・前1.7m'), ('敵', 'NH1・囲む4体'), ('敵', 'NH2・囲む4体'), ('次', 'NH0→第一段・0.08'), ('次', 'NH1→走りのまま'), ('前', 'NH0・回避→0.3'), ('前', 'NH0・反撃→0.36'), ('場所', 'NH2・急な上り')]
H, T = 'h', 't'
B = [  # [名前, 不合格に出るはずの言葉, [[h＝heavy.js／t＝table.js, 元, 壊した後], …]]
 ('鉈を左手に戻す', 'F 鉈', [[H, "parMount(s,true); const A=n.a", "parMount(s,t<.3); const A=n.a"]]),
 ('真上に跳んでから、急に前へ出る（今の版の欠点）', 'NH0', [[T, "pz:[[.055,-.02],[.11,-.015],[.155,.025],[.20,.10],[.24,.17],[.28,.24],[.32,.305],[.36,.368],[.40,.433],[.44,.50]", "pz:[[.055,0],[.11,0],[.155,0],[.20,0],[.24,0],[.28,0],[.32,0],[.36,.0],[.40,.25],[.44,.48]"]]),
 ('着地で沈まない', 'NH0 着地', [[H, "b.body.position.y+=(ch('py',t)+gp)/sc", "b.body.position.y+=((t>.45&&n.a.id==='NH0'?Math.max(-.06,ch('py',t)):ch('py',t))+gp)/sc"]]),
 ('着いた足が滑る', 'B 足の滑り', [[H, "if(k===L.length-1||t<=A.to) return {...a,", "if(k===L.length-1||t<=A.to) return {...a,z:a.z+t*.9,"]]),
 ('回転斬りの右足が、地面すれすれを滑り込んで着く（独立審査で見つかった不具合）', 'B 着く直前', [[T, "h:.07,hk:1.5,path:[[.102,[-.27,.42]],[.137,[-.07,.72]],[.17,[.29,.74]],[.202,[.50,.40]],[.235,[.25,-.08]],[.26,[.05,-.24]]]", "h:.03,path:[[.13,[-.28,.42]],[.18,[-.08,.77]],[.22,[.36,.76]],[.262,[.53,.38]]]"]]),
 ('回避・反撃の後は、旧い強攻撃になる（独立審査で見つかった不具合）', 'J 消える', [[H, "ok0=on&&able(), mine=n,", "ok0=on&&able()&&weaponPivot.parent===pm.armL.userData.hand, mine=n,"]]),
 ('急な上り坂で、下げた腰を1コマで戻す（3回目の審査で見つかった不具合）', 'E 腰が1コマ', [[H, "Math.max(0,Math.max(n.sunk||0,n.low||0)-.9*dt)", "Math.max(0,(n.sunk||0)-.5*dt)"]]),
 ('着いた足が浮く', 'B 着いているはずの', [[H, "h:k===0&&!F.pre?sink:0,", "h:(k===0&&!F.pre?sink:0)+(t>.3?.04:0),"]]),
 ('腰だけ高くして、足が届かない', 'IK', [[H, "if(dy>0){ n.low=dy;", "if(0){ n.low=dy;"], [H, "b.body.position.y+=(ch('py',t)+gp)/sc", "b.body.position.y+=(ch('py',t)+gp+(t>.25?.25:0))/sc"]]),
 ('回転斬りが2回転する', 'NH2 回った', [[T, "K:end(.70,{turn:360,", "K:end(.70,{turn:720,"]]),
 ('回転斬りで、右足を着かない（片足で回る）', 'NH2', [[T, "{from:.285,to:.47,turn:", "{from:.60,to:.601,turn:"], [T, "{to:.315,turn:", "{to:.70,turn:"], [T, "{from:.39,to:.635,f:1,dz:.19,x:.17,yaw:352,h:.05},{from:.695,to:9,f:1,dz:L[1],x:L[0],yaw:360,h:.04}", "{from:.715,to:9,f:1,dz:L[1],x:L[0],yaw:360,h:.04}"]]),
 ('回転斬りで、鉈が骨盤より先に回る', 'NH2 回る順', [[T, "[.18,[-92,-2,0,1,0]],[.23,[-72,-3,0,1,0]],[.27,[-64,-4,0,1,0]]", "[.18,[-30,-2,0,1,0]],[.23,[20,-3,0,1,0]],[.27,[40,-4,0,1,0]]"]]),
 ('技の時計を遅らせる', 'A 戦い', [[H, "n.t=a.t*a.sp; pm.par93=s;", "n.t=a.t*a.sp; a.t-=.0004; pm.par93=s;"]]),
 ('主人公の位置を動かす', 'A 戦い', [[H, "n.t=a.t*a.sp; pm.par93=s;", "n.t=a.t*a.sp; P.z+=.001; pm.par93=s;"]]),
 ('当たりの高さに使う値を渡さない', 'A 戦い', [[H, "n.t=a.t*a.sp; pm.par93=s;", "n.t=a.t*a.sp; a.rootY=0; a.fwdOff=0; pm.par93=s;"]]),
 ('体も刃も、時計より 0.06秒遅れて描く', 'H 刃', [[H, "solve(s,t+n.lead*(1-SM(t,0,.08)),true); parDisplay(s);", "solve(s,Math.max(0,t-.06),true); parDisplay(s);"]]),
 ('見えている姿勢から始めず、決まった姿勢へ飛ばす', 'E 始まり', [[H, "v=swap?take(read(o,f),swap):read(o,f), T=", "v=Object.assign(read(o,f),{py:-.2,pz:.25,by:0,cy:0,r:[-.3,.5,.6],l:[.3,.3,.6]}), T="]]),
 ('終わりの姿勢から構えへ飛ぶ', 'E 終わり', [[H, "s.px=P.x-(P.x-s.px); p97Snap(s); n=null; }", "s.px=P.x-(P.x-s.px); n=null; }"], [T, "{leap:true,tail:.62,", "{leap:true,tail:.40,"]]),
 ('首を回し過ぎる', 'G 首', [[H, "e.y=clamp(e.y,-54*D,54*D);", "e.y=e.y*1.6+.5;"]]),
 ('担いだ鉈が頭を通る', 'D 食い込み', [[T, "[.31,[-.33,.85,-.03]]", "[.31,[.10,.62,.10]]"]]),
 ('腰が1コマだけ落ちる', 'E 腰が1コマ', [[H, "b.body.position.y+=(ch('py',t)+gp)/sc", "b.body.position.y+=(ch('py',t)+gp-(t>.24&&t<.257?.12:0))/sc"]]),
 ('姿勢が壊れる（NaN）', 'J 消える', [[H, "const z=far(t)" if "const z=far(t)" in L.HEAVY else "z=far(t), x=ch('px',t)", "z=far(t), x=t>.3&&t<.34?NaN:ch('px',t)"]]),
]
async def main():
    a, z = (int(ARGV[1]), int(ARGV[2])) if len(ARGV) > 2 else (1, len(B)); J = {f'{g}｜{k}': C.G[g][k] for g, k in PICK}; hit = 0; old = {}
    async def go(heavy, table, modes): return await L.run(J, modes, par=N, js=L.parts(heavy, table, mesh=True), reduce=(lambda n, sc, r: old.setdefault(n, r) and C.reduce(n, sc, r)) if len(modes) > 1 else (lambda n, sc, r: C.reduce(n, sc, {'old0+': old[n]['old0+'], 'old+': old[n]['old+'], **r})))
    R, e = await go(L.HEAVY, L.TABLE, ['old0+', 'old+', 'new+']); bad = C.verdict(R); print('壊していない版：不合格', len(bad), bad[:3], e[:1], flush=True)
    for i, (name, want, ch) in enumerate(B, 1):
        if not a <= i <= z: continue
        src = {H: L.HEAVY, T: L.TABLE}
        miss = [x[:60] for w, x, y in ch if src[w].count(x) != 1]
        if miss: print('壊せない（元の文字が無い）', i, name, miss, flush=True); continue  # 止まらずに、見逃しとして数える
        for w, x, y in ch: src[w] = src[w].replace(x, y)
        try: R, e = await go(src[H], src[T], ['new+']); bad = C.verdict(R)
        except Exception as x: R, e, bad = {}, [repr(x)[:120]], [('全体', 'J 消える・例外：試験が止まった')]
        m = [b for b in bad if want in b[1]]; hit += bool(m); print('見つけた' if m else '見逃した', i, name, f'不合格 {len(bad)}', str((m or bad or [''])[0])[:150], '例外', e[:1], flush=True)
    print(f'故意に壊した版 {hit}/{min(z, len(B))-a+1}')
if __name__ == '__main__': asyncio.run(main())
