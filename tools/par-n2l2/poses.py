#!/usr/bin/env python3
"""作業ブランチの本体から N2-L2 の主要ポーズを画面に描き、対照画像と計測を保存する。"""
import argparse
import asyncio
import base64
import json
import os
from pathlib import Path
import secrets
import sys
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageFont
from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'par101'))
from gamepage import ARGS, ev, router

VIEWS = ('game', 'front', 'side', 'back')
LEFT_PAIRS = ('upR_torso', 'loR_torso', 'armR_head', 'loR_legs', 'arms_cross',
              'weapon_leftArm', 'blade_leftArm', 'leftArm_weapon', 'sheath_leftArm', 'leftArm_sheath')
RIGHT_PAIRS = ('upL_torso', 'loL_torso', 'armL_head', 'weapon_rightArmOutsideGrip',
               'sheath_rightArm', 'weapon_torso_rightGrip', 'weapon_head_rightGrip',
               'weapon_legs_rightGrip', 'weapon_sheath')


def require_replace(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise RuntimeError(f'本体・計測器の読み取り位置が変わりました ({anchor!r})')
    return source.replace(anchor, replacement, 1)


def mesh_checker():
    source = (ROOT / 'tools' / 'qa' / 'mesh-check.js').read_text(encoding='utf-8')
    # 同じ 1.2 cm 格子の内側で空いた腕側の判定を採る。標準の全身値も残す。
    anchor = '    return out;\n  };\n  window.__meshCheckInfo'
    extra = '''
    out.blade_leftArm = worstAny(['uarmR','farmR'], bladePts(weaponMesh));
    out.weapon_leftArm = worstAny(['uarmR','farmR'], wpn);
    out.leftArm_weapon = worstIn(sheathVol(weaponMesh), weaponMesh, Q.upR.concat(Q.loR));
    out.weapon_rightArmOutsideGrip = worstAny(['uarmL','farmL'], wpn, p=>near(p,hdL,.08));
    const gripOnly = p=>near(p,hdL,.08);
    out.weapon_torso_rightGrip = worst('torso', wpn, gripOnly);
    out.weapon_head_rightGrip = worst('head', wpn, gripOnly);
    out.weapon_legs_rightGrip = worstAny(['thighL','thighR','shinL','shinR'], wpn, gripOnly);
    if (sh.length) {
      out.sheath_leftArm = worstAny(['uarmR','farmR'], sh);
      out.sheath_rightArm = worstAny(['uarmL','farmL'], sh);
      out.leftArm_sheath = worstIn(sheathVol(hol), hol, Q.upR.concat(Q.loR));
    }
'''
    return require_replace(source, anchor, extra + anchor)


def game_crop(samples, size):
    width, height = size
    boxes = [s['measurement']['views']['game']['boundsPx'] for s in samples.values()]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    margin = height * .085
    h = min(height, max((x1 - x0 + 2 * margin) * height / width, y1 - y0 + 2 * margin))
    w = h * width / height
    left = max(0, min(width - w, (x0 + x1 - w) / 2))
    top = max(0, min(height - h, (y0 + y1 - h) / 2))
    return tuple(round(v) for v in (left, top, left + w, top + h))


def sheets(out, records, labels, size):
    width, height = size
    tile_w = min(720, width)
    tile_h = round(tile_w * height / width)
    label_h = 26
    font = ImageFont.load_default(size=16)
    for view in VIEWS:
        sheet = Image.new('RGB', (2 * tile_w, len(records) * (tile_h + label_h)), '#20272d')
        draw = ImageDraw.Draw(sheet)
        for row, (pose, record) in enumerate(records.items()):
            crop = game_crop(record['samples'], size) if view == 'game' else (0, 0, width, height)
            for col, label in enumerate(labels):
                x, y = col * tile_w, row * (tile_h + label_h)
                file = out / 'images' / view / f'{pose}-{label}.png'
                with Image.open(file) as frame:
                    if frame.size != size:
                        raise RuntimeError(f'画像の寸法が撮影設定と一致しません ({file.name})')
                    tile = frame.crop(crop).convert('RGB').resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                    sheet.paste(tile, (x, y + label_h))
                draw.text((x + 8, y + 3), f'{view}   {pose}   {label}', font=font, fill='white')
        sheet.save(out / f'sheet-{view}.png')


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def mesh_findings(records, labels):
    left_over, changed_right = {}, {}
    for pose, record in records.items():
        a, b = [record['samples'][label]['measurement']['mesh'] for label in labels]
        left_over[pose] = {
            label: {key: mesh[key]['d'] for key in LEFT_PAIRS if mesh[key]['d'] > .012}
            for label, mesh in zip(labels, (a, b))
        }
        changed_right[pose] = {
            key: {labels[0]: a[key]['d'], labels[1]: b[key]['d']}
            for key in RIGHT_PAIRS if a[key]['d'] != b[key]['d']
        }
    return {'leftOverGridM': left_over, 'rightDepthChangesM': changed_right}


async def run(out, design, labels, size):
    width, height = size
    route_game = router(ROOT)
    records = {}
    errors = []

    async def local_route(route):
        url = urlsplit(route.request.url)
        if url.netloc != 'game.local' and not url.path.endswith('/three.min.js'):
            return await route.abort()
        try:
            return await route_game(route)
        except Exception as error:
            errors.append(str(error))
            await route.abort()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=ARGS)
        try:
            ctx = await browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=1,
                                            service_workers='block')
            await ctx.route('**/*', local_route)
            page = await ctx.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            await page.goto('http://game.local/index.html', timeout=300000)
            await page.wait_for_function('window.__ev && window.__ev("S.mode===\'title\' && $(\'fatal\').hidden")',
                                         timeout=120000)
            await ev(page, mesh_checker() + '\n' + (HERE / 'capture.js').read_text(encoding='utf-8'))
            await ev(page, f'window.__n2l2.start({json.dumps(design)})')
            for pose in design['poses']:
                result = await ev(page, f'window.__n2l2.capture({json.dumps(pose)}, {json.dumps(labels)})')
                for label, sample in result['samples'].items():
                    for view, encoded in sample.pop('images').items():
                        folder = out / 'images' / view
                        folder.mkdir(parents=True, exist_ok=True)
                        (folder / f'{pose["id"]}-{label}.png').write_bytes(base64.b64decode(encoded))
                records[pose['id']] = result
        finally:
            await browser.close()
    if errors:
        raise RuntimeError('ブラウザーのエラー\n' + '\n'.join(errors))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='作業フォルダ内の空の出力先')
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT) or out == ROOT or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        parser.error('作業フォルダ内の空の出力先を指定してください')
    if not os.environ.get('THREE_JS'):
        parser.error('先に source tools/qa/setup.sh を実行してください')
    blind = os.environ.get('N2L2_BLIND') == '1'
    labels = ('D', 'L2')
    if blind:
        labels = ('Y', 'X') if secrets.randbelow(2) else ('X', 'Y')
    design = json.loads((HERE / 'poses.json').read_text(encoding='utf-8'))
    size = (int(os.environ.get('S97_W', 1280)), int(os.environ.get('S97_H', 720)))
    out.mkdir(parents=True, exist_ok=True)
    records = asyncio.run(run(out, design, labels, size))
    sheets(out, records, sorted(labels) if blind else labels, size)
    write_json(out / 'metrics.json', {'fps': design['fps'], 'sizePx': size, 'gridM': .012,
                                     'poses': records, 'meshFindings': mesh_findings(records, labels)})
    if blind:
        write_json(out / 'key.json', dict(zip(labels, ('D', 'N2-L2'))))
    print(f'{out} に静止画40枚、比較一覧4枚、metrics.json を出力しました。', flush=True)


if __name__ == '__main__':
    main()
