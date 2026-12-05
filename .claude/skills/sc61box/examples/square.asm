; square.asm — BASICから CALL &C000 で呼ぶ: [C100] の2乗を [C102](下位),[C103](上位) へ
; BASIC側(basic/call_square.bas): POKE &C100,N : CALL &C000 : PEEK &C102+256*PEEK &C103
; BASICの CALL で入ったとき J=1(norom.md / romsyms.py)。RTN で BASIC に戻る(C=0 で正常)。
; 加算の繰り返しで2乗を求める(N回 N を足す)。N=0 のときは 0。
        ORG  &C000
START:  LIDP &C100
        LDD              ; A = N
        LP   8
        EXAM             ; K = N
        LP   10
        ANIM 0           ; M = 積の下位
        LP   11
        ANIM 0           ; N = 積の上位
        LP   8
        LDM
        CPIA 0
        JRZ  STORE
        LP   9
        EXAM             ; L = 残り回数 (K のコピー)
ADDL:   LP   8
        LDM              ; A = N(値)
        LP   10
        ADM              ; M += A
        LP   11
        LIA  0
        ADCM             ; N += C
        LP   9
        SBIM 1           ; L--
        JRNZ ADDL
STORE:  LIDP &C102
        LP   10
        LII  1
        EXWD             ; [C102,C103] ⇔ M,N
        RC               ; C=0: 正常に戻る(C=1 で戻り番地+1へ RTN するとエラーにできる)
        RTN
