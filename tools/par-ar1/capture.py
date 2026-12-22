#!/usr/bin/env python3
"""隔離した本編を Chromium で計測し、実戦カメラと同視点の拡大を保存する。"""
import argparse
import asyncio
import base64
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / 'docs/par/ar1'
EXPECTED = '5bccb9230d429cef15508cf656c56a706fda703ccbd0b76229e491321a95ed0d'
SCREEN = {'width': 1280, 'height': 720}


def hash_file(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, allow_nan=False)+'\n', encoding='utf-8')


def replace(s, before, after):
    if s.count(before) != 1:
        raise RuntimeError('既存の治具と照合できません '+before)
    return s.replace(before, after, 1)


def scripts():
    begin = (HERE.parent/'par-n3/capture.js').read_text(encoding='utf-8')
    begin = replace(begin, 'facing:Math.PI/2', 'facing:0')
    begin = replace(begin, "    prog.arms.nata2=WEAPONS.nata2.maxDur;",
                    """    const y=groundH(site.x,site.z), original=REG.hfn;
    REG.hfn=(x,z)=>Math.hypot(x-site.x,z-site.z)<10?y:original(x,z);
    prog.arms.nata2=WEAPONS.nata2.maxDur;""")
    return begin


async def shot(page, record, name, folder, ev):
    encoded = await ev(page, f'__ar1Browser.bytes({json.dumps(name)})')
    if not encoded:
        raise RuntimeError('撮影データがありません '+name)
    raw = base64.b64decode(encoded, validate=True)
    info = record['shot']
    x0, y0, x1, y1 = info['rect']
    with Image.open(io.BytesIO(raw)) as image:
        if image.size != (info['W'], info['H']):
            raise RuntimeError('原画サイズが一致しません '+name)
        padding = max(16, (y1-y0)*.10)
        rect = (max(0, math.floor(x0-padding)), max(0, math.floor(y0-padding)),
                min(image.width, math.ceil(x1+padding)), min(image.height, math.ceil(y1+padding)))
        crop = image.crop(rect)
        crop.thumbnail((720, 720), Image.Resampling.LANCZOS)
        if crop.height < 480:
            crop = crop.resize((round(crop.width*480/crop.height), 480), Image.Resampling.LANCZOS)
        crop.save(folder / (name+'-zoom.jpg'), quality=86)
    (folder / (name+'-game.jpg')).write_bytes(raw)
    info['crop'] = rect


async def capture(results, out, report):
    from playwright.async_api import async_playwright

    sys.path.insert(0, str(ROOT/'tools/par101'))
    from gamepage import ARGS, ev, router

    shotdir = out/'images'
    shotdir.mkdir()
    route = router(ROOT)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        try:
            ctx = await browser.new_context(viewport=SCREEN, device_scale_factor=1, service_workers='block')
            await ctx.route('**/*', route)
            page = await ctx.new_page()
            page.set_default_timeout(180000)
            page.on('pageerror', lambda err: report['errors'].append(str(err)))
            await page.add_init_script("""(() => {
              let state=1172026;
              Math.random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
            })()""")
            await page.goto('http://game.local/index.html', timeout=180000)
            await page.wait_for_function("window.__ev && window.__ev(\"S.mode==='title' && $('fatal').hidden\")")
            report['userAgent'] = await page.evaluate('navigator.userAgent')
            await ev(page, scripts()+'\n;0')
            cfg = {'baseline': results['baseline'], 'scenario': {'distance': 1.9, 'targetX': 0, 'follow': False}}
            await ev(page, '__n3Capture.start('+json.dumps(cfg)+',60)')
            mesh = (ROOT/'tools/qa/mesh-check.js').read_text(encoding='utf-8')
            for source in [mesh, (HERE.parent/'par-n3r/motion.js').read_text(),
                           (HERE.parent/'par-n3/measure.js').read_text(), (HERE/'probe.js').read_text(),
                           'window.__meshC=.006;'+mesh,
                           'window.__ar1.fine=window.__meshCheck;window.__meshCheck=window.__ar1.coarse;window.__meshC=.012;',
                           (HERE/'browser.js').read_text()]:
                await ev(page, source+'\n;0')
            report['setup'] = await ev(page, '__ar1Browser.setup')
            if (report['setup']['revision'], report['setup']['yaw']) != ('128', 25):
                raise RuntimeError('r128 と右後方25度を確認できません')
            if any(report['setup']['guard'].get(k) != v for k, v in results['baseline'].items()):
                raise RuntimeError('D の設定が一致しません')

            async def get(name, row, calibrate=False, photo=False):
                args = [name, row['pose'], calibrate, calibrate, photo]
                value = await ev(page, '__ar1Browser.frame('+','.join(map(json.dumps,args))+')')
                value['t'] = row['t']
                if photo:
                    await shot(page, value, name, shotdir, ev)
                return value

            for row in results['calibration']:
                report['calibration'][row['name']] = await get(row['name'],row,True,True)
            for row in results['transfers']:
                report['transfers'][row['name']] = await get(row['name'],row,True,False)
            for name, path in results['paths'].items():
                print(f'[AR-1] {name} {len(path["frames"])}フレーム', flush=True)
                recorded = report['paths'][name] = []
                for i, row in enumerate(path['frames']):
                    # 時系列全点を測り、各経路の端、最大超過点、中点を撮影。
                    # 実時間を進める処理は行わず、時間は Node が渡す。
                    photo = row['shot'] and (not name.startswith('timed-') or i in (0,len(path['frames'])-1))
                    recorded.append(await get(f'{name}-{i:03}',row,False,photo))
                save(out/'metrics.json', report)
            await ctx.close()
        finally:
            await browser.close()


