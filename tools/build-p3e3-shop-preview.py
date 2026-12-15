#!/usr/bin/env python3
"""よろず屋・独自UI・集会所の検収用HTMLを、確認済みの本編から生成する。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent.parent
REF = 'b8086b1013ae354446d57a6faa76822872be5d01'
BLOB = '1e53254dd7f39b28f06e8dd2cafc48c4f6948c0d'
SEARCH_REF = '6ece987968e4405e91358591301b0874ece3f1a7'
SEARCH_BLOB = 'e60e3d0c497644e56ebe1d731e40d6fe968b8984'
BAG_REF = '31a6e857a0d46e6ddd57c755f893ce9cd8bf6444'
BAG_BLOB = '600d7729bc7068ad8560a1d9ed174d8dc2f51503'
ANIM_REF = 'ca7eeebf844e67a7ef6d725fb972d9e16f81de37'
ANIM_BLOB = '3d61c573a1df65c9e852422f3b22c314103d046d'
EQUIP_REF = '069f93f3c28118cd87f46c590617663becceab1f'
EQUIP_BLOB = '73cc59f38b549c07734c061cf8bc4f2ee4afe63b'
INTEGRATED_REF = 'a4a2d38f957c158a40257a42a6499bb97302def6'
INTEGRATED_BLOB = 'dceaa93c840e2465050ae9d9e71540ad4ab5f989'
HALL_REF = '84eabe57507bd9617f30a7f7db1e32e036612af2'
HALL_BLOB = '88a6ccc44d26b19b54ca56b614ff19a5972ffd99'
SURVIVOR_REF = '01c314212878156db91252c30ecee2ca6ba73b02'
SURVIVOR_BLOB = '45e4a6d9f214d8b431b1ed8bc518dec2e393c596'
BASE_REF = '2478d228fef698f3a29795945c9d21a01ac637a8'
BASE_BLOB = 'e6ed471b40b9baadca5b2feb6b96cb8745872e38'
WORLD_REF = '759c69bfb70c053f8c918ecf6541509b66f5fdef'
WORLD_BLOB = '9f44e8069523aa6c9133a414ead53f51661a20d4'
DEFENSE_REF = 'c66573725e4dc1c9980033d07b3d7510ed2ce53b'
DEFENSE_BLOB = '5ccdeff4346ce6d12e88c9250edef63da2eea12a'
VARIANTS = {
    'defense': (DEFENSE_REF, DEFENSE_BLOB, 'eiheiji_p3fdefense_', 'P3-F 上志比防衛戦 試遊版'),
    'defense-check': (DEFENSE_REF, DEFENSE_BLOB, 'eiheiji_p3fdefensecheck_', 'P3-F 上志比防衛戦 独立検証版'),
    'interior': (REF, BLOB, 'eiheiji_p3e3shop_', 'E3-3a よろず屋 iPhone検収用'),
    'search': (SEARCH_REF, SEARCH_BLOB, 'eiheiji_p3e3search_', 'E3-3b よろず屋の調査 iPhone検収用'),
    'check': (SEARCH_REF, SEARCH_BLOB, 'eiheiji_p3e3check_', 'E3-3b よろず屋の調査 独立検証用'),
    'bag': (BAG_REF, BAG_BLOB, 'eiheiji_p3e3uibag_', 'UI-1 帆布のバッグ iPhone検収用'),
    'bag-check': (BAG_REF, BAG_BLOB, 'eiheiji_p3e3uicheck_', 'UI-1 帆布のバッグ 独立検証用'),
    'animation': (ANIM_REF, ANIM_BLOB, 'eiheiji_p3e3ui2_', 'UI-2 立体バッグ iPhone検収用'),
    'animation-check': (ANIM_REF, ANIM_BLOB, 'eiheiji_p3e3ui2check_', 'UI-2 立体バッグ 独立検証用'),
    'equipment': (EQUIP_REF, EQUIP_BLOB, 'eiheiji_p3e3ui3_', 'UI-3 装備 iPhone検収用'),
    'equipment-check': (EQUIP_REF, EQUIP_BLOB, 'eiheiji_p3e3ui3check_', 'UI-3 装備 独立検証用'),
    'integrated': (INTEGRATED_REF, INTEGRATED_BLOB, 'eiheiji_p3e3ui6_', '独自UI 統合 iPhone検収用'),
    'integrated-check': (INTEGRATED_REF, INTEGRATED_BLOB, 'eiheiji_p3e3ui6check_', '独自UI 統合 独立検証用'),
    'hall': (HALL_REF, HALL_BLOB, 'eiheiji_p3e4hall_', 'E3-4 上志比の集会所 iPhone検収用'),
    'hall-check': (HALL_REF, HALL_BLOB, 'eiheiji_p3e4hallcheck_', 'E3-4 上志比の集会所 独立検証用'),
    'survivors': (SURVIVOR_REF, SURVIVOR_BLOB, 'eiheiji_p3e5survivors_', 'E3-5 生存者の捜索 iPhone検収用'),
    'survivors-check': (SURVIVOR_REF, SURVIVOR_BLOB, 'eiheiji_p3e5survivorscheck_', 'E3-5 生存者の捜索 独立検証用'),
    'base': (BASE_REF, BASE_BLOB, 'eiheiji_p3base_', 'P3 上志比の拠点復興 iPhone検収用'),
    'base-check': (BASE_REF, BASE_BLOB, 'eiheiji_p3basecheck_', 'P3 上志比の拠点復興 独立検証用'),
    'world': (WORLD_REF, WORLD_BLOB, 'eiheiji_p3world_', 'P3-E4 上志比の復興景観と暮らし iPhone検収用'),
    'world-check': (WORLD_REF, WORLD_BLOB, 'eiheiji_p3worldcheck_', 'P3-E4 上志比の復興景観と暮らし 独立検証用'),
}
KEYS = {
    'eiheiji_vs_beasts_v010': ('save', 1),
    'REWILDED_EIHEIJI_SETTINGS': ('sound', 1),
    'eiheiji_weatherEffects': ('weatherEffects', 1),
    'eiheiji_shadow': ('shadow', 2),
    'eiheiji_perf': ('perf', 2),
    'eiheiji_aimMode': ('aimMode', 3),
    'eiheiji_detail': ('detail', 2),
    'eiheiji_camPitch': ('camPitch', 1),
    '__t': ('probe', 2),
}


def replace(src, old, new, count=1):
    actual = src.count(old)
    if actual != count:
        raise ValueError(f'置換箇所の件数が異なる（{actual}/{count}）: {old}')
    return src.replace(old, new)


def build(src, variant='interior'):
    _, _, prefix, title = VARIANTS[variant]
    preview_keys = {}
    defense = variant in ('defense', 'defense-check')
    world = defense or variant in ('world','world-check')
    base = world or variant in ('base','base-check')
    survivors = base or variant in ('survivors','survivors-check')
    hall = survivors or variant in ('hall','hall-check')
    equipment = hall or variant in ('equipment','equipment-check','integrated','integrated-check')
    animation = variant in ('animation','animation-check') or equipment
    bag = variant in ('bag','bag-check') or animation
    keys = KEYS.copy()
    if bag:
        keys['eiheiji_bagText'] = ('bagText',1)
    if animation:
        keys['eiheiji_bagFx'] = ('bagFx',1)
    if equipment:
        keys['eiheiji_equipQuality'] = ('equipQuality',1)
    for key, (suffix, count) in keys.items():
        isolated = prefix + suffix
        preview_keys[key] = isolated
        src = replace(src, repr(key), repr(isolated), count)

    # 定数経由を含め、元のページの保存先がすべて試遊版専用であることを確認する。
    constants = dict(re.findall(r"\bconst\s+(\w+)\s*=\s*'([^']+)'", src))
    destinations = set()
    for match in re.finditer(r'\blocalStorage\b', src):
        call = re.match(r"\.(?:getItem|setItem|removeItem)\(\s*(?:'([^']+)'|(\w+))\s*[,)]",
                        src[match.end():match.end() + 180])
        if call:
            key = call[1] or constants.get(call[2])
            destinations.add(key)
        elif not any(start <= match.start() < end for start, end in comments(src)):
            raise ValueError('未対応のlocalStorage操作がある')
    if destinations != set(preview_keys.values()):
        raise ValueError('想定外の保存先がある')

    # 許可したキーだけを扱う。共有オリジンでも他の版のキーと一括消去を保護する。
    allowed = json.dumps(list(preview_keys.values()), separators=(',', ':'))
    guard = f"""<script>
