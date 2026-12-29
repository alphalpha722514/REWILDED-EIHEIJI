#!/usr/bin/env python3
"""CF-1：比較研究版の HTML そのものを、画面のボタンで候補を選んだ後、始まりの場所・向き・敵・狙い・押す時刻（ゲームの時計）を同じにして三連撃を出し、画面を 1/60 秒ずつ進めて撮る。音は、本編の効果音の関数を同じ時計で波形にする（tools/par-ar7/sound.js）。
使い方：film.py 出力フォルダ [--only=A-s5-pc,…] [--n=2] ＝ 撮る ｜ film.py join 出力フォルダ 出力.mp4 s5 pc [--sound=C] ＝ A・B・C を横に並べる ｜ film.py sheet 出力フォルダ 出力.jpg s5 pc コマ,…"""
import asyncio, base64, json, subprocess, sys, tempfile, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); N = int(O.get('frames', 112)); NF = lambda s: 420 if s[0] == 'v' else N; SETS = ('s1', 's3', 's5', 'v5'); SCREEN = {'pc': ((1000, 600), False), 'phone': ((390, 844), True)}
CLOCK = """(()=>{ const raf=window.requestAnimationFrame.bind(window), now=performance.now.bind(performance); let on=false, t=0, q=[], id=1; window.requestAnimationFrame=f=>{ if(!on) return raf(f); q.push(f); return id++; }; performance.now=()=>on?t:now(); window.__clk={start(){ t=1048576; /* A・B・C で同じ時刻から数える。0.05秒の停止が3コマか4コマかは、時計の端数で決まる（前からある作り） */ on=true; },step(n=1){ for(let i=0;i<n;i++){ t+=1000/60; const L=q; q=[]; for(const f of L) f(t); } return q.length; }}; })();"""


