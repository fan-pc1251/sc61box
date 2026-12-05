; subroutine.asm — CALL/RTN、スタック(PUSH/POP)、IXL/IYS、8×8→16ビット乗算 (PC-1251)
; [C100]×[C101]→[C102](下位),[C103](上位)、[C104]×[C105]→[C106],[C107]
; 例: --poke C100=0C0D --poke C104=FFFF → C102=9C 00 (12×13=156)、C106=01 FE (255×255=65025)
        ORG  &C000
START:  LIA  &FF         ; X = C0FF (= C100-1)
        LP   4
        EXAM
        LIA  &C0
        LP   5
        EXAM
        CALL MUL8        ; X は MUL8 のあと C103 を指す
        CALL MUL8        ; 続けて C104..C107
        RTN

; MUL8: X=データの番地-1。(X+1)×(X+2) を (X+3),(X+4) に置き、X を X+4 にして戻る
;       壊すもの: A,B,I,K,L,M,N,Y,(0C)。I をスタックに退避して戻す(PUSH/POPの例)
MUL8:   LP   0
        LDM
        PUSH             ; 呼んだ側の I を退避
        IXL              ; A = 被乗数
        LP   8
        EXAM             ; K = 被乗数
        IXL              ; A = 乗数
        LP   9
        EXAM             ; L = 乗数
        LP   10
        ANIM 0           ; M = 積の下位
        LP   11
        ANIM 0           ; N = 積の上位
        LP   12
        ANIM 0           ; (0C) = 被乗数を左シフトしたときの上位
        LII  7           ; 8ビットぶん
MLOOP:  RC
        LP   9
        LDM
        SR               ; A = L>>1、C = 押し出された最下位ビット
        LP   9
        EXAM
        JRNC NOADD
        LP   8
        LDM
        LP   10
        ADM              ; M += K
        LP   12
        LDM
        LP   11
        ADCM             ; N += (0C) + C
NOADD:  RC
        LP   8
        LDM
        SL               ; A = K<<1、C = あふれたビット
        LP   8
        EXAM
        LP   12
        LDM
        SL               ; (0C) = (0C)<<1 + C
        LP   12
        EXAM
        DECI
        JRNC MLOOP
        LP   4           ; Y = X (積の格納先 -1)
        LDM
        LP   6
        EXAM
        LP   5
        LDM
        LP   7
        EXAM
        LP   10
        LDM
        IYS              ; Y=Y+1, (Y)=A : 下位
        LP   11
        LDM
        IYS              ; 上位
        LP   6           ; X = Y (次のデータの手前)
        LDM
        LP   4
        EXAM
        LP   7
        LDM
        LP   5
        EXAM
        POP
        LP   0
        EXAM             ; I を戻す
        RTN
