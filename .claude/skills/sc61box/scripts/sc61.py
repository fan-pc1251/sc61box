#!/usr/bin/env python3
"""sc61 — sc61box をヘッドレス(GUIなし)で使うための補助CLI(Agent Skill「sc61box」用)

リポジトリ本体(sc61box/ と tools/asm61860.py)には手を加えず、その Python API を呼び出す。
ROM は不要(ROMなしモード: エミュレータ内蔵の代替ROMルーチンとROMなしBASICで動かす)。

サブコマンド
  asm     SC61860 アセンブリ(.asm)を .hex にする(tools/asm61860.py を呼ぶ)
  disasm  .hex/.asm のバイト列を逆アセンブルする(sc61box/disasm.py を呼ぶ)
  run     マシン語を実行し、停止理由・レジスタ・メモリ・LCD を表示/検証する
  basic   ROMなしBASICで .bas(と同名 .hex)や直接入力を実行し、LCD・変数・メモリを表示/検証する
  info    機種のメモリマップ等の要約を表示する

使い方(リポジトリのルートで):
  uv run python .claude/skills/sc61box/scripts/sc61.py run prog.asm --model 1251 --lcd
  uv run python .claude/skills/sc61box/scripts/sc61.py basic prog.bas --model 1251 --seconds 3
  詳細は各サブコマンドの --help と references/tooling.md を参照。

終了コード: 0=成功(期待値すべて一致)、1=期待値不一致/エラー、2=タイムアウト、3=想定外の停止
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
from contextlib import redirect_stdout
from decimal import Decimal

# ---------------------------------------------------------------- リポジトリを探す


def find_repo() -> str:
    """環境変数 SC61BOX_REPO か、このファイルから上へたどって sc61box/sc61860.py のある所"""
    env = os.environ.get("SC61BOX_REPO")
    if env and os.path.exists(os.path.join(env, "sc61box", "sc61860.py")):
        return os.path.abspath(env)
    here = os.path.dirname(os.path.abspath(__file__))
    d = here
    while True:
        if os.path.exists(os.path.join(d, "sc61box", "sc61860.py")) and os.path.exists(
            os.path.join(d, "tools", "asm61860.py")
        ):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    sys.exit(
        "sc61box のリポジトリが見つからない(SC61BOX_REPO を設定するか、リポジトリ内で実行する)"
    )


REPO = find_repo()
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")


def _isolate_user_data() -> None:
    """利用者の ~/.sc61box を読み書きしないよう、データのフォルダを一時フォルダにする"""
    import tempfile

    from sc61box import paths

    tmp = tempfile.mkdtemp(prefix="sc61-")
    paths.DATA_DIR = os.path.join(tmp, ".sc61box")
    os.environ.setdefault("SC61BOX_PROGRAMS", os.path.join(tmp, "programs"))


# ---------------------------------------------------------------- 共通の小物

REG_ADDR = {
    "I": 0,
    "J": 1,
    "A": 2,
    "B": 3,
    "XL": 4,
    "XH": 5,
    "YL": 6,
    "YH": 7,
    "K": 8,
    "L": 9,
    "M": 10,
    "N": 11,
}
CPU_ATTR = {"PC": "pc", "DP": "dp", "P": "p", "Q": "q", "R": "r", "C": "c", "Z": "z"}
ALL_MODELS = ("1250", "1251", "1255", "1245", "1260", "1261", "1262", "1350")


def num(text: str) -> int:
    """&C000 / 0xC000 / C000h / $C000 / 10進数"""
    t = text.strip()
    if t.startswith("&") or t.startswith("$"):
        return int(t[1:], 16)
    if t.lower().startswith("0x"):
        return int(t, 16)
    if re.fullmatch(r"[0-9][0-9A-Fa-f]*[hH]", t):
        return int(t[:-1], 16)
    if re.fullmatch(r"[0-9]+", t):
        return int(t)
    if re.fullmatch(r"[0-9A-Fa-f]+", t):  # 数字だけでない16進(C000など)
        return int(t, 16)
    raise ValueError(f"数として読めない: {text}")


def addr_num(text: str) -> int:
    """番地は16進が既定(C000 = &C000)。10進にしたいときは #49152"""
    t = text.strip()
    if t.startswith("#"):
        return int(t[1:])
    if re.fullmatch(r"[0-9A-Fa-f]{1,4}", t):
        return int(t, 16)
    return num(t)


def hexbytes(text: str) -> bytes:
    return bytes.fromhex(re.sub(r"[\s,]", "", text))


def get_regs(m) -> dict:
    cpu = m.cpu
    ram = cpu.ram
    out = {name: ram[a] for name, a in REG_ADDR.items()}
    out["X"] = ram[4] | ram[5] << 8
    out["Y"] = ram[6] | ram[7] << 8
    out["BA"] = ram[3] << 8 | ram[2]
    for name, attr in CPU_ATTR.items():
        out[name] = getattr(cpu, attr)
    out["cycles"] = cpu.cycles
    return out


