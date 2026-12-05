; err_return.asm — マシン語から BASIC にエラーを返す(PC-1251系の CALL の約束。doc/norom.md)
;   C=1 にして、スタックの戻り番地に 1 を足して RTN → 内部RAM 14h の番号のエラーになる。
; 実行: sc61.py basic --asm err_return.asm --line "10 CALL &C000" --expect-lcd "ERROR 2 IN 10"
        ORG  &C000
START:  LIA  2
        LP   &14
        EXAM             ; (14h) = エラー番号 2
        LDR
        STP              ; P = R → (P) は戻り番地の下位
        ADIM 1           ; 下位 + 1(C = 桁上がり)
        INCP
        LIA  0
        ADCM             ; 上位 + C
        SC               ; C = 1: エラーで戻る
        RTN
