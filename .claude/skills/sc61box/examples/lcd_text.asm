; lcd_text.asm — LCDに文字列を表示 (PC-1251/1250/1255。-D MODEL=1245 で PC-1245)
; ROMルーチン GLYPH(1FBCh: A=文字コード → X=字形の番地-1)で字形を引き、液晶RAMに5列ずつ書く。
; 左12桁は F800 から番地の増える向き(IYS)、右12桁は F87B から番地の減る向き(DYS)。
; アセンブル: sc61.py asm lcd_text.asm --rom 1251   実行: sc61.py run lcd_text.asm --rom-names
; ROMなしでは GLYPH は代替ROMルーチン(HLE)が受け持つ。実機ではROMのGLYPHが同じ働きをする
; (norom.md「表示、待ち、フォント」、romsyms.py)。期待するLCD: "HELLO, PC-1251" 相当
        IF   MODEL-1245
BASE    EQU  &C000
        ELSE
BASE    EQU  &C100        ; PC-1245はBASICがC000から
        ENDIF
        ORG  BASE
START:  LIJ  1            ; 実機ROMのGLYPHは J=1 が前提(romsyms.py J_ONE)。BASICのCALLでは元から1
        LIA  1
        LIP  &5F
        EXAM
        OUTC             ; Cポートのビット0=1: 表示ON
        LIA  &FF         ; Y = F7FF (左半分の先頭 F800 の 1つ前)
        LP   6
        EXAM
        LIA  &F7
        LP   7
        EXAM
        LIA  11          ; 左の12文字(11+1回)
        PUSH
LEFT:   CALL NEXTCH      ; A = 次の文字コード
        CAL  GLYPH       ; X = 字形-1
        LII  4
LCOL:   IXL
        IYS              ; 左半分: 番地の増える向き
        DECI
        JRNC LCOL
        LOOP LEFT
        LIA  &7C         ; Y = F87C (右半分の先頭 F87B の 1つ後)
        LP   6
        EXAM
        LIA  &F8
        LP   7
        EXAM
        LIA  11          ; 右の12文字
        PUSH
RIGHT:  CALL NEXTCH
        CAL  GLYPH
        LII  4
RCOL:   IXL
        DYS              ; 右半分: 番地の減る向き
        DECI
        JRNC RCOL
        LOOP RIGHT
        RTN

; NEXTCH: 文字列ポインタ PTR(外部RAM)の次の文字コードをAに入れ、ポインタを進める。
;   ポインタをレジスタ(M,Nなど)に置くと、ROMルーチンに壊されることがある
;   (PC-1261のGLYPHは0Bhを書き換える: norom1261.py _glyph_from_x)。外部RAMに置けば安全。
NEXTCH: LIDP PTR
        LP   4
        LII  1
        MVWD             ; X = (PTR)
        IXL              ; X++, A = (X)
        LIDP PTR
        LP   4
        LII  1
        EXWD             ; (PTR) = X(Xには古い値が入るが、すぐGLYPHが上書きする)
        RTN
PTR:    DB   lo(TEXT1-1),hi(TEXT1-1)

;          H   E   L   L   O   ,       P   C   -   1   2 | 5   1   (以降は空白)
TEXT1:  DB &58,&55,&5C,&5C,&5F,&1B,&11,&60,&53,&36,&41,&42
        DB &45,&41,&11,&11,&11,&11,&11,&11,&11,&11,&11,&11