async def main():
    sys.path.insert(0, str(ROOT/'tools/par-ar7f')); argv = sys.argv; sys.argv = [argv[0], 'x', 'x']; import check as K; K.FINE = False
    from playwright.async_api import async_playwright
    html = (ROOT/'previews/par-cf1/index.html').read_text(encoding='utf-8'); url = 'http://game.local/previews/par-cf1/index.html'; out = Path(A[0]); sem = asyncio.Semaphore(int(O.get('n', 2))); SND = (ROOT/'tools/par-ar7/sound.js').read_text(encoding='utf-8')
    LIVE = """(()=>{ for(const e of enemies.slice()) if(e.mode==='duel'&&!e.removed) removeEnemy(e); let g=20261; const r=()=>{ g=(Math.imul(g,1664525)+1013904223)>>>0; return g/4294967296; }; weather.state='clear'; weather.left=1e6; beastVoice51=()=>{}; P.maxHp=P.hp=300; const f=P.facing; window.__foes=[-70,-35,0,35,70].map((d,i)=>{ const w=f+d*Math.PI/180, e=spawnEnemy('monkey',P.x+Math.sin(w)*4.4,P.z+Math.cos(w)*4.4,'duel',{aggro:true}); e.hp=e.maxHp=150; e.rot=w+Math.PI; e.atkT=1+.2*i; e.side=i%2?1:-1; return e; }); Math.random=r; S.time=1000; window.__n=0; window.__next=0; var __go=null; window.__bot=()=>{ if(S.hitstop>0) return; const E=__foes.filter(e=>!e.removed&&e.state!=='dead'); if(!E.length) return; const q=E.reduce((a,b)=>dist(P.x,P.z,a.x,a.z)<dist(P.x,P.z,b.x,b.z)?a:b), w=Math.atan2(q.x-P.x,q.z-P.z), d=dist(P.x,P.z,q.x,q.z); keys.delete('w'); if(S.time>=__next){ __next=S.time+.13; if(d<3) tryAttack('light',w); } __go=d>=2.4&&!P.atk?w:null; }; inputWorld=()=>__go==null?{x:0,z:0,mag:0}:{x:Math.sin(__go),z:Math.cos(__go),mag:1}; })();0"""  # 動く猿5体との同じ戦い：乱数・始まり・入力（ゲームの時計で決める）を固定。中身は A・B・C で同じになり、違うのは停止だけ
    SAME = """(()=>{ [P.x,P.z,P.facing]=[6380.32,770.54,-1.9079]; P.lvx48=P.lvz48=0; P.atk=null; P.buffer=P.lastMv=null; const L=%s; for(const e of enemies.slice()) if(e.mode==='duel'&&!e.removed) removeEnemy(e); window.__foes=L.map(([d,r])=>{ const w=P.facing+d*Math.PI/180, e=spawnEnemy('monkey',P.x+Math.sin(w)*r,P.z+Math.cos(w)*r,'duel',{aggro:true}); e.hp=e.maxHp=9999; e.rot=w+Math.PI; setState(e,'stun'); e.stunT=1e6; return e; }); if(typeof setCam==='function') setCam(P.facing); window.__hit=()=>tryAttack('light',-1.9079); })();0"""  # 始まりの場所・向き・敵・狙いを、A・B・C で完全に同じにする
    FANS = {'s1': [[0, 1.6]], 's3': [[-55+55*i, 1.6] for i in range(3)], 's5': [[-72+36*i, 1.5] for i in range(5)]}
    JOBS = [f'{m}-{s}-{v}' for v in SCREEN for s in (SETS if v == 'pc' else ('s5',)) for m in 'ABC']; JOBS = [j for j in JOBS if 'only' not in O or j in O['only'].split(',')]
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=K.ARGS, chromium_sandbox=False)
        async def one(j):
            m, s, v = j.split('-'); (w, h), touch = SCREEN[v]
            async with sem:
                ctx = await b.new_context(service_workers='block', viewport={'width': w, 'height': h}, device_scale_factor=1, **({'is_mobile': True, 'has_touch': True} if touch else {})); await ctx.route('**/*', K.router(ROOT, patch=lambda _: html)); u = K.User(b, ctx, html, url, j, touch); u.home = url; u.p = p = await ctx.new_page(); p.set_default_timeout(300000); await p.goto(url, timeout=150000); await p.evaluate(CLOCK); await u.title(); await u.begin(case='duel1')
                if not touch: await p.mouse.move(w*.5, h*.36)  # 正面をねらう（A・B・C で同じ向き）
                await K.ev(p, 'for(const e of enemies.slice()) if(e.mode==="duel"&&!e.removed) removeEnemy(e); [P.x,P.z,P.facing]=[6380.32,770.54,-1.9079];0')  # 始めの猿に押されて向きが変わる前の、始めの場所と向きに置く（A・B・C の背景をそろえる）
                await u.press('ar7_cf_'+m, 'ar7f_'+(s if s[0] != 'v' else 's1')); await p.evaluate("()=>{ const c=document.createElement('style'); c.textContent='#banner,#toast,#notice{display:none!important}'; document.head.appendChild(c); }"); await p.wait_for_timeout(800); d = out/j; d.mkdir(parents=True, exist_ok=True)
                await K.ev(p, SND+"\n;(()=>{ window.__h=[]; const D=damageEnemy; damageEnemy=(...a)=>{ window.__h.push(P.atk?.id); return D(...a); }; audioInit(); })();0"); await p.evaluate('()=>__clk.start()'); await p.wait_for_timeout(250); await K.ev(p, SAME % json.dumps(FANS[s])) if s in FANS else None; await p.evaluate('()=>__clk.step(50)'); await K.ev(p, LIVE) if s[0] == 'v' else None; await K.ev(p, f'__ar7Sound.begin({NF(s)/60+.6});0'); rows = []; box = None
                if touch: box = await p.evaluate("()=>{ const e=[...document.querySelectorAll('button,div')].find(x=>x.textContent.trim()==='攻撃'&&x.getBoundingClientRect().width>20), r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2]; }")
                last = None
                for i in range(NF(s)):
                    a = rows[-1] if rows else None  # 第一段・第二段の途中で次を押す（A・B・C で、技の時計の同じ時刻に押す）
                    if s[0] == 'v': await K.ev(p, '__bot();0')
                    elif i == 6 or a and ((a['id'] == 'N1' and a['at'] >= .10 and last == 'N1') or (a['id'] == 'N2' and a['at'] >= .30 and last == 'N2')):
                        last = {None: 'N1', 'N1': 'N2', 'N2': 'N3'}[last]; await K.ev(p, '__hit();0')
                    await K.ev(p, f'__ar7Sound.at({i/60});0'); await p.evaluate('()=>__clk.step(1)'); rows.append(json.loads(await K.ev(p, 'JSON.stringify({id:P.atk?.id||null,at:P.atk?+(P.atk.t*(P.atk.sp||1)).toFixed(4):0,gt:S.time,h:window.__h.length})'))); await p.screenshot(path=str(d/f'{i:03}.jpg'), type='jpeg', quality=88)
                snd = await p.evaluate("()=>window.__ev('__ar7Sound.end()')"); (d/'sound.wav').write_bytes(base64.b64decode(snd.pop('wav'))); (d/'rows.json').write_text(json.dumps(rows)); fz = [i for i in range(1, NF(s)) if rows[i]['gt'] == rows[i-1]['gt']]; print(j, '候補', await K.ev(p, '__cf1.mode()'), '技', [k for i, k in enumerate(r['id'] for r in rows) if k and (i == 0 or rows[i-1]['id'] != k)], '命中', rows[-1]['h'], '止まったコマ', len(fz), '音', snd, flush=True); await ctx.close()
        await asyncio.gather(*[one(j) for j in JOBS]); await b.close()


