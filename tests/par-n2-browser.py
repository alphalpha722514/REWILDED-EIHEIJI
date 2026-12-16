#!/usr/bin/env python3
"""PA-R Phase N2（2026-12-15）：第二段攻撃「返し」の研究の確かめ。画面のない Chromium（SwiftShader）。実機ではない。
使い方：source tools/qa/setup.sh; python3 tests/par-n2-browser.py
確かめること：
1. 本編（index.html）の既定は今の2段目のまま（PAR_N2 v:0・link 'A'）。研究の案は無断で採用していない。
2. 研究版 previews/par-n2/：既定は D 完成候補（v:1・link 'B'・fx:2）、保存のキーは eiheiji_parN2_ だけ、切り替えのボタン。
3. 研究版の各案（v 1〜3）で、1段目→2段目を早押し・遅押しした時：鉈は体の右手のまま（KI-02 の N2 の範囲）・鞘が跳ばない・
   2段目の当たりの判定（swingPts）とダメージ・始まる時刻・終わる時刻が、今の2段目（v:0）と同じ（性能を変えていない）。
4. つなぎ B は 1段目の connect（0.20秒）まで待って2段目へ（予約は捨てない）。つなぎ C は今と同じ時刻。どれも1段目・2段目の命中は1回ずつ。
5. 20Hz でも同じ（右手のまま・命中1回ずつ）。2段目の後は PA-R の構えへ戻る（右手）。ページエラー 0。
"""
import asyncio, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'par101'))
from gamepage import ARGS, start, ev, router
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
results = []


def check(ok, msg):
    if not ok:
        raise AssertionError(msg)
    results.append(msg); print('ok', msg, flush=True)


