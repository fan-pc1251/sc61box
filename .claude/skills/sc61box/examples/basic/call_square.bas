# title: BASICからマシン語を呼ぶ(2乗)
# model: 1251
# 先に examples/square.asm を C000 に置く: sc61.py basic call_square.bas --asm ../square.asm
# 10,20,…,50 の2乗の合計 = 100×(1+4+9+16+25) = 5500
10 S=0
20 FOR N=1 TO 5
30 POKE &C100,N*10
40 CALL &C000
50 S=S+PEEK &C102+256*PEEK &C103
60 NEXT N
70 PRINT S