def set_reg(m, name: str, value: int) -> None:
    cpu = m.cpu
    n = name.upper()
    if n in REG_ADDR:
        cpu.ram[REG_ADDR[n]] = value & 0xFF
    elif n in ("X", "Y"):
        lo = 4 if n == "X" else 6
        cpu.ram[lo] = value & 0xFF
        cpu.ram[lo + 1] = value >> 8 & 0xFF
    elif n == "BA":
        cpu.ram[2] = value & 0xFF
        cpu.ram[3] = value >> 8 & 0xFF
    elif n in CPU_ATTR:
        setattr(cpu, CPU_ATTR[n], value)
    else:
        raise ValueError(f"知らないレジスタ: {name}")


def regs_text(r: dict) -> str:
    return (
        f"PC={r['PC']:04X} DP={r['DP']:04X} P={r['P']:02X} Q={r['Q']:02X} R={r['R']:02X} "
        f"C={r['C']} Z={r['Z']}\n"
        f"I={r['I']:02X} J={r['J']:02X} A={r['A']:02X} B={r['B']:02X} "
        f"X={r['X']:04X} Y={r['Y']:04X} K={r['K']:02X} L={r['L']:02X} M={r['M']:02X} N={r['N']:02X}"
    )


def hexdump(read, start: int, length: int) -> str:
    lines = []
    for a in range(start, start + length, 16):
        n = min(16, start + length - a)
        data = [read((a + i) & 0xFFFF) for i in range(n)]
        lines.append(f"{a:04X}: " + " ".join(f"{v:02X}" for v in data))
    return "\n".join(lines)


def iram_text(ram) -> str:
    out = []
    for a in range(0, 0x60, 16):
        out.append(f"{a:02X}: " + " ".join(f"{v:02X}" for v in ram[a : a + 16]))
    return "\n".join(out)


# ---------------------------------------------------------------- LCD


def _glyph_table(m) -> dict[bytes, str]:
    """LCDの5列(1列1バイト)→文字。ROMなし本体に置かれた自作フォント(charset.py)から作る"""
    from sc61box import lcdtext, norom
    from sc61box.basictext import CHARS

    cursors = {bytes([0x40] * 5): "_", bytes([0x7F] * 5): "#"}
    fam = m.model.family
    if fam == "1350":
        table = lcdtext._table(m.mem, "1350")
    elif m.model.lines == 2:
        table = lcdtext._table_pc1261(m.mem, 0x7FA5, 0x7C, 0, 0x25, (0xC6, 0xC7))
    else:
        table = {bytes(5): " "}
        for code, ch in CHARS.items():
            if norom.in_table(code):
                a = norom.font_addr(code)
                table.setdefault(bytes(m.mem[a : a + 5]), ch)
    for k, v in cursors.items():
        table.setdefault(k, v)
    return table


def lcd_text(m, unknown: str = "?") -> list[str]:
    """LCDを文字の行にする(読めない形は unknown)"""
    t = _glyph_table(m)
    cols = m.columns()
    if m.model.family == "1350":
        rows = []
        for band in range(4):
            row = cols[band * 150 : (band + 1) * 150]
            rows.append("".join(t.get(bytes(row[i : i + 5]), unknown) for i in range(0, 150, 6)))
        return rows
    text = "".join(t.get(bytes(cols[i : i + 5]), unknown) for i in range(0, len(cols), 5))
    lines = m.model.lines
    n = len(text) // lines
    return [text[i * n : (i + 1) * n] for i in range(lines)]


def lcd_dots(m, on: str = "#", off: str = ".") -> list[str]:
    """LCDのドット絵。PC-1251/1245/1261は1文字5列ごとに「|」で区切る。PC-1350は150×32"""
    cols = m.columns()
    out = []
    if m.model.family == "1350":
        for band in range(4):
            row = cols[band * 150 : (band + 1) * 150]
            for y in range(8):
                out.append("".join(on if c >> y & 1 else off for c in row))
        return out
    per_line = len(cols) // m.model.lines
    for ln in range(m.model.lines):
        row = cols[ln * per_line : (ln + 1) * per_line]
        for y in range(7):
            cells = []
            for i in range(0, len(row), 5):
                cells.append("".join(on if c >> y & 1 else off for c in row[i : i + 5]))
            out.append("|".join(cells))
        if ln + 1 < m.model.lines:
            out.append("")
    return out


def display_on(m) -> bool:
    try:
        return bool(m.display_on())
    except Exception:  # noqa: BLE001
        return True


# ---------------------------------------------------------------- アセンブル


def assemble_file(path: str, defines: dict[str, int], rom: str | None):
    """(rows, hextext) を返す。rom を渡すと ROM ルーチン名(FADD等)を使える"""
    import asm61860

    d = dict(defines)
    if rom:
        from sc61box.routines import symbols

        d = {**symbols(rom), **d}
    src = open(path, encoding="utf-8").read()
    return asm61860.build(src, d)


