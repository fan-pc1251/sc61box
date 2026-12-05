; bcd.asm — BCD(10進)多バイト演算 ADN / ADW / SBN (PC-1251)
; 内部RAM 10h-12h に 123456、18h-1Ah に 876544 を置き、ADW で加える → 000000、C=1(桁あふれ)。
; 続けて ADN で 99 を足す → 000099。さらに SBN で 1 を引く → 000098。
; 結果を C100-C102 に、ADW 直後のキャリーを C103 に書く。
; ADN/SBN/ADW/SBW は P(とQ)の指す「最下位バイト」から番地の小さい方へ I+1 バイト処理する。
; 期待値: C100=00 00 98 01
        ORG  &C000
START:  LIDP NUM1
        LP   &10
        LII  2
        MVWD             ; 10h-12h = 12 34 56
        LIDP NUM2
        LP   &18
        LII  2
        MVWD             ; 18h-1Ah = 87 65 44
        LP   &12         ; P = 被加数の最下位
        LIQ  &1A         ; Q = 加数の最下位
        LII  2
        ADW              ; (10-12) += (18-1A) BCD
        LIA  0
        JRNC NC1
        LIA  1
NC1:    LIDP &C103
        STD              ; ADW のキャリー
        LP   &12
        LII  2
        LIA  &99
        ADN              ; (10-12) += 99 BCD
        LP   &12
        LII  2
        LIA  &01
        SBN              ; (10-12) -= 1 BCD
        LIDP &C100
        LP   &10
        LII  2
        EXWD             ; C100-C102 ⇔ 10h-12h
        RTN
NUM1:   DB   &12,&34,&56
NUM2:   DB   &87,&65,&44
