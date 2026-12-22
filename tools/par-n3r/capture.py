#!/usr/bin/env python3
"""第116回。現行ページを隔離コンテキストで新旧別々に測定する。"""
import argparse
import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = HERE.parent / 'par-n3'
SCREEN = (1280, 720)
POSES = ('P0', 'P1', 'P2', 'P2b', 'P3', 'P4')
VIEWS = ('game', 'front', 'side', 'back')
EXPECTED = '5bccb9230d429cef15508cf656c56a706fda703ccbd0b76229e491321a95ed0d'
GLB = ('assets/models/weapons/normal/nata/game/nata_normal.glb',
       'assets/models/weapons/accessory/nata_sheath/game/sheath_nata.glb')
SEED = 1162026


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False)+'\n', encoding='utf-8')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def adapt(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError(f'第114回の撮影治具との照合に失敗しました ({old})')
    return source.replace(old, new, 1)


def scripts():
    # 第115回の上志比の地点・入力開始・装備の読み込みとカメラを再利用する。
    legacy = (OLD / 'capture.js').read_text()
    legacy = adapt(legacy, 'function step(){\n    placeFoe();\n    f11Sim(1/fps);\n    liveCamera(1/fps);',
                   '''function step(raw=1/fps,wall=0){
    const s=design.scenario, f=ft();
    if(!s.ai&&!s.motion)placeFoe();
    if(s.motion){
      const dt=wall-(design.lastWall||0); design.lastWall=wall;
      foe.x+=(f[1]*s.motion[0]+f[0]*s.motion[1])*dt;
      foe.z+=(-f[0]*s.motion[0]+f[1]*s.motion[1])*dt;
    }
    f11Sim(raw);
    liveCamera(Math.min(raw,.05));''')
    legacy = adapt(legacy, '    foe=spawnEnemy', '''    const s=design.scenario;
    design.foes=[];
    if(s.terrain){
      const natural=REG.hfn, y=natural(site.x,site.z);
      REG.hfn=(x,z)=>{
        const dx=x-site.x,dz=z-site.z;
        if(Math.abs(dx)>8||Math.abs(dz)>8)return natural(x,z);
        const u=dx*Math.sin(site.facing)+dz*Math.cos(site.facing);
        return y+(s.terrain==='slope'?.23*u:(u>1.16?.26:0));
      };
    }
    foe=spawnEnemy''')
    legacy = adapt(legacy, '    setCam(site.facing);', '''    placeFoe();
    design.foes.push(foe);
    for(const [side,forward] of s.extra||[]){
      const [fx,fz]=ft(), e=spawnEnemy('monkey',site.x+fx*forward+fz*side,
        site.z+fz*forward-fx*side,'duel',{aggro:true});
      e.hp=e.maxHp=9999;setState(e,'stun');e.stunT=99;
      design.foes.push(e);
    }
    setCam(site.facing);''')
    legacy = adapt(legacy, '    frame=0;\n    tryAttack', '''    if(s.motion){
      design.lastWall=0;placeFoe();
    }
    if(s.ai){
      setState(foe,'chase');
      foe.cd=.45;
    }
    if(s.barrier){
      const [fx,fz]=ft();
      addBox(site.x+1.20*fx,site.z+1.20*fz,.18,3,s.barrier);
    }
    frame=0;
    tryAttack''')
    legacy = adapt(legacy, 'return {start,run,interpolate,takeImage};', '''return {start,
    driver:()=>({step,foes:design.foes,facing:site.facing,
      enemy:e=>({id:e.id,x:e.x,z:e.z,r:e.r,ground:groundH(e.x,e.z),hp:e.hp,state:e.state,
        poise:e.poise,flinch:e.flinchT,removed:!!e.removed,type:e.type})}),
    context:()=>({site,region:REG.cur,model:weaponMesh.userData.wglb,sheath:HOL.sheath.userData.wglb,
      armed:pm.classic&&!!pm.skin,cameraYaw:CAM_CMP.yawOff,camFix:CAM_FIX.on,
      rng:window.__n3rRng(),aim:{...AIM_AST},initialD:design.baseline})};''')
    return '\n'.join([(ROOT/'tools/qa/mesh-check.js').read_text(), (OLD/'measure.js').read_text(), legacy,
                      (HERE.parent/'par-n3f/trace.js').read_text(), (HERE/'motion.js').read_text(),
                      (HERE/'trace.js').read_text()])


async def pull(page, folder, run):
    from gamepage import ev
    folder.mkdir(parents=True, exist_ok=True)
    stems = [f'{p}-{v}' for p in run['keys'] for v in VIEWS]
    stems += [f"{m['name']}-game" for m in run['movie']]
    for stem in stems:
        data = await ev(page, f'__n3r.take({json.dumps(stem)})')
        if not data:
            raise RuntimeError(f'欠けた画像 {stem}')
        (folder/f'{stem}.png').write_bytes(base64.b64decode(data, validate=True))


def media(out, name, runs, labels):
    sys.path.insert(0, str(OLD))
    from poses import placed_crop
    pair = ['old', 'candidate']
    folder = out/'blind'/name
    manifest = {'framesPerSecond':60, 'shots':{}, 'videos':{}, 'errors':[]}
    for view in VIEWS:
        sheet = Image.new('RGB', (1024, 310*len(POSES)), '#20272d')
        draw = ImageDraw.Draw(sheet)
        for j, pose in enumerate(POSES):
            records = [runs[v]['keys'].get(pose) for v in pair]
            if not all(records):
                manifest['errors'].append(f'{pose} の画像が揃いません')
                continue
            annotated = {labels[v]:r['atk']['t'] if r['atk'] else None for v,r in zip(pair,records)}
            bounds = [r['bounds'][view]['boundsPx'] for r in records]
            try:
                rect = placed_crop(bounds, SCREEN)
            except RuntimeError:
                rect = None
                manifest['errors'].append(f'{pose}-{view} の人物が画面外です')
            manifest['shots'][f'{pose}-{view}']={'rect':rect,'clockByLabel':annotated}
            for i, label in enumerate(sorted(labels.values())):
                base=folder/label/f'{pose}-{view}'
                with Image.open(base.with_suffix('.png')) as img:
                    if img.size != SCREEN:
                        raise RuntimeError(f'原画のサイズ違い {base}')
                    if rect:
                        img.crop(rect).resize(SCREEN,Image.Resampling.LANCZOS).save(str(base)+'-crop.png')
                    sheet.paste(img.resize((512, 288)), (i*512,j*310+22))
                draw.text((i*512+8,j*310+4),f'{pose} {label} {view}',fill='white')
        sheet.save(folder/f'sheet-{view}.png')
    for v in pair:
        label=labels[v]
        sub=folder/label
        if not shutil.which('ffmpeg'):
            manifest['errors'].append('ffmpeg がなく MP4 を生成できません')
            continue
        mp4=sub/'sequence.mp4'
        p=subprocess.run(['ffmpeg','-loglevel','error','-framerate','60','-start_number','0','-i',
                          str(sub/'frame-%03d-game.png'), '-vf','format=yuv420p',
                          '-c:v','libx264','-movflags','+faststart',str(mp4)], capture_output=True, text=True)
        if p.returncode:
            manifest['errors'].append(p.stderr.strip())
        else:
            manifest['videos'][label]=str(mp4.relative_to(out))
    return manifest


async def capture(out, report, cases, labels):
    from playwright.async_api import async_playwright
    sys.path.insert(0, str(ROOT/'tools/par101'))
    from gamepage import ARGS, ev, router
    scripts_text = scripts()
    use_route = router(ROOT)
    set_rng = f'''(() => {{
      let state={SEED}, calls=0;
      Math.random=()=>{{state=(Math.imul(1664525,state)+1013904223)>>>0; calls++; return state/4294967296;}};
      window.__n3rRng=()=>({{state,calls}});
    }})()'''
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        try:
            for name,spec in cases.items():
                runs=report['cases'][name]={}
                for variant in ('old','candidate'):
                    print(f'{name} / {variant}', flush=True)
                    ctx=await browser.new_context(viewport=dict(width=SCREEN[0],height=SCREEN[1]),
                        device_scale_factor=1, service_workers='block')
                    errors=[]
                    try:
                        await ctx.route('**/*', use_route)
                        page=await ctx.new_page()
                        await page.add_init_script(set_rng)
                        page.set_default_timeout(360000)
                        page.on('pageerror', lambda err: errors.append(str(err)))
                        await page.goto('http://game.local/index.html', timeout=360000)
                        await page.wait_for_function('window.__ev && window.__ev("S.mode===\'title\' && $(\'fatal\').hidden")',
                                                     timeout=120000)
                        report['userAgent']=await page.evaluate('navigator.userAgent')
                        await ev(page,scripts_text)
                        baseline=load(OLD/'poses.json')['baseline']
                        cfg={'baseline':baseline,'scenario':{**spec,'distance':spec.get('distance',1.9),
                                                             'targetX':spec.get('side',0),'follow':False}}
                        await ev(page,f'__n3Capture.start({json.dumps(cfg)},60)')
                        context=await ev(page,'__n3Capture.context()')
                        opts=dict(mesh=True,shots=bool(spec.get('shots')))
                        args=','.join((json.dumps(spec),json.dumps(variant),'__n3Capture.driver()',json.dumps(opts)))
                        run=await ev(page,f'__n3r.run({args})')
                        run['context']=context
                        run['rngAfter']=await ev(page,'window.__n3rRng()')
                        runs[variant]=run
                        if opts['shots']:
                            await pull(page,out/'blind'/name/labels[variant],run)
                    except Exception as exc:
                        errors.append(str(exc))
                    finally:
                        await ctx.close()
                    if errors:
                        report['errors'][f'{name}/{variant}']=errors
                    save(out/'metrics.json',report)
                if spec.get('shots') and len(runs)==2:
                    report['media'][name]=media(out,name,runs,labels)
        finally:
            await browser.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--case',action='append',help='条件を限定した診断。全体の合格には使わない')
    args=parser.parse_args()
    out=args.out.resolve()
    if out==HERE or not out.is_relative_to(HERE) or out.exists():
        parser.error('tools/par-n3r/ 内の新しい出力先が必要です')
    if not os.environ.get('THREE_JS'):
        parser.error('先に source tools/qa/setup.sh を実行してください')
    index=digest(ROOT/'index.html')
    if index!=EXPECTED:
        parser.error('基準の index.html の SHA-256 が一致しません')
    cases=load(HERE/'cases.json')
    if any(k not in cases for k in (args.case or [])):
        parser.error('未定義のケースです')
    cases={n:cases[n] for n in (args.case or cases)}
    out.mkdir(parents=True)
    labels=dict(zip(('old','candidate'),secrets.SystemRandom().sample(['X','Y'],2)))
    save(out/'key.json',{label:v for v,label in labels.items()})
    report={'schema':1,'environment':'chromium','indexSHA256':index,'seed':SEED,'sourceUnchanged':False,
            'glbSHA256':{f:digest(ROOT/f) for f in GLB}, 'threeSHA256':digest(Path(os.environ['THREE_JS'])),
            'toolSHA256':{f:digest(HERE/f) for f in ('cases.json','domain.json','capture.py','motion.js','trace.js','verdict.py','balance.py')},
            'screen':SCREEN,'gridM':.012,'cases':{},'errors':{},'media':{}}
    try:
        asyncio.run(capture(out,report,cases,labels))
    except Exception as exc:
        report['errors']['capture']=[str(exc)]
    report['sourceUnchanged']=index==digest(ROOT/'index.html')
    save(out/'metrics.json',report)
    print(out/'metrics.json')
    return int(bool(report['errors']) or not report['sourceUnchanged'])


if __name__=='__main__':
    sys.exit(main())
