#!/usr/bin/env python3
"""リポジトリのソースから参照表を作り直す(references/generated/ に書く)

リポジトリが更新されたら実行し、差分を確かめる:
    uv run python .claude/skills/sc61box/scripts/gen_tables.py
    git diff .claude/skills/sc61box/references/generated/

作る表(すべてソースから機械的に作るので「ソースで確認した事実」)
  opcodes.md      全オペコード: ニーモニック(asm61860/disasm)、バイト数、サイクル数(sc61860.pyで
                  実際に1命令実行して測定。分岐は成立/不成立の両方)、アセンブラ対応
  keys.md         キーマトリクス(machine.KEYS / KEYS_1350)
  rom_routines.md 代替ROMルーチン(HLE)のある入口(romsyms.py / routines.py)
  models.md       機種ごとのRAM・液晶・BASICの番地(machine.MODELS)
  SOURCE_REV.txt  作ったときのリポジトリのコミット
"""

from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sc61 import REPO  # noqa: E402  (リポジトリを探してsys.pathに入れる)

OUT = os.path.join(os.path.dirname(HERE), "references", "generated")


class _Bus:
    def __init__(self) -> None:
        self.mem = bytearray(0x10000)

    def read(self, a: int) -> int:
        return self.mem[a]

    def write(self, a: int, v: int) -> None:
        self.mem[a] = v

    def in_a(self):
        return 0

    def in_b(self):
        return 0

    def out_a(self, v):
        pass

    out_b = out_c = out_f = out_a

    def test(self, n):
        return 0

    def xin(self, c):
        return 0


def measure(op: int, setup=None) -> int:
    """op を 1 命令実行したサイクル数(I=J=0、オペランドは00)"""
    from sc61box.sc61860 import SC61860

    bus = _Bus()
    cpu = SC61860(bus)
    cpu.pc = 0x1000
    cpu.r = 0x5C
    bus.mem[0x1000] = op
    if setup:
        setup(cpu, bus)
    return cpu.step()


def _branch_taken(op: int):
    """相対分岐 op が成立するフラグにする関数"""
    z = 0 if op in (0x28, 0x29) else 1
    c = 0 if op in (0x2A, 0x2B) else 1

    def setup(cpu, bus) -> None:
        cpu.z, cpu.c = z, c

    return setup


