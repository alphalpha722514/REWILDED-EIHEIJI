#!/usr/bin/env python3
"""MU-2A 音楽の研究ページを作る。
使い方：python3 tools/par-mu2a/build.py [音源の入ったフォルダ]
  フォルダ（MU2_音源マニフェスト.json と assets/）を渡すと、9曲を照合して previews/par-mu2a/audio/ へそのまま写す。
  渡さなければ、すでにある previews/par-mu2a/audio/ を照合して使う。
旧BGM は、本編 index.html から、その部分の行だけをそのまま抜き出して使う（書き写しではない）。本編は読むだけ。"""
import hashlib, json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from tracks import tracks
OUT = os.path.join(ROOT, 'previews', 'par-mu2a')
INDEX_SHA = '5bccb9230d42'
rd = lambda p: open(p, encoding='utf-8').read()
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

def old_bgm():
    """本編の旧BGM（SONGS・f31Pattern・f31Freq・f31Note・f31Sched の曲の部分・f31SetScene）を抜き出す。"""
    p = os.path.join(ROOT, 'index.html'); assert sha(p).startswith(INDEX_SHA), '本編が想定と違う'
    s = rd(p)
    def cut(a, b, inc=True):
        assert s.count(a) == 1, (a, s.count(a)); i = s.index(a); j = s.index(b, i); return s[i:j + (len(b) if inc else 0)]
    songs = cut('const PENTA=[0,2,4,7,9];', '\nfunction f31AudioStart(){', False)
    note = cut('function f31Note(dest,f,t,d,wave,v){', '\nfunction f31Sched(){', False)
    sched = cut('function f31Sched(){ if(!AC||!AU.ok) return;', 'if(sc.off&&now>sc.off){ sc.on=false; sc.off=0; } }')
    scene = cut('function f31SetScene(k){ if(!AU.ok||AU.cur===k) return;', '\nfunction f31WindLevel(){', False)
    vol = float(re.search(r"const SND=\{se:true,bgm:true,amb:true,car:true,bgmVol:([0-9.]+),", s).group(1))
    parts = dict(songs=songs, note=note, sched=sched, scene=scene)
    code = f'''// 旧BGM：本編 index.html から抜き出した行（build.py が作る。手で書き換えない）
function mu2Old({{ctx,out}}){{ const AC=ctx, clamp=(v,a,b)=>Math.max(a,Math.min(b,v)), SND={{bgm:true,bgmVol:{vol}}}; let AU={{ok:false,bgm:null,scenes:{{}},cur:null,timer:null}};
{songs}
{note}
{sched} }}
{scene}
  return {{ get on(){{ return AU.ok; }}, get cur(){{ return AU.cur; }}, SONGS,
    start(){{ if(AU.ok) return; AU={{ok:true,bgm:AC.createGain(),scenes:{{}},cur:null,timer:null}}; AU.bgm.gain.value=SND.bgmVol; AU.bgm.connect(out);
      for(const k in SONGS){{ const g=AC.createGain(); g.gain.value=0; g.connect(AU.bgm); AU.scenes[k]={{g,step:0,next:0,on:false,mel:f31Pattern(SONGS[k]),off:0}}; }} AU.timer=setInterval(f31Sched,100); }},
    scene(k){{ f31SetScene(k); }},
    stop(d=0.6){{ if(!AU.ok) return; const a=AU,t=AC.currentTime; AU={{ok:false,bgm:null,scenes:{{}},cur:null,timer:null}}; clearInterval(a.timer); a.bgm.gain.cancelScheduledValues(t); a.bgm.gain.setValueAtTime(a.bgm.gain.value,t); a.bgm.gain.linearRampToValueAtTime(0,t+d); setTimeout(()=>a.bgm.disconnect(),(d+0.1)*1000); }} }}; }}'''
    return code, {k: hashlib.sha256(v.encode()).hexdigest()[:16] for k, v in parts.items()}

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else None
    man = os.path.join(HERE, 'manifest.json')
    if src:
        shutil.copyfile(os.path.join(src, 'MU2_音源マニフェスト.json'), man)
    tr = tracks(man); os.makedirs(os.path.join(OUT, 'audio'), exist_ok=True)
    for t in tr.values():
        dst = os.path.join(OUT, 'audio', t['file'])
        if src:
            a = os.path.join(src, 'assets', t['file']); assert sha(a) == t['sha'], a
            if not os.path.exists(dst): shutil.copyfile(a, dst)
        assert sha(dst) == t['sha'] and os.path.getsize(dst) == t['bytes'], dst
    old, parts = old_bgm()
    level = json.loads(rd(os.path.join(HERE, 'levels.json')))
    data = json.dumps(dict(tracks=tr, level=level), ensure_ascii=False, separators=(',', ':'))
    h = rd(os.path.join(HERE, 'page.html'))
    js = '\n'.join(['const MU2_DATA=' + data + ';'] + [re.sub(r"\nif\(typeof module!=='undefined'\).*\n?$", '\n', rd(os.path.join(HERE, f))) for f in ('engine.js', 'director.js')] + [old, rd(os.path.join(HERE, 'app.js'))])
    assert '</script' not in js
    h = h.replace('/*CSS*/', rd(os.path.join(HERE, 'page.css'))).replace('/*JS*/', js)
    p = os.path.join(OUT, 'index.html'); open(p, 'w', encoding='utf-8').write(h)
    print(json.dumps(dict(html=sha(p), bytes=os.path.getsize(p), old=parts), ensure_ascii=False))

if __name__ == '__main__':
    main()
