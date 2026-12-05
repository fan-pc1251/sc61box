# アセンブラ tools/asm61860.py の書式と制限

根拠: [ソース] `tools/asm61860.py`(docstring、`parse`、`select`、`assemble`、`check_page`、`to_hex`)。
[実行] このスキルの `examples/*.asm` はすべてこのアセンブラで通る(`tests/test_examples.py::test_all_examples_assemble`)。

## 使い方

```sh
uv run python .claude/skills/sc61box/scripts/sc61.py asm prog.asm -o prog.hex          # sc61 経由
uv run python .claude/skills/sc61box/scripts/sc61.py asm prog.asm -o - --rom 1251      # ROM 名を使う
uv run python tools/asm61860.py prog.asm prog.hex -D MODEL=1261 --rom 1261             # 直接
```
`sc61 run prog.asm` / `sc61 basic --asm prog.asm` は内部でアセンブルするので、.hex を作らずに試せる。

## 行の書き方

```
LABEL:  MNEM  operand      ; コメント
NAME    EQU   &C100        ; 名前に値(コロンなし)
        ORG   &C000        ; 以降の番地
        DB    1,2,&FF,lo(X),hi(X)
        IF MODEL-1245      ; 0 でなければ有効(入れ子可。ELSE / ENDIF)
        ENDIF
# title: ...               ; 「#」で始まる行は .hex の頭にそのまま写る(# run: などの設定)
```
- ラベルは `名前:`(英字か _ で始まる)。**大文字小文字を区別**。命令は大文字小文字どちらでもよい。
- ラベルだけの行も可。1 行に命令は 1 つ。

## 数と式

| 書き方 | 意味 |
| --- | --- |
| `&C100`, `0xC100`, `0C100h` | 16 進(`h` 形式は数字で始める: `C100h` は名前と見なされエラー) |
| `100` | **10 進**(`LIA 10` は 0Ah) |
| `lo(式)`, `hi(式)` | 下位/上位バイト |
| `+ - * // << >> & |` | Python の式として計算(`eval`)。ラベル・EQU・`-D` の名前が使える |

1 バイトのオペランドは −128〜255(負は 2 の補数)。文字列(`DB "ABC"`)は**使えない** → 文字コードを並べる。
`DW` / `DS` / `INCLUDE` / マクロは**ない**(16 ビットは `DB hi(X),lo(X)` や `DB lo(X),hi(X)` を自分で並べる)。

## 特別な命令

| 書き方 | 出力 |
| --- | --- |
| `JR` `JRZ` `JRNZ` `JRC` `JRNC` + ラベル | 前なら …P、後ろなら …M を自動選択(距離 0〜255。届かなければエラー) |
| `JRP`/`JRM` などを直接 | 向きを自分で指定 |
| `LOOP ラベル` | 後ろへの相対(ループの先頭) |
| `LP n` | 1 バイト(80h+n)、n は 0〜3Fh。**40h 以上は `LIP n`** |
| `CAL nnnn` | 2 バイト(0000〜1FFF のみ) |
| `PTC h,先` / `DTC` + `DB 値,hi(行き先),lo(行き先)` × h + `DB hi(既定),lo(既定)` | 多分岐 |

## 自動の確かめ

- **表のページ検査** `check_page`: `LIA lo(TABLE-1)` のように `lo(ラベル-1)` で表を引くとき、
  TABLE−1〜表の最後が同じ 256 バイトのページにないとエラー(下位バイトの足し算の桁上がりで外れるため)。
  表の長さは、DB の行が続く範囲(ラベルから次の命令まで)で数える。
- 相対分岐の距離、LP の範囲、CAL の範囲、1 バイトの範囲。

## 対応していない命令(DB で書く)

`DATA`(35h)、`CUP`(4Fh)、`READ`(56h)、`CDN`(6Fh)、`LIIH`(72h/73h/76h/77h)。
`READM`(54h)と `LIDL`(11h)はある。全オペコードの対応は [generated/opcodes.md](generated/opcodes.md)。

## ROM ルーチン名(--rom)

`--rom 1251`(1245, 1261, 1350)で `romsyms.py` の名前(FADD, GLYPH, KEYWAIT, …)が使える。
ROMなしで実行するなら [generated/rom_routines.md](generated/rom_routines.md) で「HLE あり」か確かめる。
J=1 が必要なもの(★)は呼ぶ前に `LIJ 1`。

## 出力(.hex)

```
C000 10 C1 00 ; LIDP C100          START:
C003 57       ; LDD
```
`番地 バイト… ; 命令 コメント`。エミュレータの `load_hex`、`.bas` の `# hex:` でそのまま読める。

## よくあるアセンブルエラー

| エラー | 原因と直し方 |
| --- | --- |
| `知らない命令: X` | 綴り違い、または未対応命令 → DB |
| `LPは0〜3Fまで` | `LP &5F` など → `LIP &5F` |
| `…に届かない(差n)` | 相対分岐が 255 を越えた/向きが逆 → `JP` を使う、または中継の分岐 |
| `式を計算できない` | 未定義のラベル、`C100h` のような書き方、`-D` の渡し忘れ(`IF MODEL-…`) |
| `表…が256バイトの境目をまたぐ` | ORG をずらす、表を前に置く |
| `1バイトに入らない` | 16 ビットの値を 1 バイトのオペランドに → `lo()`/`hi()` |
