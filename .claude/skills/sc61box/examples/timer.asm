; timer.asm — TEST命令でタイマを読む (PC-1251系/PC-1261系)
; 512msフラグ(TEST 01)が立つまで待ち(位相合わせ)、次に立つまでのあいだに
; 2msフラグ(TEST 02)が立った回数を16ビットで数えて C100(下位),C101(上位) に書く。
; 期待値(エミュレータ実測): 256 = 0100h 前後。タイマのフラグは読むと消える(machine.py test)。
; OUTC でビット1(カウンタのリセット)を立てると、2ms/512msの計時を最初からやり直す。
        ORG  &C000
START:  LIA  &03         ; 表示ON + カウンタのリセット
        LIP  &5F
        EXAM
        OUTC
        LIA  &01
        LIP  &5F
        EXAM
        OUTC             ; リセットを下ろす(表示ONのまま)
W1:     TEST &01         ; 最初の512ms
        JRZ  W1
        TEST &02         ; 古い2msフラグを捨てる
        LP   8
        ANIM 0
        LP   9
        ANIM 0           ; K,L = 0
LOOP2:  TEST &02
        JRZ  NO2
        LP   8
        ADIM 1
        LP   9
        LIA  0
        ADCM             ; (K,L)++
NO2:    TEST &01
        JRZ  LOOP2
        LIDP &C100
        LP   8
        LII  1
        EXWD
        RTN
