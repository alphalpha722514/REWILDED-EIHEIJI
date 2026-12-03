---
name: rewilded-combat-feedback
description: REWILDED EIHEIJI で、攻撃の手応え（振る音・命中音・体の動き・敵の見た目の反応）を現行と比べるとき、音を作り直すとき、演出の乱数が戦闘に影響しないか確かめるときに使う。
---

# 戦闘の手応えの比較と検証

手順の原本は `docs/combat-feedback-guide.md`。最初にそれを読み、その順に進める。

- 検証の環境は `source tools/qa/setup.sh`、テストは `tools/qa/run.sh`、安全検査は `python3 tools/qa/guard-check.py`。
- 音は `tools/qa/sound-render.py`（単体の描き出しと数値）と `tools/qa/combat-audio-record.py`（ゲームの中の録音）、時刻の照合は `tools/qa/attack-capture.py`、乱数の照合は `tools/p3f-duel-sim.cjs`。
- 人が聴いていない音を「試聴済み」と書かない。自動の合格を「面白くなった」と書かない。
