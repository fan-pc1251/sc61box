"""examples/ のプログラムが、記載どおりの結果になるか(ROMなしのエミュレータで実行)

ここで PASS したものは「エミュレータ(ROMなし)での実行で確認した事実」。実機での確認ではない。
"""

import os

import pytest
from conftest import EXAMPLES, REPO, sc61_json

E = EXAMPLES

CASES = [
    # (名前, argv)
    (
        "add16",
        [
            "run",
            f"{E}/add16.asm",
            "--poke",
            "C100=3412CDAB",
            "--expect-mem",
            "C104=01BE00",
            "--expect-stop",
            "rtn",
        ],
    ),
    ("loop_sum", ["run", f"{E}/loop_sum.asm", "--expect-mem", "C100=2602", "--expect-stop", "rtn"]),
    (
        "max_branch",
        ["run", f"{E}/max_branch.asm", "--expect-mem", "C100=C80305", "--expect-stop", "rtn"],
    ),
    (
        "subroutine",
        [
            "run",
            f"{E}/subroutine.asm",
            "--poke",
            "C100=0C0D",
            "--poke",
            "C104=FFFF",
            "--expect-mem",
            "C102=9C00",
            "--expect-mem",
            "C106=01FE",
            "--expect-stop",
            "rtn",
        ],
    ),
    ("bcd", ["run", f"{E}/bcd.asm", "--expect-mem", "C100=00009801", "--expect-stop", "rtn"]),
    (
        "memblock",
        [
            "run",
            f"{E}/memblock.asm",
            "--expect-mem",
            "C200=" + "5A" * 16,
            "--expect-mem",
            "C210=" + "".join(f"{i:02X}" for i in range(16)),
            "--expect-mem",
            "C300=" + "".join(f"{i:02X}" for i in range(16)),
            "--expect-stop",
            "rtn",
        ],
    ),
    (
        "lcd_text_1251",
        [
            "run",
            f"{E}/lcd_text.asm",
            "--rom-names",
            "-D",
            "MODEL=1251",
            "--expect-lcd",
            "HELLO, PC-1251",
            "--expect-stop",
            "rtn",
        ],
    ),
    (
        "lcd_text_1245",
        [
            "run",
            f"{E}/lcd_text.asm",
            "--rom-names",
            "-D",
            "MODEL=1245",
            "--model",
            "1245",
            "--expect-lcd",
            "HELLO, PC-1251",
            "--expect-stop",
            "rtn",
        ],
    ),
    (
        "lcd_1261",
        [
            "run",
            f"{E}/lcd_1261.asm",
            "--model",
            "1261",
            "--rom-names",
            "--expect-lcd",
            "PC-1261 2-LINE LCD",
            "--expect-lcd",
            "HELLO WORLD",
            "--expect-stop",
            "rtn",
        ],
    ),
    (
        "lcd_1350",
        [
            "run",
            f"{E}/lcd_1350.asm",
            "--model",
            "1350",
            "--expect-lcd",
            "PC-1350",
            "--expect-lcd",
            "150X32 DOTS",
            "--expect-lcd",
            "4 LINES OF 24",
            "--expect-stop",
            "rtn",
        ],
    ),
    (
        "keyscan_port_1251",
        [
            "run",
            f"{E}/keyscan_port.asm",
            "-D",
            "MODEL=1251",
            "--key",
            "RIGHT@0-0.27",
            "--key",
            "ENTER@0.5",
            "--expect-mem",
            "C100=05",
            "--expect-mem",
            "F805=7F",
            "--expect-stop",
            "rtn",
        ],
    ),
    (
        "keyscan_port_1261",
        [
            "run",
            f"{E}/keyscan_port.asm",
            "-D",
            "MODEL=1261",
            "--model",
            "1261",
            "--key",
            "RIGHT@0-0.55",
            "--key",
            "LEFT@0.6-0.7",
            "--key",
            "ENTER@1",
            "--seconds",
            "3",
            "--expect-mem",
            "5B00=09",
            "--expect-mem",
            "2009=7F",
            "--expect-stop",
            "rtn",
        ],
    ),
    (
        "keyscan_hle_A",
        [
            "run",
            f"{E}/keyscan_hle.asm",
            "--rom-names",
            "--key",
            "A@0.1-0.2",
            "--expect-mem",
            "C100=51",
            "--expect-stop",
            "rtn",
        ],
    ),
    (
        "keyscan_hle_ENTER",
        [
            "run",
            f"{E}/keyscan_hle.asm",
            "--rom-names",
            "--key",
            "ENTER@0.1-0.2",
            "--expect-mem",
            "C100=00",
            "--expect-stop",
            "rtn",
        ],
    ),
    ("timer_1251", ["run", f"{E}/timer.asm", "--expect-mem", "C100=0001", "--expect-stop", "rtn"]),
    (
        "basic_call_square",
        [
            "basic",
            f"{E}/basic/call_square.bas",
            "--asm",
            f"{E}/square.asm",
            "--expect-lcd",
            "5500",
            "--expect-var",
            "S=5500",
        ],
    ),
    (
        "basic_control_1251",
        [
            "basic",
            f"{E}/basic/control.bas",
            "--expect-var",
            "A=55",
            "--expect-var",
            "B=40",
            "--expect-var",
            "C=2200",
            "--expect-var",
            "I=10",
            "--expect-lcd",
            "C=2200",
        ],
    ),
    # PC-1261系/PC-1350 は NEXT で足してから終わりを調べる(run.py NEXT_ADDS_FIRST)→ I=11
    (
        "basic_control_1261",
        [
            "basic",
            f"{E}/basic/control.bas",
            "--model",
            "1261",
            "--expect-var",
            "C=2200",
            "--expect-var",
            "I=11",
        ],
    ),
    (
        "basic_control_1350",
        [
            "basic",
            f"{E}/basic/control.bas",
            "--model",
            "1350",
            "--expect-var",
            "C=2200",
            "--expect-var",
            "I=11",
        ],
    ),
    (
        "basic_control_1245",
        [
            "basic",
            f"{E}/basic/control.bas",
            "--model",
            "1245",
            "--expect-var",
            "C=2200",
            "--expect-var",
            "I=10",
        ],
    ),
    (
        "basic_strings",
        [
            "basic",
            f"{E}/basic/strings.bas",
            "--expect-var",
            "D$=PC-1251",
            "--expect-var",
            "E$=1251",
            "--expect-var",
            "F$=PC",
            "--expect-var",
            "L=7",
            "--expect-var",
            "G=1252",
            "--expect-lcd",
            "PC1251",
        ],
    ),
    (
        "basic_array",
        [
            "basic",
            f"{E}/basic/array.bas",
            "--expect-var",
            "T=150",
            "--expect-var",
            "M=50",
            "--expect-lcd",
            "150.",
        ],
    ),
    # BASIC の CALL の入口の R と J(PC-1251系 R=58h、PC-1261系 R=56h、どちらも J=1)
    (
        "call_entry_1251",
        [
            "basic",
            "--asm",
            f"{E}/call_entry.asm",
            "-D",
            "MODEL=1251",
            "--line",
            "10 CALL &C000",
            "--expect-mem",
            "C100=5801",
        ],
    ),
    (
        "call_entry_1261",
        [
            "basic",
            "--model",
            "1261",
            "--asm",
            f"{E}/call_entry.asm",
            "-D",
            "MODEL=1261",
            "--line",
            "10 CALL &5A00",
            "--expect-mem",
            "5B00=5601",
        ],
    ),
    # C=1 で戻り番地+1 へ RTN すると、(14h) の番号の BASIC エラー(PC-1251系)
    (
        "err_return",
        [
            "basic",
            "--asm",
            f"{E}/err_return.asm",
            "--line",
            "10 CALL &C000",
            "--line",
            "20 PRINT 9",
            "--expect-lcd",
            "ERROR 2 IN 10",
        ],
    ),
    # リポジトリ同梱の見本も、ヘッドレスで動くことを確かめる
    (
        "repo_ball_brk",
        [
            "run",
            f"{REPO}/programs/pc1251/ball.hex",
            "--seconds",
            "3",
            "--key",
            "BRK@1.0-1.2",
            "--expect-stop",
            "rtn",
        ],
    ),
    # primes.bas は最初に PRINT 2 を出して WAIT 32(約0.5秒)だけ見せる
    (
        "repo_primes",
        ["basic", f"{REPO}/programs/primes.bas", "--seconds", "0.05", "--expect-lcd", "2."],
    ),
]


@pytest.mark.parametrize(("name", "argv"), CASES, ids=[c[0] for c in CASES])
def test_example(name, argv):
    code, out = sc61_json(*argv)
    bad = [c["what"] for c in out["checks"] if not c["ok"]]
    assert code == 0 and not bad, f"{name}: {bad} / lcd={out.get('lcd_text')}"
    assert out["checks"], "期待値が1つもない"


def test_all_examples_assemble():
    """examples/*.asm がすべてアセンブルできる(MODELの要るものは -D MODEL=1251)"""
    for f in sorted(os.listdir(E)):
        if not f.endswith(".asm"):
            continue
        import sc61

        defines = {"MODEL": 1251}
        rom = "1261" if "1261" in f else ("1350" if "1350" in f else "1251")
        rows, _ = sc61.assemble_file(os.path.join(E, f), defines, rom)
        assert rows, f
