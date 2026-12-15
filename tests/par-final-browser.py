#!/usr/bin/env python3
"""第一段攻撃の最終改善と研究版の確かめ（2026-12-14）。画面のない Chromium（SwiftShader）。実機ではない。
使い方：source tools/qa/setup.sh; python3 tests/par-final-browser.py
- 本編（index.html）の既定は変わらない：斬撃 PAR_SLASH.v=0・照準の補助 AIM_AST.v=0・鎖骨 PAR_CLAV 無効・カメラ CAM_CMP.yawOff=0。
- 完成候補版 A（previews/par-n1-final）：E1＋F2・斬撃の候補の案・照準の補助の微強化が既定。鎖骨とカメラは現行。保存のキーは独立検証版と別。読み直すと既定に戻る。
- 研究版 B〜D：それぞれの切り替え（骨格・カメラ）がある。A には骨格とカメラの切り替えが無い。
- 照準の補助：同じ配置で前の補助（v0）と微強化（v1）の選ぶ向き（正面・少し外れ・届く範囲の 45°・届かない 45°・55°・複数）。
- 斬撃の案 0〜4：同じ1段目で、どの案もページのエラーが無く、流線の出るコマがあり、案4 は案0 より長く出る。命中の判定（命中の時刻と回数）は案で変わらない。
"""
import asyncio, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/par101'))
from gamepage import ARGS, start, ev
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
cap = (ROOT / 'tools/qa/pose-capture.py').read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]
fails = []


def check(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg, flush=True)
    if not cond: fails.append(msg)


AIM = r"""((v)=>{ AIM_AST.v=v; const e0=window.__foe; const base=P.facing, R=v=>{};
  const extra=window.__aimFoes||(window.__aimFoes=[spawnEnemy('monkey',P.x+40,P.z+40,'duel',{aggro:false})]); const e1=extra[0];
  for(const e of [e0,e1]){ setState(e,'stun'); e.stunT=99; }
  const put=(e,deg,d)=>{ const a=base+deg*Math.PI/180; e.x=P.x+Math.sin(a)*(d+e.r); e.z=P.z+Math.cos(a)*(d+e.r); };
  const far=e=>{ e.x=P.x+60; e.z=P.z+60; };
  const deg=a=>a==null?null:+(angDiff(base,a)*180/Math.PI).toFixed(1);
  const out={}; far(e1);
  for(const [k,dg,d] of [['ahead',0,1.5],['off20',20,1.5],['near45',45,2.0],['far45',45,3.5],['near55',55,2.0]]){ put(e0,dg,d); out[k]=deg(assistAim(base)); }
  put(e0,10,3.4); put(e1,45,1.8); out.multi_far10_near45=deg(assistAim(base));
  put(e0,30,1.5); put(e1,-40,1.5); out.multi_30_m40=deg(assistAim(base));
  far(e1); put(e0,0,1.9); AIM_AST.v=1; return out; })"""

