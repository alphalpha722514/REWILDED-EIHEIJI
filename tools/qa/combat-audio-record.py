#!/usr/bin/env python3
"""ブラウザーのゲームの音（WebAudio の出力をそのまま）を、実時間で録音する。鉈の一撃の比較用。
使い方：source tools/qa/setup.sh; python3 tools/qa/combat-audio-record.py <出力フォルダ> <cur|A|B|C> <duel|raid|heavy>（heavy＝強攻撃。2026-12-04）
- duel：前庭で動かないサル（体力を多くした）に、空振り3回→単発5回→約20秒の連打。途中で効果音のオフ→オン、一時停止→再開を1回ずつ。
- raid：独立検証版の「本隊の第3波の途中」から約30秒、入口のそばで攻撃を続ける（BGM・半鐘・サル・スズキあり）。
音の出力先は AudioContext の destination につながる全部（BGM・環境音・効果音）。端末のスピーカーの音ではない。
画面は小さくして描画を軽くしている（音の時刻はゲームの実時間）。"""
import asyncio, base64, json, os, sys, time
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
VAR, MODE = sys.argv[2], sys.argv[3]
LOG = OUT / f'{MODE}-{VAR}.log'


def log(msg):
    line = f'[audio-record] {time.strftime("%H:%M:%S")} {msg}'
    print(line, flush=True)
    with LOG.open('a', encoding='utf-8') as f:
        f.write(line + '\n')

# 録音と、使用中の音源の数の記録を、ゲームより先に仕込む
INIT = r"""(()=>{
  window.__voices=0; window.__voicesMax=0; window.__starts=0;
  const st=AudioScheduledSourceNode.prototype.start;
  AudioScheduledSourceNode.prototype.start=function(...a){ window.__voices++; window.__starts++; window.__voicesMax=Math.max(window.__voicesMax,window.__voices); this.addEventListener('ended',()=>{window.__voices--;}); return st.apply(this,a); };
  const cn=AudioNode.prototype.connect;
  AudioNode.prototype.connect=function(t,...a){ const r=cn.call(this,t,...a);
    if(t instanceof AudioDestinationNode){ const ctx=t.context; if(!ctx.__rec){ ctx.__rec=ctx.createMediaStreamDestination(); }
      cn.call(this,ctx.__rec); }
    return r; };
})()"""

START_REC = r"""(()=>{ const d=AC.__rec; if(!d) throw new Error('録音先が無い（音が始まっていない）');
  window.__chunks=[]; const r=new MediaRecorder(d.stream,{mimeType:'audio/webm;codecs=opus',audioBitsPerSecond:192000});
  r.ondataavailable=e=>{ if(e.data.size) window.__chunks.push(e.data); }; r.start(250); window.__rec=r; return AC.state; })()"""
