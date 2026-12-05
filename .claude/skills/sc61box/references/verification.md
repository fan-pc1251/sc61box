# 検証の記録・実機との差・未検証事項

## 1. 根拠の区別

| 印 | 意味 | 例 |
| --- | --- | --- |
| [ソース] | sc61box のソースを読んで確認 | P/Q/R は 7 ビット(`sc61860.py`) |
| [実行] | このスキルのツールで ROMなしエミュレータ上で実行して確認(`tests/` で再現可) | LOOP は n+1 回 |
| [資料] | リポジトリの文書に記載(`doc/norom.md`, `doc/guide.en.md`, README) | PC-1350 の CALL の入口 R=56h |
| [推測] | 未検証。実機または ROM ありで確かめる必要がある | 音の高さ |
| [差異] | エミュレータ(とくに ROMなし)と実機で違うと分かっている | HLE のキー入力はチャタリング除去なし |

**[実行] はエミュレータでの事実であり、実機での事実ではない。** エミュレータは作者が実機・MAME・ROM を
もとに作ったもので、[ソース] の記述や docstring に「観察」とあるものは作者の実機観察に基づく。

## 2. 実行した検証(最新: 46 passed / 0 failed、約 0.7 秒)

実行環境: Linux、Python 3.12(uv)、ROM なし。コマンド: `uv run pytest -v .claude/skills/sc61box/tests`。
リポジトリのコミットは [generated/SOURCE_REV.txt](generated/SOURCE_REV.txt)。

### examples の実行(tests/test_examples.py、28 件)

| テスト | 内容 | 期待値(PASS) |
| --- | --- | --- |
| add16 | 16 ビット加算 ABCD+1234(MVWD/ADB/EXWD) | C104 = 01 BE 00 |
| loop_sum | 10+20+…+100(PUSH/LOOP/ADM/ADCM) | C100 = 26 02(550) |
| max_branch | 最大・最小・最大の位置(CPMA/JRC/JRZ) | C100 = C8 03 05 |
| subroutine | 8×8 乗算サブルーチン(CALL、PUSH/POP、SL/SR) | 12×13=156、255×255=FE01 |
| bcd | ADW/ADN/SBN の BCD 演算と桁あふれ | C100 = 00 00 98 01 |
| memblock | FILD・IYS で塗る、MVWD/EXWD で写す | 塗った値・写した値 |
| lcd_text_1251 / _1245 | GLYPH(HLE)で液晶に文字列(右半分は DYS) | LCD に "HELLO, PC-1251" |
| lcd_1261 | 2 行液晶(GLYPH 135F、DXL) | "PC-1261 2-LINE LCD" / "HELLO WORLD" |
| lcd_1350 | 150×32 液晶の区画・段の計算 | 4 行の文字列 |
| keyscan_port_1251 / _1261 | IA/IB ストローブで走査、→←で点を動かし ENTER で終了 | 位置と液晶の点 |
| keyscan_hle_A / _ENTER | ROM の KEYWAIT(HLE) | A→51h、ENTER→00h |
| timer_1251 | 512ms の間の 2ms フラグの数 | 256 |
| basic_call_square | BASIC の POKE/CALL/PEEK とマシン語 | S=5500、LCD 5500. |
| basic_control_1251/1261/1350/1245 | FOR/IF/GOSUB | A=55, B=40, C=2200、I=10(1251/1245)/11(1261/1350) |
| basic_strings | LEN/MID$/LEFT$/VAL/STR$ | D$="PC-1251" ほか |
| basic_array | DIM、READ/DATA | T=150, M=50 |
| call_entry_1251 / _1261 | BASIC の CALL の入口 | R=58h J=1 / R=56h J=1 |
| err_return | C=1・戻り番地+1 で BASIC エラー | "ERROR 2 IN 10" |
| repo_ball_brk | リポジトリ同梱 `programs/pc1251/ball.hex` を BRK で止める | stop=rtn |
| repo_primes | 同梱 `programs/primes.bas` | LCD "2." |
| test_all_examples_assemble | examples/*.asm がすべてアセンブルできる | — |

### 命令の動作(tests/test_instructions.py、18 件)

INC/DEC のフラグ、LOOP の回数と R、CPIA/TSIA、ADIA/SBIA の桁上がり、SL/SR(キャリーを通す)、
SC/RC が Z=1 にする、ADB の 16 ビットと P+1、IXL/IYS の先増と DP、CALL の積む順序、
MVW/EXW/FILM の P/Q の進み、ADN の BCD、SRW、LIDL、BRK(TEST 08)、Bench の開始状態(4 機種)。

### このスキルの作成中に手で確かめたこと([実行]、テスト化していないもの)

- 固定変数の番地: PC-1251 で A=C698、B$=C690(F5h のあと字)、Z=C5D0。
- PRINT の数の表示は PC-1251/1261/1350 とも右寄せで "55."。
- RUN モードで打った `PRINT 5` は ERROR 1、`5*7` は 35.(PC-1251、ROMなし BASIC)。
- アセンブラ: 10 進が既定、`C100h` はエラー、`LP &5F` はエラー。

### リポジトリ本体のテスト

`uv run pytest tests`(ROM なし)で 677 passed / 1494 skipped(ROM が要るテストは飛ばされる)。
スキルの追加でリポジトリのコードは変えていない。

## 3. エミュレータと実機の違い(分かっているもの)

| 項目 | 内容 | 根拠 |
| --- | --- | --- |
| ROM ルーチン | ROMなしでは HLE(Python の代替)。表にない入口・ROM の途中への飛び込みは動かない。返すもの以外のレジスタ・RAM は実機と違う | [資料 norom.md] |
| BASIC | ROMなし BASIC は再実装。ふるまいを合わせたが、計算の最下位桁(EXP の大きな引数、2^10 など)、乱数の種、一部の CONT、エラー位置が違う | [資料] |
| フォント | 独自に作成したフォント(番地と並びは同じ、字形は違いうる) | [資料] |
| キー入力 HLE | チャタリング除去・同時押しの扱いを省略 | [資料] |
| サイクル数 | HLE は中央値。実機は入力で数倍違うことがある | [資料] |
| CPU の細部 | MAME と違う点(WAIT、LOOP、READ、BCD の非10進の桁、LIIH など)は作者の判断 | [ソース] |
| 液晶の表示の見え方 | コントラスト・残像・点滅は再現の対象外 | [推測] |

## 4. 未検証事項(このスキルでは確かめていない)

- **実機での動作**(すべて)。実機を持たないため。
- **ROM ありのエミュレータでの動作**。ROM は著作物で同梱されず、入手もしていない。
- 音(ブザー)の高さと長さ: ヘッドレスでは音声ドライバがダミー。
- プリンタ、カセット(wav)の入出力。
- PC-1350 の KO ストローブでのキー走査、PC-1350 の BASIC CALL の入口のレジスタ(資料のみ)。
- PC-1255、PC-1260、PC-1262 での実行(RAM の範囲以外は同系統と同じ実装 [ソース])。
- 実時間の正確さ(エミュレータのサイクル数 ÷ クロックで見積もった値のみ)。
- `programs/` の同梱プログラムのうち、ball と primes 以外。
