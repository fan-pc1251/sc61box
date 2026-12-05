; BASIC の CALL で入ったときの R(スタックポインタ)と J を記録する
;   PC-1251系: R=58h, J=1 → C100=58 01
;   PC-1261系: R=56h, J=1 → 5B00=56 01
; 実行: sc61.py basic --asm call_entry.asm -D MODEL=1251 --line "10 CALL &C000" --dump C100:2
;       sc61.py basic --model 1261 --asm call_entry.asm -D MODEL=1261 --line "10 CALL &5A00" --dump 5B00:2
        IF MODEL-1251
        ORG  &5A00
RESULT  EQU  &5B00
        ELSE
        ORG  &C000
RESULT  EQU  &C100
        ENDIF
START:  LDR              ; A = R(入口のスタックポインタ)
        LP   &10
        EXAM             ; 内部RAM 10h = R
        LIP  &01
        LDM              ; A = J
        LP   &11
        EXAM             ; 内部RAM 11h = J
        LII  1           ; 2バイト
        LIDP RESULT
        LP   &10
        EXWD             ; RESULT, RESULT+1 ⇔ 内部RAM 10h, 11h
        RTN
