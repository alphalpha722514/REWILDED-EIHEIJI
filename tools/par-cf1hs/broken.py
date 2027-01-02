#!/usr/bin/env python3
"""CF-1-H-S：故意に壊した表・部品を、check.py と speed.py の判定が見つけるか。使い方：python3 -B tools/par-cf1hs/broken.py [--part=0/3] [--only=番号]"""
import asyncio, math, sys
from pathlib import Path
PART = next((a[7:] for a in sys.argv if a.startswith('--part=')), '0/1'); ONLY = next((int(a[7:]) for a in sys.argv if a.startswith('--only=')), None); sys.argv = ['x', 'x', 'A', 'jump', '--mesh=1']; sys.path.insert(0, str(Path(__file__).resolve().parent)); import check as K, bench as S, speed as Q; C, L = S.C, S.L
T = S.SHARP; ADD = "return {A:make(arm),"; X = lambda f: [(ADD, "return {A:make(arm,N=>{"+f+"}),")]
B = [ # [名前, 見つける言葉, 表の差し替え, 部品（heavy.js）の差し替え]
 ('緩急をつけない（前の版のまま）', 'S1|S2', [(ADD, "return {A:make(),")], []),
 ('溜めずに、ただ全体を早く振る', 'S2', X("rep(N,'q',.30,.55,[[.32,[0,140,1,0,0]],[.36,[0,112,1,0,0]],[.40,[2,70,1,0,0]],[.44,[10,4,1,0,0]],[.477,[17,-22,1,0,0]],[.505,[21,-19,1,0,0]],[.545,[18,-15,1,0,0]]]);"), []),
 ('速くしすぎて、当たる前に振り終わる', 'H 刃|S1', X("rep(N,'q',.30,.55,[[.33,[0,150,1,0,0]],[.345,[2,90,1,0,0]],[.36,[10,4,1,0,0]],[.375,[17,-22,1,0,0]],[.505,[21,-60,1,0,0]],[.545,[18,-15,1,0,0]]]); rep(N,'r',.30,.53,[[.33,[-.47,.82,0]],[.345,[-.1,.5,.86]],[.36,[.2,-.3,.9]],[.43,[.3,-.9,.2]],[.516,[.21,-.29,.94]]]);"), []),
 ('振り下ろしが 0.06秒遅い', 'H 刃|S1', X("for(const k of ['q','r']) N.K[k]=N.K[k].map(x=>x[0]>.38&&x[0]<.52?[x[0]+.06,x[1]]:x).filter((x,i,a)=>!i||x[0]>a[i-1][0]);"), []),
 ('骨盤の向きも変える', 'S3', X("rep(N,'by',.37,.44,[[.40,-30]]);"), []),
 ('跳ぶ高さを変える', 'S3', X("N.K.py=N.K.py.map(x=>x[0]>.25&&x[0]<.40?[x[0],x[1]+.06]:x);"), []),
 ('着地を早める', 'S3', X("N.feet[0].plants[1].from=.43;"), []),
 ('体だけ、さらに前へ飛ばす', 'S8|S3', X("N.K.pz=N.K.pz.map(x=>x[0]>.25&&x[0]<.42?[x[0],x[1]+.05]:x);"), []),
 ('担いだ鉈と腕が頭を通る', 'S7|D 食い込み', X("rep(N,'r',.33,.42,[[.345,[-.1,.85,.1]],[.388,[.0,.8,.25]],[.411,[.05,.75,.4]]]);"), []),
 ('終わりの構えが変わる', 'S3', X("N.K.r[N.K.r.length-1]=[.78,[-.1,-.3,.8]];"), []),
 ('技の時計を遅らせる', 'A 戦い|S5', [], [("n.t=a.t*a.sp; pm.par93=s;", "n.t=a.t*a.sp; if(n.T===__HS.A[a.id]) a.t-=.0004; pm.par93=s;")]),
 ('主人公の位置を動かす', 'A 戦い|S5', [], [("n.t=a.t*a.sp; pm.par93=s;", "n.t=a.t*a.sp; if(n.T===__HS.A[a.id]) P.z+=.001; pm.par93=s;")]),
]
JOB = {k: v for k, v in K.jobs('jump').items() if k in ('受付｜NH0・ふつう', '受付｜Z→NH0・ふつう', '敵｜NH0・前1.7m', '敵｜NH0・囲む4体')}
def fast(o):  # S1・S2（条件：docs/par/cf1hs.md §1）
    b, x = o['new+'], o['newA+']; bad = []
    if not x['振り抜き ミリ秒'] or x['山'][0] < 1.25*b['山'][0] or not .43 <= x['山'][1] <= .48: bad.append(('S1 鋭さ', x['山'], b['山']))
    if x['溜め'] > .6*b['溜め'] or not x['振り抜き ミリ秒'] or x['振り抜き ミリ秒'] > .75*b['振り抜き ミリ秒']: bad.append(('S2 緩急', x['溜め'], x['振り抜き ミリ秒'], '基準版', b['溜め'], b['振り抜き ミリ秒']))
    return bad
async def test(sharp, heavy):
    R, e = await S.run(JOB, ['old+', 'new+', 'newA+'], par=1, js=S.parts(sharp, mesh=True, heavy=heavy), reduce=K.reduce); bad = [(n, *x) for n, *x in K.verdict(R)]
    F, e2 = await S.run({k: {**C.G['受付'][k], 'hz': 240, 'lead': 160} for k in ('NH0・ふつう',)}, ['new+', 'newA+'], par=1, js=S.parts(sharp, heavy=heavy), reduce=lambda n, sc, r: {m: Q.one(x['R']) for m, x in r.items()})
    return bad+[('速さ', *x) for x in fast(F['NH0・ふつう'])], e+e2
async def main():
    i, m = map(int, PART.split('/')); hit = tot = 0
    if i == 0 and ONLY is None: bad, e = await test(T, L.HEAVY); print('壊していない版：不合格', len(bad), bad[:2], e[:1], flush=True)
    for q, (name, want, ts, hs) in enumerate(B, 1):
        if q % m != i or ONLY and q != ONLY: continue
        t, h = T, L.HEAVY; miss = [x for x, _ in ts if t.count(x) != 1]+[x for x, _ in hs if h.count(x) != 1]; tot += 1
        if miss: print('壊せない', q, name, miss); continue
        for x, y in ts: t = t.replace(x, y)
        for x, y in hs: h = h.replace(x, y)
        bad, e = await test(t, h); f = [x for x in bad if any(w in x[1] for w in want.split('|'))]; hit += bool(f); print('見つけた' if f else '見逃した', q, name, f'不合格 {len(bad)}', str((f or bad or [''])[0])[:140], e[:1], flush=True)
    print(f'故意に壊した版 {hit}/{tot}')
if __name__ == '__main__': asyncio.run(main())
