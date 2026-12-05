# BASIC とマシン語の連携

根拠: [資料] `doc/norom.md`(「CALLで呼ぶときに渡すものと戻り方」「数の形式」「ROMなしのBASIC」)、
`doc/guide.en.md`(プログラムファイル)。[ソース] `sc61box/basic/`、`sc61box/programs.py`、
`sc61box/basictext.py`。[実行] `examples/basic/*.bas`、`examples/call_entry.asm`、`examples/err_return.asm`。

## 1. 基本: POKE で置き、CALL で呼び、PEEK で読む

```basic
10 POKE &C000,&10,&C1,&00,&57,&74,&01,&52,&37
15 REM LIDP C100 / LDD / ADIA 1 / STD / RTN
20 POKE &C100,65
30 CALL &C000
40 PRINT PEEK &C100
```
→ 液晶に `66.` [実行]。
- 引数・結果は決めた番地を介すのが簡単(`examples/square.asm` + `basic/call_square.bas`: S=5500 [実行])。
- 大きなマシン語は `.hex` にして、`.bas` の `# hex:` で先に書き込む(下の §5)。
- `sc61 basic prog.bas --asm sub.asm` で、アセンブルしたマシン語を NEW のあと BASIC の前に置ける。

## 2. CALL の約束(機種別)

| | PC-1251系 | PC-1261系 | PC-1350 |
| --- | --- | --- | --- |
| 入口の J | 1 [実行] | 1 [実行] | 1 [資料] |
| 入口の R | 58h [実行] | 56h [実行] | 56h [資料] |
| 他の入口の値 | 決まっていない。表示は OFF(Cポートのビット0=0) | X=行の中の位置、A=00h、B=66h、Y=66DDh [資料] | 56/57h に戻り番地、58/59h に BASIC の続きへの戻り番地 [資料] |
| ふつうに戻る | `RTN`(C=0)。C6B1h の指す位置の次から続ける | `RTN` | C=0 で、X の次のバイトから続きを読む |
| エラーで戻る | C=1 にして戻り番地+1 へ `RTN`、番号は (14h) [実行 err_return] | — | C=1、番号は (34h) [資料] |
| BREAK で止める | (15h) のビット5・4=1、ビット0=0 で戻る(30h など)[資料] | — | — |

- PC-1251系で CALL の後の BASIC の読み位置は C6B1h/C6B2h(CALL の番地を読み終えた最後のバイト)。
  マシン語が CALL の後ろのデータを自分で読み、C6B1h を進めれば、そのデータを BASIC が読み飛ばす [資料]。
- **CALL から入るとき PC-1251系は表示が OFF**。マシン語で表示を出すなら `OUTC` でビット0 を立てる。
- 内部RAM は BASIC も使う。戻る前に壊してはいけない範囲は明記されていない [推測]: 実績のある例は
  08h〜0Bh(K〜N)、10h・11h を作業に使って問題なく戻れた [実行]。
- RUN モードで打った行の CALL と、プログラムの中の CALL で、エラーの出方が違う [資料]。

## 3. 変数の形式

数は 8 バイトの BCD 浮動小数点(内部RAM 20h〜27h の演算X、28h〜2Fh の演算Y も同じ形)[資料 doc/norom.md]:

| バイト | 中身 |
| --- | --- |
| 0 | 指数の百の位と十の位(BCD) |
| 1 | 上位4ビット=指数の一の位、下位4ビット=符号(0 正、8 負) |
| 2〜7 | 仮数 12 桁(BCD)。先頭の桁が 1 の位 |

指数は 3 桁の 10 の補数(999 が −1)。例: 1 = `00 00 10 00…`、−1 = `00 08 10 00…`、
123 = `00 20 12 30 00…`、0.5 = `99 90 50 00…`、0 は全部 00。

[実行] PC-1251 で `A=123:Z=-1:B$="OK"` の後:
`C698: 00 20 12 30 00 00 00 00`(A)、`C5D0: 00 08 10 00 …`(Z)、`C690: F5 5F 5B 00 …`(B$)。

| | PC-1251系 | PC-1261系 | PC-1350 |
| --- | --- | --- | --- |
| 固定変数 n 番目(A=1 … Z=26)の番地 | C6A0 − 8n | 65D0 − 8n | 6D00 − 8n |
| 文字列の固定変数 | F5h の後に 7 字(同じ番地。A と A$ は共用) | 同じ形 | 同じ形 |
| 文字コード | 本体独自([generated/charset_1251.md](generated/charset_1251.md)) | ASCII | ASCII |
| 配列のポインタ | C6FC | 66FC | 6F07 |

マシン語から変数を直接読むと、引数を POKE で渡す手間が省ける(例: A の値の 1 の位 =
C69A の上位4ビット、ただし指数を見て桁位置を決める)。整数への変換は ROM の `F2I` 系
([generated/rom_routines.md](generated/rom_routines.md))。

## 4. ROMなし BASIC の注意

- BASIC 自体がエミュレータの再実装(`sc61box/basic/`)。実機と同じにしたのは「ふるまい」で、作りは独自 [資料]。
- 計算の作業に液晶RAM(1251系 F800〜F80F・F840〜F87F)を使う。計算中は表示 OFF(1251系)。
- `FOR I=1 TO 10 … NEXT` の後の I: 1251系 10、1261系/1350 11 [実行]。
- 表にない ROM の番地へ入ると CALL はそこで止まり、プログラムなら BREAK 扱い [資料]。
  `sc61 basic` の JSON の `reason` に止まった番地が出る。
- 実機の ROM の中の数表や近似誤差に依存する値(EXP の大きな引数など)は違う [資料][差異]。

## 5. プログラムファイル(.bas / .hex)

`.bas` は BASIC のテキスト。`#` で始まる行は設定(`sc61box/programs.py`、`doc/guide.en.md`):

| 行 | 意味 |
| --- | --- |
| `# title: 名前` | 一覧の名前 |
| `# run: 文字列` | 実行で打つもの(既定 RUN)。`CALL &C300` など。複数行可 |
| `# mode: PRO` | `# run:` を PRO モードで打つ |
| `# hex: file.hex` | 先に書き込むダンプ |
| `# bin: file.bin &C300` | 先に書き込むバイナリと番地 |
| `# setup: EQU#43` | NEW のあと BASIC の前に PRO モードで打つ |
| `# after: file.hex` | 実行の文字列を打った後に書き込む |
| `# model: 1251,1245` | 動く機種 |
| `# ram: 6800-7FFF` | RAM を広げる |
| `# card: 16` | PC-1350 の RAM カード |
| `# data: C100-C17F` | 逆アセンブルで DB にする範囲 |
| `# norom: 説明 / off / basic` | ROMなしでの扱い |

`.hex` は `番地 : バイト…` の行の並び。`;` 以降はコメント、行末の `:xx` はチェックサム(和の下位2桁)。
`tools/asm61860.py`(と `sc61 asm`)の出力はこの形。`sc61 basic prog.bas` は同名の `.hex` も読む。

## 6. sc61 での確かめ方

```sh
sc61 basic examples/basic/call_square.bas --asm examples/square.asm --expect-var S=5500 --expect-lcd 5500
sc61 basic --line "10 A=123" --line "20 B\$=\"OK\"" --expect-var A=123 --expect-var 'B$=OK' --dump C690:16
sc61 basic --asm sub.asm --line "10 CALL &C000" --expect-mem C100=5801
sc61 basic prog.bas --type "5\n" --until-idle            # INPUT に答える
sc61 basic prog.bas --list                               # RAM 上のプログラムを表示
```
