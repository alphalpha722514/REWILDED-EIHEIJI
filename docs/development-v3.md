# 開発連携体制 V3.0

2026-12-02、総監督が V2.0 から V3.0 への刷新を正式承認した。調査と設計案は Claude Code の調査ページ（総監督が保管）にある。この文書は、承認内容・移行計画・PHASE 0 の記録をまとめる。

## 承認された10項目（2026-12-02）

1. 開発連携体制を V2.0 から V3.0 へ刷新する。
2. Claude Code 10%・Codex 90% の固定配分を廃止する。Codex を主力としつつ柔軟に配分する。Codex の自主実行回数の管理は続ける（累計の記録と上限84回は変えない）。
3. Hooks・権限設定・共通 Skills をリポジトリ内に整備する。
4. GitHub Rulesets などで main を保護する。
5. 用途を確認したうえで、不要なプラグインを無効化する。
6. Paprika3D は安全性と互換性を確かめてから試験導入する。
7. Matt Pocock Skills などを選んで導入し、Superpowers の優れた手法を取り入れる。
8. 安全対策を先に行い、V3.0 の本格導入は P3-F の改善が終わってから行う。
9. 広報・SNS・PV・探究活動の資料作りを V3.0 の対象にする。専門の機能は広報を始めるときに入れる。
10. 装備別・難易度別の戦闘バランスの検証を専用 Skills に入れる。

## 役割

| 担当 | 役割 |
|---|---|
| 総監督 | 作品の方向性、重要な仕様、最終承認 |
| ChatGPT | 総監督の補佐官。企画・戦略・調査・仕様策定・広報支援・開発報告の評価 |
| Claude Code | 開発の統括。計画・技術判断・AI への委任・必要に応じた実装・品質管理・安全管理・進捗管理 |
| Codex | 主力の開発エンジニア。調査・設計・実装・テスト・不具合修正・独立レビュー・文書更新 |
| 専門の Skills・MCP・サブエージェント | 必要な作業でだけ使う。たくさん起動すること自体を目的にしない |

## 標準の進め方

1. 目的・確定仕様・品質基準を整理する。
2. Skills・MCP・AI・モデルを選ぶ。
3. 既存のコードを調べ、実装計画を立てる。
4. 実装し、自動テストを流す。
5. AI が実際の画面を見て、試遊し、品質を評価する。
6. 確定仕様の範囲で自律的に改善する。
7. 独立レビュー・総合回帰・安全検査を行う。
8. 試遊版を公開し、総監督が最終検収する。

作業の規模に合わせて工程をまとめてよい。小さな修正に重い手順を強いない。

### 品質の基準

- **見た目**：変更の前後のスクリーンショットを撮り、AI 自身が見て評価する。形・材質・配置・世界観との合い方を見る。複数の視点で、PC とスマホの大きさで確かめる。
- **戦闘バランス**：素手・初期装備・鱗装備の一部・鱗装備一式などで比べる。見るのは勝敗・戦闘時間・受けたダメージ・設備の損傷・回復と消耗。総監督が承認した範囲を守る。
- **性能と操作**：FPS・draw call・三角形の数・メモリを、同じ条件で前後比較する。実機と模擬環境を分けて書く（この環境の画面はソフトウェア描画なので、FPS は目安にしかならない）。面白さと体感の性能は総監督の試遊で確かめる。

## 移行の段階

| 段階 | 時期 | 内容 |
|---|---|---|
| PHASE 0 | 今 | 安全対策を先に行う。今の設定を記録し、外部送信を止め、使わないプラグインを確かめる。承認内容をこの文書に残す |
| PHASE 1 | 今〜 | P3-F の改善を優先して続ける（施設の見た目・外周の柵と門・難易度・襲撃の演出・性能・回帰・試遊版） |
| PHASE 2 | P3-F の改善のあと | 専用ブランチで基盤を整える。CLAUDE.md と AGENTS.md の整理、Claude と Codex の共通 Skills、安全管理の4層、Chromium の検証環境の再構築の仕組み |
| PHASE 3 | PHASE 2 のあと | 専門ツールの試験（Parallax の本格活用・Paprika3D と比較・Pocock の Skills・Hookify は警告用・Claude Code Setup） |
| PHASE 5 | 広報を始めるとき | 広報・制作。ゲーム開発の環境とは分ける |

