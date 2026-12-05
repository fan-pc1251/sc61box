; max_branch.asm — 比較(CPMA)と条件分岐で最大値・最小値を求める (PC-1251)
; 表の8バイトの最大値を[C100]、最小値を[C101]、最大値の位置(0から)を[C102]へ。
; 期待値: C100=C8 C101=03 C102=05
        ORG  &C000
START:  LIA  lo(TABLE-1)
        LP   4
        EXAM
        LIA  hi(TABLE-1)
        LP   5
        EXAM             ; X = TABLE-1
        LP   8
        ANIM 0           ; K = 最大値 = 0
        LP   9
        ORIM &FF         ; L = 最小値 = FF
        LP   10
        ANIM 0           ; M = 今の位置
        LP   11
        ANIM 0           ; N = 最大値の位置
        LII  7           ; I = 回数-1 (DECI で数える)
LOOP1:  IXL              ; A = 次の要素
        LP   8
        CPMA             ; (K) - A: C=1 なら K < A
        JRNC NOTMAX
        LP   8
        EXAM             ; K ← A (A には古いK)
        LP   8
        LDM              ; A = 新しい K に戻す
        EXAB             ; B = 値を退避
        LP   10
        LDM
        LP   11
        EXAM             ; N ← M
        EXAB             ; A = 値
NOTMAX: LP   9
        CPMA             ; (L) - A: C=0 かつ Z=0 なら L > A
        JRC  NOTMIN
        JRZ  NOTMIN
        LP   9
        EXAM             ; L ← A
NOTMIN: LP   10
        ADIM 1           ; M++
        DECI             ; I--, I が FF になったら C=1
        JRNC LOOP1
        LIDP &C100
        LP   8
        LII  1
        EXWD             ; C100 ← K, C101 ← L
        LP   11
        LDM
        LIDP &C102
        STD
        RTN
TABLE:  DB   17,3,99,42,7,200,150,64