def blender(python, data, out, report):
    version = subprocess.run([python, '-B', '-c', 'import bpy; print(bpy.app.version_string)'],
                             capture_output=True,text=True,check=True,timeout=30)
    report['blender'] = {'version':version.stdout.strip()}
    for name, script, args in [
        ('skin', 'skin-blender.py', [data/'lockey.glb', DATA/'skin-for-blender.json']),
        ('rigid', 'nata-blender.py', [data/'guard1.glb', data/'guard1-ref.json']),
    ]:
        target = out/f'blender-{name}.json'
        subprocess.run([python, '-B', str(HERE.parent/'par-ar0'/script), '--',
                        *map(str,args),str(target)], check=True, timeout=180)
        report['blender'][name] = json.loads(target.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--read',type=Path,required=True,help='提供された DATA')
    parser.add_argument('--bpy',help='bpy 5.3.0 の Python。指定時は AR-0 の2診断も同時実行')
    parser.add_argument('--dry-run',action='store_true',help='計測パックと既存の治具の読み込みだけ照合')
    args = parser.parse_args()
    out = args.out.resolve()
    if out==DATA or not out.is_relative_to(DATA) or out.exists():
        parser.error('docs/par/ar1/ の下の新規フォルダを指定してください')
    if hash_file(ROOT/'index.html') != EXPECTED:
        parser.error('指定の index.html の SHA-256 と異なります')
    pack = DATA/'replay.json.gz'
    with gzip.open(pack,'rt',encoding='utf-8') as f:
        results = json.load(f)
    if hash_file(args.read/'three.min.js') != results['three']:
        parser.error('DATA の three.js が Node と一致しません')
    if args.dry_run:
        scripts()
        print(f'再生資料 {len(results["calibration"])} 校正姿勢、{len(results["paths"])} 経路')
        return 0
    if not os.environ.get('THREE_JS'):
        parser.error('先に source tools/qa/setup.sh を実行してください')
    os.environ['THREE_JS'] = str((args.read/'three.min.js').resolve())
    out.mkdir()
    report = {'environment':'chromium','indexSHA256':EXPECTED,'replaySHA256':hash_file(pack),
              'threeSHA256':results['three'],'errors':[],'calibration':{},'transfers':{},'paths':{}}
    if args.bpy:
        try:
            blender(args.bpy,args.read.resolve(),out,report)
        except Exception as exc:
            report['errors'].append(f'Blender {type(exc).__name__}: {exc}')
    try:
        asyncio.run(asyncio.wait_for(capture(results,out,report),timeout=1380))
    except Exception as exc:
        report['errors'].append(f'Chromium {type(exc).__name__}: {exc}')
    report['sourceUnchanged'] = hash_file(ROOT/'index.html') == EXPECTED
    save(out/'metrics.json',report)
    print(out/'metrics.json')
    return int(bool(report['errors']) or not report['sourceUnchanged'])


if __name__ == '__main__':
    sys.exit(main())