def opcodes_md() -> str:
    import asm61860

    from sc61box import disasm

    asm_names = {code: name for name, (code, _k) in asm61860.OPS.items()}
    rows = []
    for op in range(256):
        if 0x80 <= op <= 0xBF:
            if op != 0x80:
                continue
            name, size = "LP l (80h+l)", 1
        elif op >= 0xE0:
            if op != 0xE0:
                continue
            name, size = "CAL nnnn (E0h+上位5ビット, 下位)", 2
        else:
            ins = disasm.decode(lambda a, op=op: op if a == 0x1000 else 0, 0x1000)
            if ins.name == "???":
                continue
            kind = disasm.OPS.get(op, ("", ""))[1] if op in disasm.OPS else ""
            name = ins.name + {"n": " n", "nm": " nm", "r+": " +d", "r-": " -d", "": ""}.get(
                kind, ""
            )
            if op == 0x7A:
                name = "PTC h,nm"
            size = ins.size
        c = measure(op)
        cyc = str(c)
        if op in (0x28, 0x29, 0x2A, 0x2B, 0x38, 0x39, 0x3A, 0x3B, 0x2C, 0x2D):
            taken = measure(op, _branch_taken(op))
            cyc = f"{min(c, taken)}/{max(c, taken)} (不成立/成立)"
        elif op == 0x2F:
            cont = measure(op, lambda cpu, bus: cpu.ram.__setitem__(0x5C, 5))
            cyc = f"{cont} 続行 / {c} 抜ける"
        elif op in (
            0x08,
            0x09,
            0x0A,
            0x0B,
            0x0C,
            0x0D,
            0x0E,
            0x0F,
            0x18,
            0x19,
            0x1A,
            0x1B,
            0x1C,
            0x1D,
            0x1E,
            0x1F,
            0x35,
        ):
            c1 = measure(
                op, lambda cpu, bus: (cpu.ram.__setitem__(0, 1), cpu.ram.__setitem__(1, 1))
            )
            cyc = f"{c} + {c1 - c}×n (n=I or J)"
        elif op == 0x4E:
            cyc = "6 + n"
        elif op == 0x69:
            cyc = "5 + 7×h (h=PTCの件数)"
        elif op in (0x4F, 0x6F):
            cyc = "可変(Xinを待つ)"
        asm = asm_names.get(op)
        if op == 0x80:
            asm = "LP"
        elif op == 0xE0:
            asm = "CAL"
        elif op == 0x7A:
            asm = "PTC"
        elif op == 0x69:
            asm = "DTC"
        note = "" if asm else "アセンブラ未対応(DB で書く)"
        rows.append(f"| {op:02X} | {name} | {size} | {cyc} | {note} |")
    head = (
        "# SC61860 オペコード表(自動生成)\n\n"
        "生成: `scripts/gen_tables.py`。名前は `sc61box/disasm.py`、"
        "サイクル数は `sc61box/sc61860.py` で"
        "1命令を実際に実行して測った値(I=J=0、オペランド00)。ブロック命令は I/J に比例。\n"
        "サイクルは命令サイクル(PC-1251系 192kHz、PC-1261系/PC-1350 は 256kHz)。\n"
        "「アセンブラ未対応」は `tools/asm61860.py` にニーモニックがないもの。\n\n"
        "| op | 命令 | バイト | サイクル | 備考 |\n| --- | --- | --- | --- | --- |\n"
    )
    return head + "\n".join(rows) + "\n"


def keys_md() -> str:
    from sc61box.machine import KEYS, KEYS_1350

    out = [
        "# キーマトリクス(自動生成)\n",
        "生成元: `sc61box/machine.py` の `KEYS`(PC-1251/1250/1255/1245/1260/1261/1262 共通)と"
        " `KEYS_1350`。BRK(ON)キーはマトリクスではなく `TEST 08` で読む。\n",
        "## PC-1251系・PC-1261系\n",
        '("A", n, bit): 内部RAM 5Ch(IA) のビット n を 1 にして OUTA、INA の bit を読む。',
        '("B", n, bit): 5Dh(IB) のビット n を 1 にして OUTB、INA の bit を読む。\n',
        "| キー | ポート | 出すビット | INAで読むビット |",
        "| --- | --- | --- | --- |",
    ]
    for k, (port, n, bit) in sorted(KEYS.items(), key=lambda kv: (kv[1][0], kv[1][1], kv[1][2])):
        out.append(f"| {k} | I{port} | {n} ({1 << n:02X}h) | {bit:02X}h |")
    out += [
        "",
        "## PC-1350\n",
        '("K", n, bit): 7E00-7FFF に書くストローブ KO のビット n を 1 にして INA の bit。',
        '("A", n, bit): IA のビット n を出して INA の bit(2本の線の間のキーは逆向きにも出る)。\n',
        "| キー | 線 | 出すビット | INAで読むビット |",
        "| --- | --- | --- | --- |",
    ]
    for k, (port, n, bit) in sorted(
        KEYS_1350.items(), key=lambda kv: (kv[1][0], kv[1][1], kv[1][2])
    ):
        out.append(f"| {k} | {'KO' if port == 'K' else 'IA'} | {n} ({1 << n:02X}h) | {bit:02X}h |")
    return "\n".join(out) + "\n"


