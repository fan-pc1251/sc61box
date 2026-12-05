"""references/instruction-set.md に書いた命令の動作を、エミュレータ(sc61box/sc61860.py)で確かめる

PASS は「エミュレータでの実行で確認」。sc61860.py は MAME を基に一部を実機観察で直したもの
(ファイル先頭の docstring)であり、実機そのものでの確認ではない。
"""

import pytest

HEAD = "        ORG &C000\nSTART:\n"


def regs(run_asm, body, *argv):
    code, out = run_asm(HEAD + body + "        RTN\n", "--expect-stop", "rtn", *argv)
    assert code == 0, out
    return out["regs"]


def test_inc_dec_flags(run_asm):
    r = regs(run_asm, "        LIA &FF\n        INCA\n")
    assert (r["A"], r["Z"], r["C"]) == (0, 1, 1)  # INC: 0になると Z=C=1
    r = regs(run_asm, "        LIA 0\n        DECA\n")
    assert (r["A"], r["Z"], r["C"]) == (0xFF, 0, 1)  # DEC: FFになると C=1, Z=0
    r = regs(run_asm, "        LIA 1\n        DECA\n")
    assert (r["A"], r["Z"], r["C"]) == (0, 1, 0)


def test_loop_runs_n_plus_1_times(run_asm):
    r = regs(run_asm, "        LIB 0\n        LIA 4\n        PUSH\nL1:     INCB\n        LOOP L1\n")
    assert r["B"] == 5  # PUSHした値+1回
    assert r["R"] == 0x5C  # 抜けるときに回数を捨てる(残っていればRTN後もR=5Bになる)


def test_compare_and_test(run_asm):
    r = regs(run_asm, "        LIA 5\n        CPIA 9\n")
    assert (r["A"], r["C"], r["Z"]) == (5, 1, 0)  # A<n → C=1、Aは変わらない
    r = regs(run_asm, "        LIA 9\n        CPIA 9\n")
    assert (r["C"], r["Z"]) == (0, 1)
    r = regs(run_asm, "        LIA &F0\n        TSIA &0F\n")
    assert (r["A"], r["Z"]) == (0xF0, 1)  # TSIA: A&n==0 → Z=1、Aは変わらない、Cは変わらない


def test_add_sub_carry(run_asm):
    r = regs(run_asm, "        LIA &F0\n        ADIA &20\n")
    assert (r["A"], r["C"], r["Z"]) == (0x10, 1, 0)
    r = regs(run_asm, "        LIA &10\n        SBIA &20\n")
    assert (r["A"], r["C"]) == (0xF0, 1)  # 借りで C=1


def test_shift_rotate_through_carry(run_asm):
    r = regs(run_asm, "        SC\n        LIA &80\n        SL\n")
    assert (r["A"], r["C"]) == (0x01, 1)  # SL: A←(A<<1)|C, C←旧ビット7
    r = regs(run_asm, "        RC\n        LIA &01\n        SR\n")
    assert (r["A"], r["C"]) == (0x00, 1)  # SR: A←(C<<7)|(A>>1), C←旧ビット0
    r = regs(run_asm, "        LIA &3C\n        SWP\n")
    assert r["A"] == 0xC3


def test_sc_rc_set_z(run_asm):
    r = regs(run_asm, "        LIA 1\n        CPIA 0\n        SC\n")
    assert (r["C"], r["Z"]) == (1, 1)
    r = regs(run_asm, "        RC\n")
    assert (r["C"], r["Z"]) == (0, 1)


def test_adb_16bit(run_asm):
    body = (
        "        LP 4\n        ORIM &FF\n        LP 5\n        ORIM &12\n"
        "        LIA 1\n        LIB 0\n        LP 4\n        ADB\n"
    )
    r = regs(run_asm, body)
    assert (r["X"], r["C"], r["P"]) == (0x1300, 0, 5)  # Pは+1で終わる


