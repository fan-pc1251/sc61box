# SC61860(ESR-H)CPU アーキテクチャ

根拠: [ソース] `sc61box/sc61860.py`(CPUコア)、`sc61box/machine.py`(バス・ポート・タイマ)、
`sc61box/audio.py`(ブザー)。命令ごとの詳細は [instructions.md](instructions.md)、
バイト数とサイクル数は [generated/opcodes.md](generated/opcodes.md)。

## 1. レジスタは内部RAM

SC61860 の汎用レジスタは CPU 内蔵の RAM(96 バイト、番地 00h〜5Fh)の先頭に割り当てられている。
命令は「内部RAMの番地」として扱うので、`LP 2` で P を A に向ければ `(P)` 系命令で A を操作できる。

| 内部RAM | 名前 | 主な用途 |
| --- | --- | --- |
| 00h | I | ブロック命令の回数-1(MVW, FILD, ADN…)、ループカウンタ |
| 01h | J | ブロック命令(MVB, EXB, MVBD…)の回数-1。ROM の多くは J=1 を前提(→ J_ONE) |
| 02h | A | アキュムレータ |
| 03h | B | A と組で BA(16ビット、上位B)。EXAB で交換 |
| 04h/05h | XL/XH | X ポインタ(16ビット)。IX/DX/IXL/DXL |
| 06h/07h | YL/YH | Y ポインタ。IY/DY/IYS/DYS |
| 08h〜0Bh | K, L, M, N | 汎用(INCK/DECK… がある) |
| 0Ch〜5Bh | — | 作業域とスタック(スタックは R から下へ伸びる) |
| 5Ch | IA | ポートA出力値(OUTA で出す。キーのストローブ) |
| 5Dh | IB | ポートB出力値(OUTB。キーのストローブ、プリンタ) |
| 5Eh | FO | ポートF出力値(OUTF。カセット/プリンタのデータ) |
| 5Fh | CP | ポートC出力値(OUTC。表示ON、タイマリセット、HALT、電源、ブザー) |

内部RAMの外にあるレジスタ:

| 名前 | 幅 | 説明 |
| --- | --- | --- |
| P | 7ビット | 内部RAMポインタ。`LP l`(1バイト, l<40h)、`LIP n`、`STP`、`INCP/DECP` |
| Q | 7ビット | 第2の内部RAMポインタ(MVW/EXW/ADW の転送元)。`LIQ n`、`STQ`。多くの命令が副作用で書き換える |
| R | 7ビット | スタックポインタ。`STR`/`LDR` |
| DP | 16ビット | 外部メモリのデータポインタ。`LIDP nm`、`LIDL n`(下位だけ)、IX/IY 系の副作用 |
| PC | 16ビット | プログラムカウンタ |
| C, Z | 1ビットずつ | キャリーとゼロ。**フラグはこの2つだけ**(符号・オーバーフローはない) |
| H | 8ビット | PTC が積む DTC の件数(内部) |

P/Q/R の値は 7 ビットに丸められる(`& 0x7F`)[ソース]。

## 2. スタック

- `push`: R ← R−1、(R) ← 値。`pop`: 値 ← (R)、R ← R+1 [ソース `SC61860.push/pop`]。
- `CALL nm`/`CAL` は戻り番地の**上位を先に**積む → (R)=下位、(R+1)=上位。`RTN` は逆順に取り出す。
- `PUSH` は A を積む、`POP` は A に取り出す。
- `LOOP d`: (R) を 1 減らし、借りが出なければ後ろへ飛ぶ。借りが出たら (R) を捨てて抜ける。
  → `PUSH` した値 n に対し本体は **n+1 回**実行 [実行 `tests/test_instructions.py::test_loop_runs_n_plus_1_times`]。
- `LEAVE`: (R) ← 0。直後の LOOP で抜ける(ループの途中脱出)。
- スタックは内部RAMの作業域を食う。深い再帰は 0Ch 付近まで下りて変数を壊す。
- sc61 の `run`(作業欄 Bench)は開始時に R=5Ch とし、戻り先 0000h を積む(R=5Ah)。最後の RTN で
  0000h に戻ると「RTNで戻った」として止まる [ソース `workbench.py _prepare` / 実行]。