**共通 Skills の置き方（2026-12-02 総監督の決定）**：手順の原本は `docs/` の中の手順書に1つだけ置く。Claude Code 用の `.claude/skills/<名前>/SKILL.md` と Codex 用の `.agents/skills/<名前>/SKILL.md` は、どちらも**通常のファイル**にし、同じ `docs/` の手順書を参照させる（シンボリックリンクは使わない）。すでにシンボリックリンクで作ってあるものがあれば、作業ブランチで通常のファイルに置き換える（2026-12-02 の時点で、どのブランチにも `.claude/skills`・`.agents/skills`・シンボリックリンクは無い）。GitHub Pages の公開設定は変えない。

PHASE 2 で整える共通 Skills の優先順：rewilded-regression → rewilded-save-safety → rewilded-visual-qa（スマホを含める）→ rewilded-combat-balance（装備別・難易度別）。今ある3つ（3d-model-request・change-workflow・phase-status）は共有できる形に直し、同じ役目の Skill を新しく作らない。

### 安全管理の4層（PHASE 2 で作る）

1. **リポジトリ側の保護**：GitHub Rulesets（下の手順で総監督が設定する）。
2. **共通の検査スクリプト**：Claude と Codex と委任の道具が同じものを呼ぶ。SAVE_KEY・`v:1`・three.js r128 の読み込み・最後の改行・秘密情報・生成物への伏せ字の混入を、文字列の一致だけでなく変更の中身で調べる。正当なテストや文書の変更は止めない。
3. **Claude Code の Hooks と権限**：リポジトリの `.claude/settings.json` に置く。cloud のセッションが読むのは clone した枝の `.claude/settings.json` なので、すべてのセッションで効くのは main に入ってから（main への統合には総監督の承認が要る）。
4. **Codex**：今の砂場（git とネットワークを使わない）を続け、委任のあとで検査スクリプトを自動で流す。

### 変えないこと

main への統合と正式公開には総監督の明示承認が要る。強制 push はしない。`SAVE_KEY='eiheiji_vs_beasts_v010'`・`v:1`・旧セーブとの互換を守る。three.js r128 と単一の HTML を当面続ける。ゲーム本体を全面的に書き直さない。既存の機能と PC・スマホの操作を守る。重要な物語・キャラクター・バランスを無断で変えない。追加課金・クレジット購入・API の従量課金をしない。認証情報・秘密情報・個人情報を報告や文書に書かない。未検証を検証済みと書かない。同じ原因で2回失敗したら、原因と対応案を報告する。自主実行の累計と上限を守る。

本編では `window.scene` を無条件に公開しない。外部のサービスへゲームのデータを送らない。自動で公開しない。制限のない自動ループを回さない。ツールのために three.js を勝手に更新しない。

## PHASE 0 の記録（2026-12-02、Claude Code）

### 変更前の状態

認証情報と秘密情報は含めていない。

- **cloud の環境**：個人の環境。ネットワークは制限あり（パッケージの取得元と MCP のホストは許可。追加の許可先は OpenAI の2つ）。環境変数は無し。setup script は無し。
- **Claude Code の環境の Hooks**：開始時（環境の準備の失敗の通知）と終了時（コミットしていない変更の確認）。どちらも環境側の設定で、編集できない。
- **権限**：Skill を許可。環境の設定ファイルなどの読み書きを拒否。リポジトリに `.claude/settings.json` は無い。
- **組織から同期されたプラグイン（14）**：parallax-threejs 0.4.12、frontend-design、engineering、product-management、design、code-review、github、game-trend-skills、social-media-skills、animation-studio、image-generation、cellcog、contentasoft-cad-converter、story（ClaudeStory）。
- **MCP（parallax-threejs が起動）**：chrome-devtools-mcp 1.6.0、threejs-devtools-mcp 0.2.1、@playwright/mcp 0.0.78、spector（接続できない）。
- **アカウントの Skills**：rewilded-3d-model-request・rewilded-change-workflow・rewilded-phase-status ほか、Anthropic の文書系の Skills。リポジトリには無いので Codex からは見えない。
- **Codex CLI**：0.172.0。plugin・mcp・hooks・skills（`.agents/skills`）に対応。リポジトリ側の Codex 用 Skills と Hooks は無い。

### 外部への送信の確認

| 送信 | 状態 | 対応 |
|---|---|---|
| chrome-devtools-mcp の利用統計（`play.googleapis.com`） | 既定で有効。このセッションでも監視の処理が動いていた。送り先にこの環境から届く | このセッションでは処理を止めた。環境の環境変数に `CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS=1` を足した（1.6.0 のコードで、この変数で止まることを確認）。効くのは次のセッションから |
| chrome-devtools-mcp の CrUX（性能の記録の URL を送る） | 既定で有効。止めるには起動時の `--no-performance-crux` が要る（1.6.0 に環境変数は無い）。送り先にこの環境から届く | PHASE 2 で、リポジトリの MCP の設定でこの引数を付けて起動し直す。それまでは、chrome-devtools-mcp の性能の記録（performance trace）は使わない |
| Paprika3D などの利用の通知 | まだ入れていない | 共通の停止の変数 `DO_NOT_TRACK=1` を環境に足した |
| threejs-devtools-mcp 0.2.1・@playwright/mcp 0.0.78 | 外部の送り先と利用の記録の処理は見つからなかった（パッケージの中を検索） | そのまま |
| 接続できないプラグインの MCP（github・engineering と product-management の接続先・cellcog など） | この環境のネットワークで拒否されていて、データは出ていない | プラグインの無効化（下）で起動しないようにする |

