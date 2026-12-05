# SC61860 命令の動作・フラグ・定石

根拠: [ソース] `sc61box/sc61860.py` の `_build`(1 命令ずつの実装)。✔ を付けたものは
`tests/test_instructions.py` で [実行] 確認済み。バイト数・サイクル数は [generated/opcodes.md](generated/opcodes.md)。
記法: (P) = 内部RAMの P 番地、(DP) = 外部メモリの DP 番地、n = 即値1バイト、nm = 2バイト(上位が先)。

## 読み込み・転送

| 命令 | 動作 | フラグ |
| --- | --- | --- |
| `LII n` `LIJ n` `LIA n` `LIB n` | I/J/A/B ← n | — |
| `LP l` (1バイト 80h+l) / `LIP n` / `LIQ n` | P ← l(l<40h) / P ← n / Q ← n | — |
| `LIDP nm` / `LIDL n` | DP ← nm / DP の下位 ← n ✔ | — |
| `LDP` `LDQ` `LDR` | A ← P / Q / R | — |
| `STP` `STQ` `STR` | P / Q / R ← A & 7Fh | — |
| `LDM` / `EXAM` | A ← (P) / A ⇔ (P) | — |
| `EXAB` / `SWP` / `CLRA` | A⇔B / A の上下4ビット交換 ✔ / A ← 0 | — |
| `LDD` / `STD` | A ← (DP) / (DP) ← A | — |
| `MVDM` / `MVMD` | (DP) ← (P) / (P) ← (DP) | — |
| `READ` (56h) / `READM` (54h) | A / (P) ← (PC+1)。1バイト命令で、次のバイトは命令として残る | — |
| `PUSH` / `POP` | A を積む / A に戻す | — |

## ポインタ X/Y(DP も同時に設定)

| 命令 | 動作 |
| --- | --- |
| `IX` / `DX` / `IY` / `DY` | X(Y) ← ±1、**DP ← 新しい X(Y)**、Q ← 05h(07h) |
| `IXL` / `DXL` | X ← ±1、DP ← X、**A ← (DP)**(先に増減してから読む)✔ |
| `IYS` / `DYS` | Y ← ±1、DP ← Y、**(DP) ← A**(先に増減してから書く)✔ |

→ 連続読み出しは X = 先頭−1、連続書き込みは Y = 先頭−1 で始める。
DP を計算した番地にしたいときは「Y = 番地+1 にして `DY`」が簡単(`examples/keyscan_port.asm`)。

## 増減(I, J, A, B, K, L, M, N と P)

| 命令 | 動作 | フラグ |
| --- | --- | --- |
| `INCI` `INCJ` `INCA` `INCB` `INCK` `INCL` `INCM` `INCN` | +1、Q ← レジスタの番地 | Z=C=(結果==0) ✔ |
| `DECI` … `DECN` | −1、Q ← レジスタの番地 | Z=(結果==0)、C=(結果==FFh) ✔ |
| `INCP` / `DECP` | P ±1 | — |

カウンタの定石: `LII n` … `DECI` / `JRNC 先頭` で n+1 回。

## 算術(2進)

| 命令 | 動作 | フラグ |
| --- | --- | --- |
| `ADIA n` / `SBIA n` | A ← A ± n | C=桁上がり/借り、Z ✔ |
| `ADIM n` / `SBIM n` | (P) ← (P) ± n | C, Z |
| `ADM` / `SBM` | (P) ← (P) ± A | C, Z |
| `ADCM` / `SBCM` | (P) ← (P) ± A ± C | C, Z |
| `ADB` / `SBB` | 16ビット: (P,P+1) ← (P,P+1) ± (A,B)。(P)が下位。**終わると P=P+1** | C, Z=(2バイトとも0) ✔ |

16ビットの +1: `LP lo` `ADIM 1` `LP hi` `LIA 0` `ADCM`。

## 論理・比較・ビット検査

| 命令 | 動作 | フラグ |
| --- | --- | --- |
| `ANIA n` `ORIA n` | A ← A &/| n | Z のみ(C 不変) |
| `ANIM n` `ORIM n` | (P) ← (P) &/| n | Z |
| `ANMA` `ORMA` | (P) ← (P) &/| A | Z |
| `TSIA n` `TSIM n` `TSMA` | A&n / (P)&n / (P)&A を調べるだけ | Z=(結果==0)、値は不変 ✔ |
| `ANID n` `ORID n` `TSID n` | (DP) に対して同じ。**変更前の (DP) を (R−1) に置く**(スタックの直下を壊す) | Z |
| `CPIA n` `CPIM n` `CPMA` | A−n / (P)−n / (P)−A を計算するだけ | Z=(等しい)、C=(左辺<右辺) ✔ |

比較の分岐: 「A < n なら」→ `CPIA n` / `JRC`、「A ≥ n なら」→ `JRNC`、「A == n」→ `JRZ`。
「A > n」は `JRC`/`JRZ` を両方除く(`examples/max_branch.asm`)。符号付き比較は自分で上位ビットを見る。

## シフト・回転

| 命令 | 動作 |
| --- | --- |
| `SL` | A ← (A<<1) | C、C ← 旧ビット7(**キャリーを通す回転**)✔ |
| `SR` | A ← (C<<7) | (A>>1)、C ← 旧ビット0 ✔ |
| `SLW` | (P) から番地の小さい方へ I+1 バイトを 4 ビット左へ(P が最下位バイトの BCD 数×16) |
| `SRW` | (P) から番地の大きい方へ I+1 バイトを 4 ビット右へ(12 34 → 01 23)✔ |

