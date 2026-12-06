#!/usr/bin/env python3
"""攻撃の動きを、ゲームの時計を止めて1/60秒ずつ進め、描画した後の最終の姿勢を記録する（2026-12-04）。
使い方：source tools/qa/setup.sh; python3 tools/qa/pose-capture.py <作業ツリー> <出力フォルダ> [off|on] [攻撃の並び]
- off＝比較試作なし（現行）、on＝比較試作あり（ATK_PROTO.on）。
- 攻撃の並び（POSE_SEQ、既定 "l"）：l＝通常攻撃（押し続けると連続技）、h＝強攻撃。例 "lll"（1〜3段目）、"h"。
- 2026-12-06（PA-R 第95回の準備）：POSE_VIEW=hand（鉈を持つ手と柄の拡大）・sheath（鞘と腰の拡大。window.__sheathSide=-1 で反対の側から）・POSE_NOHUD=1（分析用に画面の部品を隠す）。
- 2026-12-06（PA-R の監査）：POSE_MESH=1 で、各コマに表示モデルの面での貫通と浮き（tools/qa/mesh-check.js）を mesh として残す。
- 2026-12-05（PA-R）：並び par＝最初の試作の一続き（立つ 60コマ・敵は遠く → 前へ歩く 90コマ（スティック 0.25＝歩き） → 止まる 45コマ → 敵が正面 1.9m に来て構える 60コマ → 通常攻撃1回 → 戻る POSE_TAIL コマ（既定 60））。各コマの kind は i/w/p/g/l/r。
- 2026-12-05：背面（POSE_VIEW=back）・タッチの画面（POSE_TOUCH=1）・攻撃の後の復帰（POSE_TAIL=コマ数）。
- 2026-12-04（2）：構え（並び s）・平らな場所（POSE_SITE）・分析用の設定（POSE_FLAGS）・足首・推定の重心（com）。
- 2026-12-04：かかと・つま先と地面の高さ（heelL/toeL/heelR/toeR：[x,y,z,地面]）・頭の正面（headFwd）・描画の位置（drawn）・敵（foe）も記録する。足の評価は tools/qa/pose-metrics.py。
- 出すもの：各コマの画面（POSE_VIEW=game：ゲームのカメラ game-NNN.png／POSE_VIEW=side：主人公の右の真横 side-NNN.png）と、
  pose.json（各コマの攻撃の ID・時刻・区間と、描画の直前の各部位の世界座標と向き：腰・胸・頭・上腕・前腕・手・腿・すね・足・刃の根元と先）。
- 画面は描画した後の最終状態（`renderer.render` の後）。姿勢を計算する途中の値ではない。
- 真横のカメラは原因の分析用。見栄えの評価はゲームのカメラの画面で行う。"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
PROTO = (sys.argv[3] if len(sys.argv) > 3 else 'off') == 'on'
SEQ = sys.argv[4] if len(sys.argv) > 4 else os.environ.get('POSE_SEQ', 'l')
W, H = int(os.environ.get('POSE_W', '960')), int(os.environ.get('POSE_H', '540'))
VIEW = os.environ.get('POSE_VIEW', 'game')  # game＝ゲームのカメラ、side＝真横・front＝正面・oblique＝斜め前（原因の分析用）。1回の実行で片方だけ撮る（交互に撮るとカメラの補間が混ざる）

SETUP = r"""(()=>{
  for(const e of enemies.slice()) if(e.mode==='duel'&&!e.removed) removeEnemy(e);
  F11.hold=true; S.slowmo=0; S.hitstop=0;
  const t=P3F_SITE.tower; P.x=t.x-4+(window.__site?window.__site[0]:0); P.z=t.z-2+(window.__site?window.__site[1]:0); P.facing=Math.PI*0.5; setCam(P.facing);
  const e=spawnEnemy('monkey',P.x+Math.sin(P.facing)*1.9,P.z+Math.cos(P.facing)*1.9,'duel',{aggro:true});
  e.rot=P.facing+Math.PI; e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=99; e.ind.visible=false; e.stars.visible=false;
  window.__foe=e; P.st=100; P.atk=null; P.buffer=null; P.lastMv=null; P.lastMvEnd=-9;
  ATK_PROTO.on=window.__proto; if('move' in ATK_PROTO) ATK_PROTO.move=!!window.__move;
  for(let i=0;i<30;i++) f11Sim(1/60);
  return true;
})()"""

PARTS = r"""(()=>{
  const v=new THREE.Vector3(), q=new THREE.Quaternion(), e=new THREE.Euler();
  const P_=o=>{ if(!o) return null; o.getWorldPosition(v); o.getWorldQuaternion(q); e.setFromQuaternion(q,'YXZ'); return {p:[+v.x.toFixed(3),+v.y.toFixed(3),+v.z.toFixed(3)],r:[+e.x.toFixed(3),+e.y.toFixed(3),+e.z.toFixed(3)]}; };
  const L=pm.legs[0], R=pm.legs[1];
  const out={body:P_(pm.body),chest:P_(pm.chest),head:P_(pm.head),armL:P_(pm.armL),armR:P_(pm.armR),
    foreL:P_(pm.armL.userData.fore),foreR:P_(pm.armR.userData.fore),handL:P_(pm.armL.userData.hand),handR:P_(pm.armR.userData.hand),
    legL:P_(L),legR:P_(R),shinL:P_(L.userData.shin),shinR:P_(R.userData.shin),
    footL:P_(L.userData.shin&&L.userData.shin.userData.foot),footR:P_(R.userData.shin&&R.userData.shin.userData.foot)};
  // 2026-12-04：足のかかと・つま先（足首の骨の局所点。tests/p3f-nata-pose.cjs と同じ）、その下の地面の高さ、頭の正面の向き、描画の位置
  const LP=(o,x,y,z)=>{ if(!o) return null; const w=new THREE.Vector3(x,y,z); o.localToWorld(w); return [+w.x.toFixed(3),+w.y.toFixed(3),+w.z.toFixed(3),+groundH(w.x,w.z).toFixed(3)]; };
  for(const [k,n] of [['L','footL'],['R','footR']]){ const f=(k==='L'?L:R).getObjectByName(n); out['heel'+k]=LP(f,0,-.075,-.06); out['toe'+k]=LP(f,0,-.075,.14); }
  { const hq=new THREE.Quaternion(); pm.head.getWorldQuaternion(hq); const f=new THREE.Vector3(0,0,1).applyQuaternion(hq); out.headFwd=[+f.x.toFixed(3),+f.y.toFixed(3),+f.z.toFixed(3)]; }
  { const gp=new THREE.Vector3(); pm.g.getWorldPosition(gp); out.drawn=[+gp.x.toFixed(3),+gp.z.toFixed(3)]; }
  // 足首の位置と、仮の重さの配分で出した推定の重心（2026-12-04。人の体の正確な質量ではない。デフォルメの体に合わせた目安）
  { const fp=(o)=>{ if(!o) return null; o.getWorldPosition(v); return [v.x,v.y,v.z]; };
    out.ankleL=fp(L.getObjectByName('footL')); out.ankleR=fp(R.getObjectByName('footR'));
    const J={body:fp(pm.body),chest:fp(pm.chest),head:fp(pm.head),armL:fp(pm.armL),armR:fp(pm.armR),foreL:fp(pm.armL.userData.fore),foreR:fp(pm.armR.userData.fore),
      handL:fp(pm.armL.userData.hand),handR:fp(pm.armR.userData.hand),legL:fp(L),legR:fp(R),shinL:fp(L.userData.shin),shinR:fp(R.userData.shin),ankL:out.ankleL,ankR:out.ankleR};
    const mid=(a,b)=>a&&b?[(a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2]:null;
    const W=[[mid(J.body,J.chest),0.20],[mid(J.chest,J.head),0.22],[J.head,0.12],[mid(J.armL,J.foreL),0.025],[mid(J.armR,J.foreR),0.025],[mid(J.foreL,J.handL),0.02],[mid(J.foreR,J.handR),0.02],
      [mid(J.legL,J.shinL),0.09],[mid(J.legR,J.shinR),0.09],[mid(J.shinL,J.ankL),0.05],[mid(J.shinR,J.ankR),0.05],[J.ankL,0.02],[J.ankR,0.02]];
    let sw=0; const c=[0,0,0]; for(const [p,w] of W){ if(!p) continue; sw+=w; c[0]+=p[0]*w; c[1]+=p[1]*w; c[2]+=p[2]*w; }
    out.com=c.map(x=>+(x/sw).toFixed(3)); out.ankleL=out.ankleL&&out.ankleL.map(x=>+x.toFixed(3)); out.ankleR=out.ankleR&&out.ankleR.map(x=>+x.toFixed(3)); }
  if(window.__foe) out.foe=[+window.__foe.x.toFixed(3),+window.__foe.z.toFixed(3)];
  const a=P.atk; if(a){ const s=swingPts(a,a.t); out.blade={base:s[1].toArray().map(x=>+x.toFixed(3)),tip:s[2].toArray().map(x=>+x.toFixed(3))}; }
  out.P=[+P.x.toFixed(3),+P.z.toFixed(3),+P.facing.toFixed(3)]; out.ground=+groundH(P.x,P.z).toFixed(3);
  return out; })()"""

# 2026-12-06（PA-R）：拡大の視点。hand＝鉈を持つ手と柄（武器の模型の柄の近く）、sheath＝鞘と腰。どちらも主人公の斜め前の右から 0.8m。
CLOSE = r"""(v)=>{ const fx=Math.sin(P.facing), fz=Math.cos(P.facing), t=new THREE.Vector3();
  if(v==='hand'){ if(typeof weaponMesh!=='undefined'&&weaponMesh&&weaponMesh.visible){ weaponMesh.updateWorldMatrix(true,false); t.set(0,-0.25,0); weaponMesh.localToWorld(t); } else pm.armR.userData.hand.getWorldPosition(t); }
  else { const h=(typeof HOL!=='undefined'&&HOL.sheath&&HOL.sheath.visible)?HOL.sheath:((typeof HOL!=='undefined'&&HOL.hip)?HOL.hip:pm.body); h.updateWorldMatrix(true,false); const bb=new THREE.Box3().setFromObject(h); if(!bb.isEmpty()){ bb.getCenter(t); window.__closeR=Math.max(0.8,bb.getSize(new THREE.Vector3()).length()*1.5); } else h.getWorldPosition(t); }
  // 鞘は、体の中心から見て鞘のある側から撮る（2026-12-06：右手持ちで鞘が体の左へ移ったため）
  let side=1; if(v==='sheath'){ const c=new THREE.Vector3(); pm.body.getWorldPosition(c); side=((t.x-c.x)*(-fz)+(t.z-c.z)*fx)>=0?1:-1; if(window.__sheathSide) side=Number(window.__sheathSide); } const rx=-fz*side, rz=fx*side;
  const R=v==='sheath'?(window.__closeR||0.8)/0.8:1; cam.override={p:new THREE.Vector3(t.x+(rx*0.62+fx*0.5)*R,t.y+0.18*R,t.z+(rz*0.62+fz*0.5)*R),l:t.clone(),fov:40}; return 0; }"""
# 分析用：画面の部品（HUD・ボタン）を隠す（POSE_NOHUD=1）。ゲームの描画の canvas とその親は隠さない
NOHUD = r"""(()=>{ const cv=renderer.domElement; for(const el of document.body.querySelectorAll('*')){ if(el===cv||el.contains(cv)||cv.contains(el)) continue; if(el.parentElement===document.body||el.parentElement&&el.parentElement.contains(cv)) el.style.visibility='hidden'; } return 0; })()"""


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
            html = file.read_text(encoding='utf-8')
            anchor = 'function updateNPCs(dt){'
            html = html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor)
            return await request.fulfill(body=html, content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))

    ev = lambda pg, s: pg.evaluate('(s)=>window.__ev(s)', s)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        touch = os.environ.get('POSE_TOUCH') == '1'  # スマホのタッチ用の画面（ボタンが出る）で撮る
        ctx = await browser.new_context(viewport={'width': W, 'height': H}, has_touch=touch, is_mobile=touch)
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(300000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=300000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, f"window.__proto={'true' if PROTO else 'false'}; window.__move={'true' if os.environ.get('POSE_MOVE') == '1' else 'false'}; 0")  # POSE_MOVE=1：移動を伴う案（案B）
        site = os.environ.get('POSE_SITE')  # 例 "-30,8"：見張り台の近くの既定の場所からずらす（足元が隠れない平らな場所で分析する時）
        if site:
            dx, dz = (float(v) for v in site.split(','))
            await ev(page, f"window.__site=[{dx},{dz}]; 0")
        await ev(page, SETUP)
        MESH = os.environ.get('POSE_MESH') == '1'
        if MESH:
            await ev(page, (Path(__file__).with_name('mesh-check.js')).read_text(encoding='utf-8') + "; 0")
        if os.environ.get('POSE_FLAGS'):  # 分析用：設定を変える式（例 "ATK_PROTO.lock=false"）。本編には出ない
            await ev(page, os.environ['POSE_FLAGS'] + "; 0")
        if os.environ.get('POSE_NOHUD') == '1':
            await ev(page, NOHUD)
        await page.wait_for_timeout(1500)
        rows = []
        n = 0
        if SEQ == 'par':  # PA-R の最初の試作：立つ → 歩く → 止まる → 構える → 1段目 → 戻る
            async def frame(kind, a=None):
                nonlocal n
                if VIEW in ('hand', 'sheath'):
                    await ev(page, "(" + CLOSE + ")('" + VIEW + "')")
                if VIEW in ('side', 'front', 'oblique', 'back'):
                    ox, oz = {'side': (1.0, 0.0), 'front': (0.0, 1.0), 'oblique': (0.7071, 0.7071), 'back': (0.0, -1.0)}[VIEW]
                    await ev(page, "(()=>{ const fx=Math.sin(P.facing), fz=Math.cos(P.facing), gy=groundH(P.x,P.z); const rx=-fz, rz=fx; const ox=" + str(ox) + ", oz=" + str(oz) + ";"
                                   " const cx=P.x+rx*4.2*ox+fx*(0.9+4.2*oz), cz=P.z+rz*4.2*ox+fz*(0.9+4.2*oz);"
                                   " cam.override={p:new THREE.Vector3(cx,gy+1.25,cz),l:new THREE.Vector3(P.x+fx*0.6,gy+0.9,P.z+fz*0.6),fov:50}; return 0; })()")
                await page.wait_for_timeout(90)
                if os.environ.get('POSE_NOSHOT') != '1':
                    await page.screenshot(path=str(OUT / f'{VIEW}-{n:03d}.png'))
                rows.append({'frame': n, 'seq': 0, 'kind': kind, 'atk': a, 'parts': await ev(page, PARTS), 'mesh': (await ev(page, 'window.__meshCheck()')) if MESH else None}); n += 1
            far = "(()=>{ const e=window.__foe; if(e){ e.x=P.x+Math.sin(P.facing)*40; e.z=P.z+Math.cos(P.facing)*40; } return 0; })()"
            await ev(page, far + "; F11.hold=true; for(let i=0;i<120;i++) f11Sim(1/60); 0")  # 敵を遠くへ。待機に落ち着くまで進める
            for _ in range(60):
                await ev(page, "f11Sim(1/60); 0"); await frame('i')
            await ev(page, "joy.id=99; joy.x=0; joy.y=-(+(window.__walkMag||0.25)); 0")  # スティックを半分ほど倒して歩く（キーは全速＝走る。POSE_FLAGS で window.__walkMag を変えられる）
            for _ in range(90):
                await ev(page, "f11Sim(1/60); 0"); await frame('w')
            await ev(page, "joy.id=null; joy.x=0; joy.y=0; 0")
            for _ in range(45):
                await ev(page, "f11Sim(1/60); 0"); await frame('p')
            await ev(page, "(()=>{ const e=window.__foe; e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; e.rot=P.facing+Math.PI; return 0; })()")
            for _ in range(60):
                await ev(page, "f11Sim(1/60); 0"); await frame('g')
            await ev(page, "P.st=100; tryAttack('light',P.facing); 0")
            started = False
            for _ in range(90):
                await ev(page, "f11Sim(1/60); 0")
                a = await ev(page, "P.atk?{id:P.atk.id,t:+P.atk.t.toFixed(4),a0:+P.atk.a0.toFixed(3),a1:+P.atk.a1.toFixed(3),dur:+P.atk.dur.toFixed(3),chain:+P.atk.chainT.toFixed(3)}:null")
                if a: started = True
                await frame('l', a)
                if started and not a: break
            for _ in range(int(os.environ.get('POSE_TAIL', '60'))):
                await ev(page, "f11Sim(1/60); 0"); await frame('r')
            SEQ_DONE = True
        else:
            SEQ_DONE = False
        # 押す時刻：通常攻撃は押し続け（held）、強攻撃は1回。1つの技が終わるまで進める
        for k, kind in enumerate('' if SEQ_DONE else SEQ):
            pre = 6 if k == 0 else 0
            for _ in range(pre):
                await ev(page, "f11Sim(1/60); 0")
            if kind != 's':  # s＝攻撃せずに構えたまま（敵が近くにいる時の戦闘の構え）
                await ev(page, "P.st=100; tryAttack('" + ('heavy' if kind == 'h' else 'light') + "',P.facing); 0")
            started = False
            for i in range(90):
                await ev(page, "f11Sim(1/60); 0")
                a = await ev(page, "P.atk?{id:P.atk.id,t:+P.atk.t.toFixed(4),a0:+P.atk.a0.toFixed(3),a1:+P.atk.a1.toFixed(3),dur:+P.atk.dur.toFixed(3),chain:+P.atk.chainT.toFixed(3)}:null")
                if a: started = True
                if VIEW in ('hand', 'sheath'):
                    await ev(page, "(" + CLOSE + ")('" + VIEW + "')")
                if VIEW in ('side', 'front', 'oblique', 'back'):  # 分析用：真横（右）・正面・斜め前（右前45°）・背面
                    ox, oz = {'side': (1.0, 0.0), 'front': (0.0, 1.0), 'oblique': (0.7071, 0.7071), 'back': (0.0, -1.0)}[VIEW]
                    await ev(page, "(()=>{ const fx=Math.sin(P.facing), fz=Math.cos(P.facing), gy=groundH(P.x,P.z); const rx=-fz, rz=fx; const ox=" + str(ox) + ", oz=" + str(oz) + ";"
                                   " const cx=P.x+rx*4.2*ox+fx*(0.9+4.2*oz), cz=P.z+rz*4.2*ox+fz*(0.9+4.2*oz);"
                                   " cam.override={p:new THREE.Vector3(cx,gy+1.25,cz),l:new THREE.Vector3(P.x+fx*0.6,gy+0.9,P.z+fz*0.6),fov:50}; return 0; })()")
                await page.wait_for_timeout(90)  # 描画を1回以上進めて、最終の画面を撮る
                await page.screenshot(path=str(OUT / f'{VIEW}-{n:03d}.png'))
                parts = await ev(page, PARTS)
                rows.append({'frame': n, 'seq': k, 'kind': kind, 'atk': a, 'parts': parts, 'mesh': (await ev(page, 'window.__meshCheck()')) if MESH else None})
                n += 1
                if started and not a:
                    tail = int(os.environ.get('POSE_TAIL', '0'))  # 攻撃が終わった後も撮るコマ数（復帰の確かめ）
                    if k + 1 < len(SEQ) or tail <= 0:
                        break
                    if not hasattr(main, '_tail'):
                        main._tail = 0
                    main._tail += 1
                    if main._tail > tail:
                        break
                if kind == 's' and i >= 45:
                    break
                if kind == 'l' and k + 1 < len(SEQ) and a and a['t'] >= a['chain'] + 0.01:
                    break  # 連続技：受け付けの時刻を過ぎたら次の段を押す
        (OUT / 'pose.json').write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
        print(f'[pose-capture] {n} コマ 案={"試作" if PROTO else "現行"} 並び={SEQ}', flush=True)
        await browser.close()

asyncio.run(main())