### プラグインの扱い（案）

cloud のセッションのプラグインは claude.ai から同期され、セッションの中からは無効にできない。**総監督が claude.ai の設定で無効にする**。

| プラグイン | 扱い | 理由 |
|---|---|---|
| cellcog | 無効化 | 有料の外部生成サービス。接続もできない |
| contentasoft-cad-converter | 無効化 | Windows の PC 専用。この開発では使わない |
| github | 無効化 | この組織では GitHub の MCP が廃止されていて、接続できない。GitHub の操作は `gh api` で行う |
| product-management | 無効化 | 課題管理などの外部接続先が多く、どれもつながらない。開発では使っていない |
| story（ClaudeStory） | 無効化（必要になったら戻す） | 起動できない。引き継ぎは STATUS.md と rewilded-handoff で行う |
| parallax-threejs | 維持 | PHASE 3 で本格的に使う（Chrome DevTools MCP を含む） |
| engineering・design・frontend-design・code-review | 維持 | 開発の Skills（レビュー・設計）。engineering の外部接続先はつながらないだけで害はない |
| social-media-skills・game-trend-skills・animation-studio・image-generation | 維持 | 広報（PHASE 5）で使う |

## GitHub の main の保護（総監督が設定する）

調べた状態：リポジトリは公開（個人の持ち物）、既定の枝は main、Rulesets は0件。公開リポジトリなので、無料のプランでも Rulesets を使える。Claude の GitHub App には保護の設定を変える権限が無いことも確かめた（保護の API が拒否される）。

1. GitHub でリポジトリを開き、**Settings → Rules → Rulesets → New ruleset → New branch ruleset**。
2. 名前を `protect-main` にし、**Enforcement status** を **Active** にする。
3. **Bypass list** には **Repository admin**（総監督）だけを入れる。Claude や GitHub Apps は入れない。
4. **Target branches** で **Add target → Include default branch**。
5. **Restrict deletions**・**Block force pushes**・**Require a pull request before merging** にチェックを入れる（1人で開発するので、必要な承認の数は 0 にする）。
6. **Create** を押す。
7. （任意）作業の枝のために、もう1つのルールセットを作る。対象は `develop/p3-integrated`。**Restrict deletions** と **Block force pushes** だけを付ける（Claude は push できるまま）。

こうすると、AI が main へ直接 push しても GitHub が拒否する。main への統合は、総監督が GitHub の画面でプルリクエストをマージする操作になり、AI が承認を装うことはできない。GitHub Pages は今までどおり main から配信される。


## 導入状況（2026-12-03 の確認）

方針の承認は導入の完了ではない。4つに分けて書く：未着手／登録済み（ファイルや設定がある）／設定済み（効く設定になっている）／本作で実行確認済み（実際に動かして確かめた）。

