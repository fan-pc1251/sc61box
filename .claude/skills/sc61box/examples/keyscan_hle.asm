; keyscan_hle.asm — ROMルーチン KEYWAIT(1D17h) でキーを待ち、文字コードを C100 へ (PC-1251系)
; アセンブル時に --rom 1251(run では --rom-names)で KEYWAIT などの名前を使う。
; KEYWAIT はキーが押されるまで戻らない。戻ると A=本体の文字コード(norom.md「キー」)。
; ROMなしでは代替ROMルーチン(HLE)が働きをまねる。実機ROMでは J=1 が必要(romsyms.py J_ONE)。
; 検証: --key A@0.1-0.2 → C100=51h ('A')、--key ENTER@0.1-0.2 → 00h
        ORG  &C000
START:  LIJ  1
        CAL  KEYWAIT
        LIDP &C100
        STD
        RTN
