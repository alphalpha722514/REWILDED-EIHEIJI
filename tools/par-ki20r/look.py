#!/usr/bin/env python3
"""連続写真：同じ入力の、決めた時刻の姿を、横・前・斜め・ゲームのカメラから並べる（帯・粒は消せる）。自分の目で確かめるための道具。
使い方：look.sheet(ページを作る関数, 条件, 版の並び, 時刻の並び, 出力, 見る向き) を他の道具から呼ぶ"""
import asyncio, base64, io, json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
CAMJS = """window.__cam=null; window.__plain=false; { const R0=renderer.render.bind(renderer); renderer.render=(s,c)=>{ const k=window.__cam; if(c!==camera||!k||S.mode!=='playing') return R0(s,c); const hide=[]; if(window.__plain) scene.traverse(o=>{ if(o.visible&&(o.isSprite||o.isPoints||o===SLF?.mesh||o===SLF?.xray||o===SLASH?.mesh||o===SLF?.gh?.mesh||o===SLF?.gh?.xray||o===SLF?.acc?.g||o===heavyRing)){ hide.push(o); o.visible=false; } });
  const p=c.position.clone(), q=c.quaternion.clone(), f=c.fov, a=window.__camYaw??P.facing, g=groundH(P.x,P.z), cs=Math.cos(a), sn=Math.sin(a), A=window.__camAt||[P.x,P.z], at=(x,y,z)=>new THREE.Vector3(A[0]+x*cs+z*sn,g+y,A[1]-x*sn+z*cs), V={side:[-4.6,1.25,.35],sideL:[4.6,1.25,.35],front:[0,1.3,5],back:[0,1.5,-4.6],q:[-3.4,1.7,3.4],qb:[-3,1.9,-3.4],sideW:[-5.4,1.35,.55],qW:[-4,1.9,4.6],sideWL:[5.4,1.35,.55],top:[-.01,6.5,.4]}[k]; c.position.copy(at(...V)); c.fov=32; c.updateProjectionMatrix(); c.lookAt(k==='top'?at(0,0,.4):/W/.test(k)?at(0,1.05,.55):at(0,1,.35)); c.updateMatrixWorld(); const r=R0(s,c); c.position.copy(p); c.quaternion.copy(q); c.fov=f; c.updateProjectionMatrix(); c.updateMatrixWorld(); hide.forEach(o=>o.visible=true); return r; }; } 0"""
def font(n): return ImageFont.truetype(next(str(f) for f in Path('/usr/share/fonts').rglob('*') if f.suffix in ('.ttc', '.otf', '.ttf') and any(q in f.name.lower() for q in ('notosanscjk', 'ipag', 'gothic', 'takao'))), n)
async def shots(p, ev, sc, view, plain=True):
    """条件 sc を描きながら流し、[(技, 時刻, 画像)] を返す"""
    await ev(p, f"window.__cam={json.dumps(None if view == 'game' else view)};window.__plain={str(plain).lower()};0"); r = json.loads(await ev(p, f"JSON.stringify(__pose.go({json.dumps({**sc, 'draw': True, 'shots': True})}))")); return [(x['id'], x['t'], s) for x, s in zip(r['R'], r['shots'])]
def strip(rows, out, size=(210, 236), crop=(.27, .06, .73, .98)):
    """rows＝[(見出し, [(時刻の文字, 画像 dataURL)])]"""
    f = font(14); n = max(len(r[1]) for r in rows); im = Image.new('RGB', (n*size[0], len(rows)*(size[1]+20)), (18, 18, 20)); d = ImageDraw.Draw(im)
    for j, (name, L) in enumerate(rows):
        d.text((4, j*(size[1]+20)+2), name, font=f, fill=(255, 225, 160))
        for i, (t, s) in enumerate(L):
            q = Image.open(io.BytesIO(base64.b64decode(s.split(',')[1]))).convert('RGB'); w, h = q.size; q = q.crop((round(w*crop[0]), round(h*crop[1]), round(w*crop[2]), round(h*crop[3]))).resize(size); im.paste(q, (i*size[0], j*(size[1]+20)+20)); d.text((i*size[0]+5, j*(size[1]+20)+22), t, font=f, fill=(255, 255, 255))
    im.save(out, quality=88)
