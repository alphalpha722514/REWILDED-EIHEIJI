#!/usr/bin/env python3
"""AR-7：攻撃の途中で候補の切り替えを頼み、そのまま連打しても、1.5秒以内に切り替わるか（独立審査で見つかった不具合の再発防止）。直す前の部品（コミット 99645f4 の switch.js）では不合格になる事も確かめる。使い方：python3 -B tools/par-ar7/switchtest.py Z.table.gz Y.table.gz"""
import asyncio
from play import *
JS = """(()=>{ const [every,at,fresh]=%s; for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); P.atk=P.buffer=P.lastMv=null; P.st=100; for(let i=0;i<40;i++) __ar7Stage.tick(); __ar7Live.set(window.__ar7Table,window.__O); let k=0, asked=null, done=null, n3=[], prev=null; for(;k<600;k++){ P.st=100; if(k%%every===0) tryAttack('light',null); if(asked==null&&P.atk&&P.atk.id===at&&P.atk.t>.04){ asked=k; __ar7Switch.ask(()=>{ __ar7Live.set(window.__Y,window.__O); done=k; },'t'); } __ar7Stage.tick(); const a=P.atk; if(a&&a!==prev){ if(done!=null) n3.push(a.id); prev=a; } if(done!=null&&k>done+150) break; } return {asked,'切り替わるまで秒':done==null?null:+((done-asked)/60).toFixed(2),'その後の技':n3.slice(0,4)}; })()"""


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); bad = 0
        for lab, old in (('今の部品', False), ('直す前の部品', True)):
            async with game(b, 'switchtest', 'pc', note=lab) as page:
                if old: await ev(page, subprocess.run(['git', '-C', str(ROOT), 'show', '99645f4:tools/par-ar7/switch.js'], capture_output=True, text=True, check=True).stdout+'\n;0')
                await page.evaluate('([z,y])=>{window.__ar7Table=z;window.__Y=y}', [table(sys.argv[1]), table(sys.argv[2])]); await ev(page, "window.__O={hand:{torso:.12,arm:.1,head:.08,free:.12},ki15:'ar6',next:'all'};0"); ng = 0; n = 0
                for every in (6, 10, 15, 20):
                    for at in ('N1', 'N3'):
                        if old and at == 'N3': continue
                        r = await ev(page, JS % json.dumps([every, at, True])); t = r['切り替わるまで秒']; ok = r['asked'] is not None and t is not None and t <= 1.5 and len(r['その後の技']) > 0; ng += not ok; n += 1; print(' ', lab, f'{every}コマごとに連打・{at} の途中', 'ok' if ok else 'NG', json.dumps(r, ensure_ascii=False))
                print(lab, f'不合格 {ng}/{n}'); bad += ng if not old else (0 if ng else 1)
        await b.close(); print('合格' if not bad else '不合格'); sys.exit(bool(bad))

asyncio.run(main())