(() => {{
  const allowed = new Set({allowed});
  const storage = Storage.prototype;
  const get = storage.getItem, set = storage.setItem, remove = storage.removeItem;
  storage.getItem = function(key) {{
    key = String(key);
    return allowed.has(key) ? get.call(this, key) : null;
  }};
  storage.setItem = function(key, value) {{
    key = String(key);
    if (allowed.has(key)) set.call(this, key, value);
  }};
  storage.removeItem = function(key) {{
    key = String(key);
    if (allowed.has(key)) remove.call(this, key);
  }};
  storage.clear = function() {{}};
}})();
</script>"""
    head = '<head><meta charset=utf8>'
    src = replace(src, head, head + '<meta name="robots" content="noindex">' + guard)
    src = replace(src, '<span class="tver">v0.91 デモ版　第二章・上志比の森林</span>',
                  f'<span class="tver">{title}・ブラウザー未検証</span>')
    src = replace(src, '<button class="pri" id="btnNew">ゲーム開始</button>',
                  '<button class="pri" id="btnNew">よろず屋の前から始める</button>')
    anchor = '    <p id="pauseInfo"'
    src = replace(src, anchor, '''    <div class="lbl">よろず屋の検収</div>
    <div class="btns" style="margin-bottom:10px;flex-wrap:wrap">
      <button id="shopPreviewSuzuki" type="button">スズキ</button>
      <button id="shopPreviewTime" type="button">時刻</button>
    </div>
''' + anchor)
    src = replace(src, "$('btnNew').onclick=()=>{ audioInit(); startNew(); };",
                  "$('btnNew').onclick=shopPreviewStart;")
    src = replace(src, "$('btnContinue').onclick=()=>{ audioInit(); continueGame(); };",
                  "$('btnContinue').onclick=()=>{ audioInit(); SHOP_PREVIEW.active=true; continueGame(); };")
    src = replace(src, "$('btnRestart').onclick=()=>{ try{ localStorage.removeItem(SAVE_KEY);}catch(e){} startNew(); };",
                  "$('btnRestart').onclick=shopPreviewStart;")
    src = replace(src, "$('saveNote').textContent=storageOK?(hasSave?'セーブデータがあります。「ゲーム開始」を選ぶと最初からになります。':'進行は自動でこのブラウザに保存されます。'):",
                  "$('saveNote').textContent=storageOK?(hasSave?'試遊版のセーブがあります。店先から始めると試遊版を新しく始めます。':'試遊版の進行は本編と別に保存されます。'):")
    if not defense:
        src = replace(src, 'function updateEnemies(dt){', 'function updateEnemies(dt){\n  shopPreviewShelter();')
    src = replace(src, "$('pause').hidden=false; f11Pause(); f31Pause();",
                  "$('pause').hidden=false; f11Pause(); f31Pause(); shopPreviewRefresh();")
    runtime = Path(__file__).with_name('p3e3-shop-preview.js').read_text(encoding='utf-8')
    if variant in ('check','bag-check','animation-check','equipment-check','integrated-check'):
        selector = '''<label for="shopCheckCase">検証する状態</label>
        <select id="shopCheckCase" style="font-size:16px;min-height:44px">
          <option value="new">全地点が未調査・初めから</option>
          <option value="notice">文書のみ発見済み</option>
          <option value="hallKey">鍵のみ取得済み</option>
          <option value="beforeComplete">冷蔵設備だけ未調査（11/12）</option>
          <option value="complete">全地点を確認済み（12/12）</option>
          <option value="snacks">菓子と回復</option>
          <option value="full">報酬の取得失敗（日用品棚）</option>
          <option value="legacy">旧形式のセーブを読み直す</option>
        </select>'''
        start = '<button class="pri" id="btnNew">よろず屋の前から始める</button>'
        src = replace(src, start, selector + start)
        src = replace(src, "$('btnNew').onclick=shopPreviewStart;", "$('btnNew').onclick=shopPreviewCheckStart;")
        runtime += '\n' + Path(__file__).with_name('p3e3-shop-search-check.js').read_text(encoding='utf-8')
    if variant in ('bag-check','animation-check','equipment-check','integrated-check'):
        src = replace(src, '<option value="new">全地点が未調査・初めから</option>', '''<option value="bag-stock">多種類の所持品・多量の素材・防具・鍵・調査記録</option>
          <option value="bag-discard">廃棄の確認（傷んだ食べ物・保存食・集会所の鍵）</option>
          <option value="bag-empty">持ち物なし・空の収納枠</option>
          <option value="bag-legacy">UI追加前のセーブを読み込む</option>
          <option value="new">全地点が未調査・初めから</option>''')
        src = replace(src, "$('btnNew').onclick=shopPreviewCheckStart;", "$('btnNew').onclick=bagPreviewCheckStart;")
        runtime += '\n' + Path(__file__).with_name('p3e3-ui-bag-check.js').read_text(encoding='utf-8')
    if variant in ('animation-check','equipment-check','integrated-check'):
        src = replace(src, '<option value="bag-stock">多種類の所持品・多量の素材・防具・鍵・調査記録</option>', '''<option value="ui2-use">開閉比較・保存食と菓子・道具ベルト</option>
          <option value="ui2-full">体力・スタミナ満タン（菓子の非消費）</option>
          <option value="ui2-manual">手動配置・道具ベルト</option>
          <option value="bag-stock">多種類の所持品・多量の素材・防具・鍵・調査記録</option>''')
        src = replace(src, "$('btnNew').onclick=bagPreviewCheckStart;", "$('btnNew').onclick=ui2PreviewCheckStart;")
        runtime += '\n' + Path(__file__).with_name('p3e3-ui-animation-check.js').read_text(encoding='utf-8')
    if variant in ('equipment-check','integrated-check'):
        src = replace(src, '<option value="ui2-use">開閉比較・保存食と菓子・道具ベルト</option>', '''<option value="ui3-empty">武器・防具を未装備</option>
          <option value="ui3-owned">試着・ドラッグ装備（複数の武器・防具）</option>
          <option value="ui3-blue">蒼鱗の防具一式</option>
          <option value="ui3-raw">変異した鱗の防具一式</option>
          <option value="ui3-mixed">複数種類の防具を着用</option>
          <option value="ui2-use">開閉比較・保存食と菓子・道具ベルト</option>''')
        src = replace(src, "$('btnNew').onclick=ui2PreviewCheckStart;", "$('btnNew').onclick=ui3PreviewCheckStart;")
        runtime += '\n' + Path(__file__).with_name('p3e3-ui-equipment-check.js').read_text(encoding='utf-8')
    if variant == 'integrated-check':
        src = replace(src, '<option value="ui3-empty">武器・防具を未装備</option>', '''<option value="ui6-journey">統合確認・バッグから調査手帳まで</option>
          <option value="ui4-journal">調査手帳・未読／既読と複数のしおり</option>
          <option value="ui4-legacy">手帳とバッグを追加する前のセーブ</option>
          <option value="ui3-empty">武器・防具を未装備</option>''')
        src = replace(src, "$('btnNew').onclick=ui3PreviewCheckStart;", "$('btnNew').onclick=uiIntegratedCheckStart;")
        src = replace(src, '<output id="equipPerf" hidden></output>', '<output id="equipPerf" hidden></output><div><details><summary>装備描画の診断</summary><output id="equipDiagnostic" aria-live="polite">未描画</output></details></div>')
        runtime += '\n' + Path(__file__).with_name('p3e3-ui-integrated-check.js').read_text(encoding='utf-8')
    if hall:
        src = replace(src, 'よろず屋の前から始める</button>', '集会所の検収を始める</button>')
        src = replace(src, 'よろず屋の検収</div>', '集会所の検収</div>')
        src = replace(src, '店先から始めると試遊版を新しく始めます。', '検収を始めると試遊版を新しく始めます。')
        begin = 'hallPreviewCheckStart' if variant == 'hall-check' else '()=>hallPreviewStart()'
        src = replace(src, "$('btnNew').onclick=shopPreviewStart;", "$('btnNew').onclick=" + begin + ";")
        src = replace(src, "$('btnRestart').onclick=shopPreviewStart;", "$('btnRestart').onclick=" + begin + ";")
        runtime = replace(runtime, "    toast('古い地図を取得済みです。「調べる」でよろず屋に入れます');\n", '')
        runtime += '\n' + Path(__file__).with_name('p3e4-hall-preview.js').read_text(encoding='utf-8')
    if variant == 'hall-check':
        selector = '''<label for="shopCheckCase">検証する状態</label>
        <select id="shopCheckCase" style="font-size:16px;min-height:44px">
          <option value="locked">解放前・文書と鍵の両方なし</option>
          <option value="noticeOnly">解放前・文書のみ</option>
          <option value="keyOnly">解放前・鍵のみ</option>
          <option value="unlocked">解放済み・集会所の入口前</option>
          <option value="first">初回探索・集会所の玄関</option>
          <option value="evacuees">避難者名簿・移動記録のみ取得済み</option>
          <option value="damage">周辺地域の被害記録のみ取得済み</option>
          <option value="complete">全地点を調査済み（8/8）</option>
          <option value="legacy">集会所の状態がない旧セーブを読み込む</option>
        </select>'''
        button = '<button class="pri" id="btnNew">集会所の検収を始める</button>'
        src = replace(src, button, selector + button)
        runtime += '\n' + Path(__file__).with_name('p3e4-hall-check.js').read_text(encoding='utf-8')
    if survivors:
        button = '<button class="pri" id="btnNew">生存者の捜索を始める</button>'
        src = replace(src, '<button class="pri" id="btnNew">集会所の検収を始める</button>', button)
        src = replace(src, '集会所の検収</div>', '住民捜索の検収</div>')
        begin = 'survivorsPreviewCheckStart' if variant == 'survivors-check' else '()=>survivorsPreviewStart()'
        for id in ('btnNew','btnRestart'):
            src = replace(src, f"$('{id}').onclick=()=>hallPreviewStart();", f"$('{id}').onclick={begin};")
        runtime += '\n' + Path(__file__).with_name('p3e5-survivors-preview.js').read_text(encoding='utf-8')
        if variant == 'survivors-check':
            selector = '''<label for="shopCheckCase">検証する状態</label>
            <select id="shopCheckCase" style="font-size:16px;min-height:44px">
              <option value="hall-event">集会所の被害記録イベント前</option>
              <option value="before-search">住民捜索開始前・集会所内</option>
              <option value="trail">第一避難先の捜索途中・林道</option>
              <option value="hideout">第一生存者との遭遇前</option>
              <option value="testimony">第一生存者発見後</option>
              <option value="combat">第二避難先の救出戦前</option>
              <option value="clear">敵の排除後</option>
              <option value="rescued">全員救出後</option>
              <option value="legacy">捜索の状態がない旧セーブを読み込む</option>
            </select>'''
            src = replace(src, button, selector + button)
            runtime += '\n' + Path(__file__).with_name('p3e5-survivors-check.js').read_text(encoding='utf-8')
    if base:
        old_button = '<button class="pri" id="btnNew">生存者の捜索を始める</button>'
        button = '<button class="pri" id="btnNew">拠点復興を始める</button>'
        src = replace(src, old_button, button)
        src = replace(src, '住民捜索の検収</div>', '拠点復興の検収</div>')
        begin = 'baseRecoveryCheckStart' if variant == 'base-check' else '()=>baseRecoveryPreviewStart()'
        for id in ('btnNew','btnRestart'):
            src = replace(src, f"$('{id}').onclick=()=>survivorsPreviewStart();", f"$('{id}').onclick={begin};")
        runtime += '\n' + Path(__file__).with_name('p3-base-recovery-preview.js').read_text(encoding='utf-8')
        if variant == 'base-check':
            selector = '''<label for="shopCheckCase">検証する状態</label>
            <select id="shopCheckCase" style="font-size:16px;min-height:44px">
              <option value="before">本部の探索前・屋外</option>
              <option value="established">拠点設立直後</option>
              <option value="rescued">初期住民3人救出済み・本部入口</option>
              <option value="materials">共同住居の資材納入前</option>
              <option value="pair">初期住民2人入居・1人待機</option>
              <option value="building">共同住居の工事途中</option>
              <option value="quest">復興依頼の進行途中</option>
              <option value="near2">Lv.2到達直前・必須依頼の最終手順前</option>
              <option value="expanded">Lv.2・3人目の入居をロードで確認</option>
              <option value="haul">Lv.2・自動収集運搬</option>
              <option value="legacy">住民の入居情報を追加する前の旧セーブ</option>
              <option value="hall-event">集会所の被害記録イベント前</option>
            </select>'''
            src = replace(src, button, selector + button)
            runtime += '\n' + Path(__file__).with_name('p3-base-recovery-check.js').read_text(encoding='utf-8')
    if world:
        old_button = '<button class="pri" id="btnNew">拠点復興を始める</button>'
        button = '<button class="pri" id="btnNew">復興後の暮らしを確かめる</button>'
        src = replace(src, old_button, button)
        src = replace(src, '拠点復興の検収</div>', '復興景観の検収</div>')
        start = 'worldPreviewCheckStart' if variant == 'world-check' else '()=>worldPreviewStart()'
        for id in ('btnNew','btnRestart'):
            src = replace(src, f"$('{id}').onclick=()=>baseRecoveryPreviewStart();", f"$('{id}').onclick={start};")
        runtime += '\n' + Path(__file__).with_name('p3-recovery-world-preview.js').read_text(encoding='utf-8')
        if variant == 'world-check':
            selector = '''<label for="shopCheckCase">検証する状態</label>
            <select id="shopCheckCase" style="font-size:16px;min-height:44px">
              <option value="before">復興前の町並み</option>
              <option value="lv1">Lv.1・本部周辺</option>
              <option value="lv2">Lv.2・民家と畑</option>
              <option value="lv3">Lv.3・街灯と住民</option>
              <option value="farm">Lv.2・農園と収集運搬</option>
              <option value="fishing">九頭竜川・釣りと宗一の遭遇前</option>
              <option value="cooking">光明寺・かまどと魚料理</option>
              <option value="truck">光明寺・KEI truck発見と修理</option>
              <option value="cargo">上志比・車両整備と運搬</option>
              <option value="works">Lv.3・総合加工設備</option>
              <option value="legacy">既存の復興データの読み直し</option>
            </select>'''
            src = replace(src, button, selector + button)
            runtime += '\n' + Path(__file__).with_name('p3-recovery-world-check.js').read_text(encoding='utf-8')
    if defense:
        button = '<button class="pri" id="btnNew">防衛戦の試遊を始める</button>'
        src = replace(src, '<button class="pri" id="btnNew">復興後の暮らしを確かめる</button>', button)
        src = replace(src, '復興景観の検収</div>', '上志比防衛戦の試遊</div>')
        for id in ('btnNew', 'btnRestart'):
            src = replace(src, f"$('{id}').onclick=()=>worldPreviewStart();", f"$('{id}').onclick=defensePreviewStart;")
        if variant == 'defense-check':
            selector = '''<label for="shopCheckCase">開始する状態</label>
            <select id="shopCheckCase" style="display:block;max-width:100%;font-size:16px;min-height:44px">
              <option value="legacy">P3-F 前の旧セーブを読み込む</option>
              <option value="small">最初の小襲撃の前</option>
              <option value="prep">本隊への準備の途中</option>
              <option value="wave1">本隊の第1波</option>
              <option value="wave3">本隊の第3波の途中</option>
              <option value="retry">敗北のあと・再挑戦</option>
              <option value="postwar">勝利直後・見張り台の安否確認前</option>
              <option value="council">本部の戦後会話の途中</option>
              <option value="counter">記録帳「反撃の準備」のあと</option>
              <option value="steel">Lv3・鋼材で柵を強化</option>
              <option value="absent">スズキ不在の戦後会話</option>
              <option value="duel1">戦闘の比較・通常猿1体</option>
              <option value="duel2">戦闘の比較・通常猿2体</option>
              <option value="mixed">設備とスズキの近くで戦う（柵の修理・スズキ同行・通常猿2体）</option>
              <option value="complete">施設完成・基本防衛設備（襲撃なしで見て回る）</option>
              <option value="complete-steel">施設完成・鋼材強化済み（襲撃なしで見て回る）</option>
            </select>'''
            src = replace(src, '<div class="tact">', '<div class="tact">' + selector)
            anchor = '    <p id="pauseInfo"'
            src = replace(src, anchor, '''    <div class="lbl">いま比べるもの（独立検証版だけ）</div>
    <div class="btns" style="margin-bottom:10px;flex-wrap:wrap">
      <button id="combatRespawn" type="button">通常猿を出し直す</button>
    </div>
    <details id="devCmp" style="margin-bottom:10px"><summary class="lbl" style="cursor:pointer">開発者用（採用済みの旧仕様との比較・保留中・診断。ふだんは閉じたまま）</summary>
    <div class="btns" style="margin:6px 0 10px;flex-wrap:wrap">
      <button id="n1Cmp" type="button">1段目：採用版</button>
      <button id="slashOld" type="button">斬撃：採用の案4</button>
      <button id="aimOld" type="button">照準の補助：採用の微強化</button>
      <button id="camOld" type="button">戦闘カメラ：採用の右後方25°</button>
      <button id="n1Old" type="button">1段目の前の候補：選んでいない</button>
      <button id="atkSnd" type="button">打撃音：採用の案C（既定）</button>
      <button id="parProto" type="button">PA-R の動き：採用（既定）</button>
      <button id="parSpeed" type="button">移動の速さ：採用（既定）</button>
      <button id="hitViz" type="button">判定と刃の軌道：表示しない</button>
      <button id="combatProto" type="button">サルの動き：現行</button>
      <button id="atkProto" type="button">鉈の一撃：現行</button>
      <button id="atkMove" type="button" disabled>攻撃の前進：今の移動量（案A）</button>
      <button id="atkStance" type="button" disabled>戦闘の構え：案A（機敏な警戒型・推薦）</button>
    </div>
    <div class="lbl">録画の音の確かめ（マイクは使わない）</div>
    <div class="btns" style="margin-bottom:6px;flex-wrap:wrap">
      <button id="audioRec" type="button">ゲームの音を録る（開発用）</button>
      <a id="audioRecSave" hidden style="color:#ffd76a;align-self:center">録った音を保存</a>
    </div>
    <p id="audioRecInfo" style="font-size:12px;opacity:.8;margin:0 0 10px"></p>
    </details>
''' + anchor)
        # 共通の開始処理で通過する旧試遊地点の案内だけを外す。
        for line in (
            "  else if(p3eSearchReady()) toast('「調べる」で集会所に入れます');",
            "  if(!enterHall) toast('集会所の記録から、住民の靴跡を探す');",
            "  toast('住民3人の安全を確保した。スズキと拠点本部を調べよう。');",
            "  toast('地図と拠点の管理で、復興段階と施設を確かめられます。');",
        ):
            runtime = replace(runtime, line + '\n', '')
        runtime += '\n' + Path(__file__).with_name('p3f-defense-preview.js').read_text(encoding='utf-8')
    if bag:
        # Keep the newly tracked distribution files free of inherited line-end spaces.
        src = src.replace('r=Math.max(r,dist(t.x,t.z,cx,cz)); \n',
                          'r=Math.max(r,dist(t.x,t.z,cx,cz));\n')
    anchor = '// タイトル\nconst hasSave=!!readSave();'
    return replace(src, anchor, runtime + '\n' + anchor)


def comments(src):
    # この版では、localStorageを含むコメントは独立した行にある。
    return (match.span() for match in re.finditer(r'(?m)^\s*//[^\n]*localStorage[^\n]*', src))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', choices=VARIANTS, default='interior')
    parser.add_argument('--out', type=Path, required=True, help='出力する試遊版HTMLのパス')
    parser.add_argument('--src', type=Path, default=os.environ.get('PREVIEW_BUILD_SRC'),
                        help='指定版の元HTMLをローカルから読む（PREVIEW_BUILD_SRC、blob照合あり）')
    args = parser.parse_args()
    ref, expected, _, _ = VARIANTS[args.variant]
    source = args.src or (ROOT / 'index.html' if ref == DEFENSE_REF else None)
    data = source.read_bytes() if source else subprocess.check_output(['git', '-C', str(ROOT), 'show', f'{ref}:index.html'])
    blob = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()
    if blob != expected:
        raise SystemExit(f'元のindex.htmlのblobが異なる: {blob}')
    output = build(data.decode('utf-8'), args.variant).encode('utf-8')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(output)
    print(f'{args.out} ／ 元 {ref} ／ SHA-256 {hashlib.sha256(output).hexdigest()}')


if __name__ == '__main__':
    main()