def test_ixl_iys_pre_increment_and_dp(run_asm):
    body = (
        "        LIA &FF\n        LP 4\n        EXAM\n        LIA &C0\n        LP 5\n        EXAM\n"
        "        IXL\n"
    )
    r = regs(run_asm, body, "--poke", "C100=77")
    assert (r["X"], r["A"], r["DP"]) == (0xC100, 0x77, 0xC100)
    body = (
        "        LIA &FF\n        LP 6\n        EXAM\n        LIA &C1\n        LP 7\n        EXAM\n"
        "        LIA &99\n        IYS\n"
    )
    code, out = run_asm(HEAD + body + "        RTN\n", "--expect-mem", "C200=99")
    assert code == 0 and out["regs"]["Y"] == 0xC200


def test_call_pushes_hi_then_lo(run_asm):
    src = HEAD + (
        "        CALL SUB\n        RTN\nSUB:    LIP &58\n        LDM\n        EXAB\n"
        "        LIP &59\n        LDM\n        RTN\n"
    )
    code, out = run_asm(src, "--expect-stop", "rtn")
    r = out["regs"]
    # 作業欄の開始時に R=5Ch から戻り番地0000を積む(5A,5B)。CALLでさらに2つ積み、
    # SUB の中では R=58h:(58)=戻り番地の下位、(59)=上位。戻り番地は C003
    assert (r["B"], r["A"]) == (0x03, 0xC0)


def test_mvw_exw_and_film(run_asm):
    body = (
        "        LP &10\n        LIA &AB\n        LII 3\n        FILM\n"
        "        LP &20\n        LIQ &10\n        LII 3\n        MVW\n"
    )
    code, out = run_asm(HEAD + body + "        RTN\n", "--expect-iram", "20=ABABABAB")
    assert code == 0
    assert (out["regs"]["P"], out["regs"]["Q"]) == (0x24, 0x14)  # P,Qはそれぞれ+I+1


def test_bcd_adn(run_asm):
    body = (
        "        LP &11\n        LIA &99\n        FILM\n        LP &11\n        LII 1\n"
        "        LIA 1\n        ADN\n"
    )
    # FILM は I=0 なので 11h だけ 99。10h=00 → 00 99 + 1 = 01 00
    code, out = run_asm(HEAD + body + "        RTN\n", "--expect-iram", "10=0100")
    assert code == 0
    assert out["regs"]["C"] == 0


def test_srw_nibble_shift(run_asm):
    body = (
        "        LP &10\n        ORIM &12\n        LP &11\n        ORIM &34\n"
        "        LP &10\n        LII 1\n        SRW\n"
    )
    code, out = run_asm(HEAD + body + "        RTN\n", "--expect-iram", "10=0123")
    assert code == 0  # SRW: (P)から I+1 バイトを4ビット右へ(番地の大きい方へ桁が移る)


def test_lidl_sets_low_byte(run_asm):
    r = regs(run_asm, "        LIDP &C1FF\n        LIDL &34\n")
    assert r["DP"] == 0xC134


def test_brk_test_bit(run_asm):
    src = HEAD + "W:      TEST &08\n        JRZ W\n        LIA &42\n        RTN\n"
    code, out = run_asm(
        src, "--key", "BRK@0.1-0.2", "--expect-stop", "rtn", "--expect-reg", "A=0x42"
    )
    assert code == 0, out
    assert 0.09 < out["ms"] / 1000 < 0.12


@pytest.mark.parametrize("model", ["1251", "1245", "1261", "1350"])
def test_bench_start_state(run_asm, model):
    """作業欄からの実行開始時: R=5Ch から戻り番地0000を積む(R=5Ah)、内部RAMは0(J=0)"""
    org = {"1251": "&C000", "1245": "&C100", "1261": "&5A00", "1350": "&6100"}[model]
    src = f"        ORG {org}\nSTART:  LDR\n        RTN\n"
    code, out = run_asm(src, "--model", model, "--expect-stop", "rtn")
    assert code == 0 and out["regs"]["A"] == 0x5A and out["regs"]["J"] == 0
