# 第96回（通常攻撃1段目の再構築）の実行前の確認と準備（2026-12-11、Claude Code）

基準コミット `e558f5a`（`wip/pa-r`）。Codex への委任は `20c6b1b`（`e558f5a` に QA の道具を足しただけ）から。今回の Codex の実行の許可は1回（累計 95→96/96）。

## 1. 読んだ資料と食い違いの確認
- 読んだ：`docs/par/plan96.md`・`requirements.md`・`acceptance.md`・`evaluation-audit.md`・`left-right.md`・`accept-move.md`・`known-issues.md`・`run95-review-log.md`・`docs/combat-feedback-guide.md`・`docs/development-v3.md`（どれも同じ名前であった）。
- 補佐官の指示と今の計画の照合：**総監督の判断が要る重大な食い違いは無い**。
  - 判定（`swingPts`、体の左の肩から）は変えない・攻撃の移動量や射程を増やさない → plan96 §2・§11.1 と同じ。
  - 体の右手で持ち、体の左足（コードの `legR`・`feet[1]`）で踏み込む → requirements の PA-06・left-right.md と同じ。
  - 警戒歩行の歩幅（0.82）は既定のまま、広げる案は比較の候補 → plan96 §11.3（「広げる時は総監督に見せてから」）と同じ。
  - 音 案C を保つ → plan96 §11.1 と同じ。
  - 見た目の刃を体の右から振ると、判定（体の左の肩）との差が大きくなる（plan96 §3 は約0.5m）。判定を動かすのは今回の許可の外なので、差を測って代わりの案を報告する（食い違いではなく、予想される制約）。
- `rewilded-combat-feedback`：このセッションでは Skill として呼べない（「Unknown skill」）。リポジトリの作業の枝には `.claude/skills/` と `.agents/skills/` の両方にある（Codex の作業フォルダにもある）。このセッションは既定の枝の中身で始まったので読まれていない（`docs/development-v3.md` の「Hooks がいつ効くか」と同じ理由）。手順書を直接読んで使った。

## 2. Codex の利用枠・課金・認証
- `codex login status`：「Logged in using ChatGPT」。`codex doctor`：`stored auth mode chatgpt`・`stored API key false`（認証のファイルは開いていない）。
- 利用枠（`codex app-server` に `account/rateLimits/read` だけを送った。モデルは呼ばない）：プラン `team`、5時間の枠・週の枠とも使用 0%、`credits.hasCredits=false`・`unlimited=false`、リセットのクレジット 0件、`spendControlReached=false`。→ 枠を使い切ると止まり、追加の請求には進まない（2026-12-03 と同じ判断）。
- 委任の道具 `tools/codex-delegate.py`：`sandbox-check`（読み書きの範囲・外への書き込み・秘密の環境変数）は全部 PASS。

## 3. 画像を見る経路
| 何を | 経路 | 確かめた結果 |
|---|---|---|
| 参考画像・総監督の不合格の画像 | 依頼に添付（`codex exec -i`）＋読むだけの資料のフォルダ（`--read`） | 第95回に Codex が見た内容を正しく書いた（`review95.md` §1）。今回も最初に画像ごとの特徴を書かせ、Claude が照合する |
| 今の1段目の実際のゲームの表示 | Claude がブラウザー（画面のない Chromium）で撮って資料に入れた：普段のカメラ（HUD・背景つき）の連続コマ・真横の連続コマ | 撮った（`before-n1-game.jpg`・`before-n1-side.jpg`） |
| Codex が作った動きの絵 | **Codex の砂場の中では Chromium が起動しない**（2026-12-11 に `codex sandbox` で確かめた。モデルは呼んでいない：`sandbox_host_linux.cc:41 shutdown: Operation not permitted`。2026-11-24 の記録と同じ）。代わりに `tools/par/`（第95回に Codex が作った CPU の描き直し：本編の骨・服・正式の鉈と鞘の GLB）で描いて見る | 委任の道具の砂場の中で `capture.cjs` が動くことを確かめた。`render.py` は採用の速さで歩きが遅くなったため歩きの1周期の探し方で止まる（Codex に直させる）。直した写しで描くと、今の1段目の不良（攻撃の始まりの持ち替え・前腕のねじれ）が見えた |
- 限界：Codex が自分で見られるのは CPU の描き直し（HUD・背景・光・輪郭線は実際の表示と違う）。実際の表示（PC・スマホ縦横・普段のカメラ・等速）は、Codex の後に Claude と独立審査が見る。