| 項目 | 状態 | 根拠 |
|---|---|---|
| 検証の環境の作り直し `tools/qa/setup.sh` | 本作で実行確認済み | 空の `.qa-cache/` から three@0.128.0・linkedom@0.18.15 を入れ直し、テストが流れた |
| テストの記録 `tools/qa/run.sh` | 本作で実行確認済み | 開始・終了・終了コード・時間・ok/FAIL を残す。終了コード0でも確かめた行が0件なら「未完了」 |
| 共通の安全検査 `tools/qa/guard-check.py`（層2） | 本作で実行確認済み | 末尾・SAVE_KEY・保存形式 v:1・three r128・秘密情報・伏せ字・素材の台帳。セーブ互換は `tests/chapter2-save.cjs` で別に確かめる |
| 共通の手順 `rewilded-combat-feedback`（`.claude/skills/`・`.agents/skills/` に通常のファイル、原本は `docs/combat-feedback-guide.md`） | Codex：本作で認識を確認済み／Claude Code：このセッションでは読み込まれていない | 2026-12-03：作業ブランチで `codex debug prompt-input` を実行すると、Codex の技能の一覧に `rewilded-combat-feedback`（`.agents/skills/`）が入っていた（モデルは呼んでいない）。Claude Code は、このセッションが既定の枝（`.claude/skills/` が無い）から始まったため、技能の一覧に出ない。原本の文書を直接読んで手順に従った。開発の枝から始めたセッションで、技能の一覧に出るかを確かめる必要がある |
| 録音・音の描き出し・1/60秒の記録（`tools/qa/sound-render.py`・`combat-audio-record.py`・`attack-capture.py`） | 本作で実行確認済み | 今回の比較の資料を作った |
| Chrome DevTools MCP の利用統計の停止 | 本作で実行確認済み | 動いている 1.6.0 の処理に `CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS` が入り、送信の監視の処理が動いていない |
| Chrome DevTools MCP の CrUX の停止 | 未設定 | 起動の引数（`--no-performance-crux`）でしか止まらず、プラグインの設定は同期されて書き換えられない。性能の記録の機能は使わない |
| Claude Code の Hooks と権限（層3） | 未着手 | 下の「Hooks がいつ効くか」。今回は作っていない。これを理由に main へ統合はしない |
| GitHub の main の保護（層1） | 未確認 | 手順は上に書いた。設定は総監督の操作。こちらからは確かめられない |
| Codex の Hooks・委任の後の自動検査（層4） | 一部が本作で実行確認済み | 委任の道具 `tools/codex-delegate.py` の安全確認（砂場・通信の遮断・秘密の環境変数・認証の不可視・秘密らしい文字列の検出）が第84回で動いた。秘密らしい文字列の検出は、コードの変数 `sk-…` を誤検出した（下の「Codex の利用枠の確かめ方」）。Codex 側の Hooks は未着手 |
| Paprika3D | 試験した・不採用 | 隔離した写しで、r128 の scene を認識しなかった（`docs/p3f-attack.md`） |
| Matt Pocock Skills・Hookify・Claude Code Setup | 未着手 | 今回の改善に要らなかった |


### Hooks がいつ効くか（2026-12-03 に確かめた）

- **一般の Claude Code の仕様**：プロジェクトの共有の設定 `.claude/settings.json`（Hooks・権限）は、作業しているフォルダにチェックアウトされているファイルを読む。どの枝かは問わない（手元の CLI なら、その枝に切り替えれば効く）。
- **この環境の起動のしかた**：このセッションは claude.ai の Web から始めた cloud のセッション（`origin: web_claude_ai`・Anthropic の cloud の環境・リポジトリ1つ）。始めるときに枝を指定していないので、既定の枝（main）を clone して作業の枝（`claude/epic-gauss-caza12`）を作っている。Claude Code の文書（設定の「cloud のセッション」の節）では、リポジトリが1つのセッションは clone したファイルの `.claude/settings.json` を読む。プロジェクトのスレッドでは読まない。複数のリポジトリのセッションでは `enabledPlugins` などしか読まない。
- **この環境での制約**：Web から既定のまま始めるセッションは main の中身で始まるので、開発の枝にだけある `.claude/settings.json` は読まれない。`develop/p3-integrated` などの枝から始めるセッション（`claude --cloud` をその枝で使う、または始める枝を指定する）なら、その枝のファイルが読まれる見込み（文書による。この環境で実際に試してはいない）。
- 以前の報告の「main に入るまで効かない」は言い過ぎだった。正しくは「Web から既定のまま始めるセッションでは、main に入るまで読まれない」。これを理由に main へ統合はしない。


### Codex の利用枠の確かめ方（2026-12-03）

- 認証の方式：`codex login status`（「Logged in using ChatGPT」）と `codex doctor`（`stored auth mode chatgpt`・`stored API key false`）。認証の保存ファイルは開かない。
- 利用枠と追加クレジット：`codex app-server` に JSON-RPC で `account/rateLimits/read` だけを送る（モデルは呼ばない。`account/rateLimitResetCredit/consume`（有料リセット）などの書き込みの操作は送らない）。2026-12-03 の結果：プラン `team`、5時間枠・週枠とも使用 0%、`credits.hasCredits=false`・`unlimited=false`・`balance=null`、リセットのクレジット 0 件、`spendControlReached=false`。→ 枠を使い切ると止まり、追加の請求には進まないと判断した。
- 使えるモデル：`codex debug models`（gpt-6.2-sol・gpt-6.2-astra など）。
- 秘密らしい文字列の検出（`SECRET_VALUE`）は `sk-` の前に語の境界を見ないので、コードの `sk-0.12`（変数 `sk` の引き算）を検出する。FAIL になった時は、`runs/<番号>/exec.jsonl` の `[redacted]` の前後を読んで誤検出かを確かめる。直すかどうかは、安全の決まりを弱めないように別に決める。
