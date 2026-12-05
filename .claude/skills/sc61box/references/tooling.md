# sc61.py(ヘッドレス CLI)の使い方とデバッグ

`scripts/sc61.py` はリポジトリの Python API(`sc61box.app.open_machine`、`workbench.Bench`、
`autotype.Typer`、`loading.open_steps`、`basictext.encode_program`、`tools/asm61860.build`)を
呼ぶだけで、リポジトリ本体は変更しない。利用者のデータ(`~/.sc61box`)は一時フォルダに逃がし、触らない。
GUI は SDL の dummy ドライバ。ROM は不要(ROMなしモード)。

```sh
alias sc61='uv run python .claude/skills/sc61box/scripts/sc61.py'   # リポジトリのルートで
sc61 <asm|disasm|run|basic|info> --help
```
リポジトリの外から使うときは `SC61BOX_REPO=/path/to/sc61box` を設定する。

## サブコマンド

### asm / disasm
```sh
sc61 asm prog.asm -o prog.hex [-D NAME=V] [--rom 1251] [--listing]
sc61 disasm prog.hex [--start C000] [--length 40] [--rom 1251]
```

### run — マシン語を実行(BASIC なし)
| オプション | 意味 |
| --- | --- |
| `file` | `.asm`(その場でアセンブル)か `.hex` |
| `--model 1251`(既定) | 1251 1250 1255 1245 1260 1261 1262 1350 |
| `--card 8/16` | PC-1350 の RAM カード |
| `--start ADDR|LABEL` | 開始番地(既定: ラベル START、なければ最初の番地) |
| `--seconds 2` | 最長の実行時間(エミュレータ内の秒)。超えると `stop=timeout` |
| `-D NAME=V`, `--rom-names` | アセンブルのオプション |
| `--reg R=V` | 開始時のレジスタ(A B I J X Y K L M N P Q DP C Z)。値は 10 進、`0x`/`&`/`h` で 16 進 |
| `--iram ADDR=HEX` | 開始時の内部RAM(番地は 16 進、値はバイト列) |
| `--poke ADDR=HEX` | 開始前に外部メモリへ(例 `C100=3412CDAB`) |
| `--key KEY[+KEY]@t0-t1` | キーを押す時間帯。`BRK@1` は ON キー |
| `--brk ADDR|LABEL` | ブレークポイント(複数可)。止まると `stop=break` |
| `--watch N` | ブレークで止めずにレジスタを表示して続ける(N 回で終了) |
| `--trace N` | 先頭 N 命令を、**実行する前の**レジスタと一緒に表示。ROM 入口は `<HLE 名前>` |
| `--iram-dump` | 内部RAM 00〜5F を表示 |
| `--keep-lcd` | 開始時に液晶RAM を消さない |
| `--allow-outside` | RAM の外への書き込みでも止めない(既定は止めて報告) |
| `--expect-stop rtn|break|timeout|stopped` | 停止のしかたを検証 |

最後の `RTN` で Bench の番兵(0000)へ戻ると `stop=rtn`。開始時 R=5Ah(5Ah/5Bh に番兵)、J=0
→ **J=1 が要る ROM ルーチンを呼ぶなら自分で `LIJ 1`**。

### basic — ROMなし BASIC
| オプション | 意味 |
| --- | --- |
| `file` | `.bas`(同名の `.hex` と `# hex:` なども読む)。省略可 |
| `--line "10 ..."` | 行を追加(複数可) |
| `--asm f.asm` / `--hex f.hex` | NEW の後、BASIC の前に書き込む |
| `--run-cmd "CALL &C000"` | RUN の代わりに打つ |
| `--no-run` | 置くだけ。`--type` と組み合わせて RUN モードで打つ |
| `--type "5\n"` | 実行後に打つ文字(`\n` で ENTER) |
| `--key`, `--seconds`, `--until-idle` | キー、実行時間、入力待ちで早めに終える |
| `--list` | RAM 上のプログラムを表示 |
| `--expect-var NAME=V` | 変数(`A=55`、`'B$=OK'`) |

### 共通の確認オプション(run / basic)
`--expect-reg R=V`、`--expect-mem ADDR=HEX`、`--expect-iram ADDR=HEX`、`--expect-lcd TEXT`(含む)、
`--dump ADDR[:LEN]`、`--lcd`(ドット絵)、`--json`、`--lang ja|en`(停止理由)。

### info
`sc61 info --model 1261 [--routines]`: RAM・液晶・記号・ROM 入口の一覧。

## 出力と終了コード

```
model PC-1251  start C000  stop=rtn  cycles=… (~… ms)
reason: …
PC=… DP=… P=… Q=… R=… C=… Z=…
I=… J=… A=… B=… X=… Y=… K=… L=… M=… N=…
--- LCD text --- / --- checks --- PASS/FAIL …
```
終了コード: **0** すべて PASS(期待値なしなら正常終了)、**1** 期待値の不一致・エラー、**2** タイムアウト、
**3** 想定外の停止(RAM の外への書き込み、HLE のない ROM 番地への飛び込みなど)。
`--json` は `stop, reason, cycles, ms, regs, lcd_text, display_on, symbols, checks, dumps, trace`
(basic は `vars, program` も)を出す。テストやエージェントからはこちらを使う。

## デバッグの手順

1. 期待値を付けて実行 → FAIL の項目と `stop`/`reason` を見る。
2. `stop=timeout` → 無限ループ。`--trace 200` で回っている所を探す。分岐の条件(C/Z)と
   カウンタの初期値(n+1 回)を確かめる。
3. `stop=stopped` → `reason` を読む。RAM の外への書き込みなら、その直前の DP/X/Y を `--trace` で。
   ROM 番地への飛び込みなら、HLE のある入口か([generated/rom_routines.md](generated/rom_routines.md))、
   `CAL` の番地、`--rom-names` の付け忘れ。
4. 値が違う → 怪しい番地に `--brk` を置き、レジスタと `--dump`。ループ内なら `--brk X --watch 10`。
5. 液晶が違う → `--lcd` でドット絵、`--dump F800:128`。表示OFF(`display_on: false`)なら OUTC 忘れ。
6. 直したら同じコマンドで再実行し、すべて PASS を確認。

## よくある不具合(このスキルを作るときに実際に起きたもの)

| 症状 | 原因 | 直し方 |
| --- | --- | --- |
| 液晶の字が化ける | Y の下位に F7 を入れて Y=F7F7(F7FF のつもり)[実行] | `--trace` で Y を見る。上位・下位を別々に確かめる |
| 点が描かれない / 違う所に描く | Y=LCDTOP−1+K の計算で下位の桁上がりが上位に伝わらない(F7FF+5→F705)| Y=目標+1 を作り `DY` で DP を合わせる、または ADB で 16 ビット加算 |
| PC-1261 で 1 字目しか出ない | ROM の GLYPH(HLE)が内部RAM 0Bh を壊し、そこに置いたポインタが消えた | 呼び出しをまたぐ値は外部RAM に置く |
| `LP &5A` でアセンブルエラー | LP は 3Fh まで | `LIP &5A` |
| `--reg A=42` が 2Ah | 値は 10 進 | `A=0x42` |
| ループが 1 回多い | LOOP / DECI+JRNC は n+1 回 | 初期値を n−1 に |
| ROM ルーチンが変な値 | J≠1 | `LIJ 1` |
| BASIC の数が見えない | PC-1251 は計算中に表示 OFF、表示は数秒の WAIT の間だけ | `--seconds` を短くして表示中を捉える、または変数を `--expect-var` |