STOP_REC = r"""(async()=>{ const r=window.__rec; await new Promise(res=>{ r.onstop=res; r.stop(); });
  const b=new Blob(window.__chunks,{type:'audio/webm'}); const u8=new Uint8Array(await b.arrayBuffer());
  let s=''; for(let i=0;i<u8.length;i+=0x8000) s+=String.fromCharCode.apply(null,u8.subarray(i,i+0x8000)); return btoa(s); })()"""


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(req):
        u = urlsplit(req.request.url)
        if u.path.endswith('/three.min.js'):
            return await req.fulfill(body=three, content_type='application/javascript')
        if u.netloc != 'game.local':
            return await req.abort()
        f = (ROOT / u.path.lstrip('/')).resolve()
        if not f.is_file():
            return await req.fulfill(status=404, body='')
        if f.suffix == '.html':
            h = f.read_text(encoding='utf-8').replace('function updateNPCs(dt){', 'window.__ev=s=>eval(s);\nfunction updateNPCs(dt){')
            return await req.fulfill(body=h, content_type='text/html; charset=utf-8')
        return await req.fulfill(path=str(f))

    ev = lambda pg, s: pg.evaluate('(s)=>window.__ev(s)', s)
    log(f'開始 案={VAR} 場面={MODE} commit={os.popen("git -C " + str(ROOT) + " rev-parse --short HEAD").read().strip()}')
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        ctx = await b.new_context(viewport={'width': 400, 'height': 225}); await ctx.route('**/*', route)
        pg = await ctx.new_page(); pg.set_default_timeout(300000)
        await pg.add_init_script(INIT)
        await pg.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=300000)
        await pg.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        stage = 'duel1' if MODE in ('duel', 'heavy') else 'wave3'
        await ev(pg, f"$('shopCheckCase').value='{stage}'")
        await pg.locator('#btnNew').click()
        ready = "S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy" + ("&&defensePreviewDuelN===1" if MODE in ('duel', 'heavy') else "&&p3fBattle?.main&&p3fBattle.members.length>0")
        await pg.wait_for_function(f"window.__ev(\"{ready}\")")
        await ev(pg, f"audioInit(); S.muted=false; COMBAT_PROTO.on=false; ATK_PROTO.on={'false' if VAR == 'cur' else 'true'}; ATK_PROTO.snd='{VAR if VAR != 'cur' else 'B'}';")
        await pg.wait_for_timeout(1500)
        log(f'状態 {await ev(pg, "JSON.stringify({ac:AC&&AC.state,muted:S.muted,atk:ATK_PROTO.on,snd:ATK_PROTO.snd,ai:COMBAT_PROTO.on})")}')
        await ev(pg, START_REC)
        marks = []
        t0 = time.time()
        mark = lambda name: marks.append([round(time.time() - t0, 2), name])
        if MODE == 'heavy':  # 2026-12-04：強攻撃（空振り2回→命中4回）。1回ずつ技が終わるまで待つ
            await ev(pg, "const e=enemies.find(e=>e.mode==='duel'&&!e.removed); e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=999; window.__foe=e; P.st=100;")
            place = "const e=window.__foe; e.stunT=999; if(e.state!=='stun') setState(e,'stun'); P.x=e.x-1.7; P.z=e.z; P.facing=Math.PI/2; P.st=100; P.lastMv=null; P.lastMvEnd=-9;"
            for i in range(6):
                face = "P.facing=-Math.PI/2;" if i < 2 else ""
                await ev(pg, place + face + "tryAttack('heavy',P.facing);"); mark('強攻撃・空振り' if i < 2 else '強攻撃・命中')
                await pg.wait_for_timeout(1400)
        elif MODE == 'duel':
            await ev(pg, "const e=enemies.find(e=>e.mode==='duel'&&!e.removed); e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=999; window.__foe=e; P.st=100;")
            place = "const e=window.__foe; P.x=e.x-1.7; P.z=e.z; P.facing=Math.PI/2; P.st=100;"
            # 空振り3回（背を向けて振る）
            for i in range(3):
                await ev(pg, place + "P.facing=-Math.PI/2; tryAttack('light',P.facing);"); mark('空振り'); await pg.wait_for_timeout(900)
            # 単発5回
            for i in range(5):
                await ev(pg, place + "tryAttack('light',P.facing);"); mark('単発'); await pg.wait_for_timeout(1000)
            # 連打 約20秒（押し続け）。途中で効果音オフ→オン、一時停止→再開
            await ev(pg, place + "held.atk=true;"); mark('連打開始')
            for k in range(20):
                await pg.wait_for_timeout(1000)
                await ev(pg, "P.st=100; const e=window.__foe; e.stunT=999; if(e.state!=='stun') setState(e,'stun');")
                if k == 7: await ev(pg, "S.muted=true;"); mark('効果音オフ')
                if k == 9: await ev(pg, "S.muted=false;"); mark('効果音オン')
                if k == 12: await ev(pg, "S.mode='paused';"); mark('一時停止')
                if k == 14: await ev(pg, "S.mode='playing';"); mark('再開')
            await ev(pg, "held.atk=false;"); mark('連打終わり')
            await pg.wait_for_timeout(1200)
        else:
            await ev(pg, "P.x=P3F_MAIN.entry.x; P.z=P3F_MAIN.entry.z-2.5; P.facing=Math.PI; P.st=100; held.atk=true;"); mark('本隊・攻撃を続ける')
            for k in range(30):
                await pg.wait_for_timeout(1000)
                await ev(pg, "P.st=100; P.hp=Math.max(P.hp,P.maxHp*0.6); const f=enemies.filter(e=>e.mode==='p3f'&&!e.removed&&e.state!=='dead').sort((a,b)=>dist(a.x,a.z,P.x,P.z)-dist(b.x,b.z,P.x,P.z))[0]; if(f&&dist(f.x,f.z,P.x,P.z)<4) P.facing=Math.atan2(f.x-P.x,f.z-P.z);")
            await ev(pg, "held.atk=false;"); mark('終わり')
        stats = await ev(pg, "JSON.stringify({voicesMax:window.__voicesMax,voicesNow:window.__voices,starts:window.__starts,ac:AC.state,fps:Math.round(F11?.fps||0)})")
        data = base64.b64decode(await pg.evaluate("()=>window.__ev(" + json.dumps(STOP_REC) + ")"))
        webm = OUT / f'{MODE}-{VAR}.webm'; webm.write_bytes(data)
        (OUT / f'{MODE}-{VAR}.marks.json').write_text(json.dumps({'marks': marks, 'stats': json.loads(stats)}, ensure_ascii=False), encoding='utf-8')
        log(f'録音 {len(data)} バイト 印={len(marks)} 音源={stats}')
        await b.close()
    os.system(f'ffmpeg -y -loglevel error -i "{webm}" -ac 1 -ar 48000 "{OUT}/{MODE}-{VAR}.wav"')
    log('終了')

asyncio.run(main())