def blocks_from_rows(rows) -> list[tuple[int, bytes]]:
    blocks: list[tuple[int, bytes]] = []
    for addr, data, _t, _c in rows:
        if addr < 0 or not data:
            continue
        if blocks and blocks[-1][0] + len(blocks[-1][1]) == addr:
            blocks[-1] = (blocks[-1][0], blocks[-1][1] + data)
        else:
            blocks.append((addr, data))
    return blocks


def load_code(path: str, defines: dict[str, int], rom: str | None):
    """.asm か .hex から (blocks, 最初の番地, ラベル表) を読む"""
    if path.lower().endswith(".asm"):
        import asm61860

        try:
            rows, _hex = assemble_file(path, defines, rom)
        except asm61860.AsmError as e:
            sys.exit(f"アセンブルエラー: {e}")
        blocks = blocks_from_rows(rows)
        labels = {}
        for addr, _d, _t, com in rows:
            mm = re.match(r"([A-Za-z_]\w*):", com or "")
            if mm and addr >= 0:
                labels[mm.group(1)] = addr
        return blocks, (blocks[0][0] if blocks else None), labels
    from sc61box.programs import parse_hex

    blocks, errors = parse_hex(open(path, encoding="utf-8").read(), path)
    if errors:
        sys.exit("\n".join(errors))
    return blocks, (blocks[0][0] if blocks else None), {}


# ---------------------------------------------------------------- 検証


class Checks:
    def __init__(self) -> None:
        self.results: list[tuple[bool, str]] = []

    def add(self, ok: bool, what: str) -> None:
        self.results.append((ok, what))

    @property
    def ok(self) -> bool:
        return all(ok for ok, _ in self.results)

    def text(self) -> str:
        return "\n".join(("PASS " if ok else "FAIL ") + w for ok, w in self.results)


def run_expectations(args, m, checks: Checks, lcd_lines: list[str] | None = None) -> None:
    regs = get_regs(m)
    for spec in args.expect_reg or []:
        name, _, val = spec.partition("=")
        want = num(val)
        have = regs.get(name.upper())
        checks.add(
            have == want,
            f"reg {name.upper()}: want {want:#x} have {'?' if have is None else hex(have)}",
        )
    for spec in args.expect_mem or []:
        a, _, val = spec.partition("=")
        addr = addr_num(a)
        want = hexbytes(val)
        have = bytes(m.read((addr + i) & 0xFFFF) for i in range(len(want)))
        checks.add(
            have == want,
            f"mem {addr:04X}: want {want.hex(' ').upper()} have {have.hex(' ').upper()}",
        )
    for spec in args.expect_iram or []:
        a, _, val = spec.partition("=")
        addr = num(a) if not re.fullmatch(r"[0-9A-Fa-f]{1,2}", a) else int(a, 16)
        want = hexbytes(val)
        have = bytes(m.cpu.ram[addr : addr + len(want)])
        checks.add(
            have == want,
            f"iram {addr:02X}: want {want.hex(' ').upper()} have {have.hex(' ').upper()}",
        )
    lines = lcd_lines if lcd_lines is not None else lcd_text(m)
    joined = "\n".join(lines)
    flat = " ".join(s.strip() for s in lines)
    for want in args.expect_lcd or []:
        checks.add(want in joined or want in flat, f"lcd contains {want!r}: have {lines!r}")


def print_reason(r) -> str:
    return str(r) if r else ""


# ---------------------------------------------------------------- asm / disasm


def cmd_asm(args) -> int:
    import asm61860

    defines = {}
    for d in args.define or []:
        name, _, value = d.partition("=")
        defines[name.strip()] = num(value or "1")
    try:
        rows, hextext = assemble_file(args.src, defines, args.rom)
    except asm61860.AsmError as e:
        print(f"アセンブルエラー: {e}", file=sys.stderr)
        return 1
    out = args.out or os.path.splitext(args.src)[0] + ".hex"
    if out == "-":
        sys.stdout.write(hextext)
    else:
        with open(out, "w", encoding="utf-8") as f:
            f.write(hextext)
        addrs = [(a, len(d)) for a, d, _, _ in rows if a >= 0 and d]
        if addrs:
            lo = min(a for a, _ in addrs)
            hi = max(a + n for a, n in addrs)
            print(f"{out}: {lo:04X}-{hi - 1:04X} ({sum(n for _, n in addrs)} bytes)")
        if args.listing:
            sys.stdout.write(hextext)
    return 0