- BASIC の CALL から入ったときのスタックは機種ごとに違う([basic-integration.md](basic-integration.md))。

## 3. メモリ空間(16ビット、64KB)

内部 ROM 8KB(0000h〜1FFFh、CAL で 2 バイト呼び出し可能)+ 外部の BASIC ROM / RAM / 液晶RAM。
機種別の配置は [generated/models.md](generated/models.md) と [models-porting.md](models-porting.md)。
外部メモリへのアクセスは DP 経由(LDD/STD/MVDM/MVMD/MVWD/EXWD/FILD…)か X/Y 経由(IXL/IYS…)だけ。
**外部→外部の直接転送命令はない**ので、内部RAMを経由する(`examples/memblock.asm`)。

## 4. ポートと入出力命令

| 命令 | 動作 |
| --- | --- |
| `OUTA` | (5Ch) をポートAに出す。Q←5Ch |
| `OUTB` | (5Dh) をポートBに出す。Q←5Dh |
| `OUTC` | (5Fh) をポートC(制御)に出す。Q←5Fh |
| `OUTF` | (5Eh) をポートFに出す。Q←5Eh |
| `INA` | A ← ポートAの入力(キーマトリクス)。Z=(A==0) |
| `INB` | A ← ポートBの入力(モードスイッチ、プリンタの応答)。Z=(A==0) |
| `TEST n` | Z ← ((信号 & n) == 0)。読むとタイマのフラグは消える |

ポートC(OUTC)のビット [ソース `machine.py out_c`, `audio.py`]:

| ビット | 意味 |
| --- | --- |
| 0 | 表示ON(PC-1251/1245。PC-1261系・PC-1350 はこのビットで消えない) |
| 1 | 2ms/512ms カウンタのリセット(立っているタイマのフラグも消える) |
| 2 | HALT: キー入力か 512ms タイマで起きるまで止まる |
| 3 | 電源OFF |
| 6〜4 | ブザー: 0,4=LOW 1,5=HIGH 2=2kHz発振 3=4kHz発振 6,7=カセット入力を出す。マシン語の音は 5 と 4 を交互に書くことが多い |

TEST の信号ビット [ソース `machine.py test_bits`]:

| ビット | 信号 |
| --- | --- |
| 01h | 512ms タイマ(読むと消える) |
| 02h | 2ms タイマ(読むと消える) |
| 08h | BRK(ON)キー |
| 40h | 裏の RESET ボタン |
| 80h | カセット入力 Xin |

## 5. クロックとタイミング

- PC-1251/1250/1255/1245: 576kHz、命令サイクル 192kHz(1サイクル≒5.21µs)[ソース `machine.CLOCK`]。
- PC-1260/1261/1262/1350: 768kHz、命令サイクル 256kHz。エミュレータは時刻を 192kHz 単位で数え、
  CPU サイクルに 3/4 を掛けて足す(`Model.ratio`)[ソース]。
- 2ms フラグは 384 時刻単位(192000/500)ごと、512ms は 2ms の 256 回ごと
  [実行 `examples/timer.asm`: 512ms の間に 2ms フラグ 256 回]。タイマはクロック差によらず実時間。
- `WAIT n` は 6+n サイクル(MAME は 9+2n。エミュレータの選択)[ソース]。

## 6. エミュレータの CPU が MAME と違う所(sc61860.py の docstring)

READ/READM を 1 バイト命令に、LOOP は抜けるときだけ回数を捨てる、WAIT のサイクル、CUP/CDN の動作、
IYS/DYS/PTC/DTC のサイクル、ANID/ORID/TSID が変更前の (DP) を (R−1) に置く、72h/73h/76h/77h を
LIIH(2バイト)とする、ADN/SBN/ADW/SBW を 2 進加算+DAA 補正とする(非10進の桁で結果が違う)。
これらは実機の観察やソフトの動作に基づく作者の判断で、[ソース] として確認済みだが、実機での
個別検証はこのスキルでは行っていない [推測→[verification.md](verification.md)]。

## 7. 未定義の命令

表にないオペコードは「何もしない 2 サイクル」として実行される [ソース `_build` の末尾]。
実機の動作は不明なので使わない。
