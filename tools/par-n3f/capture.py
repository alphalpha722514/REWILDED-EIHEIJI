#!/usr/bin/env python3
"""旧 N3 と第114回の A/B を Chromium の同じ戦闘・表示モデルで診断する。"""
import argparse
import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys
from urllib.parse import urlsplit

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LEGACY = HERE.parent / 'par-n3'
sys.path.insert(0, str(LEGACY))
from poses import placed_crop, write_json

VIEWS = ('game', 'front', 'side', 'back', 'right25')
POSES = ('P0', 'P1', 'P2', 'P2b', 'P3', 'P4')
VARIANTS = ('old', 'A', 'B')
SCREEN = (1280, 720)
EXPECTED_INDEX = '5bccb9230d429cef15508cf656c56a706fda703ccbd0b76229e491321a95ed0d'


def read(path):
    return path.read_text(encoding='utf-8')


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def adapt(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError(f'第114回の撮影治具と差分があります ({old})')
    return source.replace(old, new, 1)


def scripts():
    # 第114回と同じ開始位置・初期服・GLB・敵・D の適用を使う。
    legacy = read(LEGACY / 'capture.js')
    legacy = adapt(legacy, 'function step(){', 'function step(raw=1/fps){')
    legacy = adapt(legacy, 'f11Sim(1/fps);\n    liveCamera(1/fps);',
                   'f11Sim(raw);\n    liveCamera(Math.min(raw,.05));')
    legacy = adapt(legacy, 'return {start,run,interpolate,takeImage};',
                   'return {start,driver:shots=>({step,foe,facing:site.facing,shots})};')
    return '\n'.join([read(ROOT / 'tools/qa/mesh-check.js'), read(LEGACY / 'measure.js'),
                      read(LEGACY / 'pose.js'), legacy, read(HERE / 'trace.js')])


def image_path(out, case, pose, label, view, cropped=False):
    suffix = '-crop' if cropped else ''
    return out / 'images' / case / f'{pose}-{label}-{view}{suffix}.png'


async def pull_images(page, ev, out, case, measured, labels):
    (out / 'images' / case).mkdir(parents=True, exist_ok=True)
    captures = measured['images'] = {}
    for pose, record in measured['keys'].items():
        captures[pose] = {}
        for view in VIEWS:
            samples = record['samples']
            bounds = [row['views'][view]['boundsPx'] for row in samples.values()]
            # 装備が画面外なら画像を保全し、そのコマを検収不足として記録する。
            clipped = False
            try:
                rect = placed_crop(bounds, SCREEN)
            except RuntimeError:
                clipped = True
                rect = placed_crop([(max(0, min(SCREEN[0], x0)), max(0, min(SCREEN[1], y0)),
                                     max(0, min(SCREEN[0], x1)), max(0, min(SCREEN[1], y1)))
                                    for x0, y0, x1, y1 in bounds], SCREEN)
            captures[pose][view] = {'sourceRectPx':rect, 'clipped':clipped,
                                    'native':[], 'crop':[]}
            for variant in samples:
                args = ','.join(map(json.dumps, (pose, variant, view)))
                data = await ev(page, f'__n3f.takeImage({args})')
                if not data:
                    continue
                native = image_path(out, case, pose, labels[variant], view)
                native.write_bytes(base64.b64decode(data, validate=True))
                crop = image_path(out, case, pose, labels[variant], view, True)
                with Image.open(native) as img:
                    if img.size != SCREEN:
                        raise RuntimeError(f'原画の寸法が異なります ({native.name})')
                    img.crop(rect).resize(SCREEN, Image.Resampling.LANCZOS).save(crop)
                captures[pose][view]['native'].append(str(native.relative_to(out)))
                captures[pose][view]['crop'].append(str(crop.relative_to(out)))


def sheets(out, labels, measured):
    labels = sorted(labels)
    for case, run in measured.items():
        if not run.get('images'):
            continue
        for view in VIEWS:
            for enlarged in (False, True):
                size = (512, 288)
                sheet = Image.new('RGB', (size[0]*len(labels), (size[1]+22)*len(POSES)), '#20272d')
                draw = ImageDraw.Draw(sheet)
                for j, pose in enumerate(POSES):
                    for i, label in enumerate(labels):
                        file = image_path(out, case, pose, label, view, enlarged)
                        if file.is_file():
                            with Image.open(file) as img:
                                sheet.paste(img.resize(size, Image.Resampling.LANCZOS),
                                            (i*size[0], j*(size[1]+22)+22))
                        draw.text((i*size[0]+10, j*(size[1]+22)+5), f'{case} {pose} {label} {view}')
                suffix = '-crop' if enlarged else ''
                sheet.save(out / 'images' / case / f'sheet-{view}{suffix}.png')


async def capture(out, metrics, design, labels, selected):
    from playwright.async_api import async_playwright
    sys.path.insert(0, str(ROOT / 'tools' / 'par101'))
    from gamepage import ARGS, ev, router

    route_local = router(ROOT)
    source = scripts()

    async def local_route(route):
        uri = urlsplit(route.request.url)
        if uri.netloc == 'game.local' or uri.path.endswith('/three.min.js'):
            return await route_local(route)
        return await route.abort()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        metrics['browserVersion'] = getattr(browser, 'version', None)
        try:
            for name, spec in selected.items():
                print(f'{name} を測定中', flush=True)
                ctx = await browser.new_context(viewport=dict(zip(('width','height'),SCREEN)),
                                                device_scale_factor=1, service_workers='block')
                errors = []
                try:
                    await ctx.route('**/*', local_route)
                    page = await ctx.new_page()
                    page.set_default_timeout(360000)
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    await page.goto('http://game.local/index.html', timeout=360000)
                    await page.wait_for_function('window.__ev && window.__ev("S.mode===\'title\' && $(\'fatal\').hidden")',
                                                 timeout=120000)
                    if 'userAgent' not in metrics:
                        metrics['userAgent'] = await page.evaluate('navigator.userAgent')
                    await ev(page, source)
                    settings = {**design, 'scenario':{**design['scenario'],
                                'distance':spec.get('distance',design['scenario']['distance'])}}
                    await ev(page, f'__n3Capture.start({json.dumps(settings)}, 60)')
                    arguments = {**spec, 'meshFrames':True}
                    shots = 'true' if spec.get('shots') else 'false'
                    run = await ev(page, f'__n3f.run({json.dumps(design)}, {json.dumps(arguments)}, __n3Capture.driver({shots}))')
                    metrics['cases'][name] = run
                    if spec.get('shots'):
                        await pull_images(page, ev, out, name, run, labels)
                except Exception as error:
                    errors.append(str(error))
                finally:
                    await ctx.close()
                if errors:
                    metrics['errors'][name] = errors
                    print(f'{name} の資料が不足しています ({errors[0]})', flush=True)
                write_json(out / 'metrics.json', metrics)
        finally:
            await browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='作業フォルダ内の空の出力先')
    parser.add_argument('--case', action='append', help='限定診断の条件名。既定は全条件')
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT) or out == ROOT or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        parser.error('作業フォルダ内の空の出力先を指定してください')
    if not os.environ.get('THREE_JS'):
        parser.error('先に source tools/qa/setup.sh を実行してください')
    index_hash = hash_file(ROOT / 'index.html')
    if index_hash != EXPECTED_INDEX:
        parser.error('比較元の本体 SHA-256 と一致しません')
    cases = json.loads(read(HERE / 'cases.json'))
    for name in args.case or ():
        if name not in cases:
            parser.error(f'不明な条件 {name}')
    selected = {name: cases[name] for name in (args.case or cases)}
    design_path = LEGACY / 'poses.json'
    design = json.loads(read(design_path))
    labels = ['X','Y','Z']
    secrets.SystemRandom().shuffle(labels)
    mapping = dict(zip(VARIANTS,labels))
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / 'key.json', {label:variant for variant,label in mapping.items()})
    metrics = {'schema':1, 'environment':'chromium', 'indexSHA256':index_hash,
               'designSHA256':hash_file(design_path), 'sizePx':SCREEN, 'gridM':.012,
               'scene':design['scenario'], 'cases':{}, 'errors':{}, 'sourceUnchanged':False}
    try:
        asyncio.run(capture(out,metrics,design,mapping,selected))
    except Exception as error:
        metrics['errors']['browser'] = [str(error)]
    metrics['sourceUnchanged'] = index_hash == hash_file(ROOT/'index.html')
    sheets(out, labels, metrics['cases'])
    write_json(out / 'metrics.json', metrics)
    print(f'{out.relative_to(ROOT)}/metrics.json と画像・札の対応表を保存しました。')
    return 1 if metrics['errors'] or not metrics['sourceUnchanged'] else 0


if __name__ == '__main__':
    sys.exit(main())
