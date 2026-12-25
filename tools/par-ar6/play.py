#!/usr/bin/env python3
"""AR-6（AR-4 の写し）：本編を画面のない Chromium で動かし、戦闘カメラを落ち着かせてから、第三段までの連続の攻撃を再生して測る・撮る部品。本編のファイルは変えない。
開いたページごとに、始めの時刻・終わりの時刻・正式な検査の回数を docs/par/ar6/ledger.jsonl に書く。"""
import base64, datetime, gzip, json, subprocess, sys, time
from contextlib import asynccontextmanager
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'par-ar1')); sys.path.insert(0, str(ROOT/'tools/par101'))
import capture as ar1
from gamepage import ARGS, ev, router
read = lambda p: (ROOT/p).read_text(encoding='utf-8')
SCREENS = {'pc': dict(viewport={'width': 1280, 'height': 720}, device_scale_factor=1), 'sp': dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)}
BASE = json.loads(read('tools/par-n3/poses.json'))['baseline']
COUNT = "(()=>{ if(window.__ar6Count) return 0; window.__ar6Count={official:0}; const f=window.__meshCheck; window.__meshCheck=(...a)=>{ window.__ar6Count.official++; return f(...a); }; return 0; })()"
table = lambda p: json.loads(gzip.decompress(Path(p).read_bytes()))
now = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')
OPT5 = {'hand': {'torso': .12, 'arm': .1, 'head': .08, 'free': .12}, 'blendFix': 'slerp'}  # AR-5 の既定
PRESS = {'late': [['N1', .10], ['N2', .32]], 'normal': [['N1', .10], ['N2', .20]], 'early': [['N1', .10], ['N2', .05]]}


@asynccontextmanager
async def game(browser, tool, screen='pc', scenario=None, settle=True, note='', extra=(), live='ar6'):
    entry = {'tool': tool, 'note': note, 'environment': 'chromium', 'screen': screen, 'start': now(), 'officialPoints': 0}; errors = []
    ctx = await browser.new_context(service_workers='block', **SCREENS[screen]); page = None
    try:
        await ctx.route('**/*', router(ROOT)); page = await ctx.new_page(); page.set_default_timeout(240000); page.on('pageerror', lambda e: errors.append(str(e)))
        await page.add_init_script("""(() => { let state=1172026; Math.random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;}; })()""")
        await page.goto('http://game.local/index.html', timeout=240000)
        await page.wait_for_function("window.__ev && window.__ev(\"S.mode==='title' && $('fatal').hidden\")")
        await ev(page, 'window.__ar6Camera=updateCamera;0'); await ev(page, ar1.scripts()+'\n;0')
        await ev(page, '__n3Capture.start('+json.dumps({'baseline': BASE, 'scenario': scenario or {'distance': 1.9, 'targetX': 0, 'follow': False}})+',60)')
        await ev(page, read('tools/qa/mesh-check.js')+'\n;0'); await ev(page, COUNT)
        # live='ar5'：前の候補（X・M・V）は、AR-5 の時の部品そのまま（名前だけ __ar6 に替える）で動かす。見た目・つなぎを今の部品で変えないため
        mid = live.endswith(':ar6')  # 'コミット:ar6'＝その時の par-ar6 の部品
        old = {f'tools/par-ar6/{f}.js' for f in (('api', 'ki15', 'ki18', 'live', 'stage') if mid else ('api', 'live', 'stage'))} if live != 'ar6' else set(); git = lambda p: subprocess.run(['git', '-C', str(ROOT), 'show', f"{live.split(':')[0]}:{p}"], capture_output=True, text=True, check=True).stdout if live != 'ar5' else read(p)  # live にコミットの番号を渡すと、その時の部品を git から取り出して使う（直す前の部品で、試験が不具合を見つけられるかの確認）
        for s in ['tools/par-n3r/motion.js', 'tools/par-n3/measure.js', 'tools/par-ar1/probe.js', 'tools/par-ar6/api.js', 'tools/par-ar6/ki15.js', 'tools/par-ar6/ki18.js', 'tools/par-ar6/live.js', 'tools/par-ar6/stage.js', *extra]:
            if live != 'ar6' and not mid and s.endswith(('ki15.js', 'ki18.js')): continue
            await ev(page, (git(s if mid else s.replace('par-ar6', 'par-ar5')).replace('__ar5', '__ar6') if s in old else read(s))+'\n;0')
        if settle: entry['settle'] = await ev(page, '__ar6Stage.settle()')
        page.ar5 = entry; yield page
        entry['exit'] = 0
    except BaseException as e:
        entry['exit'] = repr(e)[:200]; raise
    finally:
        try: entry['officialPoints'] = await ev(page, 'window.__ar6Count?.official||0')
        except Exception: entry['officialPoints'] = None
        entry['errors'] = errors; entry['end'] = now(); (ROOT/'docs/par/ar6/ledger.jsonl').open('a', encoding='utf-8').write(json.dumps(entry, ensure_ascii=False)+'\n'); await ctx.close()
