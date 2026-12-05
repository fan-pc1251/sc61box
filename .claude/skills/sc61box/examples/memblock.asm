; memblock.asm — メモリのブロック操作: FILD(塗りつぶし)、IYS(連続書き込み)、
;                MVWD/EXWD(内部RAM経由の転送) (PC-1251)
; C200-C20F を 5Ah で埋め、C210-C21F に 00..0F を置いたあと、C210-C21F を C300-C30F へ写す。
; 外部メモリ→外部メモリの直接転送命令はないので、内部RAM(30h-3Fh)を経由する。
; 期待値: C200=5A×16、C210=00..0F、C300=00..0F
        ORG  &C000
START:  LIDP &C200
        LIA  &5A
        LII  15
        FILD             ; (DP..DP+I) ← A  (I+1=16バイト)
        LIA  &0F         ; Y = C20F
        LP   6
        EXAM
        LIA  &C2
        LP   7
        EXAM
        CLRA
        LII  15
FILL2:  IYS              ; Y=Y+1, (Y)=A
        INCA
        DECI             ; I が 0→FF で C=1
        JRNC FILL2
        LIDP &C210
        LP   &30
        LII  15
        MVWD             ; 30h-3Fh ← C210-C21F
        LIDP &C300
        LP   &30
        LII  15
        EXWD             ; C300-C30F ⇔ 30h-3Fh
        RTN