def routines_md() -> str:
    from sc61box import romsyms, routines

    out = [
        "# ROMルーチンの入口と代替ROMルーチン(自動生成)\n",
        "生成元: `sc61box/romsyms.py`(名前と番地)、`sc61box/routines.py`(ROMなしで働く入口)。"
        "仕様(入力・出力・サイクル)は `doc/norom.md`。`J=1` が必要なもの(J_ONE)に ★。\n",
        "アセンブラで名前を使うには `sc61.py asm --rom 1251` / `run --rom-names`。\n",
    ]
    for fam, model in (("1251", "1251"), ("1261", "1261"), ("1350", "1350")):
        table = routines.for_model(model)
        jone = romsyms.J_ONE.get(fam, set())
        out.append(f"## 系統 {fam}\n")
        out.append("| 番地 | 名前 | ROMなし(HLE) | J=1 |")
        out.append("| --- | --- | --- | --- |")
        for name, addr in sorted(routines.symbols(model).items(), key=lambda kv: kv[1]):
            hle = "あり" if addr in table else "なし"
            if name in romsyms.RAM_1251 and addr < 0x60:
                hle = "(内部RAMの番地: " + romsyms.RAM_1251[name][1] + ")"
            out.append(f"| {addr:04X} | {name} | {hle} | {'★' if name in jone else ''} |")
        out.append("")
    return "\n".join(out) + "\n"


def models_md() -> str:
    from sc61box.machine import MODELS

    out = [
        "# 機種の番地(自動生成)\n",
        "生成元: `sc61box/machine.py` の `MODELS`。\n",
        "| 機種 | RAM | ミラー | 液晶RAM | 行×桁 | BASIC ROM | プログラム先頭(FF) | クロック比 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for md in MODELS.values():
        mirror = f"{md.mirror[0]:04X}-{md.mirror[1] - 1:04X}" if md.mirror else "-"
        lcd = ", ".join(f"{a:04X}-{b - 1:04X}" for a, b in md.lcd)
        clock = "192kHz(576kHz/3)" if md.ratio == (1, 1) else "256kHz(768kHz/3)"
        out.append(
            f"| {md.title} | {md.ram[0]:04X}-{md.ram[1] - 1:04X} | {mirror} | {lcd} | "
            f"{md.lines}×{md.cells} | {md.bas_addr:04X}-{md.bas_addr + md.bas_size - 1:04X} | "
            f"{md.prog_start:04X} | {clock} |"
        )
    return "\n".join(out) + "\n"


def charset_md() -> str:
    from sc61box import norom
    from sc61box.basictext import CHARS

    out = [
        "# PC-1251系の文字コード(自動生成)\n",
        "生成元: `sc61box/basictext.py` の `CHARS`。PC-1251/1250/1255/1245 の本体の文字コードは"
        " ASCII ではない。PC-1261系・PC-1350 は ASCII(+カナ A1h-DFh)。\n",
        "字形の番地(ROMと同じ並び。ROMなしでは自作フォントが同じ番地に置かれる。"
        "norom.py font_addr): 11h-1Fh は 4414h+5×コード、30h-6Ah は 43C4h+5×コード"
        "(5バイト、1バイト=縦1列、ビット0が上)。\n",
        "| コード | 字 | 字形の番地 |",
        "| --- | --- | --- |",
    ]
    for code, ch in sorted(CHARS.items()):
        at = f"{norom.font_addr(code):04X}" if norom.in_table(code) else "-"
        shown = ch.replace("|", "\\|")
        out.append(f"| {code:02X} | {shown} | {at} |")
    return "\n".join(out) + "\n"


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    files = {
        "opcodes.md": opcodes_md(),
        "keys.md": keys_md(),
        "rom_routines.md": routines_md(),
        "models.md": models_md(),
        "charset_1251.md": charset_md(),
    }
    for name, text in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(text)
    try:
        rev = subprocess.run(
            ["git", "-C", REPO, "log", "-1", "--format=%H %s"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except Exception:  # noqa: BLE001
        rev = "(unknown)"
    from sc61box import app

    with open(os.path.join(OUT, "SOURCE_REV.txt"), "w", encoding="utf-8") as f:
        f.write(f"repo commit: {rev}\nsc61box version: {app._version()}\n")
    print("\n".join(os.path.join(OUT, n) for n in [*files, "SOURCE_REV.txt"]))


if __name__ == "__main__":
    main()
