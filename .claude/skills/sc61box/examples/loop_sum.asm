; loop_sum.asm — LOOP命令と IXL による表の合計 (PC-1251)
; 表 TABLE の10バイトを16ビットで合計し、[C100](下位),[C101](上位)へ。
; 期待値: 10+20+…+100 = 550 = 0226h → C100=26 02
        ORG  &C000
START:  LIA  lo(TABLE-1)
        LP   4
        EXAM             ; XL = lo(TABLE-1)
        LIA  hi(TABLE-1)
        LP   5
        EXAM             ; XH = hi(TABLE-1)
        LP   8
        ANIM 0           ; K = 0 (合計の下位)
        LP   9
        ANIM 0           ; L = 0 (合計の上位)
        LIA  9           ; 回数-1 (LOOPは (R)が0から-1になるまで → 10回)
        PUSH
NEXT:   IXL              ; X=X+1, A=(X)
        LP   8
        ADM              ; K += A (C=桁上がり)
        LP   9
        LIA  0
        ADCM             ; L += 0 + C
        LOOP NEXT
        LIDP &C100
        LP   8
        LII  1
        EXWD             ; [C100,C101] ⇔ K,L
        RTN
TABLE:  DB   10,20,30,40,50,60,70,80,90,100