## 4. 参考資料（補佐官の調査）
| 資料 | 取れたか |
|---|---|
| 桜井政博：攻撃モーションの内訳（youtube.com） | **取れない・未確認**（この環境のネットワークの設定で `www.youtube.com` が許されていない） |
| 桜井政博：攻撃アニメーション関連講座まとめ（youtube.com） | 同上・未確認 |
| Diablo III の GDC 講演の記録（purediablo.com） | **取れない・未確認**（`www.purediablo.com` が許されていない） |
| ゲームにおけるアニメーションの12原則（gamedeveloper.com） | **取れない・未確認**（`www.gamedeveloper.com`） |
| Gears of War：Inertialization（gdcvault.com） | **取れない・未確認**（`www.gdcvault.com`） |
- 制限を回り道していない。資料の内容を見たとは書かない。Codex の砂場は通信を遮断している。

## 5. 今の1段目のゲーム上の値（ブラウザーで測った。`tools/qa/n1-timing.py`、PA-R 有効・採用の速さ・音 案C）
| 項目 | 値 |
|---|---|
| 入力から攻撃の始まり | 押したコマ（0秒） |
| 当たる区間 | 0.11〜0.20秒 |
| 最初の命中（正面 1.9m） | 0.1667秒、1回 |
| 攻撃の全体 | 0.36秒（ヒットストップ込みで 0.433秒に終わる） |
| ヒットストップ | 0.05秒 |
| 攻撃の間の移動 | 0.35m |
| 次の攻撃の受付 | 0.16秒から（それより前に押すと 0.1667秒に2段目） |
| 回避の受付 | 0秒から（押した次のコマで回避） |
| 射程 | 2.6m まで命中・2.8m から外れる |
| ダメージ | 14（気絶させたサル・この条件） |
| スタミナ | 0 |
| 音 | 振る音（`swingP`）0.1167秒・命中音（`hitP`）0.1667秒 |

## 6. 貫通の検査の追加（`tools/qa/mesh-check.js`）
- 足した組：**鞘と胴**（`sheath_torso`）・**手の鉈と鞘**（`weapon_sheath`。鞘の模型から中身の格子を作る）。
- 不良の写しで検出を確かめた（`tools/qa/pose-studio.py`、待機・歩き・構え・1段目の命中）：鉈を鞘の中心へ移す → `weapon_sheath` 7.2cm（約400点）。鞘を背の中心へ 8cm 押し込む → `sheath_torso` 1.2〜2.4cm。元に戻すと 0。普段の待機・歩き・構えはどちらも 0。
- 今の1段目（基準）の命中のコマで `sheath_torso` 2.4cm（上体をひねると背の鞘が胴に入る）。
- 今の1段目の一続き（歩き→止まる→構え→1段目）の最大：鉈と頭 14.4cm・腕（体の右）と頭 9.6cm・前腕（体の左）と胴 6cm・上腕と胴 6cm・鉈と胴 4.8cm・腕（体の左）と頭 4.8cm・鞘と腕 2.4cm・腕どうし 1.2cm。
- 測れない物：連続の時間（1/60秒の間）・服の薄い重なり・1.2cm より浅い重なり・手の中の柄（意図した接触として除く）・足と地面は別の測り（足裏の高さ）。鞘の中身は鞘の根の縮尺の中で作るので、格子の大きさは見た目の縮尺（0.9）の分だけ細かい。

## 7. Codex への依頼
- 依頼文：`p3f/j96-task.md`（作業メモ。要点は：画像の特徴を最初に書く・守る物・目標・ゲーム上の値・5局面の主要ポーズ・踏み込みと接地・武器と判定の三次元の比較・貫通・移動からのつなぎ・音・CPU の描き直しで見て直す記録・模擬の相談役会議・テスト・`rewilded-combat-feedback` と手順書の使い方を分けて報告）。
- 添付した画像：鉈の参考写真・総監督の不合格の振りかぶりと命中と横・今の1段目の普段のカメラと真横。資料のフォルダ：上に加えて総監督の不合格の待機・歩き・走り・第94回の独立審査の画像・今の1段目の CPU の描き直し・今の値。
- 実行：`codex-delegate.py run --mode rw --max-runs 1 --model gpt-6.2-astra --reasoning-effort high --timeout 6900`（第95回と同じ組み合わせ）。
