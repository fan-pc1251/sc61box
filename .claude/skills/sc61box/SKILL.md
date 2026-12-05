---
name: sc61box
description: >-
  SHARP ポケットコンピュータ(PC-1251/1250/1255/1245/1260/1261/1262/1350)と CPU SC61860 の
  マシン語・BASIC プログラミングを、sc61box エミュレータ(このリポジトリ)でヘッドレスに
  作成→アセンブル→実行→レジスタ/メモリ/LCD 検証→修正まで行うスキル。SC61860 の命令・フラグ・
  内部RAM・メモリマップ・LCD/キーボード制御・BASIC とマシン語の連携(POKE/CALL/PEEK)・機種間の移植、
  tools/asm61860.py の書式、ROMなし実行(代替ROMルーチン)について答えるときや、ポケコン/ポケコンの
  マシン語/PC-1251/SC61860 に関するコードを書く・直す・確かめるときに使う。
---

# sc61box: SC61860 / SHARP ポケコン開発スキル

このリポジトリ(sc61box)の Python 実装を、GUI なしで呼び出す補助 CLI `scripts/sc61.py` を中心に、
**書く → アセンブル → 実行 → 確認 → 直す** を自律的に回す。ROM は不要(ROMなしモード)。

## 前提

- リポジトリのルートで `uv run python .claude/skills/sc61box/scripts/sc61.py ...` を実行する
  (依存は `uv sync` で入る。`uv` がなければ `pip install pygame-ce pillow typer` 後に `python3`)。
  以下 `sc61` はこのコマンドの略。
- ROM はシャープの著作物で同梱されていない。ROM を探したり作ったりしない。ROMなしでは
  ROM ルーチンは**代替ROMルーチン(HLE)のある入口だけ**動き、他の ROM 番地へ飛ぶと停止する。
- 事実の確度を区別して答える(下の「根拠の区別」)。

## 基本の手順

1. **仕様を決める**: 機種、置く番地(RAM内。PC-1251 は `C000`〜が定番)、入出力(メモリ番地/レジスタ/LCD)。
   機種の番地は `sc61 info --model 1251`、詳細は下の参照資料。
2. **書く**: `examples/*.asm` を雛形に。書式は [references/assembler.md](references/assembler.md)。
   命令の意味とフラグは [references/instructions.md](references/instructions.md)。
3. **アセンブル**: `sc61 asm prog.asm -o prog.hex`(ROM ルーチン名を使うなら `--rom 1251`)。
4. **実行と検証**(期待値を付けると PASS/FAIL と終了コードで判定できる):
   ```sh
   sc61 run prog.asm --model 1251 --poke C100=0C0D --expect-mem C102=9C00 --expect-stop rtn
   sc61 run prog.asm --lcd --expect-lcd "HELLO"          # LCD の文字とドット絵
   sc61 run prog.asm --key RIGHT@0-0.3 --key ENTER@0.5   # キーを押す時間帯(秒)
   sc61 basic prog.bas --asm sub.asm --expect-var S=5500 --expect-lcd 5500   # BASIC + マシン語
   ```
   マシン語は開始番地から実行し、最後の `RTN` で戻ると `stop=rtn`。
5. **不具合の分析**: `--trace N`(先頭N命令のレジスタ推移)、`--brk ADDR`(停止)、
   `--brk ADDR --watch N`(止めずにN回表示)、`--dump ADDR:LEN`、`--iram-dump`、`--lcd`。
   典型的な原因は [references/tooling.md](references/tooling.md) の「よくある不具合」。
6. **直して再実行**し、期待値がすべて PASS になったものを出力する。検証したコマンドも添える。

## 参照資料(必要なときに読む)

| 知りたいこと | ファイル |
| --- | --- |
| CPU の構造(レジスタ=内部RAM、P/Q/R/DP、フラグ、スタック、ポート、タイマ、TEST) | [references/cpu.md](references/cpu.md) |
| 命令の動作・フラグ・定石 | [references/instructions.md](references/instructions.md) |
| 全オペコード・バイト数・サイクル数(ソースから生成) | [references/generated/opcodes.md](references/generated/opcodes.md) |
| **PC-1251 の詳細**(メモリ、LCD、キー、BASIC の作業域、CALL の約束) | [references/pc1251.md](references/pc1251.md) |
| 機種ごとの違いと移植 | [references/models-porting.md](references/models-porting.md) |
| LCD・キーボード・音(全機種) | [references/lcd-keyboard.md](references/lcd-keyboard.md) |
| BASIC とマシン語の連携、変数の形式 | [references/basic-integration.md](references/basic-integration.md) |
| ROM ルーチンの入口(HLE の有無、J=1 の要否) | [references/generated/rom_routines.md](references/generated/rom_routines.md)、仕様は `doc/norom.md` |
| アセンブラ(tools/asm61860.py)の書式と制限 | [references/assembler.md](references/assembler.md) |
| sc61.py の全オプション、デバッグ手順、よくある不具合 | [references/tooling.md](references/tooling.md) |
| 何がどの根拠で確かめられているか、実機との差、未検証事項 | [references/verification.md](references/verification.md) |
| ソースファイル対応表、リポジトリ更新時の手順、外部資料の追加方法 | [references/sources.md](references/sources.md) |

例題の一覧と確かめるコマンド: [examples/README.md](examples/README.md)。
生成表: `references/generated/`(opcodes, keys, rom_routines, models, charset_1251)。
リポジトリ更新後は `uv run python .claude/skills/sc61box/scripts/gen_tables.py` で作り直す。

## 根拠の区別(回答では必ず明示する)

- **[ソース]** sc61box のソースコードで確認(ファイル名を添える)
- **[実行]** このスキルのツールでエミュレータ上で実行して確認(`tests/` に再現手順)
- **[資料]** リポジトリの文書(`doc/norom.md`, `doc/guide.en.md`, README)に記載
- **[推測]** 未検証。実機・ROMありでの確認が必要
- **[差異]** エミュレータ(とくに ROMなし)と実機で違うと分かっていること

エミュレータで動いた ≠ 実機で動く。ROMなしの代替ROMルーチン、タイミング、フォントは実機と異なりうる
([references/verification.md](references/verification.md))。実行できなかった検証を成功扱いにしない。

## 最小の例(PC-1251)

```asm
        ORG  &C000
START:  LIDP &C100       ; DP = C100
        LDD              ; A = (DP)
        ADIA 1           ; A = A + 1
        STD              ; (DP) = A
        RTN
```
`sc61 run inc.asm --poke C100=41 --expect-mem C100=42 --expect-stop rtn` → `PASS`。
BASIC からは `POKE &C100,65:CALL &C000:PRINT PEEK &C100`。

## 他のエージェント(Codex など)で使う

このフォルダは Agent Skills の形式(`SKILL.md` の `name`/`description` と、必要なときに読む
`references/`・`scripts/`)だけでできており、Claude 固有の機能に依存しない。
- 使うエージェントのスキルの置き場所に、このフォルダをコピーするかリンクする
  (置き場所はエージェントと版による。例: リポジトリの `.agents/skills/sc61box`)。
- `scripts/sc61.py` はリポジトリを上へたどって探す。フォルダを外へ置いたときは
  `SC61BOX_REPO=/path/to/sc61box` を設定する。必要なのは Python(リポジトリは 3.10 以上。確認は 3.12)と `uv sync` の依存だけ。

## 自己テスト

`uv run pytest -q .claude/skills/sc61box/tests`(例題とCPU命令の動作を ROMなしで検証。46件、約1秒)。
