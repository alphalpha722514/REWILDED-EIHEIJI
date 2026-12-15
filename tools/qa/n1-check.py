#!/usr/bin/env python3
"""通常攻撃1段目（N1）の「移動からのつなぎ」と「見た目の鉈と判定の三次元の差」を、実際のゲーム（画面のない Chromium）で測る（2026-12-11、第96回の検証。QA 専用）。
使い方：source tools/qa/setup.sh; python3 tools/qa/n1-check.py <作業ツリー> <出力の JSON> [Hz の並び（既定 60,30,20）]
- 入る前の状態：idle（普段の待機・敵は遠い）・guard（構え・正面 1.9m）・walk（歩き、スティック 0.25・敵は遠い）・run（走り、一杯）・
  cwalk（警戒歩行、敵は体の右 3m を付いて来る）・crun（戦闘走行）。歩き・走りは周期の違う8か所（歩き出しから 1/8 周期ずつずらす）で押す。
- 毎コマ：鉈を持つ手（見た目の鉈の握りに近い手：R=体の右・L=体の左）・鞘の体に対する位置の跳び・足裏の高さと接地中のずれ・表示の面の貫通（mesh-check.js）・
  見た目の刃（武器の模型の刃の点の刃元と刃先）と判定（swingPts の刃元と刃先）の差を、主人公の向きで前後・左右（体の右が＋）・上下に分けて。
- ゲームの時計は止めて、1コマ（1/Hz 秒）ずつ f11Sim で進める（20・30・60 コマ相当）。
- 2026-12-14：N1C_RICH=1 で、関節の角度・通常カメラに映した肩・肘・手首・部位の位置（速度は後で差を取る）・肘の3次元と画面の角度・画面の中の主人公と敵の重なり・ダメージの数字と体力の帯・歩きの足と走りの位相・カメラも残す（tools/par101/probe-summary.py で集計）。
"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUTJ = Path(sys.argv[2])
HZS = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '60,30,20').split(',')]
cap = (Path(__file__).with_name('pose-capture.py')).read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]

HELP = r"""(()=>{
const V=()=>new THREE.Vector3();
const base=window.__base||(window.__base=[P.x,P.z]);
function frameOf(){ const f=P.facing; return {fx:Math.sin(f),fz:Math.cos(f),rx:-Math.cos(f),rz:Math.sin(f)}; } // 体の右＝(-cos,sin)（骨の −x 側。left-right.md）
function rel(p,o,F){ const dx=p.x-o.x,dz=p.z-o.z; return [+(dx*F.fx+dz*F.fz).toFixed(4),+(dx*F.rx+dz*F.rz).toFixed(4),+(p.y-o.y).toFixed(4)]; }
function bladeEnds(){ const m=weaponMesh; if(!m||!m.visible) return null; m.updateMatrixWorld(true); const inv=new THREE.Matrix4().copy(m.matrixWorld).invert(), w=V(), l=V(); let tip=null,tipY=1e9,root=null,rootY=-1e9;
  m.traverse(o=>{ if(!o.isMesh||!o.visible) return; const A=o.geometry.attributes.position; const st=Math.max(1,Math.floor(A.count/1500)); for(let i=0;i<A.count;i+=st){ w.fromBufferAttribute(A,i).applyMatrix4(o.matrixWorld); l.copy(w).applyMatrix4(inv); if(l.y<-0.25){ if(l.y<tipY){ tipY=l.y; tip=w.clone(); } if(l.y>rootY){ rootY=l.y; root=w.clone(); } } } });
  return tip&&root?{tip,root}:null; }
function handOf(){ const m=weaponMesh; if(!m||!m.visible) return null; const g=V(); m.getWorldPosition(g); const hR=V(), hL=V(); pm.armL.userData.hand.getWorldPosition(hR); pm.armR.userData.hand.getWorldPosition(hL); const dR=g.distanceTo(hR), dL=g.distanceTo(hL); return [dR<dL?'R':'L',+Math.min(dR,dL).toFixed(3)]; }
function sheathRel(){ const h=(typeof HOL!=='undefined'&&HOL.hip&&HOL.hip.visible)?(HOL.sheath&&HOL.sheath.visible?HOL.sheath:HOL.hipBox):null; if(!h) return null; const p=V(); h.getWorldPosition(p); pm.body.worldToLocal(p); return [p.x,p.y,p.z]; } // 2026-12-11：腰の骨（body）の局所で（体のひねりに付いて動くのは跳びと数えない）
function soles(){ const out=[]; for(const [i,n] of [[0,'footL'],[1,'footR']]){ const f=pm.legs[i].getObjectByName(n); if(!f){ out.push(null); continue; } const h=V().set(0,-.087,-.07), t=V().set(0,-.087,.17); f.localToWorld(h); f.localToWorld(t); out.push([+h.x.toFixed(4),+h.z.toFixed(4),+(h.y-groundH(h.x,h.z)).toFixed(4),+t.x.toFixed(4),+t.z.toFixed(4),+(t.y-groundH(t.x,t.z)).toFixed(4)]); } return out; }
// 2026-12-14（PA-R Phase 1-A：戦闘の共通の検証）：N1C_RICH=1 の時だけ、毎コマ updateCamera・updateLabels も進め、次を足す（ほかの記録は変えない）。
// pos：各部位（肩・肘・手首の左右、骨盤＝body、胸、頭、刃先）の位置（主人公の向きで前後・体の右・上下）／scr：通常カメラに映した位置（−1〜1）／
// ang：骨の局所の回り（度）／elb：肘の角度（3次元 R3・L3 と、画面に映した R2・L2。R＝体の右＝鉈の腕）／box：画面の中の主人公（関節と足と刃先）と敵の囲み・重なり（敵の囲みの何割が主人公に重なるか）／
// lab：表示中のダメージの数字と体力の帯の数／sup：歩きの足（PA-R の step：どちらの足が動いているか i と進み u）と走りの位相／cam：カメラの位置（主人公から）
function richOf(){ const F=frameOf(), o={x:P.x,y:groundH(P.x,P.z),z:P.z}, W=n=>{ const v=V(); n.getWorldPosition(v); return v; };
  const J={shR:W(pm.armL),elR:W(pm.armL.userData.fore),wrR:W(pm.armL.userData.hand),shL:W(pm.armR),elL:W(pm.armR.userData.fore),wrL:W(pm.armR.userData.hand),pel:W(pm.body),chest:W(pm.chest),head:W(pm.head)};
  const ft=soles(); const b=bladeEnds(); if(b) J.tip=b.tip;
  const pos={}, scr={}; for(const [k,v] of Object.entries(J)){ pos[k]=rel(v,o,F); const q=v.clone().project(camera); scr[k]=[+q.x.toFixed(4),+q.y.toFixed(4)]; }
  const ang={}; for(const [k,n] of [['armR',pm.armL],['foreR',pm.armL.userData.fore],['handR',pm.armL.userData.hand],['armL',pm.armR],['foreL',pm.armR.userData.fore],['handL',pm.armR.userData.hand],['chest',pm.chest],['head',pm.head],['body',pm.body]]) ang[k]=[n.rotation.x,n.rotation.y,n.rotation.z].map(a=>+(a*180/Math.PI).toFixed(1));
  const a3=(a,b,c)=>+(a.clone().sub(b).angleTo(c.clone().sub(b))*180/Math.PI).toFixed(1), asp=innerWidth/innerHeight;
  const a2=(a,b,c)=>{ const u=[(a[0]-b[0])*asp,a[1]-b[1]], w=[(c[0]-b[0])*asp,c[1]-b[1]], d=Math.hypot(...u)*Math.hypot(...w)||1; return +(Math.acos(Math.max(-1,Math.min(1,(u[0]*w[0]+u[1]*w[1])/d)))*180/Math.PI).toFixed(1); };
  const elb={R3:a3(J.shR,J.elR,J.wrR),L3:a3(J.shL,J.elL,J.wrL),R2:a2(scr.shR,scr.elR,scr.wrR),L2:a2(scr.shL,scr.elL,scr.wrL)};
  const hb=[1,1,-1,-1]; const add=(q)=>{ hb[0]=Math.min(hb[0],q[0]); hb[1]=Math.min(hb[1],q[1]); hb[2]=Math.max(hb[2],q[0]); hb[3]=Math.max(hb[3],q[1]); };
  for(const k in scr) add(scr[k]); for(const f of ft) if(f){ add([...new THREE.Vector3(f[0],groundH(f[0],f[1])+.02,f[1]).project(camera).toArray().slice(0,2)]); }
  const hd=J.head.clone(); hd.y+=.25; add(hd.project(camera).toArray().slice(0,2));
  let box=null; const e=window.__foe; if(e&&e.m&&e.m.g&&dist(e.x,e.z,P.x,P.z)<8){ const bb=new THREE.Box3().setFromObject(e.m.g), fb=[1,1,-1,-1];
    for(const x of [bb.min.x,bb.max.x]) for(const y of [bb.min.y,bb.max.y]) for(const z of [bb.min.z,bb.max.z]){ const q=new THREE.Vector3(x,y,z).project(camera); fb[0]=Math.min(fb[0],q.x); fb[1]=Math.min(fb[1],q.y); fb[2]=Math.max(fb[2],q.x); fb[3]=Math.max(fb[3],q.y); }
    const ix=Math.max(0,Math.min(hb[2],fb[2])-Math.max(hb[0],fb[0])), iy=Math.max(0,Math.min(hb[3],fb[3])-Math.max(hb[1],fb[1])), fa=Math.max(1e-6,(fb[2]-fb[0])*(fb[3]-fb[1]));
    box={hero:hb.map(v=>+v.toFixed(3)),foe:fb.map(v=>+v.toFixed(3)),ovl:+(ix*iy/fa).toFixed(3)}; }
  const s=pm.par93; const sup=s?{step:s.step?[s.step.i,+(+s.step.u||0).toFixed(3)]:null,runPh:s.run?+(+s.run.phase||0).toFixed(3):null,runW:s.run?+s.run.w.toFixed(3):null}:null;
  const c=camera.position; const lab={dmg:floats.filter(f=>f.d.style.display!=='none').map(f=>f.d.textContent),hp:hpBars.filter(b=>b.style.display==='block').length};
  return {pos,scr,ang,elb,box,lab,sup,cam:rel(c,o,F)}; }
const H={
 reset(){ joy.id=null; joy.x=0; joy.y=0; P.atk=null; P.buffer=null; P.dodge=null; P.dodgeCD=0; P.dbuf=0; P.stagger=0; P.st=STAM.max; P.lvx48=0; P.lvz48=0; P.lastMv=null; P.lastMvEnd=-9; S.hitstop=0;
   P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; setCam(P.facing); window.__foeOff=null; const e=window.__foe; setState(e,'stun'); e.stunT=99; e.hp=e.maxHp; e.x=P.x+Math.sin(P.facing)*40; e.z=P.z+Math.cos(P.facing)*40; },
 run(entry,lead,hz){ H.reset(); const dt=1/hz, e=window.__foe, step=()=>{ if(window.__foeOff){ e.x=P.x+window.__foeOff[0]; e.z=P.z+window.__foeOff[1]; } f11Sim(dt); if(window.__rich){ (window.__uc||updateCamera)(Math.min(dt,0.05)); (window.__ul||updateLabels)(dt); } };
   for(let i=0;i<Math.round(1.2*hz);i++) step(); // 落ち着かせる
   const near=()=>{ e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; e.rot=P.facing+Math.PI; window.__foeOff=null; };
   const side=()=>{ e.x=P.x-Math.cos(P.facing)*3; e.z=P.z+Math.sin(P.facing)*3; window.__foeOff=[e.x-P.x,e.z-P.z]; };
   const stick={idle:0,guard:0,walk:-.25,run:-1,cwalk:-.25,crun:-1}[entry];
   if(entry==='guard') near(); if(entry==='cwalk'||entry==='crun') side();
   if(stick){ joy.id=99; joy.x=0; joy.y=stick; }
   for(let i=0;i<Math.round(lead*hz);i++) step();
   // 押す直前に、正面 1.9m に敵を置く（命中を見るため。歩き・走りはそのまま押す）
   if(entry!=='idle'){ const keep=window.__foeOff; near(); window.__foeOff=null; }
   const rows=[]; const rec=(tag)=>{ pm.g.updateMatrixWorld(true); if(typeof weaponRig!=='undefined') weaponRig.updateMatrixWorld(true); if(typeof HOL!=='undefined'&&HOL.hip) HOL.hip.updateMatrixWorld(true); const F=frameOf(); const r={tag,t:P.atk?+P.atk.t.toFixed(4):null,id:P.atk?P.atk.id:null,P:[+P.x.toFixed(4),+P.z.toFixed(4)],hand:handOf(),sheath:sheathRel(),soles:soles()};
     const b=bladeEnds(); if(P.atk&&b){ const s=swingPts(P.atk,P.atk.t); const o={x:P.x,y:groundH(P.x,P.z),z:P.z}; r.vis=[rel(b.root,o,F),rel(b.tip,o,F)]; r.hit=[rel(s[1],o,F),rel(s[2],o,F)]; r.inWin=P.atk.t>=P.atk.a0&&P.atk.t<=P.atk.a1; }
     if(window.__meshCheck){ const m=window.__meshCheck(); const o={}; for(const [k,v] of Object.entries(m)) if(v&&typeof v==='object'&&v.d>0) o[k]=v.d; r.mesh=o; } if(window.__rich) r.rich=richOf(); rows.push(r); };
   rec('pre'); if(window.__n1prep){ H._st={step,rec,rows,hz,n:0}; return rows; } tryAttack('light',P.facing); joy.id=null; joy.x=0; joy.y=0;
   let n=0; const cmb=(window.__combo||[]).map(c=>({t:c[0],k:c[1],done:0})); // 2026-12-15（N2 以降の調査）：N1C_COMBO で、押した後 t 秒に次の入力（light／heavy／dodge）を足す
   while(n<Math.round((window.__n1after||0.6)*hz)){ for(const c of cmb) if(!c.done&&n/hz>=c.t-1e-9){ c.done=1; if(c.k==='dodge') tryDodge(); else tryAttack(c.k,P.facing); } step(); n++; rec(P.atk?'atk':'after'); } // 2026-12-13：N1C_AFTER で攻撃の後の長さ（秒）を延ばせる（空いた手の戻りの確かめ）
   return rows; },
};
// 画面を撮る時：window.__n1prep=1 で run を押す直前で止め、press()・tick() で1コマずつ進める
H.press=()=>{ tryAttack('light',P.facing); joy.id=null; joy.x=0; joy.y=0; H._st.k=0; H._st.cmb=(window.__combo||[]).map(c=>({t:c[0],k:c[1],done:0})); return 0; };
H.tick=()=>{ const c=H._st; if(c.cmb){ for(const q of c.cmb) if(!q.done&&(c.k||0)/c.hz>=q.t-1e-9){ q.done=1; if(q.k==='dodge') tryDodge(); else tryAttack(q.k,P.facing); } c.k=(c.k||0)+1; } c.step(); c.n++; c.rec(P.atk?'atk':'after'); return c.n; }; // 2026-12-15：撮る時も N1C_COMBO の入力を足す
window.__n1c=H; return 0; })()"""


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'):
            return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc != 'game.local':
            return await request.abort()
        file = (ROOT / url.path.lstrip('/')).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file():
            return await request.fulfill(status=404, body='')
        if file.suffix == '.html':
            html = file.read_text(encoding='utf-8'); anchor = 'function updateNPCs(dt){'
            return await request.fulfill(body=html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor), content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))

    ev = lambda pg, s: pg.evaluate('(s)=>window.__ev(s)', s)
    out = {}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await browser.new_context(viewport={'width': int(os.environ.get('N1C_W', '960')), 'height': int(os.environ.get('N1C_H', '540'))}, has_touch=os.environ.get('N1C_TOUCH') == '1', is_mobile=os.environ.get('N1C_TOUCH') == '1')
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(900000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=600000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0")
        await ev(page, SETUP)
        await ev(page, (Path(__file__).with_name('mesh-check.js')).read_text(encoding='utf-8') + "; 0")
        await ev(page, HELP)
        if os.environ.get('N1C_TOUCH') == '1': await ev(page, 'touchMode=true; 0')
        if os.environ.get('N1C_RICH') == '1': await ev(page, 'window.__rich=1; window.__uc=updateCamera; window.__ul=updateLabels; updateCamera=()=>{}; updateLabels=()=>{}; 0')  # 2026-12-14：カメラとダメージの数字・体力の帯も、ゲームの時計（1コマずつ）で進める（実際のコマの時間で数字が早く消えないように）
        if os.environ.get('N1C_COMBO'): await ev(page, f"window.__combo={os.environ['N1C_COMBO']}; 0")  # 2026-12-15：例 [[0.16,'light']]
        if os.environ.get('N1C_AFTER'): await ev(page, f"window.__n1after={float(os.environ['N1C_AFTER'])}; 0")
        if os.environ.get('N1C_CFG'): await ev(page, os.environ['N1C_CFG'] + '; 0')  # 例：PAR_HITPHASE.on=true（比較の版を選ぶ）
        # 歩き・走りの1周期（秒）：歩き 約0.66秒・走り 約0.46秒（第98回の測り）。8か所にずらす
        cyc = {'walk': 0.66, 'cwalk': 0.66, 'run': 0.46, 'crun': 0.46}
        for hz in HZS:
            for entry in ['idle', 'guard', 'walk', 'run', 'cwalk', 'crun']:
                leads = [0.0] if entry in ('idle', 'guard') else [0.9 + cyc[entry] * k / 8 for k in range(8)]
                if entry == 'guard': leads = [1.0]
                for k, lead in enumerate(leads):
                    key = f'{hz}:{entry}:{k}'
                    only = os.environ.get('N1C_ONLY')
                    if only and key not in only.split(','): continue
                    shots = os.environ.get('N1C_SHOTS')
                    if shots:  # 画面を1コマずつ撮る（等速の動画用。押す前 0.5秒から）
                        d = Path(shots) / key.replace(':', '-'); d.mkdir(parents=True, exist_ok=True)
                        pre_n = round(0.5 * hz) if lead >= 0.5 else 0
                        await ev(page, "window.__n1prep=1; 0")
                        await ev(page, f"__n1c.run('{entry}',{lead - pre_n / hz},{hz})")
                        await ev(page, "window.__n1prep=0; 0")
                        if entry == 'guard' or entry == 'idle': pass
                        for q in range(pre_n):
                            await ev(page, "__n1c.tick()"); await page.screenshot(path=str(d / f'{q:03d}.png'))
                        await ev(page, "__n1c.press()")
                        for q in range(round(float(os.environ.get('N1C_AFTER', '0.6')) * hz)):  # 2026-12-15：N1C_AFTER で撮る長さも
                            await ev(page, "__n1c.tick()"); await page.screenshot(path=str(d / f'{pre_n + q:03d}.png'))
                        continue
                    rows = await ev(page, f"__n1c.run('{entry}',{lead},{hz})")
                    out[f'{hz}:{entry}:{k}'] = rows
            print('[n1-check]', hz, 'Hz', flush=True)
        await browser.close()
    # 集計
    summ = {}
    for key, rows in out.items():
        hands = sorted({(r['hand'] or ['-'])[0] for r in rows})
        sh = [r['sheath'] for r in rows if r['sheath']]
        shjump = max((sum((a - b) ** 2 for a, b in zip(sh[i], sh[i - 1])) ** .5 for i in range(1, len(sh))), default=0)
        mesh = {}
        for r in rows:
            for k, v in (r.get('mesh') or {}).items():
                if k == 'sheath_gap': continue
                mesh[k] = max(mesh.get(k, 0), v)
        # 両足が浮く（足裏の踵か爪先のどちらかが 2cm 以内を接地）コマ
        air = sum(1 for r in rows if r['tag'] == 'atk' and all(s and min(s[2], s[5]) > 0.02 for s in r['soles']))
        sink = min((min(s[2], s[5]) for r in rows for s in r['soles'] if s), default=0)
        # 接地中のずれ（同じ足が続けて接地している間の踵の水平の動きの最大）
        slip = 0
        for i in range(1, len(rows)):
            for f in range(2):
                a, b = rows[i - 1]['soles'][f], rows[i]['soles'][f]
                if a and b and min(a[2], a[5]) < 0.02 and min(b[2], b[5]) < 0.02:
                    slip = max(slip, ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5)
        win = [r for r in rows if r.get('inWin')]
        gap = None
        if win:
            gap = {'tip_fwd_lat_up_max_abs': [round(max(abs(r['vis'][1][j] - r['hit'][1][j]) for r in win), 3) for j in range(3)],
                   'root_fwd_lat_up_max_abs': [round(max(abs(r['vis'][0][j] - r['hit'][0][j]) for r in win), 3) for j in range(3)]}
        summ[key] = {'hands': hands, 'sheath_jump_m': round(shjump, 3), 'mesh_max': mesh, 'both_feet_air_frames': air, 'sole_min_m': round(sink, 3), 'support_slip_m_per_frame': round(slip, 3), 'blade_vs_hit': gap}
    OUTJ.write_text(json.dumps({'summary': summ, 'raw': out}, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({k: v for k, v in list(summ.items())[:12]}, ensure_ascii=False, indent=0))

asyncio.run(main())
