#!/usr/bin/env python3
"""PA-R の歩きの速さ（採用設定と従来）の確かめ（2026-12-11、PC 実機検収で総監督が改善案を採用した後）。
使い方：source tools/qa/setup.sh; python3 tests/par-speed-browser.py [出力の JSON]
- 独立検証版（previews/p3f-defense-check）を画面のない Chromium で開き、ゲームの時計を止めて 1/60秒ずつ進める。
- 3つの設定で同じ場面を流す：
    on     ＝PA-R 有効・採用の速さ（PAR_SPEED.on=true。試遊版の既定）
    off    ＝PA-R 有効・従来の速さ（PAR_SPEED.on=false。試遊版の「移動の速さ」で切り替えた時）
    paroff ＝PA-R 無効（PAR.on=false。2026-12-12 までの本編の既定＝旧仕様。PAR_SPEED.on=true のままでも従来と同じであること）
- 期待値は設定ごとに分けて書く（EXPECT）。速さに関係しないもの（走り・止まる時間・攻撃と回避の始まり・スタミナ・命中・セーブ）は3つで同じであること。
- 8.5m の境界（既存の戦闘の状態 P.readyK）の前後の速さの変わり方も測って出す（合否は「速さが行ったり来たりしない」「1コマの変化が小さい」）。
"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
OUTJ = Path(sys.argv[1]) if len(sys.argv) > 1 else None
cap = (ROOT / 'tools/qa/pose-capture.py').read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]
from playwright.async_api import async_playwright

# 設定ごとの期待値（m/s）。スティック 0.25（スマホの小さな倒し）・平らな場所・定常。
EXPECT = {
    'on':     {'walk': 1.505, 'cwalk': 1.24},   # 採用（2026-12-11 総監督が選んだ改善案。警戒歩行は従来の 50%）
    'off':    {'walk': 2.48,  'cwalk': 2.48},   # 従来
    'paroff': {'walk': 2.48,  'cwalk': 2.48},   # PA-R 無効＝従来の仕様
}
TOL = 0.03
RUN = 6.2  # 走り・戦闘走行（スティック一杯）。3つとも同じ

HELP = r"""(()=>{
const st=n=>{ for(let i=0;i<n;i++){ if(window.__foeOff){ const e=window.__foe; e.x=P.x+window.__foeOff[0]; e.z=P.z+window.__foeOff[1]; } f11Sim(1/60); } };
const sp=()=>Math.hypot(P.lvx48||0,P.lvz48||0);
const base=window.__base||(window.__base=[P.x,P.z]);
const H={
 cfg(c){ PAR.on=c!=='paroff'; PAR_SPEED.on=c!=='off'; },
 reset(foe){ joy.id=null; joy.x=0; joy.y=0; P.atk=null; P.buffer=null; P.dodge=null; P.dodgeCD=0; P.dbuf=0; P.stagger=0; P.st=STAM.max; P.lvx48=0; P.lvz48=0;
   P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; setCam(P.facing); window.__foeOff=null;
   { const e=window.__foe; setState(e,'stun'); e.stunT=99; e.hp=e.maxHp; } // 毎回、敵を止めた状態に戻す（長く流すと 99秒の気絶が切れて敵が動き出し、結果が混ざった）
   H.foe(foe); st(90); },
 // 敵の置き方：far＝40m 先（戦闘の状態にならない）・side＝体の右 3m（ついて来る。戦闘の状態）・front<d>＝正面 d m に止める
 foe(m){ const e=window.__foe, fx=Math.sin(P.facing), fz=Math.cos(P.facing);
   if(m==='far'){ e.x=P.x+fx*40; e.z=P.z+fz*40; window.__foeOff=null; }
   else if(m==='side'){ e.x=P.x-fz*3; e.z=P.z+fx*3; window.__foeOff=[e.x-P.x,e.z-P.z]; }
   else { const d=+m.slice(5); e.x=P.x+fx*d; e.z=P.z+fz*d; e.rot=P.facing+Math.PI; window.__foeOff=null; } },
 stick(x,y){ joy.id=(x||y)?99:null; joy.x=x; joy.y=y; },
 // 定常の速さ：1.0秒歩いてから 0.5秒の実際の移動（位置の差）と P.lvx48 の大きさ
 steady(foe,y){ H.reset(foe); H.stick(0,y); st(60); const x0=P.x,z0=P.z; st(30); const d=Math.hypot(P.x-x0,P.z-z0)/0.5; const r={mps:+d.toFixed(3),lv:+sp().toFixed(3),readyK:+(P.readyK||0).toFixed(3)}; H.stick(0,0); return r; },
 // 止まる：定常から指を離して、速さが 0.04 未満になるまでの時間
 stop(foe,y){ H.reset(foe); H.stick(0,y); st(60); H.stick(0,0); let n=0; while(sp()>=.04&&n<120){ st(1); n++; } return +(n/60).toFixed(3); },
 // 歩き→走り：定常の歩きからスティック一杯で、走りの 95% に達するまで
 toRun(foe,y){ H.reset(foe); H.stick(0,y); st(60); H.stick(0,-1); let n=0; while(sp()<6.2*.95&&n<120){ st(1); n++; } const r=+(n/60).toFixed(3); H.stick(0,0); return r; },
 // 方向転換：歩きの定常から真後ろへ。反対向きの速さが定常の 95% に戻るまで
 turn(foe,y){ H.reset(foe); H.stick(0,y); st(60); const v0=sp(), fx=P.lvx48/v0, fz=P.lvz48/v0; H.stick(0,-y); let n=0; while(n<180){ st(1); n++; const along=-(P.lvx48*fx+P.lvz48*fz); if(along>=v0*.95) break; } H.stick(0,0); return {t:+(n/60).toFixed(3),v0:+v0.toFixed(3)}; },
 // 距離の調整：正面 3m の敵（戦闘の状態）へ、止まった所から 0.5m 詰める／0.5m 下がる時間
 adjust(y){ H.reset('front3'); const e=window.__foe, d0=Math.hypot(e.x-P.x,e.z-P.z); H.stick(0,y); let n=0; while(n<240){ st(1); n++; if(Math.abs(Math.hypot(e.x-P.x,e.z-P.z)-d0)>=.5) break; } H.stick(0,0); return +(n/60).toFixed(3); },
 // 攻撃：正面 1.9m の敵へ、警戒歩行の途中で通常攻撃1段目。始まり・命中の時刻と回数・スタミナ・攻撃の間の移動
 attack(){ H.reset('front1.9'); H.stick(0,-.25); st(20); const e=window.__foe; e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; e.rot=P.facing+Math.PI;
   const st0=P.st, hp0=e.hp, x0=P.x, z0=P.z, v0=sp(); H.stick(0,0); P.lastMv=null; P.lastMvEnd=-9; tryAttack('light',P.facing);
   const started=!!P.atk; let hits=[],n=0,hp=e.hp; while(P.atk&&n<90){ st(1); n++; if(e.hp<hp){ hits.push(+(n/60).toFixed(3)); hp=e.hp; } }
   return {foeState:window.__foe.state,started,hits,dmg:+(hp0-e.hp).toFixed(2),stamina:+(st0-P.st).toFixed(2),dur:+(n/60).toFixed(3),move:+Math.hypot(P.x-x0,P.z-z0).toFixed(3),entry:+v0.toFixed(3)}; },
 // 回避：警戒歩行の途中で後ろへ。始まり・スタミナ・0.6秒の移動
 dodge(){ H.reset('side'); H.stick(0,-.25); st(60); const st0=P.st, x0=P.x, z0=P.z, v0=sp(); H.stick(0,.25); tryDodge(false); const started=!!P.dodge; let n=0; while(P.dodge&&n<60){ st(1); n++; } const dmove=+Math.hypot(P.x-x0,P.z-z0).toFixed(3), dt_=+(n/60).toFixed(3); st(Math.max(0,36-n));
   const r={started,stamina:+(st0-P.st).toFixed(2),dodgeMove:dmove,dodgeT:dt_,move:+Math.hypot(P.x-x0,P.z-z0).toFixed(3),entry:+v0.toFixed(3)}; H.stick(0,0); return r; },
 // 8.5m の境界：正面 12m の止まった敵へ歩いて近づき（5m まで）、向きを変えて離れる（12m まで）。1コマごとの距離・速さ・P.readyK
 boundary(){ H.reset('front12'); const e=window.__foe, rows=[]; const rec=k=>rows.push([k,+Math.hypot(e.x-P.x,e.z-P.z).toFixed(3),+sp().toFixed(3),+(P.readyK||0).toFixed(3)]);
   H.stick(0,-.25); let n=0; while(Math.hypot(e.x-P.x,e.z-P.z)>5&&n<600){ st(1); n++; rec('in'); }
   H.stick(0,.25); n=0; while(Math.hypot(e.x-P.x,e.z-P.z)<12&&n<900){ st(1); n++; rec('out'); } H.stick(0,0); return rows; },
 // 境界の上で止まる・少し動く：敵の 8.4m と 8.6m の間で前後に 0.5秒ずつ 4往復
 hover(){ H.reset('front8.4'); const e=window.__foe, rows=[];
   for(let k=0;k<4;k++) for(const y of [.25,-.25]){ H.stick(0,y); for(let i=0;i<30;i++){ st(1); rows.push([+Math.hypot(e.x-P.x,e.z-P.z).toFixed(3),+sp().toFixed(3),+(P.readyK||0).toFixed(3)]); } } H.stick(0,0); return rows; },
 // セーブ：同じ状態で saveGame して、保存の中身のキーに速さの設定が入らないこと（設定で中身が変わらないこと）
 save(){ H.reset('far'); try{ localStorage.clear(); }catch(e){} saveGame(); let raw=null; for(let i=0;i<localStorage.length;i++){ const k=localStorage.key(i); if(/vs_beasts|p3fdefense/.test(k)) raw=localStorage.getItem(k); }
   if(!raw) return {ok:false}; const d=JSON.parse(raw); return {ok:true,v:d.v,keys:Object.keys(d).sort().join(','),par:/PAR_SPEED|parSpeed/.test(raw)}; },
};
window.__ps=H; return 0; })()"""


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
    fails = []

    def check(cond, msg):
        print(('ok   ' if cond else 'FAIL ') + msg, flush=True)
        if not cond: fails.append(msg)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await browser.new_context(viewport={'width': 960, 'height': 540})
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(600000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=600000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        # 開いた時の既定：PA-R 有効・採用の速さ・ボタンの表示
        init = await ev(page, "({par:PAR.on,sp:PAR_SPEED.on,walk:PAR_SPEED.walk,cwalk:PAR_SPEED.cwalk,label:$('parSpeed').textContent})")
        print('既定', json.dumps(init, ensure_ascii=False))
        check(init['par'] and init['sp'] and init['walk'] == 0.607 and init['cwalk'] == 0.5 and '採用' in init['label'], '試遊版の既定は PA-R 有効・採用の速さ（0.607・0.5）')
        await ev(page, "$('shopCheckCase').value='duel1'; 0")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0")
        await ev(page, SETUP)
        await ev(page, HELP)
        # 切り替えのボタン：採用 → 従来 → 採用
        tg = await ev(page, "(()=>{ const r=[]; $('parSpeed').onclick(); r.push([PAR_SPEED.on,$('parSpeed').textContent]); $('parSpeed').onclick(); r.push([PAR_SPEED.on,$('parSpeed').textContent]); return r; })()")
        print('切り替え', json.dumps(tg, ensure_ascii=False))
        check(tg[0][0] is False and '従来' in tg[0][1] and tg[1][0] is True and '採用' in tg[1][1], '「移動の速さ」で 採用 ⇄ 従来 に切り替わる')

        R = {}
        for c in ('on', 'off', 'paroff'):
            await ev(page, f"__ps.cfg('{c}'); 0")
            r = {}
            r['walk'] = await ev(page, "__ps.steady('far',-.25)")
            r['cwalk'] = await ev(page, "__ps.steady('side',-.25)")
            r['run'] = await ev(page, "__ps.steady('far',-1)")
            r['crun'] = await ev(page, "__ps.steady('side',-1)")
            r['stopWalk'] = await ev(page, "__ps.stop('far',-.25)")
            r['stopCwalk'] = await ev(page, "__ps.stop('side',-.25)")
            r['stopRun'] = await ev(page, "__ps.stop('far',-1)")
            r['toRunWalk'] = await ev(page, "__ps.toRun('far',-.25)")
            r['toRunCwalk'] = await ev(page, "__ps.toRun('side',-.25)")
            r['turnWalk'] = await ev(page, "__ps.turn('far',-.25)")
            r['turnRun'] = await ev(page, "__ps.turn('far',-1)")
            r['closeHalf'] = await ev(page, "__ps.adjust(-.25)")
            r['backHalf'] = await ev(page, "__ps.adjust(.25)")
            r['attack'] = await ev(page, "__ps.attack()")
            r['dodge'] = await ev(page, "__ps.dodge()")
            r['save'] = await ev(page, "__ps.save()")
            if c != 'paroff':
                r['boundary'] = await ev(page, "__ps.boundary()")
                r['hover'] = await ev(page, "__ps.hover()")
            R[c] = r
            print(c, json.dumps({k: v for k, v in r.items() if k not in ('boundary', 'hover')}, ensure_ascii=False), flush=True)
        await ev(page, "__ps.cfg('on'); 0")
        await browser.close()

    # 速さ（設定ごとの期待値）
    for c, ex in EXPECT.items():
        for k in ('walk', 'cwalk'):
            got = R[c][k]['mps']
            check(abs(got - ex[k]) <= TOL, f'{c} の {k} の速さ {got} m/s（期待 {ex[k]}±{TOL}）')
        for k in ('run', 'crun'):
            got = R[c][k]['mps']
            check(abs(got - RUN) <= 0.06, f'{c} の {k} の速さ {got} m/s（期待 {RUN}。3つとも同じ）')
        check(R[c]['walk']['readyK'] < .01 and R[c]['cwalk']['readyK'] > .99, f'{c}：遠い敵で通常の歩き・近い敵で戦闘の状態')
    # PA-R 無効は従来と全く同じ（速さに関係しない項目も）
    for k in ('walk', 'cwalk', 'run', 'crun', 'stopWalk', 'stopCwalk', 'stopRun', 'toRunWalk', 'toRunCwalk', 'turnWalk', 'turnRun', 'closeHalf', 'backHalf'):
        a, b = R['paroff'][k], R['off'][k]
        a = a['mps'] if isinstance(a, dict) and 'mps' in a else a; b = b['mps'] if isinstance(b, dict) and 'mps' in b else b
        check(a == b, f'PA-R 無効と従来（PA-R 有効・従来の速さ）で {k} が同じ（{a} / {b}）')
    # 速さに関係しない項目：採用と従来で同じ・上限
    for c in ('on', 'off', 'paroff'):
        r = R[c]
        check(r['stopWalk'] <= .25 and r['stopCwalk'] <= .25 and r['stopRun'] <= .25, f"{c}：止まるまで 0.25秒以内（歩き {r['stopWalk']}・警戒 {r['stopCwalk']}・走り {r['stopRun']}）")
        check(r['toRunWalk'] <= .2 and r['toRunCwalk'] <= .2, f"{c}：歩き→走りの 95% まで 0.2秒以内（{r['toRunWalk']}・{r['toRunCwalk']}）")
        check(r['attack']['started'] and r['dodge']['started'], f'{c}：警戒歩行の途中から攻撃と回避がすぐ始まる')
        check(r['save']['ok'] and r['save']['v'] == 1 and not r['save']['par'], f'{c}：セーブは v:1 で速さの設定を含まない')
    for k in ('hits', 'dmg', 'stamina', 'dur'):
        vals = [json.dumps(R[c]['attack'][k]) for c in ('on', 'off', 'paroff')]
        check(len(set(vals)) == 1, f'攻撃の {k} が3つで同じ（{" / ".join(vals)}）')
    check(len(R['on']['attack']['hits']) >= 1, '攻撃が正面の敵に当たる')
    check(len({R[c]['dodge']['stamina'] for c in R}) == 1, f"回避のスタミナが3つで同じ（{R['on']['dodge']['stamina']}）")
    check(len({(R[c]['dodge']['dodgeMove'], R[c]['dodge']['dodgeT']) for c in R}) == 1, f"回避そのものの移動と長さが3つで同じ（{[(R[c]['dodge']['dodgeMove'], R[c]['dodge']['dodgeT']) for c in R]}）")
    check(len({R[c]['save']['keys'] for c in R}) == 1, 'セーブの中身のキーが3つで同じ')
    # 8.5m の境界：速さが行ったり来たりしない（近づく間は減る一方・離れる間は増える一方。0.005 の揺れは許す）・1コマの変化 0.05 m/s 以下
    for c in ('on', 'off'):
        rows = R[c]['boundary']
        for phase, sign in (('in', -1), ('out', 1)):
            ph = [r for r in rows if r[0] == phase][20:]  # 歩き出しと向きを変える所を除く
            sp = [r[2] for r in ph]
            rev = sum(1 for i in range(1, len(sp)) if (sp[i] - sp[i - 1]) * sign < -0.005)
            jump = max(abs(sp[i] - sp[i - 1]) for i in range(1, len(sp)))
            check(rev == 0 and jump <= 0.05, f'{c} の境界（{"近づく" if phase == "in" else "離れる"}）：逆戻り {rev}回・1コマの最大の変化 {jump:.3f} m/s')
    # 境界の数字（報告用）
    rep = {}
    for c in ('on', 'off'):
        rows = R[c]['boundary']; o = {}
        for phase in ('in', 'out'):
            ph = [r for r in rows if r[0] == phase]
            k1 = next((r for r in ph if (r[3] > .05 if phase == 'in' else r[3] < .95)), None)
            k2 = next((r for r in ph if (r[3] > .95 if phase == 'in' else r[3] < .05)), None)
            o[phase] = {'readyK_start_d': k1 and k1[1], 'readyK_done_d': k2 and k2[1], 'speed_at_start': k1 and k1[2], 'speed_at_done': k2 and k2[2]}
        hv = R[c]['hover']; o['hover'] = {'d': [min(r[0] for r in hv), max(r[0] for r in hv)], 'speed': [min(r[1] for r in hv), max(r[1] for r in hv)], 'readyK': [min(r[2] for r in hv), max(r[2] for r in hv)]}
        rep[c] = o
    print('境界', json.dumps(rep, ensure_ascii=False))
    if OUTJ: OUTJ.write_text(json.dumps({'results': R, 'boundary': rep, 'expect': EXPECT}, ensure_ascii=False, indent=1), encoding='utf-8')
    if fails:
        print('FAIL', len(fails), '件'); sys.exit(1)
    print('合格　PA-R の歩きの速さ（採用・従来・PA-R 無効の3つ）と、速さに関係しない項目・8.5m の境界・セーブ')

asyncio.run(main())