ただのシフトにするには先に `RC` で C=0 にする。`SC`/`RC` は C を 1/0 にし、**どちらも Z=1** にする ✔。

## BCD(10進)多バイト演算

| 命令 | 動作 |
| --- | --- |
| `ADN` / `SBN` | (P) から**番地の小さい方へ** I+1 バイトの BCD 数 ± A(A は最下位バイトにだけ足す) |
| `ADW` / `SBW` | (P..) ± (Q..)、どちらも番地の小さい方へ I+1 バイト(最後に Q はさらに −1) |

フラグ: C=桁あふれ/借り、Z=(結果がすべて0)。P は最下位バイト(大きい番地)を指して始める ✔
(`examples/bcd.asm`)。BASIC の数値(仮数12桁BCD)の計算と同じ仕組み。
エミュレータは「2進で足して DAA と同じ補正」[ソース]。A〜F の桁を含むと MAME と結果が違う。

## ブロック転送・塗りつぶし

| 命令 | 動作 | 終わったあと |
| --- | --- | --- |
| `MVW` / `MVB` | (P) ← (Q) を I+1 / J+1 バイト(番地の大きい方へ) | P,Q は +I+1 ✔ |
| `EXW` / `EXB` | (P) ⇔ (Q) を I+1 / J+1 バイト | 同上 |
| `MVWD` / `MVBD` | (P) ← (DP) を I+1 / J+1 バイト | P は +I+1、DP は **最後に読んだ番地** |
| `EXWD` / `EXBD` | (P) ⇔ (DP) を I+1 / J+1 バイト | 同上 |
| `FILM` | (P) ← A を I+1 バイト | P は +I+1 ✔ |
| `FILD` | (DP) ← A を I+1 バイト | DP は最後に書いた番地 |
| `DATA` (35h) | (P) ← (BA) を I+1 バイト、BA は進む | アセンブラ未対応(`DB 35h`) |

内部RAM → 外部メモリへの「写し」命令はない → `EXWD`(交換)を使う(内部RAM側には外部の古い値が入る)。

## 分岐・呼び出し

| 命令 | 動作 |
| --- | --- |
| `JP nm` `JPZ` `JPNZ` `JPC` `JPNC` | 絶対分岐(3バイト、成立しても 6 サイクル) |
| `JRP d` `JRM d` / `JRZP` `JRZM` `JRNZP` `JRNZM` `JRCP` `JRCM` `JRNCP` `JRNCM` | 相対分岐(2バイト)。基点は**オフセットのバイトの番地**(命令の番地+1)、P=前へ +d、M=後ろへ −d(0〜255)。アセンブラは `JR`/`JRZ`/`JRNZ`/`JRC`/`JRNC` + ラベルで向きを自動選択 |
| `LOOP d` | (R)−1、借りがなければ後ろへ d。抜けるとき (R) を捨てる。PUSH n で n+1 回 ✔ |
| `CALL nm` | 戻り番地(上位→下位の順に積む)を積んで nm へ ✔ |
| `CAL nnnn` | 2バイトの CALL(0000h〜1FFFh、内部ROM専用)。`E0h+上位5ビット, 下位` |
| `RTN` | 戻る |
| `PTC h,nm` + `DTC` | 多分岐: PTC が件数 h を覚え nm を戻り先として積む。DTC は A を表 `DB 値,hi(先),lo(先)` × h 行と比べて一致した先へ。なければ続く `DB hi,lo` の先へ。行き先の処理が RTN すると nm に戻る |

## 入出力・その他

`INA` `INB` `OUTA` `OUTB` `OUTC` `OUTF` `TEST n` → [cpu.md](cpu.md) §4。
`WAIT n`(6+n サイクル待つ)、`NOPW`(2)、`NOPT`(3)、`LEAVE`((R)←0、LOOP を抜けさせる)、
`CUP`/`CDN`(カセット入力の変化を待つ。ROM のテープ処理用。アセンブラ未対応)、
`LIIH n`(72h/73h/76h/77h、非公式。I←H、H←n、Z←0。アセンブラ未対応)。

## 定石集

- **内部RAMのレジスタに値を入れる**: `LIA v` `LP 8` `EXAM`(A には K の旧値が入る)、または
  `LP 8` `ANIM 0` / `ORIM v`(A を壊さない)。
- **表引き**: `LIA lo(TABLE-1)` に添字(1から)を足して X の下位に。TABLE−1〜末尾が同じ 256 バイトの
  ページにないと桁上がりで外れる(アセンブラの `check_page` がエラーにする)[ソース]。
- **DP を計算で決める**: Y(X)= 目標+1 にして `DY`(`DX`)。または `LIDP` の即値を書き換える
  自己書き換え(RAM 上なら動く。`examples/lcd_1350.asm` GETB)。
- **ROM ルーチンを呼ぶ前**: `LIJ 1`(J_ONE のルーチン)。返すもの以外のレジスタ・内部RAMは
  壊れると考え、ポインタなどは外部RAMに置く(PC-1261 の GLYPH は 0Bh を書き換える
  [ソース `norom1261._glyph_from_x`])。
- **BASIC へエラーで戻る**(PC-1251系): C=1 にして戻り番地+1 へ RTN、エラー番号は (14h)。
  → [basic-integration.md](basic-integration.md)。
