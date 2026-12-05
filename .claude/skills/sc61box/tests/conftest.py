"""sc61box スキルの試験の共通部品。sc61.py を同じプロセスで呼び、JSON の結果を返す"""

import io
import json
import os
import sys
from contextlib import redirect_stdout

import pytest

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
EXAMPLES = os.path.join(SKILL, "examples")

import sc61  # noqa: E402

REPO = sc61.REPO


def sc61_json(*argv: str) -> tuple[int, dict]:
    """sc61.py を --json 付きで呼び、(終了コード, 結果) を返す"""
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = sc61.main([*argv, "--json"])
    return code, json.loads(buf.getvalue())


@pytest.fixture
def run_asm(tmp_path):
    """アセンブリの文字列を一時ファイルにして run する"""

    def go(src: str, *argv: str):
        p = tmp_path / "t.asm"
        p.write_text(src, encoding="utf-8")
        return sc61_json("run", str(p), *argv)

    return go
