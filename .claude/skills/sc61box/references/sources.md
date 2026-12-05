# ソースとの対応・更新手順・外部資料の追加

このスキルの記述は、作成時のリポジトリ(コミットは [generated/SOURCE_REV.txt](generated/SOURCE_REV.txt))に基づく。
リポジトリが変わったら、下の手順で差分を確かめて直す。

## 1. 話題とソースファイルの対応

| 話題 | ファイル | このスキルの参照資料 |
| --- | --- | --- |
| CPU コア(命令・フラグ・サイクル、MAME との違い) | `sc61box/sc61860.py` | cpu.md, instructions.md, generated/opcodes.md |
| 逆アセンブラ(ニーモニック) | `sc61box/disasm.py` | generated/opcodes.md |
| アセンブラ | `tools/asm61860.py` | assembler.md |
| 機種・メモリマップ・液晶・キー・ポート・タイマ | `sc61box/machine.py`(MODELS, SYMBOLS*, KEYS*, columns, PC1350) | pc1251.md, models-porting.md, lcd-keyboard.md, generated/models.md, generated/keys.md |
| ブザー | `sc61box/audio.py` | cpu.md §4, lcd-keyboard.md §5 |
| ROM ルーチンの名前と番地、J=1 | `sc61box/romsyms.py` | generated/rom_routines.md |
| 代替ROMルーチン(HLE)の登録簿と実装 | `sc61box/routines.py`, `norom.py`, `norom1261.py`, `norom1350.py` | generated/rom_routines.md、`doc/norom.md` |
| 字の形・文字コード | `sc61box/charset.py`, `basictext.py`(CHARS, CHARS_PC1261), `lcdtext.py` | generated/charset_1251.md, lcd-keyboard.md |
| ROMなし BASIC | `sc61box/basic/`(`pc1251/`, `pc1261/`, `run.py`, `variables.py`, `dialect.py`) | basic-integration.md, pc1251.md |
| プログラムファイル(# 設定) | `sc61box/programs.py`, `loading.py` | basic-integration.md §5 |
| マシン語の作業欄(ヘッドレス実行の土台) | `sc61box/workbench.py` | tooling.md |
| 起動・機種の生成 | `sc61box/app.py`(open_machine), `cli.py` | tooling.md |
| キーの自動入力 | `sc61box/autotype.py`, `keytype.py` | tooling.md(basic --type) |
| 利用者向け文書 | `README.md`, `README.en.md`, `doc/guide.en.md`, `doc/norom.md` | 各所の [資料] |
| 同梱の見本 | `programs/`(pc1251, pc1245, pc1261, pc1350) | examples の雛形として参照 |
| リポジトリのテスト | `tests/`(test_cpu.py, test_norom*.py, test_workbench.py ほか) | verification.md |

`doc/manual.pdf`, `doc/pcinterp.pdf` はこのスキルでは内容を取り込んでいない。

## 2. リポジトリが更新されたときの手順

```sh
git log --oneline -1                                     # いまのコミット
cat .claude/skills/sc61box/references/generated/SOURCE_REV.txt   # スキルを作ったときのコミット
git diff <作成時のコミット> -- sc61box/sc61860.py sc61box/machine.py sc61box/romsyms.py \
     sc61box/routines.py tools/asm61860.py sc61box/workbench.py sc61box/app.py doc/norom.md
uv run python .claude/skills/sc61box/scripts/gen_tables.py   # 生成表を作り直す
git diff .claude/skills/sc61box/references/generated/        # 生成表の差分
uv run pytest -q .claude/skills/sc61box/tests                # 例題と命令の動作が変わっていないか
```
- テストが落ちたら、まずエミュレータの変更か、sc61.py が使う API(`open_machine`, `Bench`,
  `open_steps`, `encode_program`, `store_program`, `lcdtext._table*`)の変更かを見分ける。
- 手で書いた資料(cpu.md など)の中の番地・挙動は、上の表のファイルで確かめて直す。

## 3. 外部資料(マニュアル・書籍・雑誌記事)の追加

`references/external/` に置く([external/README.md](external/README.md) の書式)。
- **著作権のある資料の本文を丸写ししない**。要約・番地や表の事実・出典(書名、版、ページ)を書く。
- 根拠の印は [外部] とし、出典を併記する。エミュレータと食い違う場合は verification.md の §3 に [差異] として追記。
- SKILL.md の参照資料の表に 1 行足す。

## 4. 権利

- リポジトリのコードと大部分の見本は MIT ライセンス(`LICENSE`)。`programs/pc1261/lc3*.hex` と記事の見本、
  `programs/pcint.hex`、`mogura.bas` は各作者の著作物(README「権利について」)。
  このスキルはそれらを複製せず、実行テストでリポジトリ内のファイルを参照するだけ。
- SHARP の ROM は著作物で同梱されていない。このスキルは ROM を使わない・探さない・作らない。
- このスキルの追加物(`.claude/skills/sc61box/` 以下)はリポジトリと同じ MIT ライセンスで扱う想定。
