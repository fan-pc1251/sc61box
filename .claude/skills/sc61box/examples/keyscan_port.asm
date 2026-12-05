; keyscan_port.asm — キーボードのポートを直接読む (PC-1251/1250/1255/1245/1260/1261/1262)
; ←→でLCDの点を動かし、ENTERで終わる。終わったときの位置(0-59)を RESULT(PC-1251系 C100、PC-1261 5B00)に書く。
; -D MODEL=1251 (既定に相当する値を必ず渡す) / -D MODEL=1261
; キーの読み方(sc61box/machine.py KEYS): 内部RAM 5Ch(IA)に行のビットを置いて OUTA、
;   または 5Dh(IB)に置いて OUTB し、INA で列のビットを読む。
;   ← : IA ビット1 → INA ビット4      → : IA ビット2 → INA ビット4
;   ENTER: IA ビット5 → INA ビット7
; 1歩ごとに2msタイマ(TEST 02)を25回待つ(約50ms)。
; 検証例: --key RIGHT@0-0.27 --key ENTER@0.5 → 位置 5 前後(エミュレータで実測)
        IF   MODEL-1261
LCDTOP  EQU  &F800        ; PC-1251/1245: 液晶RAM(左半分の先頭)
RESULT  EQU  &C100
        ELSE
LCDTOP  EQU  &2000        ; PC-1261: 1行目の左12桁
RESULT  EQU  &5B00
        ENDIF
        IF   MODEL-1261
        ORG  &C000
        ELSE
        ORG  &5A00
        ENDIF
START:  LIA  1
        LIP  &5F
        EXAM
        OUTC             ; 表示ON
        LP   8
        ANIM 0           ; K = 位置
MAIN:   CALL DRAW
        LII  24          ; 約50ms待つ(2msフラグを25回)
WT:     TEST &02
        JRZ  WT
        DECI
        JRNC WT
        LIA  &20         ; ENTER?
        CALL SCANA
        TSIA &80
        JRNZ DONE
        LIA  &04         ; → ?
        CALL SCANA
        TSIA &10
        JRZ  NORIGHT
        LP   8
        CPIM 59
        JRNC NORIGHT     ; K>=59 なら動かない
        ADIM 1
NORIGHT: LIA &02         ; ← ?
        CALL SCANA
        TSIA &10
        JRZ  MAIN
        LP   8
        CPIM 0
        JRZ  MAIN
        SBIM 1
        JR   MAIN
DONE:   LP   8
        LDM
        LIDP RESULT
        STD
        RTN

; SCANA: A=IAに出すビット。IB=0 にして IA を出し、INA の結果を A に返す
SCANA:  LIP  &5C
        EXAM             ; (5C) = IA の値
        OUTA
        LIP  &5D
        ANIM 0
        OUTB             ; IB = 0
        WAIT 10          ; 出してから読むまで少し待つ(実機では必要とされる。エミュレータは即時)
        INA
        RTN

; DRAW: 液晶の左60列を消して、K列目に縦線を描く
DRAW:   LIDP LCDTOP
        CLRA
        LII  59
        FILD
        LP   8           ; Y = LCDTOP + K + 1(LCDTOPの下位は00、K<=59 なので桁上がりなし)
        LDM
        INCA
        LP   6
        EXAM
        LIA  hi(LCDTOP)
        LP   7
        EXAM
        DY               ; Y = Y-1 と同時に DP = Y (IX/DX/IY/DY は DP も設定する)
        LIA  &7F
        STD              ; (DP) = 7F  縦7ドットの線
        ; 注: 最初は Y=LCDTOP-1+K としていたが、F7FF+K で下位バイトが桁上がりし
        ;     Y=F705 のように液晶RAMの外を指した(トレースで発見・修正)
        RTN
