#!/usr/bin/env python3
"""同じ画角で本編の防衛・復興設備を撮る。P3F_ROOT で改善前の作業コピーも選べる。"""
import asyncio
import json
import os
from pathlib import Path
import runpy
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get('P3F_ROOT', HERE)).resolve()
SHOTS = Path(os.environ['P3F_SHOTS'])
BASE = runpy.run_path(str(HERE / 'tests/p3e3-farm-browser.py'))['BASE']


async def scenario(browser, route, width, height, touch):
    context = await browser.new_context(viewport={'width': width, 'height': height},
                                        has_touch=touch, is_mobile=touch, device_scale_factor=1)
    await context.route('**/*', route)
    page = await context.new_page()
    errors, measurements = [], []
    page.on('pageerror', lambda err: errors.append(str(err)))

    async def ev(script):
        return await page.evaluate('s => window.__ev(s)', script)

    async def wait(script):
        await page.wait_for_function('s => window.__ev(s)', arg=script, timeout=180_000)

    async def capture(name, site, offset, aim=0.9, span=10, fixed_eye=False):
        # 実際のプレイヤーも現地に置き、遠景用メッシュのまま撮らない。
        # 縦画面は同じ方角から距離を取り、主要部を横幅に収める。
        await ev(f"""(()=>{{
          const {{x,z}}={site}, inside=P3A.inside, y=inside?0:kamiH(x,z);
          prog.f10.tod=300;f10LightNow();
          P.x=x+(inside?0:2.8); P.z=z+(inside?1.4:2.8);
          const d=new THREE.Vector3(...{json.dumps(offset)});
          const halfWidth=Math.tan(24*Math.PI/180)*camera.aspect*d.length();
          const scale=Math.max(1,{span}/(2*halfWidth));
          // 施設間の路地では後退すると家や外周の中に入る。縦画面は同じ位置で画角を広げる。
          const fov={str(fixed_eye).lower()}?2*Math.atan(Math.tan(24*Math.PI/180)*scale)*180/Math.PI:48;
          if(!{str(fixed_eye).lower()}) d.multiplyScalar(scale);
          const l=new THREE.Vector3(x,y+{aim},z);
          cam.override={{p:l.clone().add(d),l,fov}};
          updateCamera(0); return true;
        }})()""")
        fps = await page.evaluate('''async () => {
          const frame=()=>new Promise(r=>requestAnimationFrame(r));
          const start=await frame();
          let end=start;
          for(let i=0;i<12;i++) end=await frame();
          return Math.round(120000/(end-start))/10;
        }''')
        stats = await ev("""(()=>{updateCamera(0);renderer.render(scene,camera);
          const {triangles,calls}=renderer.info.render;
          const D=P3C.defG, seen=new Set();let modelTriangles=0,modelCalls=0;
          for(const root of P3A.inside?[]:[D.done,D.bell]) root.traverseVisible(m=>{
            if(!m.isMesh||seen.has(m)) return;
            seen.add(m);modelTriangles+=(m.geometry.index||m.geometry.attributes.position).count/3;
            modelCalls++;
          });
          const facilities={};
          for(const [id,parts] of Object.entries(P3A.inside?{}:P3C.f2||{})){
            const m=[parts.done,parts.wip].find(o=>o?.visible);
            if(m){
              let triangles=0,calls=0;
              m.traverseVisible(o=>{if(o.isMesh){triangles+=(o.geometry.index||o.geometry.attributes.position).count/3*(o.isInstancedMesh?o.count:1);calls++;}});
              facilities[id]={triangles,calls};
            }
          }
          return {triangles,calls,modelTriangles,modelCalls,facilities};})()""")
        assert stats['triangles'] > 0 and stats['calls'] > 0, name
        measurements.append({'種類': name, 'fps': fps, **stats})
        print(width, height, name, stats, flush=True)
        await page.screenshot(path=str(SHOTS / f'{name}-{width}x{height}.png'), timeout=120_000)

    try:
        await page.goto('http://game.local/', timeout=300_000)
        await page.locator('#btnNew').click()
        for _ in range(18):
            if await ev("S.mode==='playing'"):
                break
            await page.locator('#dialog').click()
            await page.wait_for_timeout(200)
        await wait("S.mode==='playing'")
        await ev(BASE)
        await ev("""prog.p3.hq.plan=1;prog.p3.hq.beasts=1;prog.p3c.lv=3;
          for(const id of ['housing','defense','garage','farm','haul','works']) p3cFac()[id].done=1;
          prog.p3c.req.trace={a:1,r:1,s:[1,1,1]};prog.p3c.req.bell={a:1,r:1,s:[1]};
          prog.f10.tod=600;prog.chapter2.progress.p3f=p3fLoad({step:'counter'});
          prog.p3.rep.storage=[1,1,1];prog.p3.rep.workshop=[1,1,1];
          inv.wood=12;inv.rope=4;inv.steel=2;inv.trapKit=1;""")
        assert await ev("regionTravel('kamishihi',null,{force:true})")
        await wait("REG.cur==='kamishihi'&&!REG.busy&&P3C.defG?.done.visible")
        await ev("P.x=6363.83;P.z=762.4;P3C.defG.cover.visible=true;p3cDefenseVis()")
        # 旧版にもある操作から同じ状態を作る。新版のメッシュ名に依存しない。
        fence = 'P3F_SITE.left'
        for name, damage in [('sound', 0), ('worn', 25), ('broken', 100)]:
            await ev(f"p3fState().damage.left={damage};p3cDefenseVis()")
            await capture(f'fence-{name}', fence, [2.7, 2.3, -8.4])
        await ev("P.x=P3F_SITE.left.x;P.z=P3F_SITE.left.z-1")
        assert await ev("p3fRepair('left')")
        await capture('fence-repaired', fence, [2.7, 2.3, -8.4])
        await ev("P.x=P3F_SITE.left.x;P.z=P3F_SITE.left.z-1")
        assert await ev("p3fRepair('left',false,true)")
        await capture('fence-steel', fence, [2.7, 2.3, -8.4])
        await capture('perimeter', 'P3A.HQ', [0, 127, 66], 0, 103)
        await capture('perimeter-close', '({x:6407,z:779})', [-6, 2.9, -3], 1.1, 8, True)
        for label, x, z, camera in [('north', 6382.2, 766.64, [4, 5.5, -13]),
                                     ('west', 6356, 770, [-13, 5, -3]),
                                     ('east', 6407, 789.3, [13, 5, 3])]:
            await capture('gate-' + label, f'({{x:{x},z:{z}}})', camera, span=15)
        await capture('tower', 'P3F_SITE.tower', [-3.6, 2.8, 6.4], 1.6, 4.4)
        await capture('bell', '({x:P3F_SITE.tower.x+1.35,z:P3F_SITE.tower.z})', [2.8, 1.2, 3.9], 1.5, 3.5)
        for state in ['empty', 'armed', 'sprung']:
            await ev(f"p3fState().trap='{state}';p3cDefenseVis()")
            await capture('trap-' + state, 'P3F_SITE.trap', [-2.3, 2.4, -3.7], 0.55, 2.8)
        # 整備場は開いた妻側から。共同住居は本部2階なので、外では入館口と階上の窓を写す。
        shots = [('garage', [-0.5, 2.3, -8.6], 1.6, 11), ('farm', [17, 17, -18], 0.9, 30),
                 ('haul', [7, 2.1, 4.9], 1.45, 11), ('works', [-3.4, 2.4, 8.1], 1.9, 13)]
        for key, camera, aim, span in shots:
            assert await ev(f'P3C.f2.{key}.done.visible')
            await capture(key, f'p3cHQLocal(P3C_SITE.{key}.a,P3C_SITE.{key}.d)', camera,
                          aim, span, True)
        entrance = 'p3cHQLocal(P3A.HQ.L/2+0.3,-6.8)'
        await capture('housing-entrance', entrance, [3.0, 0.8, -8.6], 3.1, 9, True)
        await ev("for(const id of ['housing','garage','farm','haul','works']){const f=p3cFac()[id];f.done=0;f.dl={wood:1}}p3cFac2Vis()")
        for key, camera, aim, span in shots:
            assert await ev(f'P3C.f2.{key}.wip.visible')
            await capture(key+'-wip', f'p3cHQLocal(P3C_SITE.{key}.a,P3C_SITE.{key}.d)', camera,
                          aim, span, True)
        await capture('housing-entrance-wip', entrance, [3.0, 0.8, -8.6], 3.1, 9, True)
        await capture('yard-materials', 'p3cHQLocal(P3A.HQ.L/2+3.5,-15)', [1, 2, -5], 0.7, 5, True)
        for key in ['salvage', 'tools']:
            spot = f"p3cSpot(P3C_REQ_BY.{key}.steps[0])"
            await capture(key, spot, [3, 3, 6], 1.0, 7, True)
            await ev(f"prog.p3c.req.{key}={{a:1,r:0,s:[1]}};p3cReqVis()")
            await capture(key+'-cleared', spot, [3, 3, 6], 1.0, 7, True)
        await ev("for(const id of ['housing','garage','farm','haul','works'])p3cFac()[id].done=1;p3cFac2Vis()")
        await ev("cam.override=null;const dr=P3A.doors.find(d=>d.id==='hq');P.x=dr.x;P.z=dr.z;p3aEnter(dr)")
        await wait("P3A.inside&&!P3A.busy&&P3A.inId==='hq'")
        await capture('housing', '({x:P3A_IN.x+48,z:P3A_IN.z+9})', [0.8, 5.9, 2.1], 0.25, 6.2)
        await capture('storage', '({x:P3A_IN.x+15,z:P3A_IN.z+4})', [0.7, 3.5, 4], 1.0, 12, True)
        await capture('workshop', '({x:P3A_IN.x+16,z:P3A_IN.z+15})', [0.7, 3.2, -4], 1.0, 12, True)
        assert not errors, errors
        return {'幅': width, '高さ': height, 'ページエラー': errors, '場面': measurements}
    finally:
        await context.close()


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    anchor = 'function updateNPCs(dt){'
    assert html.count(anchor) == 1
    html = html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor, 1)
    SHOTS.mkdir(parents=True, exist_ok=True)

    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'):
            return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc == 'game.local':
            if url.path == '/':
                return await request.fulfill(body=html, content_type='text/html; charset=utf-8')
            asset = (ROOT / url.path.lstrip('/')).resolve()
            if asset.is_relative_to(ROOT) and asset.is_file():
                return await request.fulfill(path=str(asset))
            return await request.fulfill(status=404, body='')
        await request.abort()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=os.getenv('SHOP_CHROMIUM_SANDBOX') != '0',
                                           args=['--use-gl=angle', '--use-angle=swiftshader',
                                                 '--enable-unsafe-swiftshader'])
        try:
            results = [await scenario(browser, route, *size)
                       for size in [(1280, 720, False), (390, 844, True)]]
            (SHOTS / 'geometry.json').write_text(json.dumps(results, ensure_ascii=False, indent=2),
                                                 encoding='utf-8')
        finally:
            await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