RUN = r"""((c)=>{
  const dt=1/c.hz; F11.hold=true; S.hitstop=0; S.slowmo=0; PAR_N2.v=c.v; PAR_N2.link=c.link; PAR_N2.connect=c.connect||.18; PAR_N2.snd=c.snd||0; PAR_N2.fx=c.fx??2;
  const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead');
  for(const o of enemies) if(o!==e&&o.mode==='duel'&&!o.removed){ o.x=P.x-30; setState(o,'stun'); o.stunT=999; }
  e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999; e.pk=0; if(e.h36){ e.h36.x=0; e.h36.z=0; }
  P.atk=null; P.buffer=null; P.dodge=null; P.st=100; P.lastMv=null; P.lastMvEnd=-9; P.stagger=0; joy.id=null; joy.x=0; joy.y=0; if(!window.__P0) window.__P0=[P.x,P.z]; P.x=__P0[0]; P.z=__P0[1]; P.vx=P.vz=0; P.facing=-Math.PI/2; // 毎回同じ所・同じ向きから
  const place=()=>{ e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; };
  place(); for(let i=0;i<60;i++){ f11Sim(1/60); place(); }
  let T=0; const log=[], dmg=damageEnemy; damageEnemy=function(en,d,...r){ if(en===e) log.push({id:P.atk?P.atk.id:null,d:+(+d).toFixed(3),T:+T.toFixed(4)}); return dmg.call(this,en,d,...r); };
  const seq=[], hands=new Set(), sw=[]; let shJump=0, last=null;
  try{
    tryAttack('light',P.facing); let pressed=false;
    for(let i=0;i<Math.round(1.3*c.hz);i++){
      if(!pressed&&T>=c.press-1e-9){ pressed=true; tryAttack('light',P.facing); }
      f11Sim(dt); T+=dt; place();
      const id=P.atk?P.atk.id:null; if(!seq.length||seq[seq.length-1][0]!==id) seq.push([id,+T.toFixed(4)]);
      if(P.atk) hands.add(weaponPivot.parent===pm.armL.userData.hand?'R':'L');
      if(P.atk&&P.atk.id==='N2'){ const s=swingPts(P.atk,P.atk.t); sw.push([+P.atk.t.toFixed(4),...s[1].toArray(),...s[2].toArray()].map(v=>+v.toFixed(3))); }
      if(typeof HOL!=='undefined'&&HOL.hip&&HOL.hip.visible){ HOL.hip.updateMatrixWorld(true); const p=new THREE.Vector3(); HOL.hip.getWorldPosition(p); pm.body.worldToLocal(p); if(last) shJump=Math.max(shJump,p.distanceTo(last)); last=p; }
    }
  } finally { damageEnemy=dmg; }
  const n2=seq.find(s=>s[0]==='N2'), k=n2?seq.indexOf(n2):-1;
  return {seq,hands:[...hands],log,n2start:n2?n2[1]:null,n2end:k>=0&&seq[k+1]?seq[k+1][1]:null,shJump:+shJump.toFixed(3),sw,par93:!!pm.par93,handEnd:weaponPivot.parent===pm.armL.userData.hand?'R':'L'};
})"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=os.environ.get('SHOP_CHROMIUM_SANDBOX') != '0', args=ARGS)
        # 1. 本編の既定
        ctx = await b.new_context(viewport={'width': 1280, 'height': 720})
        await ctx.route('**/*', router(ROOT)); pg = await ctx.new_page(); pg.set_default_timeout(600000)
        await pg.goto('http://game.local/index.html', timeout=600000)
        await pg.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'&&$('fatal').hidden\")")
        f = await ev(pg, "({v:PAR_N2.v,link:PAR_N2.link,fx:PAR_N2.fx,snd:PAR_N2.snd,keys:Object.keys(localStorage).filter(k=>/parN2/.test(k)).length})")
        check(f['v'] == 0 and f['link'] == 'A' and f['snd'] == 0, f'本編の既定は今の2段目のまま（研究の案は採用していない）{f}')
        await ctx.close()
        # 2. 研究版の既定と保存のキー
        ctx, pg, errs = await start(b, ROOT, 1280, 720, 'duel1', preview='par-n2')
        await pg.wait_for_function("window.__ev(\"!!document.getElementById('parN2V')\")")
        f = await ev(pg, "({v:PAR_N2.v,link:PAR_N2.link,fx:PAR_N2.fx,snd:PAR_N2.snd,gh:PAR_N2.gh,connect:PAR_N2.connect,keys:Object.keys(localStorage),lab:$('parN2V').textContent})")
        check(f['v'] == 4 and f['link'] == 'B' and f['fx'] == 2 and f['snd'] == 0 and f['gh'] == 2 and abs(f['connect'] - 0.18) < 1e-9, f"研究版の既定は改良した完成候補（A' 切り上げ・つなぎ B 0.18秒・返しの弧・打撃音は案C）{ {k: f[k] for k in ('v', 'link', 'fx', 'snd', 'gh', 'connect')} }")
        bad = [k for k in f['keys'] if k.startswith('eiheiji_') and not k.startswith('eiheiji_parN2_')]
        check(not bad, f'研究版の保存のキーは eiheiji_parN2_ だけ（本編・ほかの試遊版のセーブと混ざらない）{bad}')
        lab = await ev(pg, "(()=>{ const o=[]; for(let i=0;i<6;i++){ $('parN2V').click(); o.push(PAR_N2.v); } for(let i=0;i<3;i++){ $('parN2Link').click(); o.push(PAR_N2.link); } $('parN2Con').click(); o.push(PAR_N2.connect); $('parN2Snd').click(); o.push(PAR_N2.snd); $('parN2Gh').click(); o.push(PAR_N2.gh); $('parN2A').click(); o.push(PAR_N2.v,PAR_N2.link); $('parN2Prev').click(); o.push(PAR_N2.v,PAR_N2.link,PAR_N2.connect,PAR_N2.fx,PAR_N2.gh); $('parN2D').click(); o.push(PAR_N2.v,PAR_N2.link,PAR_N2.connect,PAR_N2.fx,PAR_N2.snd,PAR_N2.gh); return o; })()")
        check(lab == [5, 1, 0, 2, 3, 4, 'C', 'A', 'B', 0.2, 1, 0, 0, 'A', 1, 'B', 0.2, 3, 0, 4, 'B', 0.18, 2, 0, 2], f'切り替え：動き（改良候補→腰を大きく→前回 D→基準→B→C）・つなぎ A/B/C・待つ時刻・打撃音・1段目の弧の残し方・基準版・前回の候補 D（弧の残しなし）・改良した完成候補 {lab}')
        # 3〜5. 性能が同じ・右手のまま・鞘が跳ばない
        base = {}
        for hz in (60, 30, 20):
            for press in (0.10, 0.30):
                r0 = await pg.evaluate('(c)=>window.__ev(c)', f"({RUN})({json.dumps({'v': 0, 'link': 'A', 'hz': hz, 'press': press})})")
                base[(hz, press)] = r0
                check(r0['hands'] == ['R', 'L'] or set(r0['hands']) == {'R', 'L'}, f'{hz}Hz 押す {press}秒：今の2段目（v:0）は体の左手へ持ち替わる（KI-02 の記録どおり）{r0["hands"]}')
                for v in (1, 2, 3, 4, 5):
                    for link in ('A', 'C'):
                        r = await pg.evaluate('(c)=>window.__ev(c)', f"({RUN})({json.dumps({'v': v, 'link': link, 'hz': hz, 'press': press})})")
                        tag = f'{hz}Hz 押す {press}秒 v{v} つなぎ{link}'
                        check(r['hands'] == ['R'] and r['handEnd'] == 'R' and r['par93'], f'{tag}：鉈は体の右手のまま（持ち替えない）・終わりも右手の PA-R')
                        check(r['shJump'] < 0.05, f'{tag}：鞘が跳ばない（腰の局所で1コマ最大 {r["shJump"]}）')
                        check(r['n2start'] == r0['n2start'] and r['n2end'] == r0['n2end'], f'{tag}：2段目の始まりと終わりは今と同じ（{r["n2start"]}・{r["n2end"]}）')
                        check(r['sw'] == r0['sw'], f'{tag}：2段目の当たりの判定（刃元と刃先の通り道）は今と同じ（{len(r["sw"])}コマ）')
                        check(r['log'] == r0['log'] and [l['id'] for l in r['log']].count('N1') == 1 and [l['id'] for l in r['log']].count('N2') == 1,
                              f'{tag}：命中は1段目・2段目とも1回ずつ、ダメージと時刻も今と同じ {r["log"]}')
                rb = await pg.evaluate('(c)=>window.__ev(c)', f"({RUN})({json.dumps({'v': 4, 'link': 'B', 'hz': hz, 'press': press, 'connect': 0.18})})")
                ids = [l['id'] for l in rb['log']]
                check(ids.count('N1') == 1 and ids.count('N2') == 1 and rb['hands'] == ['R'], f'{hz}Hz 押す {press}秒 つなぎB：命中は1回ずつ・右手のまま {rb["log"]}')
                check(rb['n2start'] is not None and rb['n2start'] >= r0['n2start'] and rb['n2start'] - r0['n2start'] <= (0.18 - 0.16) + 0.05 + 2 / hz + 1e-6,
                      f'{hz}Hz 押す {press}秒 つなぎB：予約は捨てずに2段目へ（始まり {r0["n2start"]} → {rb["n2start"]}。遅れは connect−chain 0.02秒＋1段目の命中の停止 0.05秒＋2コマ以内）')
                check(rb['n2end'] - r0['n2end'] <= 0.034 + 1e-6, f'{hz}Hz 押す {press}秒 つなぎB：連続の終わりの遅れは 0.034秒以内（{r0["n2end"]} → {rb["n2end"]}）')
        # 6. 1段目の弧が2段目の始まりで消えない（前の攻撃の弧として本来の寿命で消える）・連続の後に演出が残らない・2段目の打撃音（研究の比べる案）
        g = await ev(pg, r"""(()=>{ PAR_N2.v=4; PAR_N2.link='B'; PAR_N2.connect=.18; PAR_N2.fx=2; PAR_N2.snd=0; F11.hold=true; S.hitstop=0;
          const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead'); e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999;
          P.x=__P0[0]; P.z=__P0[1]; P.facing=-Math.PI/2; P.atk=null; P.buffer=null; P.lastMv=null; P.lastMvEnd=-9; P.st=100;
          const pl=()=>{ e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; }; pl(); for(let i=0;i<60;i++){ f11Sim(1/60); pl(); }
          const calls={C:0,C2s:0,C2h:0}; const keep={}; for(const k of ['C','C2s','C2h']){ keep[k]=NATA_SND[k].hit; NATA_SND[k].hit=function(...a){ if(P.atk&&P.atk.id==='N2') calls[k]++; return keep[k].apply(this,a); }; }
          const out={gh:[],ang:[],ang1:[],end:null,calls:null};
          const ang=()=>+(2*Math.acos(Math.min(1,Math.abs(SLF.gh.mesh.quaternion.w)))*180/Math.PI).toFixed(1);
          PAR_N2.gh=1; tryAttack('light',P.facing); for(let i=0;i<50;i++){ if(i===6) tryAttack('light',P.facing); f11Sim(1/60); pl(); if(P.atk&&P.atk.id==='N2'&&SLF.gh.mesh.visible) out.ang1.push(ang()); }
          for(let i=0;i<40;i++){ f11Sim(1/60); pl(); } PAR_N2.gh=2; P.atk=null; P.buffer=null; P.lastMv=null; P.lastMvEnd=-9;
          try{ tryAttack('light',P.facing); for(let i=0;i<90;i++){ if(i===6) tryAttack('light',P.facing); f11Sim(1/60); pl(); if(P.atk&&P.atk.id==='N2'){ out.gh.push(SLF.gh&&SLF.gh.mesh.visible?1:0); if(SLF.gh.mesh.visible) out.ang.push(ang()); } }
            out.end={main:SLF.mesh.visible,xray:SLF.xray.visible,gh:SLF.gh.mesh.visible,ghx:SLF.gh.xray.visible,mark:SLF.acc.g.visible};
            PAR_N2.snd=1; P.atk=null; P.buffer=null; P.lastMv=null; for(let i=0;i<30;i++){ f11Sim(1/60); pl(); } tryAttack('light',P.facing); for(let i=0;i<60;i++){ if(i===6) tryAttack('light',P.facing); f11Sim(1/60); pl(); }
          } finally { for(const k of ['C','C2s','C2h']) NATA_SND[k].hit=keep[k]; PAR_N2.snd=0; }
          out.calls=calls; return out; })()""")
        check(g['gh'][:3] == [1, 1, 1] and 0 in g['gh'], f'1段目の弧は2段目の始まりに残り（前の攻撃の弧）、寿命で消える {g["gh"][:16]}')
        check(len(g['ang']) >= 3 and g['ang'][-1] > 20 and all(b >= a for a, b in zip(g['ang'], g['ang'][1:])) and g['ang'][-1] <= 55.01, f'改良（gh 2）：1段目の弧は1段目の振りの向きへ流れながら消える（回った角度。55°以内で増え続ける）{g["ang"]}')
        check(g['ang1'] and max(g['ang1']) < 0.01, f'前の版（gh 1）：1段目の弧は止めたまま消える {g["ang1"]}')
        check(not any(g['end'].values()), f'連続の後に斬撃・前の弧・命中の印が残らない {g["end"]}')
        check(g['calls']['C'] >= 1 and g['calls']['C2s'] >= 1 and g['calls']['C2h'] == 0, f'2段目の打撃音：既定は案C、比べる案（短く鋭い）に切り替わる（呼び出しの数。音そのものは試聴していない）{g["calls"]}')
        check(not errs, f'ページエラー 0 {errs[:2]}')
        await ctx.close(); await b.close()
    print(f'合格 第二段攻撃の研究（{len(results)}項目。画面のない Chromium・実機ではない）')

asyncio.run(main())
