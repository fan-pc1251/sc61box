; add16.asm — 16ビット加算 (PC-1251, C000番地)
; [C100,C101](下位,上位) + [C102,C103] → [C104,C105]、桁あふれはC106に1
; 検証: sc61.py run add16.asm --poke C100=3412CDAB --expect-mem C104=01BE00
        ORG  &C000
START:  LIDP &C100       ; DP = C100
        LP   4           ; P = 4 (XL)
        LII  3           ; 4バイト転送 (I+1)
        MVWD             ; (P..P+3) ← (DP..DP+3)  … XL,XH,YL,YH = 被加数,加数
        LP   6
        LDM              ; A = YL
        EXAB             ; B = YL
        LP   7
        LDM              ; A = YH
        EXAB             ; A = YL, B = YH
        LP   4           ; (4)(5) = X
        ADB              ; (P,P+1) += (A,B)  16bit加算, C=桁あふれ
        CLRA
        JRNC NOCARRY
        INCA
NOCARRY: LIDP &C106
        STD              ; [C106] = 桁あふれ
        LIDP &C104
        LP   4
        LII  1
        EXWD             ; [C104,C105] ⇔ (4,5)
        RTN
