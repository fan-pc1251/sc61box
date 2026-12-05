; lcd_1261.asm — PC-1261/1260/1262 の2行液晶に文字を書く(移植例: lcd_text.asm のPC-1261版)
; 違い(sc61box/machine.py、romsyms.py):
;   液晶RAM: 1行目 左12桁=2000-203B、右12桁=2800-283B(どちらも番地の増える向き)
;            2行目 左=2040-207B、右=2840-287B。PC-1251のような右半分の逆順はない
;   GLYPH は 135Fh で、X = 字形の「終わりの次」の番地(字形は逆順に格納 → DXL で左の列から読める)
;   文字コードは ASCII と同じ(PC-1251系は独自コード)
;   マシン語は RAM 4000-67FF のうち BASIC の領域と重ならない所(サンプルは 5A00〜)
; 期待するLCD: 1行目 "PC-1261 2-LINE LCD"、2行目 "HELLO WORLD"
        ORG  &5A00
START:  LIJ  1
        LIA  1
        LIP  &5F
        EXAM
        OUTC
        LIA  &1F         ; 1行目 左: Y=1FFF
        LIB  &FF
        CALL PUT12
        LIA  &27         ; 1行目 右: Y=27FF
        LIB  &FF
        CALL PUT12
        LIA  &20         ; 2行目 左: Y=203F
        LIB  &3F
        CALL PUT12
        LIA  &28         ; 2行目 右: Y=283F
        LIB  &3F
        CALL PUT12
        RTN

; PUT12: Y = A:B(上位A、下位B)から12文字を書く
PUT12:  LP   7
        EXAM
        EXAB
        LP   6
        EXAM             ; Y = A:B
        LIA  11
        PUSH
P1:     LIDP PTR         ; 文字列ポインタは外部RAMに置く。GLYPHは0Bh(N)を書き換えるので、
        LP   4           ; M,N に置いたら壊れた(最初の版で 'P' しか出なかった原因)
        LII  1
        MVWD             ; X = (PTR)
        IXL              ; A = 次の文字
        LIDP PTR
        LP   4
        LII  1
        EXWD             ; (PTR) = X
        CAL  GLYPH       ; X = 字形の終わり+1
        LII  4
P2:     DXL              ; X=X-1, A=(X)
        IYS
        DECI
        JRNC P2
        LOOP P1
        RTN
PTR:    DB   lo(TEXT-1),hi(TEXT-1)
;          0         1         2
;          012345678901234567890123
TEXT:   DB &50,&43,&2D,&31,&32,&36,&31,&20,&32,&2D,&4C,&49   ; "PC-1261 2-LI"
        DB &4E,&45,&20,&4C,&43,&44,&20,&20,&20,&20,&20,&20   ; "NE LCD      "
        DB &48,&45,&4C,&4C,&4F,&20,&57,&4F,&52,&4C,&44,&20   ; "HELLO WORLD "
        DB &20,&20,&20,&20,&20,&20,&20,&20,&20,&20,&20,&20
