#!/usr/bin/env python3
"""PA-R Phase N2（2026-12-15）：1段目→2段目の入力の受付とつなぎ方（PAR_N2.link）の比較。QA 専用で本編に入れない。
画面のない Chromium（SwiftShader）。ゲームの時計を止め、1コマずつ f11Sim で進める（20・30・60Hz）。実機ではない。
使い方：source tools/qa/setup.sh; python3 tools/par101/n2link.py <作業ツリー> <出力の JSON>
環境変数：N2L_V（PAR_N2.v。既定 1）・N2L_LINKS（既定 A,B,C）・N2L_HZ（既定 60,30,20）
入力の型（押した時刻は1段目を押してからの秒）：
  fast   0.02 秒（いちばん早い）／ normal 0.10 ／ chain 0.16（受付の時刻ちょうど）／ late 0.30 ／ after 0.42（1段目の後 0.06 秒）
  mash   0.033 秒ごとに 0.6 秒まで押し続ける（連打。3段目へも進む）／ hold2 0.10 と 0.12 に2回
各組で、空振り（敵 6m 先）と命中（敵 1.9m）の両方。
記録：2段目が始まった時刻・1段目と2段目の命中の回数（ダメージの呼び出し。同じ振りで2回当たらないか）・2段目の終わり・持ち手（R/L）。
"""
import asyncio, json, os, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from gamepage import ARGS, start, ev
from playwright.async_api import async_playwright

ROOT = sys.argv[1]; OUT = sys.argv[2]
V = int(os.environ.get('N2L_V', '1'))
LINKS = os.environ.get('N2L_LINKS', 'A,B,C').split(',')
CONNECTS = [float(x) for x in os.environ.get('N2L_CONNECT', '0.20').split(',')]  # 2026-12-15（N2-R）：つなぎ B の待つ時刻の比較
HZS = [int(x) for x in os.environ.get('N2L_HZ', '60,30,20').split(',')]
PRESS = {'fast': [0.02], 'normal': [0.10], 'chain': [0.16], 'late': [0.30], 'after': [0.42], 'hold2': [0.10, 0.12],
         'mash': [round(0.033 * i, 3) for i in range(1, 19)]}

RUN = r"""((c)=>{
  const dt=1/c.hz; F11.hold=true; S.hitstop=0; S.slowmo=0; PAR_N2.v=c.v; PAR_N2.link=c.link; PAR_N2.connect=c.connect||.20;
  const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead');
  for(const o of enemies) if(o!==e&&o.mode==='duel'&&!o.removed){ o.x=P.x-30; setState(o,'stun'); o.stunT=999; }
  e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999; e.pk=0; if(e.h36){ e.h36.x=0; e.h36.z=0; }
  P.atk=null; P.buffer=null; P.dodge=null; P.st=100; P.lastMv=null; P.lastMvEnd=-9; P.stagger=0; joy.id=null; joy.x=0; joy.y=0;
  const place=()=>{ const d=c.miss?6:1.9; e.x=P.x+Math.sin(P.facing)*d; e.z=P.z+Math.cos(P.facing)*d; };
  place(); for(let i=0;i<40;i++){ f11Sim(1/60); place(); }
  const log=[]; const dmg=damageEnemy; damageEnemy=function(en,...r){ if(en===e) log.push({t:+T.toFixed(4),id:P.atk?P.atk.id:null,at:P.atk?+P.atk.t.toFixed(4):null}); return dmg.call(this,en,...r); };
  let T=0; const seq=[], hands=[];
  try{
    tryAttack('light',P.facing); const presses=c.press.slice();
    for(let i=0;i<Math.round(1.4*c.hz);i++){
      while(presses.length&&T>=presses[0]-1e-9){ presses.shift(); tryAttack('light',P.facing); }
      f11Sim(dt); T+=dt; if(!c.miss) place();
      const id=P.atk?P.atk.id:null; if(!seq.length||seq[seq.length-1][0]!==id) seq.push([id,+T.toFixed(4),P.atk?+P.atk.t.toFixed(4):null]);
      const s=pm.par93, hand=weaponPivot.parent===pm.armL.userData.hand?'R':'L'; if(P.atk&&(!hands.length||hands[hands.length-1]!==hand)) hands.push(hand);
    }
  } finally { damageEnemy=dmg; }
  return {seq,log,hands};
})"""


async def main():
    out = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=ARGS)
        ctx, pg, errs = await start(b, ROOT, 960, 540, 'duel1')
        for link in LINKS:
          for connect in (CONNECTS if link == 'B' else [0.20]):
            for hz in HZS:
                for name, press in PRESS.items():
                    for miss in (False, True):
                        c = {'v': V, 'link': link, 'hz': hz, 'press': press, 'miss': miss, 'connect': connect}
                        r = await pg.evaluate('(c)=>window.__ev(c)', f"({RUN})({json.dumps(c)})")
                        seq = r['seq']; n2 = next((s for s in seq if s[0] == 'N2'), None)
                        n1hits = [l for l in r['log'] if l['id'] == 'N1']; n2hits = [l for l in r['log'] if l['id'] == 'N2']
                        endN2 = None
                        if n2:
                            k = seq.index(n2)
                            endN2 = seq[k + 1][1] if k + 1 < len(seq) else None
                        row = {'link': link, 'connect': connect, 'hz': hz, 'input': name, 'miss': miss, 'n2start': n2[1] if n2 else None,
                               'n1hits': len(n1hits), 'n2hits': len(n2hits), 'n1hitAt': [l['at'] for l in n1hits], 'n2end': endN2,
                               'seq': seq, 'hands': r['hands']}
                        out.append(row)
                        print('[n2link]', json.dumps({k: row[k] for k in ('link', 'connect', 'hz', 'input', 'miss', 'n2start', 'n1hits', 'n2hits', 'n1hitAt', 'n2end', 'hands')}, ensure_ascii=False), flush=True)
        if errs:
            print('[n2link] page errors', errs[:3], flush=True)
        await ctx.close(); await b.close()
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=0)

asyncio.run(main())
