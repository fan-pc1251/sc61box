# 例題(すべて ROMなしのエミュレータで実行して確認済み)

リポジトリのルートで実行する。`sc61` = `uv run python .claude/skills/sc61box/scripts/sc61.py`、
`E` = `.claude/skills/sc61box/examples`。下のコマンドは `tests/test_examples.py` と同じもので、
すべて PASS(終了コード 0)になる。新しいプログラムを書くときの雛形にする。

## マシン語(PC-1251、ORG C000)

| ファイル | 内容 | 確かめるコマンド |
| --- | --- | --- |
| `add16.asm` | 16 ビット加算(MVWD → ADB → EXWD) | `sc61 run $E/add16.asm --poke C100=3412CDAB --expect-mem C104=01BE00 --expect-stop rtn` |
| `loop_sum.asm` | 10+20+…+100 = 550(PUSH/LOOP、IXL、ADM/ADCM) | `sc61 run $E/loop_sum.asm --expect-mem C100=2602` |
| `max_branch.asm` | 最大・最小・最大の位置(CPMA と JRC/JRZ) | `sc61 run $E/max_branch.asm --expect-mem C100=C80305` |
| `subroutine.asm` | 8×8→16 ビット乗算のサブルーチン(CALL、PUSH/POP、SL/SR) | `sc61 run $E/subroutine.asm --poke C100=0C0D --poke C104=FFFF --expect-mem C102=9C00 --expect-mem C106=01FE` |
| `bcd.asm` | BCD の ADW/ADN/SBN と桁あふれ | `sc61 run $E/bcd.asm --expect-mem C100=00009801` |
| `memblock.asm` | FILD・IYS で塗る、内部RAM 経由で外部メモリを写す | `sc61 run $E/memblock.asm --expect-mem C300=000102030405060708090A0B0C0D0E0F` |
| `timer.asm` | 512ms の間の 2ms タイマの数(TEST 01/02、OUTC ビット1) | `sc61 run $E/timer.asm --expect-mem C100=0001` |
| `square.asm` | BASIC から呼ぶ 2 乗(下の call_square.bas 用) | (BASIC の例で確認) |

## 液晶・キー

| ファイル | 内容 | 確かめるコマンド |
| --- | --- | --- |
| `lcd_text.asm` | ROM の GLYPH で 24 桁液晶に文字列(右半分は逆順 DYS)。`-D MODEL=1245` で PC-1245 版 | `sc61 run $E/lcd_text.asm --rom-names -D MODEL=1251 --lcd --expect-lcd "HELLO, PC-1251"` |
| `lcd_1261.asm` | PC-1261 の 2 行液晶(GLYPH 135F、DXL) | `sc61 run $E/lcd_1261.asm --model 1261 --rom-names --expect-lcd "HELLO WORLD"` |
| `lcd_1350.asm` | PC-1350 の 150×32 液晶(番地計算、自己書き換えの LIDP) | `sc61 run $E/lcd_1350.asm --model 1350 --expect-lcd "4 LINES OF 24"` |
| `keyscan_port.asm` | ポートを直接走査して点を動かす(→←、ENTER で終了)。1251/1261 両用 | `sc61 run $E/keyscan_port.asm -D MODEL=1251 --key RIGHT@0-0.27 --key ENTER@0.5 --expect-mem C100=05 --expect-mem F805=7F` |
| `keyscan_hle.asm` | ROM の KEYWAIT でキーを待つ | `sc61 run $E/keyscan_hle.asm --rom-names --key A@0.1-0.2 --expect-mem C100=51` |

## BASIC との連携

| ファイル | 内容 | 確かめるコマンド |
| --- | --- | --- |
| `basic/call_square.bas` + `square.asm` | POKE → CALL → PEEK | `sc61 basic $E/basic/call_square.bas --asm $E/square.asm --expect-var S=5500` |
| `call_entry.asm` | CALL の入口の R と J を記録 | `sc61 basic --asm $E/call_entry.asm -D MODEL=1251 --line "10 CALL &C000" --expect-mem C100=5801` |
| `err_return.asm` | C=1・戻り番地+1 で BASIC エラーを返す | `sc61 basic --asm $E/err_return.asm --line "10 CALL &C000" --expect-lcd "ERROR 2 IN 10"` |
| `basic/control.bas` | FOR/IF/GOSUB(機種で FOR の終値が違う) | `sc61 basic $E/basic/control.bas --expect-var C=2200 --expect-var I=10`(1261/1350 は I=11) |
| `basic/strings.bas` | 文字列関数 | `sc61 basic $E/basic/strings.bas --expect-var 'D$=PC-1251' --expect-var G=1252` |
| `basic/array.bas` | DIM と READ/DATA | `sc61 basic $E/basic/array.bas --expect-var T=150 --expect-var M=50` |

## 新しい例題を足すとき

1. `xxx.asm`(先頭のコメントに目的・入出力・実行コマンド・期待値)を書く。
2. `sc61 run` で期待値付きで PASS させる。
3. `tests/test_examples.py` の `CASES` に同じ argv を足し、`uv run pytest -q .claude/skills/sc61box/tests`。
4. この表に 1 行足す。
