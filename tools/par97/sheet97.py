#!/usr/bin/env python3
"""studio97.py の出力から、時刻つきの連続コマの並べた画像と、時系列のグラフを作る（QA 専用）。
使い方：python3 tools/par97/sheet97.py <出力フォルダ> [視点 [コマの間隔 [切り出し x0,y0,x1,y1（割合）]]]
  sheet-<視点>.png：コマ番号と時刻（τ＝入力または試作の開始からの秒）つき
  graph.png：近似の全身重心（前後・左右・高さと前後の速さ）・骨盤の高さ・骨盤／胸／頭の向き・頭の胸に対する回り・的への視線の差・足幅・左右の足裏の高さ（支持）・右手と刃先の位置
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1]); view = sys.argv[2] if len(sys.argv) > 2 else 'game'
import os
BLIND = os.environ.get('S97_BLIND') == '1'  # 独立審査用：攻撃の時計とヒットストップの印を出さない
NAME = os.environ.get('S97_NAME')
every = int(sys.argv[3]) if len(sys.argv) > 3 else 2
crop = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else [0.28, 0.12, 0.72, 0.98]
F = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', 14)
ser = json.loads((OUT / 'series.json').read_text())
files = sorted((OUT / view).glob('*.png'))
idx = list(range(0, len(files), every))
tiles = []
for i in idx:
    im = Image.open(files[i]).convert('RGB'); w, h = im.size
    c = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    c = c.resize((240, int(240 * c.height / c.width)))
    d = ImageDraw.Draw(c); m = ser[i] if i < len(ser) else {}
    lab = f"{i} | {m.get('tau', i/60):.3f}s" + ('' if BLIND else (f" | t{m['atk']['t']:.3f}" if m.get('atk') else '') + (' 止' if m.get('hitstop', 0) > 0 else ''))
    d.rectangle((0, 0, 240, 17), fill=(255, 255, 255)); d.text((3, 1), lab, fill=(0, 0, 0), font=F); tiles.append(c)
cols = 8; rows = (len(tiles) + cols - 1) // cols; th = tiles[0].height
S = Image.new('RGB', (240 * cols, th * rows), (240, 240, 240))
for k, t in enumerate(tiles):
    S.paste(t, ((k % cols) * 240, (k // cols) * th))
S.save(OUT / (NAME or f'sheet-{view}.png'))
if BLIND:
    sys.exit(0)

import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'); plt.rcParams['font.family'] = 'IPAGothic'
T = [m['tau'] for m in ser]
def col(k, j): return [m[k][j] if m.get(k) else None for m in ser]
fig, ax = plt.subplots(4, 2, figsize=(14, 13)); ax = ax.ravel()
# 1 重心と支持
ax[0].plot(T, col('com', 2), label='重心 前後 z'); ax[0].plot(T, col('com', 0), label='重心 左右 x（＋体の左）')
for k, c in (('L', 'tab:red'), ('R', 'tab:blue')):
    ax[0].plot(T, col('ank' + k, 2), '--', color=c, label=f'足首 前後（{"体の右" if k=="L" else "体の左"}）')
ax[0].set_title('近似の全身重心と足首（前後・左右 m）'); ax[0].legend(fontsize=8)
v = [None] + [(ser[i]['com'][2] - ser[i-1]['com'][2]) * 60 for i in range(1, len(ser))]
vx = [None] + [(ser[i]['com'][0] - ser[i-1]['com'][0]) * 60 for i in range(1, len(ser))]
ax[1].plot(T, v, label='重心の速さ 前後 m/s'); ax[1].plot(T, vx, label='重心の速さ 左右 m/s'); ax[1].legend(fontsize=8); ax[1].set_title('重心の速さ（1/60秒の差分）')
ax[2].plot(T, col('pelvis', 1), label='骨盤（股関節の中点）の高さ'); ax[2].plot(T, col('com', 1), label='重心の高さ'); ax[2].plot(T, col('headC', 1), label='頭の中心の高さ'); ax[2].legend(fontsize=8); ax[2].set_title('高さ m')
ax[3].plot(T, [m['yawBody'] for m in ser], label='骨盤の向き'); ax[3].plot(T, [m['yawChest'] for m in ser], label='胸の向き'); ax[3].plot(T, [m['yawHead'] for m in ser], label='頭の向き')
ax[3].legend(fontsize=8); ax[3].set_title('向き（度、＋＝体の左へ回る）')
ax[4].plot(T, col('headRel', 0), label='頭の胸に対する X（うなずき）'); ax[4].plot(T, col('headRel', 1), label='頭の胸に対する Y（首の回り）'); ax[4].plot(T, col('headRel', 2), label='頭の胸に対する Z（傾げ）')
ax[4].plot(T, [m.get('gazeYaw') for m in ser], 'k--', label='的の方向−頭の正面（左右）'); ax[4].plot(T, [m.get('gazePitch') for m in ser], 'k:', label='頭の正面−的の方向（上下、＋＝上を見る）'); ax[4].legend(fontsize=8); ax[4].set_title('頭と首（度）')
wid = [abs(m['ankL'][0] - m['ankR'][0]) for m in ser]; lng = [abs(m['ankL'][2] - m['ankR'][2]) for m in ser]
ax[5].plot(T, wid, label='足幅 左右'); ax[5].plot(T, lng, label='足の前後の開き'); ax[5].legend(fontsize=8); ax[5].set_title('足幅（足首、m）')
for k, c, n in (('L', 'tab:red', '体の右'), ('R', 'tab:blue', '体の左')):
    ax[6].plot(T, [min(m['heel' + k][3], m['toe' + k][3]) for m in ser], color=c, label=f'{n}の足裏（かかとかつま先の低い方）')
ax[6].axhline(0.02, color='gray', lw=.5); ax[6].legend(fontsize=8); ax[6].set_title('足裏の地面からの高さ（m、0.02 以下＝接地の目安）')
ax[7].plot(T, col('handL', 0), label='右手 左右'); ax[7].plot(T, col('handL', 2), label='右手 前後'); ax[7].plot(T, col('handL', 1), label='右手 高さ')
if any(m.get('bladeTip') for m in ser):
    ax[7].plot(T, col('bladeTip', 0), '--', label='刃先 左右'); ax[7].plot(T, col('bladeTip', 2), '--', label='刃先 前後')
if any(m.get('hitTip') for m in ser):
    ax[7].plot(T, col('hitTip', 0), ':', label='判定の刃先 左右'); ax[7].plot(T, col('hitTip', 2), ':', label='判定の刃先 前後')
ax[7].legend(fontsize=7); ax[7].set_title('鉈を持つ手（体の右）と刃先（m）')
for a in ax:
    a.grid(alpha=.3); a.set_xlabel('τ 秒')
fig.tight_layout(); fig.savefig(OUT / 'graph.png', dpi=80)
print('sheet', len(tiles), 'graph ok')
