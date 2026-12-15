#!/usr/bin/env python3
"""前庭の小襲撃と本隊戦、戦後報告・記録帳・鋼材強化をPCとタッチで通す。P3F_SHOTS で撮影。"""
import asyncio
import json
import os
from pathlib import Path
import runpy
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
FARM = runpy.run_path(str(ROOT / 'tests/p3e3-farm-browser.py'))


async def scenario(browser, width, height, touch, route, shots, detail=None):
    context = await browser.new_context(viewport={'width': width, 'height': height},
                                        has_touch=touch, is_mobile=touch)
    if detail:
        # PCは影を含める。タッチでは本編の低負荷設定に従う。
        await context.add_init_script(f"localStorage.setItem('eiheiji_detail','{detail}');localStorage.setItem('eiheiji_shadow','1')")
    await context.route('**/*', route)
    page = await context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))

    async def ev(code):
        return await page.evaluate('s => window.__ev(s)', code)

    async def wait(code):
        await page.wait_for_function('s => window.__ev(s)', arg=code, timeout=180000)

    async def press(locator):
        if touch:
            await locator.tap()
        else:
            await locator.click()

    async def act(label, option=None):
        await wait(f"curInter?.label.includes('{label}')")
        if touch:
            await page.locator('#tbAct').tap()
        else:
            await page.keyboard.press('e')
        choice = page.locator('#defenseChoice button').filter(has_text=option or label)
        if await choice.count():
            await press(choice.first)

    async def track_waves():
        await ev("""window.waveCounts=[];window.waveSpawns=[];window.mainPeaks=[0,0,0];
          const spawn=spawnEnemy;spawnEnemy=function(...args){const e=spawn(...args);
            if(e.mode==='p3f'){waveSpawns.push(e.type);waveCounts.push(enemies.filter(x=>x.mode==='p3f'&&x.state!=='dead').length);}return e;};
          const deploy=p3fDeploy;p3fDeploy=function(b){deploy(b);if(b.main){
            const n=enemies.filter(e=>e.mode==='p3f'&&e.state!=='dead').length+Number(b.loading);
            const w=p3fState().fight.wave;mainPeaks[w]=Math.max(mainPeaks[w],n);
          }};""")

    async def enter_hall():
        await ev("const d=P3A.doors.find(d=>d.id==='hq');P.x=d.x;P.z=d.z")
        await act('拠点本部に入る')
        await wait("P3A.inside&&!P3A.busy&&S.mode==='playing'")
        await ev("P.x=P3F_HALL.x;P.z=P3F_HALL.z")

    async def dialogue(name, fragment, tag=None):
        await wait("S.mode==='dialog'&&!$('dialog').hidden")
        assert await page.locator('#dlgName').inner_text() == name
        assert fragment in await page.locator('#dlgText').inner_text()
        assert await page.locator('#dlgTag').is_visible()
        if tag:
            await shot(tag)
        await wait('performance.now()-dlgLock>=180')
        await press(page.locator('#dialog'))

    async def shot(tag):
        if shots and detail != 'lite':
            await page.screenshot(path=str(shots / f'{tag}-{width}x{height}.png'))

    async def measure_final():
        # 同じ前庭・画角で、4体がそろった最初の描画から通常の戦闘更新を続ける。
        # 影パスは r128 の自動リセットより前。主画面を描く直前だけカウンタを手動でリセットする。
        samples = await ev("""(async()=>{
          const members=p3fBattle.members, origin=P3F_MAIN.entry;
          const aim=new THREE.Vector3(origin.x,kamiH(origin.x,origin.z)+1.2,origin.z-12);
          const back=Math.max(32,34/(Math.tan(Math.PI/6)*camera.aspect));
          const before=cam.override, render=renderer.render, reset=renderer.info.autoReset;
          const frames=[];
          try{
            cam.override={p:aim.clone().add(new THREE.Vector3(0,back*0.52,back)),l:aim,fov:60};
            renderer.render=function(world,view,...args){
              if(world!==scene||view!==camera) return render.call(this,world,view,...args);
              const fx=p3fFx, site=P3F_SITE.left;
              if(!parts.some(p=>p.owner===fx&&p.life>0))
                spawnParticles(site.x,1.3,site.z,9,0xb88952,4,fx);
              this.info.autoReset=false;this.info.reset();
              try{
                render.call(this,world,view,...args);
                const live=members.filter(e=>e.hp>0&&!e.removed&&e.m.g.visible).length;
                const particles=parts.filter(p=>p.owner===fx&&p.life>0&&p.m.visible).length;
                const {triangles,calls}=this.info.render;
                frames.push({ms:performance.now(),live,particles,triangles,calls});
              }finally{this.info.autoReset=reset;}
            };
            while(frames.length<13) await new Promise(requestAnimationFrame);
            return {detail:GFX.detail,shadow:renderer.shadowMap.enabled,frames};
          }finally{renderer.render=render;cam.override=before;setCam(P.facing);}
        })()""")
        frames = samples['frames']
        assert samples['detail'] == detail and samples['shadow'] == (not touch)
        assert all(f['live'] == 4 and min(f['particles'], f['triangles'], f['calls']) > 0 for f in frames)
        samples.update(width=width, height=height, renderer='SwiftShader',
                       fps=round((len(frames)-1)*1000/(frames[-1]['ms']-frames[0]['ms']), 2),
                       triangles=max(f['triangles'] for f in frames), calls=max(f['calls'] for f in frames))
        file = shots / f'final-wave-{width}x{height}-{detail}.json'
        file.write_text(json.dumps(samples, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
        print(f"{width}×{height} {detail}　{samples['triangles']} 三角形・{samples['calls']} draw call・{samples['fps']} FPS", flush=True)

    try:
        await page.goto('http://game.local/', timeout=300000)
        await page.locator('#btnNew').click()
        for _ in range(18):
            if await ev("S.mode==='playing'"):
                break
            await page.locator('#dialog').click()
            await page.wait_for_timeout(200)
        await wait("S.mode==='playing'")
        await ev(FARM['BASE'])
        await ev("""prog.chapter2.progress.mutantMet=true; prog.p3.hq.plan=1; prog.p3.hq.beasts=1;
          prog.p3c.lv=2; prog.p3c.ev.res=1; p3cFac().defense.done=1; prog.p3c.req.trace={r:1,a:1,s:[1,1,1]};
          inv.wood=10; inv.rope=4; inv.trapKit=1;""")
        if not touch:
            await ev("prog.p3c.req.bell={r:1,a:1,s:[1]}")
        await ev("regionTravel('kamishihi',null,{force:true})")
        await wait("REG.cur==='kamishihi'&&!REG.busy&&S.mode==='playing'")
        await ev("P.x=P3F_SITE.tower.x;P.z=P3F_SITE.tower.z;P.facing=-Math.PI/2;setCam(P.facing)")
        await track_waves()
        await wait("pm.g.visible&&P3C.defG.done.visible&&!P3C.defG.cover.visible&&P3C.defG.sections.tower.visible")
        await shot('tower-under')
        await ev("P.x=P3F_SITE.tower.x-5;P.z=P3F_SITE.tower.z;P.facing=Math.PI/2;setCam(P.facing)")
        await wait("P3C.defG.cover.visible")
        await shot('tower-outside')
        await ev("P.x=P3F_SITE.tower.x;P.z=P3F_SITE.tower.z;P.facing=-Math.PI/2;setCam(P.facing)")
        for number, total in [(1, 3), (2, 4)]:
            await act('見張りの報告')
            await wait("p3fState()?.encounter==='prep'&&p3fState().left>0")
            assert '準備' in await ev('objective()[0]')
            await shot(f'prepare-{number}')
            # 既存の休息時計で予告を早送りし、出現・道順・接敵は通常のフレームで進める。
            await ev('waveSpawns.length=0; p3bAdvance(1)')
            await wait('!!p3fBattle')
            assert ('見張りの声' if touch else '半鐘') in await page.locator('#banner').inner_text()
            side = 'left' if number == 1 else 'right'
            await wait(f"p3fBattle?.members.length==={total}&&p3fState().damage.{side}>0")
            assert await ev('waveSpawns.slice()') == ['monkey'] * 3 + (['mutant'] if number == 2 else [])
            assert await ev('Math.max(...waveCounts)') <= total
            await shot(f'raid-{number}')
            # 倒すまでの入力回数には依存させず、本編の被弾・撃破処理を通す。
            await ev("for(const e of p3fBattle.members) damageEnemy(e,10000,'heavy',0,{dot:true})")
            await wait('!p3fBattle')
            assert await ev("enemies.filter(e=>e.mode==='p3f').length") == 0
            await ev(f'P.x=P3F_SITE.{side}.x;P.z=P3F_SITE.{side}.z')
            wood, damage = await ev(f'[inv.wood,p3fState().damage.{side}]')
            await act('左柵' if number == 1 else '右柵')
            await wait(f'p3fState().damage.{side}<{damage}')
            assert await ev('inv.wood') < wood
            assert await ev(f'readSave().chapter2.progress.p3f.damage.{side}===p3fState().damage.{side}')
            await shot(f'repair-{number}')
            await ev('P.x=P3F_SITE.tower.x; P.z=P3F_SITE.tower.z')
        await act('見張りの報告')
        await wait("p3fState().step==='main'&&p3fState().left>0")
        await ev('p3fAdvance(p3fState().left-12)')
        await wait("p3fFx?.stage===2&&!$('p3fNE').hidden&&S.mode==='playing'")
        assert '北東' in await page.locator('#banner').inner_text()
        await ev('P.x-=100; p3bAdvance(3);')
        await wait("p3fState().left===0")
        assert await ev("!p3fBattle&&p3fState().encounter==='prep'")
        await ev('P.x=P3F_SITE.tower.x;P.z=P3F_SITE.tower.z')
        await wait("p3fBattle?.main&&p3fState().fight.wave===0")
        await wait("p3fFx?.edges.left>0&&$('banner').classList.contains('show')")
        alarm = await page.locator('#banner').inner_text()
        assert '第1波' in alarm and ('見張りの声' if touch else '半鐘') in alarm
        assert await ev("S.mode==='playing'&&f31Scene()==='invasion'")
        await wait("AU.ok&&AU.cur==='invasion'&&p3fFx.buses.has('seleft')")
        assert await ev("p3fFx.buses.get('seleft').pan.value*p3fPan('left')>=0")
        await shot('alarm')
        # 無防備の入口を実際の敵が攻撃するまで待ち、以後は同じAIの時計を早送りする。
        await wait("p3fState().fight?.gate<P3F_MAIN.gate&&p3fBattle.members.some(e=>e.p3fPastFence&&dist(e.x,e.z,P3F_MAIN.entry.x,P3F_MAIN.entry.z)<=2)")
        # 通常セーブの書込みだけを拒否し、敗北直後に同じタブを再読込する。
        await ev("""const write=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){
            if(this===localStorage&&k===SAVE_KEY)throw new DOMException('容量不足','QuotaExceededError');
            return write.call(this,k,v);
        }""")
        await ev("""const e=p3fBattle.members.find(e=>e.p3fPastFence&&dist(e.x,e.z,P3F_MAIN.entry.x,P3F_MAIN.entry.z)<=2);
          for(let i=0;i<1500&&p3fState().fight.gate>0;i++){e.st+=0.05;p3fEnemy(e,0.05)}""")
        await wait("S.mode==='dead'&&p3fState().encounter==='retry'")
        assert '本部入口' in await page.locator('#deadReason').inner_text()
        assert await ev("enemies.filter(e=>e.mode==='p3f').length") == 0
        wear = await ev('p3fState().damage')
        assert wear['left'] + wear['right'] > 0
        deaths = await ev("stats.deaths")
        assert await ev("JSON.parse(localStorage.getItem(SAVE_KEY)).chapter2.progress.p3f.encounter") == 'ready'
        assert await ev("readSave().chapter2.progress.p3f.encounter") == 'retry'
        await page.reload(timeout=300000)
        await press(page.locator('#btnContinue'))
        await wait("!REG.busy&&S.mode==='dead'&&p3fState().encounter==='retry'")
        assert await ev("JSON.parse(localStorage.getItem(SAVE_KEY)).chapter2.progress.p3f.encounter") == 'retry'
        assert await ev("stats.deaths") == deaths
        assert await ev("p3fState().damage") == wear
        await track_waves()
        fullness, durability, wear_cost = await ev('[P.full,P.dur,P.weapon?WEAPONS[P.weapon].maxDur*0.25:0]')
        if touch:
            await page.locator('#btnRetry').tap()
        else:
            await page.locator('#btnRetry').click()
        await wait("S.mode==='playing'&&!P.dead&&p3fState().encounter==='prep'")
        assert await ev('p3fState().damage') == wear
        assert await ev("readSave().full") == max(15, fullness - 25)
        assert await ev("readSave().dur") == max(0, durability - wear_cost)
        # 敗北の代償は体力半分（厳密な値は tests/death-penalty.cjs）。画面の待ち時間の自然回復だけ許す。
        assert await ev('P.hp>=Math.ceil(P.maxHp*0.5)&&P.hp<=Math.ceil(P.maxHp*0.5)+2')
        await ev("waveSpawns.length=0;P.x=P3F_SITE.tower.x;P.z=P3F_SITE.tower.z;p3bAdvance(3)")
        for wave, count in enumerate([3, 4, 4]):
            if wave == 2:
                await wait("p3fState().fight?.wave===2&&$('banner').classList.contains('p3fFinal')")
                assert '変異猿2体' in await page.locator('#banner').inner_text()
                assert await ev("S.mode==='playing'&&f31Scene()==='boss'")
                await wait("AU.cur==='boss'")
                await shot('final-wave')
            await wait(f"p3fState().fight?.wave==={wave}&&p3fBattle?.members.length==={count}")
            assert set(await ev('p3fBattle.members.map(e=>e.p3fSide)')) == {'left', 'right'}
            if wave == 2:
                assert await ev("p3fBattle.members.filter(e=>e.type==='mutant').map(e=>e.p3fSide)") == ['right', 'left']
                if detail:
                    await measure_final()
                # 低FPSでも撤退帯の表示開始と消え際を取り逃さないようにDOM変更時に採寸。
                # 2026-12-15：まれに落ちる原因を次に突き止めるため、帯の変化をすべて記録する（判定は前と同じ。落ちた時だけ出力する）
                await ev("""window.retreatBounds=[];window.retreatLog=[];const b=$('banner');
                  const observer=new MutationObserver(()=>{
                    retreatLog.push({t:+S.time.toFixed(3),bt:+(bannerT||0).toFixed(3),txt:b.textContent.slice(0,16),cls:b.className,fx:!!p3fFx,mode:S.mode,op:!!b.offsetParent});
                    if(!b.textContent.includes('猿の本隊が撤退')) return;
                    const css=getComputedStyle(b), r=b.getBoundingClientRect(), parent=b.offsetParent.getBoundingClientRect();
                    const shown=b.classList.contains('show');
                    retreatBounds.push({shown,ok:b.classList.contains('p3fNotice')&&
                      r.left>=parent.left+parseFloat(css.left)-1&&r.right<=parent.right-parseFloat(css.right)+1&&
                      b.scrollWidth<=b.clientWidth+1});
                    if(!shown) observer.disconnect();
                  });observer.observe(b,{attributes:true,childList:true})""")
            if wave == 1:
                # 敵が前庭に来てから撮る。主人公の足元は見張り台のまま。
                await wait("p3fBattle.members.some(e=>e.climbT>0||e.p3fPastFence)")
                await ev("""const e=p3fBattle.members.find(e=>e.climbT>0||e.p3fPastFence);
                  P.facing=Math.atan2(e.x-P.x,e.z-P.z);setCam(P.facing)""")
                await wait("cam.init&&!P3C.defG.cover.visible&&pm.g.visible")
                await shot('main-wave-2')
            await ev("for(const e of p3fBattle.members) damageEnemy(e,10000,'heavy',0,{dot:true})")
        await wait("!p3fBattle&&p3fState().step==='postwar'")
        assert '本隊が撤退' in await page.locator('#banner').inner_text()
        await wait("p3fFx?.retreat>0&&p3fFx.runner.g.visible&&p3fResidentWalk('evac')&&P3CM.evac.m.g.visible")
        await ev("const r=p3fFx.runner.g.position;P.facing=Math.atan2(r.x-P.x,r.z-P.z);setCam(P.facing)")
        await wait("cam.init&&p3fFx?.retreat>0")
        await shot('retreat')
        await wait("!p3fFx&&$('p3fWest').hidden&&$('p3fNE').hidden")
        if not await ev("retreatBounds.some(b=>b.shown)&&retreatBounds.some(b=>!b.shown)&&retreatBounds.every(b=>b.ok)"):
            print('撤退の帯の記録', json.dumps(await ev("({bounds:retreatBounds,log:retreatLog})"), ensure_ascii=False), flush=True)
        assert await ev("retreatBounds.some(b=>b.shown)&&retreatBounds.some(b=>!b.shown)&&retreatBounds.every(b=>b.ok)")
        assert await ev("readSave().chapter2.progress.p3f.step") == 'postwar'
        assert await ev("enemies.filter(e=>e.mode==='p3f').length") == 0
        assert await ev('mainPeaks') == [3, 4, 4]
        assert await ev('waveSpawns.length') == 11
        assert await ev('p3cLevel()===2&&!p3fState().reinforced.left&&!p3fState().reinforced.right')
        await act('住民の無事')
        await dialogue('見張り', 'みんな無事')
        await wait("p3fState().step==='report'")
        await ev('openMap()')
        await wait("$('mapObj').textContent.includes('本部入口ホール')")
        await press(page.locator('#mapClose'))

        # 初勝利後にだけLv3と加工設備を用意し、現場の通常操作で左柵を強化する。
        await ev('''prog.p3c.lv=3;p3cFac().works.done=1;inv.steel=1;inv.wood=2;
          P.x=P3F_SITE.left.x;P.z=P3F_SITE.left.z''')
        wear = await ev('p3fState().damage')
        await act('左柵', '鋼材で強化')
        await wait("p3fState().reinforced.left")
        assert await ev('[inv.steel,inv.wood,readSave().chapter2.progress.p3f.reinforced.right]') == [0, 0, False]
        assert await ev('p3fState().damage') == wear
        if not touch:
            await ev("szJoin()")
            # 仲間になった直後は既存のスズキの会話が始まることがある。工程5の流れの前に読み終える。
            for _ in range(20):
                await page.wait_for_timeout(400)
                if not await ev("S.mode==='dialog'"):
                    break
                await wait('performance.now()-dlgLock>=180')
                await press(page.locator('#dialog'))
            assert await ev("S.mode==='playing'")
        await enter_hall()
        await act('戦後の報告')
        await dialogue('本部の住民', '本部を守り切れました', 'postwar-report')
        await wait("readSave().chapter2.progress.p3f.step==='council'")
        await page.reload(timeout=300000)
        await press(page.locator('#btnContinue'))
        await wait("REG.cur==='kamishihi'&&!REG.busy&&S.mode==='playing'")
        assert await ev('p3fState().reinforced.left')
        await enter_hall()
        await act('戦後の話を続ける')
        await dialogue('本部の住民' if touch else 'スズキ', '食べ物' if touch else 'こっちから')
        await dialogue('主人公', '次は反撃')
        await wait("S.mode==='playing'&&p3fState().step==='counter'")
        assert await ev("readSave().chapter2.progress.p3f.step") == 'counter'
        if touch:
            await press(page.locator('#tbPause'))
        else:
            await page.keyboard.press('Escape')
        await press(page.locator('#btnPauseJournal'))
        await wait("JOURNAL.phase==='open'")
        await press(page.locator('#journalContents'))
        record = page.locator('#shopRecordList [data-record="base:counter"]')
        assert await record.count() == 1
        await press(record)
        await wait("JOURNAL.phase==='open'&&JOURNAL.records[JOURNAL.index].id==='base:counter'")
        assert '反撃の準備' in await page.locator('#journalPages').inner_text()
        await shot('counter-journal')
        assert not errors, errors
        print(f'合格 {width}×{height}　見張り台の下と外・小襲撃2回・修理・準備末期・警報・本隊突破・再挑戦・最終波・撤退・3波勝利・同時最大4・戦闘後の敵0・戦後報告・鋼材強化・反撃の記録帳・ページエラー0')
    finally:
        await context.close()


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()
    shots = Path(os.environ['P3F_SHOTS']) if os.environ.get('P3F_SHOTS') else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)

    async def route(r):
        url = urlsplit(r.request.url)
        if url.path.endswith('/three.min.js'):
            return await r.fulfill(body=three, content_type='application/javascript')
        if url.netloc == 'game.local':
            if url.path in ('/', '/index.html'):
                return await r.fulfill(body=FARM['HTML'], content_type='text/html; charset=utf-8')
            file = (ROOT / url.path.lstrip('/')).resolve()
            if file.is_relative_to(ROOT) and file.is_file():
                return await r.fulfill(path=str(file))
            return await r.fulfill(status=404, body='')
        await r.abort()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=os.environ.get('SHOP_CHROMIUM_SANDBOX') != '0',
                                            args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        try:
            for width, height, touch in [(1280, 720, False), (390, 844, True)]:
                for detail in (('std', 'lite') if shots else (None,)):
                    await scenario(browser, width, height, touch, route, shots, detail)
        finally:
            await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