def cmd_disasm(args) -> int:
    from sc61box import disasm

    mem = bytearray(0x10000)
    if args.file:
        blocks, first, _ = load_code(args.file, {}, args.rom)
        for a, d in blocks:
            mem[a : a + len(d)] = d
        start = addr_num(args.start) if args.start else first
        end = max(a + len(d) for a, d in blocks)
    else:
        sys.exit("ファイルを指定する")
    if args.length:
        end = start + num(args.length)
    names = {}
    if args.rom:
        from sc61box.routines import symbols

        names = {v: k for k, v in symbols(args.rom).items()}
    read = lambda a: mem[a & 0xFFFF]  # noqa: E731
    for ins in disasm.lines(read, start):
        if ins.addr >= end:
            break
        raw = " ".join(f"{mem[ins.addr + i]:02X}" for i in range(ins.size))
        note = ins.note
        if ins.target is not None and ins.target in names:
            note = (note + " " if note else "") + names[ins.target]
        line = f"{ins.addr:04X} {raw:<12} {ins.text()}"
        print(line + (f"   ; {note}" if note else ""))
    return 0


# ---------------------------------------------------------------- run(マシン語)


def parse_keys(specs: list[str]) -> list[tuple[float, float, set[str]]]:
    """KEY[+KEY]@開始秒[-終了秒] のリスト(終了を省くと最後まで)"""
    out = []
    for s in specs or []:
        keys, _, when = s.partition("@")
        t0, t1 = 0.0, float("inf")
        if when:
            a, _, b = when.partition("-")
            t0 = float(a) if a else 0.0
            t1 = float(b) if b else float("inf")
        out.append(
            (
                t0,
                t1,
                {
                    k.strip().upper() if len(k.strip()) > 1 else k.strip()
                    for k in keys.split("+")
                    if k.strip()
                },
            )
        )
    return out


def held_at(schedule, t: float) -> tuple[set[str], bool]:
    held: set[str] = set()
    for t0, t1, keys in schedule:
        if t0 <= t < t1:
            held |= keys
    brk = "BRK" in held
    held.discard("BRK")
    return held, brk