def frames(d, s, v, crop, size, mark=True):
    from PIL import Image, ImageDraw, ImageFont
    F = lambda n: ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf', n); big, small = F(20), F(16); T = {'A': 'A　今のまま', 'B': 'B　停止は一振り1回', 'C': 'C　B＋敵ごとの反応'}; R = {m: json.loads((d/f'{m}-{s}-{v}'/'rows.json').read_text()) for m in 'ABC'}
    def f(i):
        w, h = size; S = Image.new('RGB', (w*3, h+56), (18, 18, 20)); D = ImageDraw.Draw(S)
        for q, m in enumerate('ABC'):
            im = Image.open(d/f'{m}-{s}-{v}'/f'{i:03}.jpg'); im = im.crop((int(crop[0]*im.width), int(crop[1]*im.height), int(crop[2]*im.width), int(crop[3]*im.height))); S.paste(im.resize(size, Image.LANCZOS), (q*w, 56)); r = R[m]; fz = i > 0 and r[i]['gt'] == r[i-1]['gt']; D.text((q*w+8, 5), T[m], fill=(255, 255, 255), font=big); D.text((q*w+8, 31), ({'N1': '第一段', 'N2': '第二段', 'N3': '第三段'}.get(r[i]['id'], '')+f"　命中 {r[i]['h']}"+('　■停止中' if fz else '')), fill=(255, 150, 120) if fz else (190, 220, 190), font=small)
        return S
    return f


CROP = {'pc': (.27, .30, .73, .88), 'phone': (.0, .30, 1, .74)}; SIZE = {'pc': (426, 322), 'phone': (390, 372)}
if A and A[0] == 'join':
    d, out, s, v = Path(A[1]), A[2], A[3], A[4]; f = frames(d, s, v, CROP[v], SIZE[v]); t = Path(tempfile.mkdtemp()); n = 0; snd = O.get('sound'); N = NF(s); [f(i).save(t/f's{i:03}.jpg', quality=92) for i in range(N)]
    for rep in ((1,) if snd or s[0] == 'v' else (1, 4)):
        for i in range(N):
            for _ in range(rep+(24 if i == N-1 else 0)): (t/f'f{n:05}.jpg').symlink_to(t/f's{i:03}.jpg'); n += 1
    a = ['-i', str(d/f'{snd}-{s}-{v}'/'sound.wav')] if snd else []; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '60', '-i', str(t/'f%05d.jpg'), *a, '-c:v', 'libx264', '-crf', '24', '-pix_fmt', 'yuv420p', *(['-c:a', 'aac', '-b:a', '128k', '-af', 'apad', '-t', str(n/60)] if a else []), '-movflags', '+faststart', out], check=True); shutil.rmtree(t); print(out, n, 'コマ')
elif A and A[0] == 'seq':  # 1つずつ、音つきで続けて見る：A → B → C
    from PIL import Image, ImageDraw, ImageFont
    d, out, s, v = Path(A[1]), A[2], A[3], A[4]; F = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf', 26); T = {'A': 'A　今のまま', 'B': 'B　停止は一振り1回', 'C': 'C　B＋敵ごとの反応'}; t = Path(tempfile.mkdtemp()); parts = []
    for m in 'ABC':
        k = d/f'{m}-{s}-{v}'; n = len(list(k.glob('*.jpg'))); q = t/m; q.mkdir()
        for i in range(n): im = Image.open(k/f'{i:03}.jpg'); D = ImageDraw.Draw(im); D.rectangle((0, im.height-40, 330, im.height), fill=(18, 18, 20)); D.text((10, im.height-34), T[m], fill=(255, 220, 140), font=F); im.save(q/f'{i:03}.jpg', quality=90)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '60', '-i', str(q/'%03d.jpg'), '-i', str(k/'sound.wav'), '-c:v', 'libx264', '-crf', '24', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-af', 'volume=6dB,apad', '-t', str(n/60+.4), str(t/f'{m}.mp4')], check=True); parts.append(f"file '{t/f'{m}.mp4'}'")
    (t/'l.txt').write_text('\n'.join(parts)); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(t/'l.txt'), '-c', 'copy', '-movflags', '+faststart', out], check=True); shutil.rmtree(t); print(out)
elif A and A[0] == 'sheet':
    from PIL import Image
    d, out, s, v = Path(A[1]), A[2], A[3], A[4]; f = frames(d, s, v, CROP[v], SIZE[v]); L = [f(int(i)) for i in A[5].split(',')]; k = float(O.get('scale', .62)); w, h = int(L[0].width*k), int(L[0].height*k); S = Image.new('RGB', (w*2, h*((len(L)+1)//2))); [S.paste(x.resize((w, h), Image.LANCZOS), ((i % 2)*w, (i//2)*h)) for i, x in enumerate(L)]; S.save(out, quality=88); print(out, S.size)
else: asyncio.run(main())
