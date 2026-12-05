# check_frames.py — move_a.asm を ROMなしで実行し、各コマ(DRAW の直後)の液晶を表示して確かめる
# 使い方(リポジトリのルートで): uv run python move_a/check_frames.py move_a/move_a.asm [STEP=1]
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".claude", "skills", "sc61box", "scripts"))
import sc61
sc61.find_repo(); sc61._isolate_user_data()
from sc61box import workbench
from sc61box.app import open_machine
from sc61box.machine import CLOCK
defs = {}
for d in sys.argv[2:]:
    k, v = d.split("="); defs[k] = int(v)
blocks, first, labels = sc61.load_code(sys.argv[1], defs, None)
m, _ = open_machine("1251", None, False, norom=True, basic=False)
b = workbench.Bench(m)
for a, d in blocks:
    for i, v in enumerate(d): m.write(a + i, v)
b.clear_lcd = True
AFTER_DRAW = labels["FRAME"] + 7   # CALL DRAW の次
b.breaks |= {AFTER_DRAW}
b.run(labels["START"])
c0 = m.cpu.cycles; frames = []; prev = None
while m.cpu.cycles - c0 < CLOCK * 20:
    if b.state == "pause":
        t = (m.cpu.cycles - c0) / CLOCK
        k = m.cpu.ram[8]
        text = sc61.lcd_text(m)[0]
        dots = sc61.lcd_dots(m)
        lit = sum(r.count("#") for r in dots)
        frames.append((t, k, text, lit))
        b.resume(); continue
    if b.state == "edit": break
    if b.pass_pc is not None: b.pass_step(); continue
    if m.run(CLOCK // 1000, b.guard()): b.trapped()
end = (m.cpu.cycles - c0) / CLOCK
ok = True
for n, (t, k, text, lit) in enumerate(frames):
    pos = text.find("A")
    good = text.count("A") == 1 and text.replace("A", " ").strip() == "" if defs.get("STEP", 5) == 5 else lit == 18
    if defs.get("STEP", 5) == 5:
        good = good and pos == k // 5
    ok &= good
    if n < 3 or n > len(frames) - 4 or defs.get("STEP", 5) == 5:
        print(f"#{n:3d} t={t*1000:7.1f}ms p0={k:3d} lit={lit:2d} [{text}] {'OK' if good else 'NG'}")
print(f"frames={len(frames)} end={end*1000:.1f}ms state={b.state} all_ok={ok}")
print("dt(ms):", sorted({round((frames[i+1][0]-frames[i][0])*1000,1) for i in range(len(frames)-1)}))