def cmd_run(args) -> int:  # noqa: C901
    _isolate_user_data()
    from sc61box import disasm, i18n, routines, workbench
    from sc61box.app import open_machine
    from sc61box.machine import CLOCK, KEYS, KEYS_1350

    i18n.set_language(args.lang)
    defines = {}
    for d in args.define or []:
        name, _, value = d.partition("=")
        defines[name.strip()] = num(value or "1")
    rom_names = args.model if args.rom_names else None
    blocks, first, labels = load_code(args.file, defines, rom_names)
    m, _norom = open_machine(args.model, args.card, False, norom=True, basic=False)
    b = workbench.Bench(m)
    outside = [a for a, d in blocks for a in range(a, a + len(d)) if not m.writable(a)]
    if outside and not args.allow_outside:
        lo, hi = m.model.ram
        sys.exit(
            f"エラー: RAM/液晶RAMの外の番地には書けない: {outside[0]:04X} ほか{len(outside)}バイト"
            f"(PC-{args.model} のRAMは {lo:04X}-{hi - 1:04X}。--allow-outside で無視)"
        )
    for a, d in blocks:
        for i, v in enumerate(d):
            m.write(a + i, v)
    for spec in args.poke or []:
        a, _, val = spec.partition("=")
        for i, v in enumerate(hexbytes(val)):
            m.write(addr_num(a) + i, v)
    if args.start:
        start = labels.get(args.start, None)
        start = addr_num(args.start) if start is None else start
    else:
        start = labels.get("START", first)
    if start is None:
        sys.exit("開始番地がない")
    b.clear_lcd = not args.keep_lcd
    b.run(start)
    for spec in args.reg or []:
        name, _, val = spec.partition("=")
        set_reg(m, name, num(val))
    for spec in args.iram or []:
        a, _, val = spec.partition("=")
        at = int(a, 16) if re.fullmatch(r"[0-9A-Fa-f]{1,2}", a) else num(a)
        m.cpu.ram[at : at + len(hexbytes(val))] = hexbytes(val)
    breaks = set()
    for s in args.brk or []:
        breaks.add(labels[s] if s in labels else addr_num(s))
    b.breaks |= breaks
    keymap = KEYS_1350 if m.model.family == "1350" else KEYS
    schedule = parse_keys(args.key)
    for _t0, _t1, keys in schedule:
        for k in keys:
            if k != "BRK" and k not in keymap:
                sys.exit(f"知らないキー: {k}(使えるキー: {' '.join(sorted(keymap))} BRK)")

    limit = int(CLOCK * args.seconds)
    c0 = m.cpu.cycles
    trace_left = args.trace
    trace_lines: list[str] = []
    hits: dict[int, int] = {}
    chunk = CLOCK // 200
    read = lambda a: m.read(a & 0xFFFF)  # noqa: E731
    stop = "timeout"
    while True:
        used = m.cpu.cycles - c0
        if used >= limit:
            stop = "timeout"
            break
        held, brk = held_at(schedule, used / CLOCK)
        m.held = held
        m.brk = brk
        if b.state == "pause":
            pc = m.cpu.pc
            if pc in breaks and args.watch:
                hits[pc] = hits.get(pc, 0) + 1
                print(f"[break {pc:04X} #{hits[pc]}] {regs_text(get_regs(m))}".replace("\n", " | "))
                if hits[pc] >= args.watch:
                    stop = "break"
                    break
                b.resume()
                continue
            stop = "break" if pc in breaks else "stopped"
            break
        if b.state == "edit":
            stop = "rtn"
            break
        if b.pass_pc is not None:
            b.pass_step()
            continue
        if trace_left > 0:
            pc = m.cpu.pc
            hle = routines.for_machine(m).get(pc) if not b.in_ram(pc) else None
            text = f"<HLE {hle.name}>" if hle is not None else disasm.decode(read, pc).text()
            r = get_regs(m)
            trace_lines.append(
                f"{pc:04X} {text:<16} A={r['A']:02X} B={r['B']:02X} I={r['I']:02X} "
                f"J={r['J']:02X} X={r['X']:04X} Y={r['Y']:04X} DP={r['DP']:04X} P={r['P']:02X} "
                f"Q={r['Q']:02X} R={r['R']:02X} C={r['C']} Z={r['Z']}"
            )
            trace_left -= 1
            if m.run(1, b.guard()):
                b.trapped()
            continue
        if m.run(min(chunk, limit - used), b.guard()):
            b.trapped()

    regs = get_regs(m)
    lines = lcd_text(m)
    checks = Checks()
    if args.expect_stop:
        checks.add(stop == args.expect_stop, f"stop: want {args.expect_stop} have {stop}")
    run_expectations(args, m, checks, lines)
    report = {
        "model": args.model,
        "start": f"{start:04X}",
        "stop": stop,
        "reason": print_reason(b.reason),
        "cycles": m.cpu.cycles - c0,
        "ms": round((m.cpu.cycles - c0) / CLOCK * 1000, 3),
        "regs": {k: v for k, v in regs.items() if k != "cycles"},
        "lcd_text": lines,
        "display_on": display_on(m),
        "symbols": sorted(m.symbols()),
        "checks": [{"ok": ok, "what": w} for ok, w in checks.results],
    }
    dumps = {}
    for spec in args.dump or []:
        a, _, n = spec.partition(":")
        addr = labels.get(a, None)
        addr = addr_num(a) if addr is None else addr
        length = num(n) if n else 16
        dumps[f"{addr:04X}"] = bytes(m.read((addr + i) & 0xFFFF) for i in range(length)).hex()
    report["dumps"] = dumps
    if args.trace:
        report["trace"] = trace_lines
    if args.json:
        if args.lcd:
            report["lcd_dots"] = lcd_dots(m)
        if args.iram_dump:
            report["iram"] = bytes(m.cpu.ram[:0x60]).hex()
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(
            f"model PC-{args.model}  start {start:04X}  stop={stop}  "
            f"cycles={report['cycles']} (~{report['ms']} ms)"
        )
        if report["reason"]:
            print(f"reason: {report['reason']}")
        print(regs_text(regs))
        if trace_lines:
            print("--- trace ---")
            print("\n".join(trace_lines))
        if args.iram_dump:
            print("--- internal RAM 00-5F ---")
            print(iram_text(m.cpu.ram))
        for a, h in dumps.items():
            print(f"--- mem {a} ---")
            print(hexdump(read, int(a, 16), len(h) // 2))
        print("--- LCD text" + ("" if report["display_on"] else " (display OFF)") + " ---")
        for ln in lines:
            print(f"[{ln}]")
        if report["symbols"]:
            print("symbols:", " ".join(report["symbols"]))
        if args.lcd:
            print("--- LCD dots ---")
            print("\n".join(lcd_dots(m)))
        if checks.results:
            print("--- checks ---")
            print(checks.text())
    if not checks.ok:
        return 1
    if checks.results:
        return 0
    return {"rtn": 0, "break": 0, "timeout": 2}.get(stop, 3)


# ---------------------------------------------------------------- basic(ROMなしBASIC)


def fmt_num(d: Decimal) -> str:
    """BASICの数を短く書く(55.0000 → 55、1.5E-9 はそのまま)"""
    if d == d.to_integral_value():
        return str(int(d))
    t = format(d.normalize(), "f")
    return t if len(t) <= 20 else str(d.normalize())


def read_fixed_vars(m) -> dict[str, str]:
    """固定変数A〜Z(0や空でないもの)。番地は sc61box/basic/*/variables.py の FIXED_TOP"""
    from sc61box.basictext import CHARS, CHARS_PC1261
    from sc61box.number import get_num

    chars = CHARS_PC1261 if (m.model.family == "1350" or m.model.lines == 2) else CHARS
    if m.model.family == "1350":
        top = 0x6D00
    elif m.model.lines == 2:
        top = 0x65D0
    else:
        top = 0xC6A0
    out = {}
    for n in range(1, 27):
        a = top - 8 * n
        data = bytes(m.read(a + i) for i in range(8))
        name = chr(ord("A") + n - 1)
        if data[0] == 0xF5:  # 文字列(STRING_MARK)
            raw = data[1:].split(b"\0", 1)[0]
            out[name + "$"] = "".join(chars.get(c, f"<{c:02X}>") for c in raw)
        elif any(data):
            try:
                out[name] = fmt_num(get_num(data, 0))
            except Exception:  # noqa: BLE001
                out[name] = "?" + data.hex()
    return out


def basic_lines_text(m) -> str:
    from sc61box import basictext
    from sc61box.app import basic_keywords, pc1261_basic

    try:
        return basictext.program_text(m.mem, basic_keywords(m), m.program_start(), pc1261_basic(m))
    except Exception as e:  # noqa: BLE001
        return f"(読めない: {e})"


def cmd_basic(args) -> int:  # noqa: C901
    _isolate_user_data()
    from sc61box import basictext, i18n, keytype
    from sc61box.app import basic_keywords, open_machine, pc1261_basic
    from sc61box.autotype import Typer
    from sc61box.loading import open_steps
    from sc61box.machine import CLOCK
    from sc61box.programs import Program, load_program, parse_hex

    i18n.set_language(args.lang)
    m, _ = open_machine(args.model, args.card, False, norom=True, basic=True)
    if m.basic is None:
        sys.exit(f"PC-{args.model} にはROMなしBASICがない")
    m.run(CLOCK // 2)
    t = Typer(m)

    def pump(max_seconds: float = 60.0) -> None:
        end = m.cpu.cycles + int(CLOCK * max_seconds)
        while t.busy and m.cpu.cycles < end:
            t.step()
            m.run(CLOCK // 200)

    def store(text: str) -> None:
        model = m.model.name
        data = None
        if keytype.typeable(text, model):
            typed = keytype.typed_text(text, model)
            data = basictext.encode_program(typed, m.mem, pc1261_basic(m), basic_keywords(m))
        if data is not None and m.store_program(data):
            return
        print("注意: 中間コードを直接置けないので、キー入力で打ち込む", file=sys.stderr)
        t.add_program(text)
        t.add_idle()
        pump(600)

    if args.file:
        prog = load_program(args.file)
        if prog.errors:
            sys.exit("\n".join(prog.errors))
    else:
        prog = Program(name="inline")
    for h in args.hex or []:
        blocks, errors = parse_hex(open(h, encoding="utf-8").read(), h)
        if errors:
            sys.exit("\n".join(errors))
        prog.blocks += blocks
    defines = {}
    for d in args.define or []:
        name, _, value = d.partition("=")
        defines[name.strip()] = num(value or "1")
    for a in args.asm or []:
        blocks, _first, _labels = load_code(a, defines, args.model if args.rom_names else None)
        prog.blocks += blocks
    for line in args.line or []:
        prog.basic += line + "\n"
    if args.run_cmd is not None:
        prog.run = args.run_cmd.replace("\\n", "\n")
    run = not args.no_run
    steps = open_steps(prog, run, "RUN")
    if not (prog.basic or prog.setup):
        for a, d in prog.blocks:
            for i, v in enumerate(d):
                m.write(a + i, v)
    for st in steps:
        if st.kind == "mode":
            t.add_mode(st.text)
        elif st.kind == "text":
            t.add_text(st.text)
        elif st.kind == "idle":
            t.add_idle()
        elif st.kind == "write":
            pump()
            for a, d in st.blocks:
                for i, v in enumerate(d):
                    m.write(a + i, v)
        elif st.kind == "basic":
            pump()
            store(st.text)
        pump()
    for s in args.type or []:
        t.add_text(s.replace("\\n", "\n"))
    schedule = parse_keys(args.key)
    # 打ち込みを終えるまで進め、そのあと指定秒数だけ動かす(キーの予定はここからの時刻)
    pump()
    c0 = m.cpu.cycles
    limit = int(CLOCK * args.seconds)
    while m.cpu.cycles - c0 < limit:
        t.step()
        held, brk = held_at(schedule, (m.cpu.cycles - c0) / CLOCK)
        if schedule:
            m.held = held | (m.held if t.busy else set())
            m.brk = brk
        m.run(CLOCK // 200)
        if args.until_idle and not t.busy and m.waiting_for_key() and not schedule:
            break
    lines = lcd_text(m)
    checks = Checks()
    run_expectations(args, m, checks, lines)
    vars_ = read_fixed_vars(m)
    for spec in args.expect_var or []:
        name, _, val = spec.partition("=")
        have = vars_.get(name.upper())
        ok = have is not None and (
            Decimal(have) == Decimal(val) if not name.endswith("$") else have == val
        )
        if have is None and val in ("0", ""):
            ok = True
        checks.add(ok, f"var {name.upper()}: want {val} have {have}")
    report = {
        "model": args.model,
        "lcd_text": lines,
        "display_on": display_on(m),
        "symbols": sorted(m.symbols()),
        "vars": vars_,
        "cycles": m.cpu.cycles - c0,
        "checks": [{"ok": ok, "what": w} for ok, w in checks.results],
    }
    dumps = {}
    for spec in args.dump or []:
        a, _, n = spec.partition(":")
        addr = addr_num(a)
        length = num(n) if n else 16
        dumps[f"{addr:04X}"] = bytes(m.read((addr + i) & 0xFFFF) for i in range(length)).hex()
    report["dumps"] = dumps
    if args.list:
        report["program"] = basic_lines_text(m)
    if args.json:
        if args.lcd:
            report["lcd_dots"] = lcd_dots(m)
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(f"model PC-{args.model}  ran {report['cycles'] / CLOCK:.2f}s after typing")
        if args.list:
            print("--- program ---")
            print(report["program"], end="")
        print(
            "--- LCD text"
            + (
                ""
                if report["display_on"]
                else " (display OFF: 液晶RAMは計算の作業域に使われることがある)"
            )
            + " ---"
        )
        for ln in lines:
            print(f"[{ln}]")
        if report["symbols"]:
            print("symbols:", " ".join(report["symbols"]))
        if vars_:
            print("vars:", " ".join(f"{k}={v}" for k, v in vars_.items()))
        read = lambda a: m.read(a & 0xFFFF)  # noqa: E731
        for a, h in dumps.items():
            print(f"--- mem {a} ---")
            print(hexdump(read, int(a, 16), len(h) // 2))
        if args.lcd:
            print("--- LCD dots ---")
            print("\n".join(lcd_dots(m)))
        if checks.results:
            print("--- checks ---")
            print(checks.text())
    return 0 if checks.ok else 1


# ---------------------------------------------------------------- info


def cmd_info(args) -> int:
    from sc61box.machine import MODELS

    md = MODELS[args.model]
    print(
        f"{md.title}: RAM {md.ram[0]:04X}-{md.ram[1] - 1:04X}"
        + (f" (mirror {md.mirror[0]:04X}-{md.mirror[1] - 1:04X})" if md.mirror else "")
    )
    print(
        "LCD RAM: "
        + ", ".join(f"{a:04X}-{b - 1:04X}" for a, b in md.lcd)
        + f"  lines={md.lines} cells={md.cells}"
    )
    print(
        f"BASIC ROM {md.bas_addr:04X}-{md.bas_addr + md.bas_size - 1:04X}, internal ROM 0000-1FFF"
    )
    print(
        f"BASIC program start (FF) {md.prog_start:04X}; CPU clock ratio {md.ratio} "
        f"(1 = 192kHz instruction cycles)"
    )
    if md.symbols:
        print(
            "LCD symbols: " + ", ".join(f"{k}={a:04X}.{b:02X}" for k, (a, b) in md.symbols.items())
        )
    if args.routines:
        from sc61box.routines import symbols

        try:
            syms = symbols(args.model)
        except Exception as e:  # noqa: BLE001
            print(f"(ROMルーチン名なし: {e})")
        else:
            for k, v in sorted(syms.items(), key=lambda kv: kv[1]):
                print(f"  {v:04X} {k}")
    return 0


# ---------------------------------------------------------------- main


def add_expect(p) -> None:
    p.add_argument("--expect-reg", action="append", metavar="R=V", help="例 A=0x37, X=C123h, C=1")
    p.add_argument("--expect-mem", action="append", metavar="ADDR=HEX", help="例 C100=0102FF")
    p.add_argument("--expect-iram", action="append", metavar="ADDR=HEX", help="内部RAM 例 10=FF00")
    p.add_argument(
        "--expect-lcd",
        action="append",
        metavar="TEXT",
        help="LCDの文字に含まれる(行をまたぐ時は空白で連結)。複数可",
    )
    p.add_argument("--dump", action="append", metavar="ADDR[:LEN]", help="メモリを16進表示")
    p.add_argument("--json", action="store_true", help="JSONで出力")
    p.add_argument("--lcd", action="store_true", help="LCDのドット絵も出す")
    p.add_argument("--lang", default="ja", choices=("ja", "en"), help="停止理由の言語")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="sc61", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("asm", help="アセンブル(.asm→.hex)")
    p.add_argument("src")
    p.add_argument("-o", "--out", help="出力(.hex)。- で標準出力")
    p.add_argument("-D", "--define", action="append", metavar="NAME=V")
    p.add_argument("--rom", choices=ALL_MODELS, help="ROMルーチン名(FADD, KEYSCAN…)を使う機種")
    p.add_argument("--listing", action="store_true", help="生成した.hexも表示")
    p.set_defaults(fn=cmd_asm)

    p = sub.add_parser("disasm", help="逆アセンブル(.hex/.asm)")
    p.add_argument("file")
    p.add_argument("--start")
    p.add_argument("--length")
    p.add_argument("--rom", choices=ALL_MODELS, help="ROMルーチン名を注記する機種")
    p.set_defaults(fn=cmd_disasm)

    p = sub.add_parser("run", help="マシン語を実行(ROMなし・BASICなし)")
    p.add_argument("file", help=".asm か .hex")
    p.add_argument("--model", default="1251", choices=ALL_MODELS)
    p.add_argument("--card", type=int, default=0, choices=(0, 8, 16), help="PC-1350のRAMカード(KB)")
    p.add_argument("--start", help="開始番地かラベル(既定: ラベルSTART、なければ最初の番地)")
    p.add_argument("--seconds", type=float, default=2.0, help="最長の実行時間(エミュレータ内の秒)")
    p.add_argument("-D", "--define", action="append", metavar="NAME=V")
    p.add_argument("--rom-names", action="store_true", help="ROMルーチン名を使ってアセンブル")
    p.add_argument(
        "--reg",
        action="append",
        metavar="R=V",
        help="開始時のレジスタ(A,B,I,J,X,Y,K..N,P,Q,DP,C,Z)",
    )
    p.add_argument("--iram", action="append", metavar="ADDR=HEX", help="開始時の内部RAM")
    p.add_argument("--poke", action="append", metavar="ADDR=HEX", help="開始前にメモリへ書く")
    p.add_argument(
        "--key",
        action="append",
        metavar="KEY[+KEY]@T0-T1",
        help="キーを押す時間帯(秒)。例 RIGHT@0-0.5、BRK@1、A+SHIFT@0.2-0.4",
    )
    p.add_argument("--brk", "--break", dest="brk", action="append", metavar="ADDR|LABEL")
    p.add_argument(
        "--watch",
        type=int,
        default=0,
        metavar="N",
        help="ブレークポイントで止めずにレジスタを表示して続ける(N回で終了)",
    )
    p.add_argument("--trace", type=int, default=0, metavar="N", help="最初のN命令をトレース")
    p.add_argument("--iram-dump", action="store_true", help="内部RAM 00-5Fを表示")
    p.add_argument("--keep-lcd", action="store_true", help="開始時にLCDを消さない")
    p.add_argument("--allow-outside", action="store_true", help="RAM外への書き込みを無視して続ける")
    p.add_argument("--expect-stop", choices=("rtn", "break", "timeout", "stopped"))
    add_expect(p)
    p.set_defaults(fn=cmd_run)

    p = sub.add_parser("basic", help="ROMなしBASICで実行")
    p.add_argument("file", nargs="?", help=".bas(同名の.hexも読む)。省略可")
    p.add_argument("--model", default="1251", choices=ALL_MODELS)
    p.add_argument("--card", type=int, default=0, choices=(0, 8, 16))
    p.add_argument("--hex", action="append", help="追加で書き込む.hex(NEWのあと、BASICの前)")
    p.add_argument("--asm", action="append", help="アセンブルして書き込む.asm(--hex と同じ扱い)")
    p.add_argument("-D", "--define", action="append", metavar="NAME=V", help="--asm 用")
    p.add_argument("--rom-names", action="store_true", help="--asm でROMルーチン名を使う")
    p.add_argument("--line", action="append", help="BASICの行(例 '10 PRINT 1')")
    p.add_argument("--run-cmd", help="RUNの代わりに打つ文字列(例 'CALL &C000')")
    p.add_argument("--no-run", action="store_true", help="置くだけで実行しない")
    p.add_argument("--type", action="append", help="実行後に打つ文字列(\\nでENTER)")
    p.add_argument("--key", action="append", metavar="KEY@T0-T1", help="実行中に押すキー")
    p.add_argument("--seconds", type=float, default=2.0, help="打ち込み後に動かす秒数")
    p.add_argument("--until-idle", action="store_true", help="入力待ちになったら早めに終える")
    p.add_argument("--list", action="store_true", help="RAM上のBASICプログラムを表示")
    p.add_argument("--expect-var", action="append", metavar="NAME=V", help="例 A=55, B$=OK")
    add_expect(p)
    p.set_defaults(fn=cmd_basic)

    p = sub.add_parser("info", help="機種の要約")
    p.add_argument("--model", default="1251", choices=ALL_MODELS)
    p.add_argument("--routines", action="store_true", help="代替ROMルーチンの入口を一覧")
    p.set_defaults(fn=cmd_info)

    args = ap.parse_args(argv)
    if getattr(args, "lang", None) is None:
        args.lang = "ja"
    if not hasattr(args, "expect_lcd"):
        args.expect_lcd = None
    # pygame の起動メッセージなどを標準出力に混ぜない
    buf = io.StringIO()
    with redirect_stdout(buf):
        import sc61box.app  # noqa: F401
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
