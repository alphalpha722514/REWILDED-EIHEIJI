#!/usr/bin/env python3
"""KI-20R：故意に壊した部品を、check.py の判定が見つけるか。使い方：python3 -B tools/par-ki20r/broken.py [番号の始め 終わり]"""
import asyncio, sys
from pathlib import Path
sys.dont_write_bytecode = True; ARGV = sys.argv; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.argv = ['x', 'x', 'x']; import check, lab
S = lab.STEP
PICK = [('再現', k) for k in ('走り17', '走り19', '走り21', '走り23', '走り25', '走り26', '走り34', '走り50', '走り40', '走り53', '走り56', '歩き20', '歩き34', '立ち止まり')]+[('走り方', '折り返し・53'), ('走り方', '止まり際・47'), ('走り方', '歩きから走り・38'), ('走り方', '止まり際・50'), ('走り方', '止まり際・56'), ('場所', '坂・38'), ('更新', '144Hz・5'), ('更新', '30Hz・5'), ('沿う', '沿いB・69'), ('沿う', '沿いB・71'), ('沿う', '沿いC・59'), ('沿う', '壁1・-45°・56'), ('前の技', '立ち・回避の後・0.42'), ('離した後', '0.05秒・59'), ('離した後', '0.15秒・53'), ('離した後', '0.2秒・53'), ('続き', '→NH1・ふつう・38'), ('続き', '→D→Z・早い・56')]+[('走り出し', k) for k in ('止まった所から・14コマ', '止まった所から・15コマ', '止まった所から・30Hz・6コマ', '止まった所から・30Hz・7コマ', '被弾の後・30Hz・0', '被弾の後・30Hz・2')]
TAIL = "  return {set(m){"
B = [ # [名前, 不合格に出るはずの言葉, [[元, 壊した後], …]]
 ('何も直さない', '沈み', [["b.ki=plan(s,b);", "b.ki=null; last={};"]]),
 ('腰の高さだけを固定して、原因を隠す（体は後ろへ引かれる）', '取り残し|直した後も低い', [["const b=live; if(!b||busy||!fit||s.b97!==b||b.t>=.16) return H(s,g,fit,...r);", "const b=live; if(!b||busy||!fit||s.b97!==b) return H(s,g,fit,...r); { const z=H(s,g,fit,...r); return Math.max(z,-.27/pm.root.scale.y); }"], ["k=solve(x=>low(s,b,to(x)),want)*w0;", "k=0;"]]),
 ('腰の高さだけを固定し、体も引かれないようにする（足が届かない）', 'IK', [["const b=live; if(!b||busy||!fit||s.b97!==b||b.t>=.16) return H(s,g,fit,...r);", "const b=live; if(!b||busy||!fit||s.b97!==b) return H(s,g,fit,...r); { const z=H(s,g,fit,...r); s.cutShiftZ=Math.max(s.cutShiftZ,-.1); return Math.max(z,-.27/pm.root.scale.y); }"], ["k=solve(x=>low(s,b,to(x)),want)*w0;", "k=0;"]]),
 ('支える左足を浮かせたまま', '両足が宙', [["    if(q.hR&&t<q.endR)", "    if(q.toL&&t>=q.tau) s.feet[1].toe.y+=.08; if(t>.1) s.feet[0].toe.y+=.05;\n    if(q.hR&&t<q.endR)"]]),
 ('支える左足が滑る', '滑り', [["    if(q.hR&&t<q.endR)", "    if(q.toL&&t>=q.tau) s.feet[1].toe.x+=2*(t-q.tau);\n    if(q.hR&&t<q.endR)"]]),
 ('歩き・立ち止まりまで直す', '直してはいけない', [["ok:-.245,", "ok:-.12,"], ["||!ran(s,b.a)", ""]]),
 ('下がり過ぎていない走りまで直す', '直してはいけない', [["ok:-.245,", "ok:-.12,"]]),
 ('攻撃の時計を遅らせる', '戦いの中身', [["feet(s,b,b.t,b.ki); live=b; };", "feet(s,b,b.t,b.ki); live=b; b.a.t-=.0003; };"]]),
 ('主人公の位置を動かす', '戦いの中身', [["feet(s,b,b.t,b.ki); live=b; };", "feet(s,b,b.t,b.ki); live=b; P.x+=.0005; };"]]),
 ('スタミナを変える', '戦いの中身', [["feet(s,b,b.t,b.ki); live=b; };", "feet(s,b,b.t,b.ki); live=b; P.st-=.02; };"]]),
 ('後ろ向きの足を直さない', '後ろ向き', [["const odd=f=>up(f)>.014&&", "const odd=f=>false&&"]]),
 ('左足を1コマで移す', '速すぎる', [["tau:t0+Math.max(C.land-t0,.06)*SM(full*k,0,C.full)}", "tau:0}"]]),
 ('案Aにすり替わる', '取り残し', [["if(mode==='B'&&r.airL){", "if(false){"]]),
 ('試した計算の後始末を忘れる（位置が残る）', '戦いの中身', [["}finally{ P.x=x; P.z=z;", "}finally{"]]),
 ('直していない時も、写しの足が残る', '直していないのに', [["r.turn=any; last=r; if(h0>=C.ok) return any?none:null;", "r.turn=any; last=r; if(h0>=C.ok){ if(!any) b.feet0[1].toe.x+=.03; return any?none:null; }"]]),
 ('キーを離した後は、走りと見なさない（再審査で見つかった不具合）', '沈み', [["C={run:.35,", "C={run:.02,"]]),
 # 次の1つは、こちらの条件では再現できず、見つけられない（走りの足ができて、ちょうど1コマ後の時だけ沈む。審査員の無作為の入力では、直す前 0.087m・直した後 0.516m）。見逃しのまま残す
 ('走りの印を、処理の前だけで付ける（3回目の審査で見つかった不具合）', '沈み', [[" if(s&&!P.atk&&s.run&&(s.run.feet||s.run.w>.5)) s.kiLast=S.time;", ""]]),
 ('先読みが、壁に沿う滑りを見ない（独立審査で見つかった不具合）', '沈み', [["resolve(o,false); L.push", "L.push"], ["if(Math.hypot(dx,dz)<.01) return;", "return;"]]),
 ('1コマ目の足首の回りすぎを直さない', '足首', [["Math.min(3600*dt,80)", "Math.min(9e9,999)"]]),
 ('腰の縛りを急に入れる', '1コマで大きく', [["SM(t,lerp(e,q.tau,.25),q.tau),q.a)", "(t<.1?0:1),q.a)"], ["lerp(1,SM(t,.05,.125),q.a)", "(t<.1?0:1)"]]),
 ('足首が1コマで回る', '足首', [["f.toe.y+=c.h*(1-k); spin(f,f.yaw+c.d*(1-k));", "f.toe.y+=c.h*(1-k); spin(f,f.yaw+(t<.06?Math.PI*.9:0));"]]),
]
async def main():
    a, z = (int(ARGV[1]), int(ARGV[2])) if len(ARGV) > 2 else (1, len(B)); J = {f'{g}｜{k}': check.G[g][k] for g, k in PICK}; hit = 0
    R, e = await lab.run(J, ['off0', 'off', 'B'], reduce=check.reduce); _, bad = check.verdict(R); print('壊していない版：不合格', len(bad), bad[:3])
    for i, (name, want, ch) in enumerate(B, 1):
        if not a <= i <= z: continue
        s = S
        for x, y in ch: assert s.count(x) == 1, (name, s.count(x), x[:60]); s = s.replace(x, y)
        R, e = await lab.run(J, ['off0', 'off', 'B'], step=s, reduce=check.reduce); _, bad = check.verdict(R); m = [b for b in bad if any(w in b[1] for w in want.split('|'))]; hit += bool(m); print('見つけた' if m else '見逃した', i, name, f'不合格 {len(bad)}', (m or bad or [''])[0], '例外', e[:1])
    print(f'故意に壊した版 {hit}/{z-a+1}')
if __name__ == '__main__': asyncio.run(main())
