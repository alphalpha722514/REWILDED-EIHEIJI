#!/usr/bin/env python3
"""通常攻撃1段目の命中の性能を、A（現行）・B（流線と入りのなめらかさ）・C（B＋命中の曲線の位相の比較試験）で同じ条件で比べる（2026-12-11、QA 専用）。
使い方：source tools/qa/setup.sh; python3 tools/qa/n1-hitmap.py <作業ツリー> <出力の JSON> [C の遅れ（秒、既定は本編の PAR_HITPHASE.delay）]
- 独立検証版を画面のない Chromium で開き、ゲームの時計を止めて 1/60秒ずつ進める。構え（正面に敵がいる状態から始める）で押す。
- 敵は気絶させて止めた物。方向は主人公の向きから（＋＝体の右）。距離は主人公の中心から敵の中心まで。
- 記録：当たったか・最初に当たった攻撃の時計（a.t）と、押してからの実際の経過（コマ数×1/60秒。ヒットストップを含む）・ダメージ・1回で当たった数。
"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUTJ = Path(sys.argv[2]); DELAY = sys.argv[3] if len(sys.argv) > 3 else None
cap = (Path(__file__).with_name('pose-capture.py')).read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]

HELP = r"""(()=>{
const base=window.__base||(window.__base=[P.x,P.z]); const extra=[];
const log=window.__hlog=[]; if(!window.__hhook){ window.__hhook=1; const _d=damageEnemy; damageEnemy=function(e,d,kind,...a){ const r=_d(e,d,kind,...a); log.push([e.__tag||'?',+d.toFixed(2),P.atk?+P.atk.t.toFixed(4):null,window.__hn+1]); /* f11Sim の中で当たるので、今進めているコマ（＝押してからのコマ数）は __hn+1 */ return r; }; }
function place(e,deg,dist){ const f=P.facing+deg*Math.PI/180*-1; // ＋＝体の右（体の右は向きから時計回り＝角度を引く）
  e.x=P.x+Math.sin(f)*dist; e.z=P.z+Math.cos(f)*dist; e.rot=Math.atan2(P.x-e.x,P.z-e.z); }
const H={
 cfg(c){ PAR_N1FX.trail=PAR_N1FX.ease=(c==='B'||c==='C'); PAR_HITPHASE.on=(c==='C'); if(typeof PAR_BODY97!=='undefined') PAR_BODY97.on=(c==='D'); if(typeof PAR_BODYE!=='undefined'){ PAR_BODYE.on=c[0]==='E'||c[0]==='F'; PAR_BODYE.v=/^E[12]|^F[02]/.test(c)?1:/^F1/.test(c)?2:0; PAR_BODYE.fx=/^E2/.test(c); PAR_BODYE.fx2=c==='F2'; } if(typeof PAR_HITE!=='undefined'){ PAR_HITE.on=['EB','EBX','E1B','E2B'].includes(c); PAR_HITE.ext=c==='EBX'?.3:0; } }, // D＝全身動作の再建試験。E＝斜め斬撃の見た目、EB＝E＋判定 B（E の刃の通り道）、EBX＝EB の刃先を 0.3m 伸ばす。E1／E2＝E+（E2 は流線と音も）、E1B／E2B＝それに判定 B。2026-12-12：F0＝E1・F1＝E1＋空いた手・F2＝F1＋演出（判定はどれも A）
 // 敵の並び：[[種類,角度,距離],…]。1回の1段目を押し、終わるまで進める
 one(list){ joy.id=null; if(P.weapon) P.dur=Math.max(P.dur,50); /* 耐久が尽きるとダメージ×0.4（試験の繰り返しで尽きないように） */ P.atk=null; P.buffer=null; P.dodge=null; P.st=STAM.max; P.lvx48=0; P.lvz48=0; P.lastMv=null; P.lastMvEnd=-9; S.hitstop=0;
   P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; setCam(P.facing);
   for(const e of extra) removeEnemy(e); extra.length=0;
   const foe=window.__foe; foe.x=P.x-40; foe.z=P.z-40;
   const es=[]; list.forEach(([type,deg,dist],i)=>{ let e; if(i===0&&type==='monkey'){ e=foe; } else { e=spawnEnemy(type,P.x,P.z,'duel',{aggro:true}); extra.push(e); }
     e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=99; if(e.ind) e.ind.visible=false; if(e.stars) e.stars.visible=false; e.__tag=type+'@'+deg+'/'+dist; place(e,deg,dist); es.push(e); });
   for(let i=0;i<30;i++){ for(const e of es){ e.stunT=99; } f11Sim(1/60); }
   for(const [k,e] of es.entries()) place(e,list[k][1],list[k][2]);
   log.length=0; window.__hn=0; tryAttack('light',P.facing); let n=0;
   while(P.atk&&n<120){ for(const [k,e] of es.entries()) place(e,list[k][1],list[k][2]); f11Sim(1/60); n++; window.__hn=n; }
   const hits=log.map(([tag,d,t,fr])=>({tag,d,atkT:t,elapsed:+(fr/60).toFixed(4)}));
   return {hits,count:new Set(log.map(x=>x[0])).size}; },
 // 命中の時刻の判定の刃先（主人公の前・体の右・高さ）
 tipAt(t){ P.lastMv=null; tryAttack('light',P.facing); f11Sim(1/60); const a=P.atk; const s=swingPts(a,parHitT(a,t)); const f=P.facing, dx=s[2].x-P.x, dz=s[2].z-P.z;
   const r=[+(dx*Math.sin(f)+dz*Math.cos(f)).toFixed(3),+(-dx*Math.cos(f)+dz*Math.sin(f)).toFixed(3),+(s[2].y-groundH(P.x,P.z)).toFixed(3)]; while(P.atk){ P.atk.t=P.atk.dur+1; f11Sim(1/60); } return r; },
};
window.__hm=H; return 0; })()"""


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'):
            return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc != 'game.local':
            return await request.abort()
        file = (ROOT / url.path.lstrip('/')).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file():
            return await request.fulfill(status=404, body='')
        if file.suffix == '.html':
            html = file.read_text(encoding='utf-8'); anchor = 'function updateNPCs(dt){'
            return await request.fulfill(body=html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor), content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))

    ev = lambda pg, s: pg.evaluate('(s)=>window.__ev(s)', s)
    R = {}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await browser.new_context(viewport={'width': 960, 'height': 540})
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(900000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=600000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0")
        await ev(page, SETUP)
        await ev(page, HELP)
        if DELAY: await ev(page, f"PAR_HITPHASE.delay={float(DELAY)}; 0")
        R['delay'] = await ev(page, "PAR_HITPHASE.delay")
        dirs = [-90, -60, -45, -30, -15, 0, 15, 30, 45, 60, 90]
        dists = [1.0, 1.5, 1.9, 2.2, 2.4, 2.6, 2.8, 3.0]
        for c in os.environ.get('HM_VERS', 'A,B,C').split(','):  # 2026-12-11：HM_VERS=A,D で全身動作の再建試験と比べる
            await ev(page, f"__hm.cfg('{c}'); 0")
            r = {'tipAtHit': await ev(page, "__hm.tipAt(0.1667)")}
            m = {}
            for dg in dirs:
                for ds in dists:
                    m[f'monkey:{dg}:{ds}'] = await ev(page, f"__hm.one([['monkey',{dg},{ds}]])")
            for ty in ['weasel', 'boar', 'deer']:
                for dg in [-60, -30, 0, 30, 60]:
                    for ds in [1.5, 2.2]:
                        m[f'{ty}:{dg}:{ds}'] = await ev(page, f"__hm.one([['monkey',0,40],['{ty}',{dg},{ds}]])")
            m['multi3'] = await ev(page, "__hm.one([['monkey',0,1.9],['monkey',-40,1.9],['monkey',40,1.9]])")
            m['multi2wide'] = await ev(page, "__hm.one([['monkey',-70,1.6],['monkey',70,1.6]])")
            m['multi2line'] = await ev(page, "__hm.one([['monkey',0,1.4],['monkey',0,2.4]])")
            r['cases'] = m
            R[c] = r
            print('[n1-hitmap]', c, r['tipAtHit'], flush=True)
        await browser.close()
    OUTJ.write_text(json.dumps(R, ensure_ascii=False, indent=0), encoding='utf-8')
    # 差の集計
    def key(r): return (tuple(sorted((h['tag'], h['atkT'], h['elapsed']) for h in r['hits'])), r['count'])
    for a, b in [('A', v) for v in R if v != 'A' and isinstance(R[v], dict) and 'cases' in R[v]]:  # 2026-12-11：比べた版（HM_VERS）のどれも A と比べる
        diff = [k for k in R[a]['cases'] if key(R[a]['cases'][k]) != key(R[b]['cases'][k])]
        print(f'{a} と {b} の違い：{len(diff)}／{len(R[a]["cases"])} 件', diff[:40])

asyncio.run(main())
