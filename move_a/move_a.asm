; move_a.asm — PC-1251: 液晶の右端から左端へ「A」を1桁ずつ動かす
;
; ・字形は自前(5バイト)。ROMルーチンを呼ばないので ROM の有無に依存しない。
; ・液晶の位置はドット列番号 p(0〜119)で扱う。列 p の液晶RAM番地は
;     p < 60  : F800 + p          (左12桁は番地の増える向き)
;     p >= 60 : F87B - (p-60) = F8B7 - p   (右12桁は番地の減る向き)
;   DYS(Y←Y-1, (Y)←A)で書くため、Y = 番地+1 を作る。
; ・待ち時間は 2ms タイマ(TEST 02)で数えるので、CPU速度に依存しない。
; ・ON(BRK)キーで途中終了。
;
; 内部RAMの使い方: K(08h)=いまの左端の列 p0、M(0Ah)=描いている列 p、
;                  X=字形の読み出し位置-1、Y=液晶RAMの書き込み位置+1、I=列のカウンタ
;
; 検証(リポジトリのルートで。sc61 = uv run python .claude/skills/sc61box/scripts/sc61.py):
;   sc61 run move_a/move_a.asm --seconds 5 --expect-stop rtn --expect-lcd "A" --expect-mem F800=7E0909097E
;   uv run python move_a/check_frames.py move_a/move_a.asm     (24コマの位置と間隔)
;   sc61 basic move_a/move_a_loader.bas --seconds 20 --expect-var S=10311   (POKE ローダ)
STEP    EQU  5            ; 1回に動くドット列数(5=1桁ずつ。1にすると1ドットずつ動く。-D では上書きできないのでここを書き換える)
START_P EQU  115          ; 右端の桁(23桁目)の左端の列 = 23*5。STEP で割り切れること
DLY     EQU  50           ; 1コマの待ち: 2ms × 50 = 約100ms
HOLD    EQU  250          ; 左端に着いてからの待ち: 2ms × 250 = 約0.5s

        ORG  &C000
START:  LIA  1            ; Cポート: ビット0=1 表示ON(CALL直後は表示OFFのため)
        LIP  &5F
        EXAM
        OUTC
        CLRA              ; 液晶のドット部分(左右 60 バイトずつ)を消す。記号(F83C〜F83E)は残す
        LII  59
        LIDP &F800
        FILD
        LII  59
        LIDP &F840
        FILD
        LIA  hi(FONT_A)   ; XH = 字形の上位(字形と空白は同じページ: 下の lo() でアセンブラが検査)
        LP   5
        EXAM
        LIA  START_P      ; K = p0 = 115(右端の桁)
        LP   8
        EXAM

FRAME:  LIA  lo(FONT_A-1) ; X = 「A」の字形 - 1
        LP   4
        EXAM
        CALL DRAW         ; p0 の位置に「A」を描く
        LII  DLY-1
        CALL DELAY        ; 約100ms 待つ
        TEST &08          ; ON(BRK)キーが押されていたら終わる
        JRNZ DONE
        LP   8
        LDM               ; A = p0
        CPIA 0
        JRZ  ARRIVE       ; 左端(p0=0)に着いた
        LIA  lo(BLANK-1)  ; X = 空白 - 1
        LP   4
        EXAM
        CALL DRAW         ; いまの「A」を消す
        LIA  STEP
        LP   8
        SBM               ; p0 = p0 - STEP(1桁左へ)
        JR   FRAME

ARRIVE: LII  HOLD-1
        CALL DELAY        ; 左端で少し止める(BASIC に戻ると表示が書き換わるため)
DONE:   RTN

; DRAW: 列 K(=p0)から5列に、X+1 からの5バイトを書く。I, M, Y, A を壊す
DRAW:   LP   8
        LDM               ; A = p0
        LP   10
        EXAM              ; M = p = p0
        LIA  &F8
        LP   7
        EXAM              ; YH = F8
        LII  4            ; 5列(4+1回)
DCOL:   LP   10
        LDM               ; A = p
        CPIA 60
        JRC  DLEFT        ; p < 60 なら左半分
        LIA  &B8          ; 右半分: YL = B8 - p (= F8B7-p の下位 + 1)
        LP   6
        EXAM
        LP   10
        LDM               ; A = p
        LP   6
        SBM               ; YL = B8 - p
        JR   DPUT
DLEFT:  INCA              ; 左半分: YL = p + 1
        LP   6
        EXAM
DPUT:   IXL               ; A = 次の字形バイト
        DYS               ; Y = Y-1、(Y) = A
        LP   10
        INCM              ; p = p + 1
        DECI
        JRNC DCOL
        RTN

; DELAY: 2ms タイマのフラグを I+1 回数える(約 2ms × (I+1))
DELAY:  TEST &02
        JRZ  DELAY        ; フラグが立つまで待つ(読むとフラグは消える)
        DECI
        JRNC DELAY
        RTN

; 字形: 1バイト = 縦1列、ビット0 が上。 「A」
;   .###.
;   #...#
;   #...#
;   #####
;   #...#
;   #...#
;   #...#
FONT_A: DB   &7E,&09,&09,&09,&7E
BLANK:  DB   0,0,0,0,0
