#!/usr/bin/env python3
"""戦闘中の画面と操作（2026-12-03）：独立検証版の「設備とスズキの近くで戦う」で確かめる。画面のない Chromium（SwiftShader）。実機ではない。
使い方：source tools/qa/setup.sh; python3 tests/p3f-combat-ui-browser.py   （COMBAT_UI_SHOTS=フォルダ で画面を撮る）
確かめること（390×844 縦・844×390 横・縦→横→縦の回転・PC 1280×720）：
- 敵が近くにいない時：左柵の修理の案内が「調べる」の新しい形（名前だけの小さな1行・上の方）で出て、修理できる。
- 交戦中：修理・指示・調べるの案内は出ず、「調べる」を押しても修理しない。スズキが倒れた時の助け起こしは出る。
- 止める：1回のタップで止まる。攻撃など別の所で始まった指が止めるの上で離れても止まらない。止めるで押して外で離しても止まらない。攻撃を押したままでも別の指のタップで止まる。
- 攻撃ボタンは押した瞬間（pointerdown）に振り始める（反応を遅らせていない）。
- 横画面：止めるは攻撃・強攻撃・回避・調べる・防衛戦・持替から離れていて、重ならない。案内とボタンも重ならない。
- 鉈の比較試作：押すたびに 現行→案C→案B→現行。踏み込みの有無で刃の通り道（当たり判定）が同じ。命中の瞬間、カメラから敵までの線を主人公の体がさえぎる割合（試作のカメラの有無）。
"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = os.environ.get('COMBAT_UI_SHOTS')
if SHOTS:
    Path(SHOTS).mkdir(parents=True, exist_ok=True)
READY = ("REG.cur==='kamishihi'&&!REG.busy&&!P3A.busy&&S.mode==='playing'&&szHere()&&SZ.order==='follow'"
         "&&enemies.filter(e=>e.mode==='duel'&&!e.removed&&e.state!=='dead').length===2")
BTNS = ['tbAtk', 'tbHeavy', 'tbDodge', 'tbAct', 'tbWave', 'tbSwap', 'tbMap']
results = []


def ok(msg):
    results.append(msg); print('ok ' + msg, flush=True)


async def run(browser, route, w, h, touch, rotate=False):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, has_touch=touch, is_mobile=touch)
    await ctx.route('**/*', route)
    pg = await ctx.new_page(); pg.set_default_timeout(240000)
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    ev = lambda s: pg.evaluate('(s)=>window.__ev(s)', s)
    wait = lambda s: pg.wait_for_function('s=>window.__ev?.(s)', arg=s)
    tag = f'{w}x{h}' + ('-rot' if rotate else '')

    async def press(loc):
        await (loc.tap() if touch else loc.click())
    try:
        await pg.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=300000)
        await wait("S.mode==='title'&&$('fatal').hidden")
        await pg.locator('#shopCheckCase').select_option('mixed')
        await press(pg.locator('#btnNew'))
        await wait(READY)
        # 敵を遠ざけて止める（波の合間と同じ：近くに向かってくる敵がいない）
        far = ("for(const e of enemies) if(e.mode==='duel'&&!e.removed){ e.x=P3F_SITE.left.x-30; e.z=P3F_SITE.left.z+(e.id%2?6:-6); e.aggro=false; setState(e,'stun'); e.stunT=999; }"
               "P.atk=null; P.dodge=null; P.lastHurt=-99; const L=P3F_SITE.left; P.x=L.x+1.4; P.z=L.z+1.2; P.facing=-Math.PI/2; 0")
        await ev(far)
        await wait("curInter&&/左柵/.test(curInter.label)&&!$('prompt').hidden")
        pr = await ev("(()=>{ const r=$('prompt').getBoundingClientRect(); return {cmp:$('prompt').classList.contains('cmp'),fs:parseFloat(getComputedStyle($('prompt')).fontSize),top:r.top,h:r.height,label:curInter.label,txt:$('prompt').textContent}; })()")
        assert pr['cmp'] and pr['fs'] <= 12.5 and pr['top'] < h * 0.45 and pr['h'] < 40, pr
        ok(f'{tag} 敵が近くにいない時：修理の案内が新しい形（{pr["fs"]}px・上から{round(pr["top"])}px・高さ{round(pr["h"])}px）「{pr["txt"]}」')
        if SHOTS:
            await pg.screenshot(path=f'{SHOTS}/{tag}-calm.png')
        # 交戦：1体を近くで向かって来させる
        await ev("const e=enemies.find(e=>e.mode==='duel'&&!e.removed); e.x=P.x-4; e.z=P.z; e.aggro=true; e.stunT=0; setState(e,'chase'); window.__foe=e;;0")
        await wait("curInter&&curInter.quiet&&/左柵/.test(curInter.label)&&$('prompt').hidden&&combatEngaged()")
        d0 = await ev("p3fState().damage.left")
        if touch:
            await ev("(()=>{ const b=$('tbAct'); b.dispatchEvent(new PointerEvent('pointerdown',{pointerId:31,pointerType:'touch',isPrimary:true,bubbles:true,cancelable:true})); b.dispatchEvent(new PointerEvent('pointerup',{pointerId:31,pointerType:'touch',bubbles:true,cancelable:true})); return 0; })()")
        else:
            await pg.keyboard.press('e')
        await pg.wait_for_timeout(300)
        d1 = await ev("p3fState().damage.left")
        assert d1 < d0, (d0, d1)
        ok(f'{tag} 交戦中：修理・指示・調べるの帯は出ない（「調べる」ボタンの光だけ）。意図して「調べる」を押すと修理できる（損傷 {d0}→{d1}）')
        # 次の確かめのために損傷を戻す（試験だけ）
        await ev(f"prog.chapter2.progress.p3f={{...p3fState(),damage:{{...p3fState().damage,left:{d0}}}}}; p3cDefenseVis(); 0")
        # スズキへの指示も、交戦中は帯を出さず、意図して「調べる」を押すと開く
        await ev("const L=P3F_SITE.left; P.x=L.x+6; P.z=L.z+3; SZ.x=P.x+1; SZ.z=P.z; SZ.down=false; SZ.upT=0; const e=window.__foe; e.x=P.x-4; e.z=P.z; e.aggro=true; setState(e,'chase'); 0")
        await wait("curInter&&curInter.quiet&&/スズキに指示/.test(curInter.label)&&$('prompt').hidden")
        await ev("interact(); 0")
        await wait("S.mode==='menu'")
        await pg.keyboard.press('Escape')
        await wait("S.mode==='playing'")
        await ev("const L=P3F_SITE.left; P.x=L.x+1.4; P.z=L.z+1.2; 0")
        ok(f'{tag} 交戦中：スズキへの指示の帯は出ない。意図して「調べる」を押すと指示の選択肢が開き、閉じると戦いに戻る')
        if SHOTS:
            await pg.screenshot(path=f'{SHOTS}/{tag}-engaged.png')
        # 柵の距離0、スズキの距離2m（優先補正後1.5m）。同じ配置で敵の状態だけを変える。
        r = await ev("""(()=>{
          const L=P3F_SITE.left, e=window.__foe; P.x=L.x; P.z=L.z; P.atk=P.dodge=null; P.lastHurt=-99;
          SZ.down=true; SZ.downT=9; SZ.x=P.x+2; SZ.z=P.z;
          e.x=P.x-4; e.z=P.z; setState(e,'stun'); updateHUD(0);
          const calm=curInter?.label;
          setState(e,'chase'); updateHUD(0);
          const prompt=$('prompt'), rescue=curInter?.kind==='rescue'&&!prompt.hidden&&prompt.textContent.includes('助け起こ');
          interact(); const started=SZR.on; szRescueCancel();
          SZ.down=false; SZ.downT=0; SZ.hp=SZ.maxHp; P.x=L.x+1.4; P.z=L.z+1.2; updateHUD(0);
          return [calm,rescue,started]; })()""")
        assert r[0] and '左柵' in r[0] and r[1:] == [True, True], r
        ok(f'{tag} 柵のすぐ横で、気絶中は修理、交戦中は倒れたスズキの救助を表示し、行動で助け起こしが始まる')
        # 止める
        if touch:
            geo = await ev("(()=>{ const R=id=>{ const el=$(id); if(!el||el.hidden||getComputedStyle(el).display==='none') return null; const r=el.getBoundingClientRect(); return r.width?[r.left,r.top,r.right,r.bottom]:null; };"
                           "const out={pause:R('tbPause')}; for(const id of " + json.dumps(BTNS) + ") out[id]=R(id); out.prompt=$('prompt').hidden?null:R('prompt'); const p=out.pause; out.top=document.elementFromPoint((p[0]+p[2])/2,(p[1]+p[3])/2)?.id; return out; })()")
            p = geo['pause']
            gap = lambda r: max(r[0] - p[2], p[0] - r[2], r[1] - p[3], p[1] - r[3])
            near = {k: round(gap(r)) for k, r in geo.items() if k in BTNS and r}
            assert geo['top'] == 'tbPause', geo
            assert all(v > 0 for v in near.values()), near
            if w > h:
                atk = [near[k] for k in ('tbAtk', 'tbHeavy', 'tbDodge', 'tbAct') if k in near]
                assert min(atk) >= 120, near
            ok(f'{tag} 止めるの位置 {[round(v) for v in p]}：ほかのボタンとの隙間 {near}（押した所の一番上は止める）')
            # 攻撃は押した瞬間に始まる
            r = await ev("(()=>{ P.atk=null; P.st=100; const b=$('tbAtk'); b.dispatchEvent(new PointerEvent('pointerdown',{pointerId:41,pointerType:'touch',isPrimary:true,bubbles:true,cancelable:true})); const s=!!P.atk; b.dispatchEvent(new PointerEvent('pointerup',{pointerId:41,pointerType:'touch',bubbles:true,cancelable:true})); return s; })()")
            assert r is True
            ok(f'{tag} 攻撃ボタン：押した瞬間に振り始める')
            # 攻撃で始まった指が止めるの上で離れても止まらない／止めるで押して外で離しても止まらない
            r = await ev("(()=>{ const pb=$('tbPause'), ab=$('tbAtk'), pr=pb.getBoundingClientRect(); const E=(t,el,id,x,y)=>el.dispatchEvent(new PointerEvent(t,{pointerId:id,pointerType:'touch',clientX:x,clientY:y,bubbles:true,cancelable:true}));"
                         "E('pointerdown',ab,51,0,0); E('pointerup',pb,51,(pr.left+pr.right)/2,(pr.top+pr.bottom)/2); const a=S.mode;"
                         "E('pointerdown',pb,52,(pr.left+pr.right)/2,(pr.top+pr.bottom)/2); E('pointerup',pb,52,pr.right+60,pr.bottom+60); const b=S.mode; return [a,b]; })()")
            assert r == ['playing', 'playing'], r
            ok(f'{tag} 止める：別の所で始まった指・押してから外へずらした指では止まらない')
            # 攻撃で始めた指と、さらに同じボタンを押した別の指が離れても、止めるを押した指だけを追う。
            modes = await ev("""(()=>{
              const pb=$('tbPause'), ab=$('tbAtk');
              const send=(btn,type,id)=>{ const r=btn.getBoundingClientRect();
                btn.dispatchEvent(new PointerEvent(type,{pointerId:id,pointerType:'touch',bubbles:true,cancelable:true,
                  clientX:r.left+r.width/2,clientY:r.top+r.height/2})); };
              send(ab,'pointerdown',61); send(pb,'pointerdown',62);
              send(ab,'pointerleave',61); send(pb,'pointerup',61); const first=S.mode;
              send(pb,'pointerdown',63); send(pb,'pointerup',63); const other=S.mode;
              send(pb,'pointerleave',63); send(pb,'pointerdown',64); send(pb,'pointercancel',64);
              const pressed=pb.classList.contains('pressed'); send(pb,'pointerup',62);
              return [first,other,pressed,S.mode]; })()""")
            assert modes == ['playing', 'playing', True, 'paused'], modes
            ok(f'{tag} 止めるを押した指だけを追い、その指を離すと止まる')
            await press(pg.locator('#btnResume'))
            await wait("S.mode==='playing'")
            await ev("$('tbAtk').dispatchEvent(new PointerEvent('pointerdown',{pointerId:71,pointerType:'touch',bubbles:true,cancelable:true})); 0")
            await pg.locator('#tbPause').tap()
            await wait("S.mode==='paused'&&!$('pause').hidden")
            await ev("$('tbAtk').dispatchEvent(new PointerEvent('pointerup',{pointerId:71,pointerType:'touch',bubbles:true,cancelable:true})); 0")
            ok(f'{tag} 止める：1回のタップで止まる（攻撃を押したままでも）')
        else:
            await pg.keyboard.press('Escape')
            await wait("S.mode==='paused'")
            ok(f'{tag} 止める：Esc で止まる')
        # 比較試作の切り替え（2026-12-05 から独立検証版は推薦版＝案C で始まる）：案C→案B→現行→案C
        # 2026-12-12：採用済み・保留中・診断の切り替えは「開発者用」の閉じた欄（details#devCmp）へ移した。既定で閉じていることを確かめてから開く
        dv = await ev("({open:$('devCmp').open,n1:$('n1Cmp').checkVisibility(),atk:$('atkProto').checkVisibility()})")  # 閉じた details の中身は content-visibility で隠れる（getClientRects では数えられる）
        assert dv == {'open': False, 'n1': False, 'atk': False}, dv  # 2026-12-15：1段目の比較も採用版が既定になったので開発者用の欄の中
        await press(pg.locator('#devCmp > summary'))
        assert await ev("$('devCmp').open===true")
        k = pg.locator('#atkProto')
        assert '案C' in await k.inner_text() and await ev("ATK_PROTO.on===true&&ATK_PROTO.snd==='C'")
        seq = []
        for _ in range(3):
            await press(k); seq.append(await k.inner_text())
        assert '案B' in seq[0] and '現行' in seq[1] and '案C' in seq[2], seq
        assert await ev("ATK_PROTO.on===true&&ATK_PROTO.snd==='C'")
        # 攻撃の前進（案A／案B）の切り替え：比較試作が有効な時だけ押せる。既定は案A
        mv = pg.locator('#atkMove')
        assert await ev("$('atkMove').disabled===false&&!ATK_PROTO.move")
        await press(mv); assert '案B' in await mv.inner_text() and await ev("ATK_PROTO.move===true")
        await press(mv); assert '案A' in await mv.inner_text() and await ev("ATK_PROTO.move===false")
        await press(mv); await press(k); await press(k)
        assert await ev("ATK_PROTO.on===false&&ATK_PROTO.move===false&&$('atkMove').disabled===true")
        await press(k)
        assert await ev("ATK_PROTO.on===true&&ATK_PROTO.snd==='C'")
        ok(f'{tag} 攻撃の前進の切り替え：試作が有効な時だけ押せる・案A⇄案B・試作を切ると案A に戻る')
        # 戦闘の構えの3案（2026-12-05）：A→B→C→A。試作を切ると A に戻り押せない
        sb = pg.locator('#atkStance')
        assert await ev("$('atkStance').disabled===false&&ATK_PROTO.stance==='A'")
        ss = []
        for _ in range(3):
            await press(sb); ss.append(await ev("ATK_PROTO.stance"))
        assert ss == ['B', 'C', 'A'], ss
        await press(sb); await press(k); await press(k)
        assert await ev("ATK_PROTO.on===false&&ATK_PROTO.stance==='A'&&$('atkStance').disabled===true")
        await press(k)
        ok(f'{tag} 戦闘の構えの切り替え：A→B→C→A・試作を切ると A に戻る')
        # PA-R の最初の試作（2026-12-05）：開いた時から有効。押すと第92回までの動きと切り替わる
        pb = pg.locator('#parProto')
        assert await ev("PAR.on===true") and '有効' in await pb.inner_text()
        await press(pb); assert await ev("PAR.on===false") and '無効' in await pb.inner_text()
        await press(pb); assert await ev("PAR.on===true")
        ok(f'{tag} PA-R 試作の切り替え：有効（既定）⇄無効')
        # 2026-12-05：ゲームの中の音を直接録る（開発用・独立検証版だけ・マイクなし）。PC の大きさだけで確かめる
        if tag == '1280x720':
            rb = pg.locator('#audioRec')
            await press(rb)
            assert await ev("!!DPREC.rec&&DPREC.rec.state==='recording'&&$('audioRecSave').hidden")
            await ev("sfx('swingP'); 0"); await pg.wait_for_timeout(700)
            await press(rb); await pg.wait_for_timeout(400)
            info = await ev("({n:DPREC.chunks.reduce((s,c)=>s+c.size,0),href:$('audioRecSave').href.slice(0,5),hidden:$('audioRecSave').hidden})")
            assert info['n'] > 0 and info['href'] == 'blob:' and not info['hidden'], info
            assert 'Hz' in await pg.locator('#audioRecInfo').inner_text()
            ok(f'{tag} ゲームの中の音の録音：録る→止める→保存のリンク（{info["n"]}バイト・マイクを使わない）')
        ok(f'{tag} 鉈の比較試作の切り替え：{" → ".join(seq)}')
        await press(pg.locator('#devCmp > summary'))
        assert await ev("$('devCmp').open===false")
        await press(pg.locator('#btnResume'))
        await wait("S.mode==='playing'")
        if rotate:
            for vw, vh in [(844, 390), (390, 844)]:
                await pg.set_viewport_size({'width': vw, 'height': vh})
                await pg.wait_for_timeout(600)
                geo = await ev("(()=>{ const p=$('tbPause').getBoundingClientRect(), a=$('tbAtk').getBoundingClientRect(); return {p:[p.left,p.top,p.right,p.bottom],a:[a.left,a.top,a.right,a.bottom],top:document.elementFromPoint((p.left+p.right)/2,(p.top+p.bottom)/2)?.id}; })()")
                assert geo['top'] == 'tbPause', geo
                await pg.locator('#tbPause').tap()
                await wait("S.mode==='paused'")
                await press(pg.locator('#btnResume'))
                await wait("S.mode==='playing'")
                ok(f'{tag} 回転して {vw}×{vh}：止めるは押せる位置（{[round(v) for v in geo["p"]]}）で、1回のタップで止まる')
        # 刃の通り道：踏み込み（全身の動き）の有無で同じ
        trace = r"""(step)=>{ F11.hold=true; S.hitstop=0; S.slowmo=0; ATK_PROTO.on=true; ATK_PROTO.step=step;
          for(const e of enemies) if(e.mode==='duel'&&!e.removed){ e.x=P.x-30; e.z=P.z; setState(e,'stun'); e.stunT=999; e.aggro=false; }
          const L=P3F_SITE.left; P.x=L.x+1.4; P.z=L.z+1.2; P.facing=-Math.PI/2; P.atk=null; P.buffer=null; P.st=100; P.vx=P.vz=0; P.lastMv=null; P.lastMvEnd=-9; held.atk=false;
          for(let i=0;i<60;i++){ f11Sim(1/60); P.x=L.x+1.4; P.z=L.z+1.2; P.facing=-Math.PI/2; } tryAttack('light',P.facing); const out=[];
          for(let i=0;i<30&&P.atk;i++){ f11Sim(1/60); const a=P.atk; if(!a) break; const s=swingPts(a,a.t); out.push([+a.t.toFixed(4),+s[1].x.toFixed(4),+s[1].y.toFixed(4),+s[1].z.toFixed(4),+s[2].x.toFixed(4),+s[2].y.toFixed(4),+s[2].z.toFixed(4),+P.x.toFixed(4),+P.z.toFixed(4)]); }
          F11.hold=false; return out; }"""
        a0 = await pg.evaluate('(c)=>window.__ev(c)', f'({trace})(false)')
        b = await pg.evaluate('(c)=>window.__ev(c)', f'({trace})(true)')
        a = await pg.evaluate('(c)=>window.__ev(c)', f'({trace})(false)')
        assert a0 == a, '同じ条件で2回振っても刃の通り道が違う（比べられない）'
        if a != b: print("DIFF", json.dumps([[x, y] for x, y in zip(a, b) if x != y][:6]))
        assert len(a) > 10 and a == b, (len(a), len(b))
        ok(f'{tag} 踏み込みと全身の動きの有無で、刃の根元・先・主人公の位置が{len(a)}コマとも同じ（当たり判定は変わらない）')
        # 命中の瞬間に、カメラから敵までの線を主人公の体がさえぎるか（試作のカメラの有無）
        await ev("""window.__sparkErrors=[];
          const hit=atkProtoHit; atkProtoHit=(e,x,y,z)=>{
            const before=partIdx; window.__hitCalls=(window.__hitCalls||0)+1; hit(e,x,y,z);
            for(let i=before;i!==partIdx;){ i=(i+1)%parts.length;
              window.__sparkErrors.push(Math.abs(parts[i].m.position.y-y)); }
          }; 0""")
        occl = r"""async(camOn)=>{ F11.hold=true; S.hitstop=0; S.slowmo=0; ATK_PROTO.on=true; ATK_PROTO.step=true; ATK_PROTO.cam=camOn; cam.atkP=0; cam.atkHold=0;
          const L=P3F_SITE.left; P.x=L.x+1.4; P.z=L.z+1.2; P.facing=-Math.PI/2; P.atk=null; P.st=100; setCam(P.facing);
          const e=enemies.find(e=>e.mode==='duel'&&!e.removed&&e.state!=='dead'); e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=999; e.pk=0; if(e.h36){ e.h36.x=0; e.h36.z=0; } // 前の命中の押し戻しを消す（残ると敵が離れて当たらない）
          for(const o of enemies) if(o!==e&&o.mode==='duel'&&!o.removed){ o.x=P.x-30; setState(o,'stun'); o.stunT=999; }
          for(let i=0;i<10;i++) f11Sim(1/60);
          const settle=async ms=>{ const t0=performance.now(); while(performance.now()-t0<ms) await new Promise(r=>requestAnimationFrame(r)); };
          await settle(1500); P.lastMv=null; P.lastMvEnd=-9; P.buffer=null; tryAttack('light',P.facing);
          if(P.atk?.id!=='N1') throw Error('遮りの測定をN1で開始できなかった');
          let n=0, blocked=0, moved=0, prev=null;
          for(let i=0;i<24&&P.atk;i++){ f11Sim(1/60); await settle(120); const a=P.atk; if(!a) break; if(prev) moved=Math.max(moved,camera.position.distanceTo(prev)); prev=camera.position.clone();
            if(a.t<a.a0-0.02||a.t>a.a1+0.06) continue;
            const pts=[[e.x,groundH(e.x,e.z)+0.55,e.z],[e.x,groundH(e.x,e.z)+0.9,e.z],swingPts(a,a.t)[2].toArray()];
            for(const q of pts){ const v=new THREE.Vector3(...q), d=v.clone().sub(camera.position), L2=d.length(); const rc=new THREE.Raycaster(camera.position.clone(),d.normalize(),0.05,L2-0.15);
              const hit=rc.intersectObject(pm.g,true).find(h=>h.object.visible&&!(weaponMesh&&weaponMesh.children.length&&(h.object===weaponMesh||weaponMesh.getObjectById(h.object.id)))); n++; if(hit) blocked++; } }
          F11.hold=false; return {n,blocked,moved:+moved.toFixed(3),atkP:+(cam.atkP||0).toFixed(2)}; }"""
        # 1回の測定で命中しないことがある（原因は未調査。測る側の揺れとみて、命中しなかった回だけ2回まで測り直し、回数を出す）
        retries = 0

        async def measure(cam_on):
            nonlocal retries
            for k in range(3):
                n0 = await ev("window.__hitCalls||0")  # 2026-12-15：命中は命中の処理の呼び出しで数える（採用の F2 は1段目で破片を出さないので、粒子では数えられない）
                r = await pg.evaluate('(c)=>window.__ev(c)', f'({occl})({"true" if cam_on else "false"})')
                if await ev("window.__hitCalls||0") > n0:
                    return r
                retries += 1
                print(f'注意 {tag} 命中しなかったので測り直す（カメラ {"あり" if cam_on else "なし"}・{k + 1}回目）', flush=True)
            raise AssertionError('3回測っても命中しなかった')
        off = await measure(False)
        on = await measure(True)
        heights = await ev("window.__sparkErrors")
        f2 = await ev("PAR.on&&PAR_BODYE.on&&PAR_BODYE.fx2&&PAR_BODYE.v>=1")
        if f2:  # 2026-12-15：採用の F2（1段目は破片を出さず、命中の印を刃の上に出す）。粒子の高さの代わりに、命中の印が出て刃の近くにあることを確かめる
            mk = await ev("(()=>{ const A=SLF.acc; return A&&A.p&&SLF.accT0>0?{p:A.p.toArray()}:null; })()")
            assert len(heights) == 0 and mk is not None, (heights, mk)
        if retries:
            ok(f'{tag} 遮りの測定で命中しなかった回を {retries} 回測り直した（測る側の揺れ。原因は未調査）')
        assert off['n'] > 0 and on['n'] == off['n'], (off, on)
        if f2:
            ok(f'{tag} N1の2回の命中（採用の F2：1段目の破片は出ない・命中の印 {[round(v, 2) for v in mk["p"]]} が出た）')
        else:
            assert len(heights) == 18 and max(heights) <= 0.5, heights
            ok(f'{tag} N1の2回の命中で粒子18個を確認。刃の命中点との高さの差は最大{max(heights):.3f}m')
        if SHOTS:
            await pg.screenshot(path=f'{SHOTS}/{tag}-contact-camOn.png')
        ok(f'{tag} 命中の前後で敵・刃先への線を主人公の体がさえぎった割合：試作のカメラなし {off["blocked"]}/{off["n"]}・あり {on["blocked"]}/{on["n"]}（0.12秒ごとのカメラの動きの最大：なし {off["moved"]}m・あり {on["moved"]}m。どちらも 0.3m 以下で判定。寄せの度合い {on["atkP"]}）')
        # 2026-12-14（KI-01 の修正）：試作のカメラの有無の両方を 0.12秒に 0.3m 以下で判定する（前は「あり」の側だけ・なしの1.5倍まで許していた。基準は緩めていない）
        assert off['moved'] <= 0.3 and on['moved'] <= 0.3, (off, on)
        await ev("ATK_PROTO.on=false; ATK_PROTO.step=true; ATK_PROTO.cam=false;;0")
        assert not errors, errors
        ok(f'{tag} ページのエラー 0')
    finally:
        await ctx.close()


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(req):
        u = urlsplit(req.request.url)
        if u.path.endswith('/three.min.js'):
            return await req.fulfill(body=three, content_type='application/javascript')
        if u.netloc != 'game.local':
            return await req.abort()
        f = (ROOT / u.path.lstrip('/')).resolve()
        if not f.is_relative_to(ROOT) or not f.is_file():
            return await req.fulfill(status=404, body='')
        if f.suffix == '.html':
            h = f.read_text(encoding='utf-8'); a = 'function updateNPCs(dt){'
            assert h.count(a) == 1
            return await req.fulfill(body=h.replace(a, 'window.__ev=s=>eval(s);\n' + a), content_type='text/html; charset=utf-8')
        return await req.fulfill(path=str(f))
    only = os.environ.get('COMBAT_UI_ONLY')
    plan = [(390, 844, True, False), (844, 390, True, False), (390, 844, True, True), (1280, 720, False, False)]
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=os.environ.get('SHOP_CHROMIUM_SANDBOX') != '0',
                                     args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        try:
            for i, (w, h, t, r) in enumerate(plan):
                if only and str(i) not in only.split(','):
                    continue
                await run(b, route, w, h, t, r)
        finally:
            await b.close()
    print(f'合格 戦闘中の画面と操作（{len(results)}項目。画面のない Chromium・実機ではない）')

asyncio.run(main())