SLASH = r"""((v)=>{ if(!window.__uc){ window.__uc=updateCamera; window.__ul=updateLabels; updateCamera=()=>{}; updateLabels=()=>{}; }
  PAR_BODYE.on=true; PAR_BODYE.v=1; PAR_BODYE.fx=false; PAR_BODYE.fx2=true; PAR_HITE.on=false; PAR_SLASH.v=v; F11.hold=true; S.hitstop=0;
  P.atk=null; P.buffer=null; P.st=STAM.max; P.lastMv=null; P.lastMvEnd=-9; const base=window.__base||(window.__base=[P.x,P.z]); P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; setCam(P.facing);
  const e=window.__foe; setState(e,'stun'); e.stunT=99; e.hp=e.maxHp; e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9;
  const dt=1/60; for(let i=0;i<60;i++){ f11Sim(dt); window.__uc(dt); }
  const hp0=e.hp; let first=null, vis=0, xr=0, mk=0; tryAttack('light',P.facing);
  for(let i=1;i<=48;i++){ f11Sim(dt); window.__uc(dt); renderer.render(scene,camera); if(first==null&&e.hp<hp0) first=i; if(SLF.mesh&&SLF.mesh.visible) vis++; if(SLF.xray&&SLF.xray.visible) xr++; if(SLF.acc&&SLF.acc.g.visible) mk++; }
  PAR_SLASH.v=0; return {first, dmg:hp0-e.hp, vis, xr, mk}; })"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=ARGS)
        # 1. 本編の既定
        ctx = await b.new_context(viewport={'width': 1280, 'height': 720})
        from gamepage import router
        await ctx.route('**/*', router(ROOT)); pg = await ctx.new_page(); pg.set_default_timeout(600000)
        await pg.goto('http://game.local/index.html', timeout=600000)
        await pg.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'&&$('fatal').hidden\")")
        f = await ev(pg, "({s:PAR_SLASH.v,a:AIM_AST.v,c:PAR_CLAV.on,y:CAM_CMP.yawOff,fx:CAM_FIX.on,sw:CAM_FIX.sweep,ry:CAM_FIX.ray,hit:ATK_SND.hit,bodyE:PAR_BODYE.on})")
        check(f == {'s': 4, 'a': 1, 'c': False, 'y': 25, 'fx': True, 'sw': 1, 'ry': 2, 'hit': 'C', 'bodyE': True}, f'本編の既定は第一段攻撃の完成仕様（2026-12-15 正式採用：E1・斬撃 案4・照準の微強化・右後方25°の戦闘カメラ・打撃音C。鎖骨なし・KI-01 の修正あり。2026-12-15 の安定化：回転の途中も確かめる・離れる時は目標の視線上へ）{f}')
        await ctx.close()
        # 2. 完成候補版と研究版
        names = {'par-n1-final': [], 'par-clavicle': ['parClavV'], 'par-camera': ['parCamV'], 'par-combo': ['parClavV', 'parCamV']}
        for d, want in names.items():
            ctx, pg, errs = await start(b, ROOT, 1280, 720, 'duel1', preview=d)
            await pg.wait_for_function("window.__ev(\"defensePreviewDuelN===1\")")
            f = await ev(pg, "({s:PAR_SLASH.v,a:AIM_AST.v,c:PAR_CLAV.on,y:CAM_CMP.yawOff,e:PAR_BODYE.on&&PAR_BODYE.v===1&&PAR_BODYE.fx2,ids:['parSlashV','parAimV','parClavV','parCamV'].filter(i=>$(i)),lab:$('n1Cmp')?.textContent||'',keys:Object.keys(localStorage)})")
            check(f['s'] == 4 and f['a'] == 1 and not f['c'] and f['y'] == 25 and f['e'], f'{d}：既定は E1＋F2・斬撃 案4・照準の微強化・現行の骨格・右後方25°（2026-12-15 から本編の既定と同じ）{[f[k] for k in "sacye"]}')
            check(set(f['ids']) == set(['parSlashV', 'parAimV'] + want), f'{d}：研究版の切り替え {f["ids"]}')
            check('F2' in f['lab'], f'{d}：1段目の比較の表示は F2 {f["lab"][:24]}')
            pre = {'par-n1-final': 'eiheiji_parA_', 'par-clavicle': 'eiheiji_parB_', 'par-camera': 'eiheiji_parC_', 'par-combo': 'eiheiji_parD_'}[d]
            await ev(pg, "saveGame(); 0"); keys = await ev(pg, "Object.keys(localStorage)")
            check(not any(k.startswith('eiheiji_p3fdefensecheck_') for k in keys) and any(k.startswith(pre) for k in keys), f'{d}：保存のキーは独立検証版と別（{pre}…）{[k for k in keys if k.startswith("eiheiji")][:4]}')
            if 'parCamV' in want:
                seq = []
                for _ in range(3):
                    await ev(pg, "$('parCamV').click(); 0"); seq.append(await ev(pg, "CAM_CMP.yawOff"))
                check(seq == [0, -25, 25], f'{d}：カメラの切り替え 右後方25°（既定）→真後ろ→左後方25°→右後方25° {seq}')
            if 'parClavV' in want:
                seq = []
                for _ in range(3):
                    await ev(pg, "$('parClavV').click(); 0"); seq.append(await ev(pg, "[PAR_CLAV.on,PAR_CLAV.keepWrist]"))
                check(seq == [[True, True], [True, False], [False, True]], f'{d}：骨格の切り替え 現行→鎖骨（手首を保つ）→鎖骨（腕ごと）→現行 {seq}')
            if d == 'par-n1-final':
                await ev(pg, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0"); await ev(pg, SETUP)
                a0 = await ev(pg, f"({AIM})(0)"); a1 = await ev(pg, f"({AIM})(1)")
                print('aim v0', json.dumps(a0, ensure_ascii=False)); print('aim v1', json.dumps(a1, ensure_ascii=False))
                check(a0['ahead'] == 0 and a1['ahead'] == 0 and a0['off20'] == 20 and a1['off20'] == 20, f'照準：正面・20°外れは前と同じ {a0["ahead"]},{a0["off20"]}')
                check(a0['near45'] is None and a1['near45'] == 45, f'照準：届く範囲の 45°は微強化だけ合わせる（前 {a0["near45"]}・後 {a1["near45"]}）')
                check(a0['far45'] is None and a1['far45'] is None, '照準：届かない 45°はどちらも合わせない（攻撃の範囲を広げていない）')
                check(a0['near55'] is None and a1['near55'] is None, '照準：55°はどちらも合わせない（過剰な自動照準にしない）')
                check(a1['multi_far10_near45'] == 10 and a0['multi_far10_near45'] == 10, f'照準：複数（遠い 10°・近い 45°）は入力に近い 10°を選ぶ {a1["multi_far10_near45"]}')
                check(a1['multi_30_m40'] == 30 == a0['multi_30_m40'], f'照準：複数（30°・−40°）は 30° {a1["multi_30_m40"]}')
                res = {}
                for v in range(5):
                    res[v] = await ev(pg, f"({SLASH})({v})")
                print('slash', json.dumps(res))
                check(all(res[v]['first'] == res[0]['first'] and res[v]['dmg'] == res[0]['dmg'] for v in res), f'斬撃の案で命中の時刻・ダメージは同じ {[ (res[v]["first"], res[v]["dmg"]) for v in res]}')
                check(all(res[v]['vis'] > 0 for v in res) and res[4]['vis'] > res[0]['vis'] and res[4]['xr'] > 0 and res[4]['mk'] > res[0]['mk'], f'斬撃：どの案も流線が出る・案4 は案0 より長く出る（コマ数 {[res[v]["vis"] for v in res]}・体越し {res[4]["xr"]}・命中の印 {[res[v]["mk"] for v in res]}）')
            check(not errs, f'{d}：ページのエラー 0 {errs[:2]}')
            await ctx.close()
        await b.close()
    print('PASS: par-final' if not fails else f'FAILED {len(fails)}')
    sys.exit(1 if fails else 0)

asyncio.run(main())
