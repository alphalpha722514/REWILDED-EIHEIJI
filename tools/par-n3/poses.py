#!/usr/bin/env python3
"""本編 N1→D→旧 N3 と第三段の主要ポーズ案を匿名で撮影する。"""
import argparse
import asyncio
import base64
import hashlib
import itertools
import json
import os
from pathlib import Path
import secrets
import sys
from urllib.parse import urlsplit

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RAW_VIEWS = ('game', 'front', 'side', 'back')
VIEWS = ('game', 'game-crop', 'front', 'side', 'back')
LABELS = ('X', 'Y', 'Z')


def placed_crop(boxes, size):
    width, height = size
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    if x0 < 0 or y0 < 0 or x1 > width or y1 > height:
        raise RuntimeError('通常画面の枠から人物か装備が外れています')
    # 同じ時刻の3案すべてを含む切り抜き。上下左右の画角を変えて撮り直さない。
    h = min(height, max(36, (y1 - y0) * 1.5, (x1 - x0) * height / width * 1.35))
    w = h * width / height
    left = max(0, min(width - w, (x0 + x1 - w) / 2))
    top = max(0, min(height - h, (y0 + y1 - h) / 2))
    return tuple(round(x) for x in (left, top, left + w, top + h))


def shot_path(out, view, pose, label):
    return out / 'images' / view / f'{pose}-{label}.png'


def compare_images(out, records, size):
    width, height = size
    for pose, record in records.items():
        boxes = [r['measurement']['views']['game']['boundsPx'] for r in record['samples'].values()]
        crop = placed_crop(boxes, size)
        record['gameCrop'] = {'sourceRectPx': crop, 'sizePx': size, 'scaleY': height/(crop[3]-crop[1])}
        for label in LABELS:
            with Image.open(shot_path(out, 'game', pose, label)) as frame:
                if frame.size != size:
                    raise RuntimeError(f'通常画面の寸法が {size} と一致しません')
                frame.crop(crop).resize(size, Image.Resampling.LANCZOS).save(
                    shot_path(out, 'game-crop', pose, label))
    tile_w = min(width, 640)
    tile_h = round(tile_w * height / width)
    for view in VIEWS:
        sheet = Image.new('RGB', (3 * tile_w, len(records) * (tile_h + 24)), '#20272d')
        draw = ImageDraw.Draw(sheet)
        for row, pose in enumerate(records):
            for col, label in enumerate(LABELS):
                x, y = col * tile_w, row * (tile_h + 24)
                with Image.open(shot_path(out, view, pose, label)) as frame:
                    if frame.size != size:
                        raise RuntimeError(f'{view} の画像の寸法が撮影設定と一致しません')
                    sheet.paste(frame.convert('RGB').resize((tile_w, tile_h), Image.Resampling.LANCZOS),
                                (x, y + 24))
                draw.text((x + 8, y + 6), f'{pose}  {label}  {view}', fill='white')
        sheet.save(out / f'sheet-{view}.png')


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def mesh_findings(records):
    return {pose: {label: {pair: value['d'] for pair, value in sample['measurement']['mesh'].items()
                           if isinstance(value, dict) and value['d'] > .012}
                   for label, sample in record['samples'].items()} for pose, record in records.items()}


async def capture_all(out, design, labels, size):
    from playwright.async_api import async_playwright
    sys.path.insert(0, str(ROOT / 'tools' / 'par101'))
    from gamepage import ARGS, ev, router

    source = '\n'.join(p.read_text(encoding='utf-8') for p in [
        ROOT / 'tools' / 'qa' / 'mesh-check.js', HERE / 'measure.js', HERE / 'pose.js', HERE / 'capture.js'])
    route_local = router(ROOT)

    async def local_route(route):
        uri = urlsplit(route.request.url)
        # 本番 CDN 等へのフォールバックもローカルから返す。
        if uri.netloc == 'game.local' or uri.path.endswith('/three.min.js'):
            return await route_local(route)
        return await route.abort()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=ARGS)
        try:
            async def run_session(press_at, hz, capture):
                ctx = await browser.new_context(viewport=dict(zip(('width','height'),size)),
                                                device_scale_factor=1, service_workers='block')
                try:
                    await ctx.route('**/*', local_route)
                    page = await ctx.new_page()
                    page.set_default_timeout(210000)
                    errors = []
                    page.on('pageerror', lambda e: errors.append(str(e)))
                    await page.goto('http://game.local/index.html', timeout=300000)
                    await page.wait_for_function('window.__ev && window.__ev("S.mode===\'title\' && $(\'fatal\').hidden")',
                                                 timeout=120000)
                    await ev(page, source)
                    await ev(page, f'__n3Capture.start({json.dumps(design)}, {hz})')
                    result = await ev(page, f'window.__n3Run=__n3Capture.run({press_at}, {json.dumps(labels if capture else None)})')
                    if capture:
                        for pose in result['samples']:
                            for label in LABELS:
                                for view in RAW_VIEWS:
                                    args = ', '.join(json.dumps(x) for x in (pose, label, view))
                                    data = await ev(page, f'__n3Capture.takeImage({args})')
                                    shot_path(out, view, pose, label).write_bytes(base64.b64decode(data, validate=True))
                        result['interpolation'] = await ev(
                            page, f'__n3Capture.interpolate(__n3Run.samples, {json.dumps(labels)})')
                    if errors:
                        raise RuntimeError('ブラウザーのエラー\n' + '\n'.join(errors))
                    return result
                finally:
                    await ctx.close()

            main = await run_session(design['scenario']['pressAt'], design['fps'], True)
            main['samples'] = {p['id']: main['samples'][p['id']] for p in design['poses']}
            for name, press, hz in [('early120',.05,120),('normal60',.20,60),('late60',.32,60)]:
                main[name] = await run_session(press, hz, False)
            return main
        finally:
            await browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='作業フォルダ内の空の出力先')
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT) or out == ROOT or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        parser.error('作業フォルダ内の空の出力先を指定してください')
    if not os.environ.get('THREE_JS'):
        parser.error('先に source tools/qa/setup.sh を実行してください')
    size = (int(os.environ.get('N3_W', 1280)), int(os.environ.get('N3_H', 720)))
    if min(size) < 240:
        parser.error('画面の各辺は240画素以上を指定してください')
    design_file = HERE / 'poses.json'
    design_bytes = design_file.read_bytes()
    design = json.loads(design_bytes)
    index_hash = hashlib.sha256((ROOT / 'index.html').read_bytes()).hexdigest()
    perm = secrets.choice(tuple(itertools.permutations(LABELS)))
    labels = dict(zip(('old','A','B'),perm))
    for view in VIEWS:
        (out / 'images' / view).mkdir(parents=True, exist_ok=True)
    data = asyncio.run(capture_all(out, design, labels, size))
    if index_hash != hashlib.sha256((ROOT / 'index.html').read_bytes()).hexdigest():
        raise RuntimeError('撮影中に本体が変わりました')
    records = data.pop('samples')
    compare_images(out, records, size)
    write_json(out / 'metrics.json', {
        'indexSHA256': index_hash,
        'designSHA256': hashlib.sha256(design_bytes).hexdigest(),
        'sizePx': size,'gridM': .012,'scene': design['scenario'],'poses': records,
        'poseMeshOverGridM': mesh_findings(records), 'timeline': data,
    })
    write_json(out / 'key.json', dict(zip(perm, ('旧N3','案A','案B'))))
    print(f'{out} に静止画{len(records)*len(LABELS)*len(VIEWS)}枚、比較一覧5枚、metrics.json、key.json を出力しました。')


if __name__ == '__main__':
    main()
