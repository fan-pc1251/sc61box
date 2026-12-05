# ROMルーチンの入口と代替ROMルーチン(自動生成)

生成元: `sc61box/romsyms.py`(名前と番地)、`sc61box/routines.py`(ROMなしで働く入口)。仕様(入力・出力・サイクル)は `doc/norom.md`。`J=1` が必要なもの(J_ONE)に ★。

アセンブラで名前を使うには `sc61.py asm --rom 1251` / `run --rom-names`。

## 系統 1251

| 番地 | 名前 | ROMなし(HLE) | J=1 |
| --- | --- | --- | --- |
| 0014 | ERRNO | (内部RAMの番地: エラーの番号) |  |
| 0020 | FX | (内部RAMの番地: 演算X(20〜27番地)) |  |
| 0028 | FY | (内部RAMの番地: 演算Y(28〜2F番地)) |  |
| 0A3A | FDMS | あり |  |
| 0B26 | FABS | あり |  |
| 0B2B | FSGN | あり |  |
| 0B50 | FADD | あり |  |
| 0B67 | FSUB | あり |  |
| 0B76 | FMUL | あり |  |
| 0B7F | FDIV | あり |  |
| 0B88 | FPOW | あり |  |
| 0B8F | FSQR | あり |  |
| 0B96 | FSIN | あり |  |
| 0B9C | FCOS | あり |  |
| 0BA2 | FTAN | あり |  |
| 0BAF | FASN | あり |  |
| 0BB5 | FACS | あり |  |
| 0BBB | FATN | あり |  |
| 0BC1 | FEXP | あり |  |
| 0BC7 | FLN | あり |  |
| 0BCD | FLOG | あり |  |
| 0BD7 | SNE | あり | ★ |
| 0BE0 | SEQ | あり | ★ |
| 0C3D | SGE | あり |  |
| 0C46 | SLE | あり |  |
| 0C54 | SLT | あり |  |
| 0C56 | SGT | あり |  |
| 0C9F | FEQ | あり |  |
| 0CA9 | FGT | あり |  |
| 0CAD | FLT | あり |  |
| 0CB9 | FLE | あり |  |
| 0CCC | FNE | あり |  |
| 0CDA | FGE | あり |  |
| 0CDE | FINT | あり |  |
| 0D01 | FROUND | あり |  |
| 0D3B | U2F | あり |  |
| 0D42 | I2F | あり |  |
| 0EBE | FSTRS | あり |  |
| 0F1C | FVAL | あり |  |
| 0F6A | FASC | あり |  |
| 0F8C | FCHRS | あり | ★ |
| 10E0 | RANGE16 | あり |  |
| 110B | WAIT6MS | あり |  |
| 110F | WAIT4MS | あり |  |
| 1113 | WAIT2MS | あり |  |
| 1118 | SAVEX | あり |  |
| 1125 | LOADX | あり |  |
| 1184 | LCDXM | あり |  |
| 118F | PRGTOP | あり |  |
| 119A | TEXTX | あり |  |
| 119C | TEXTXM | あり |  |
| 11AF | SHOWBUF | あり |  |
| 11C7 | PUSHX | あり |  |
| 11D2 | POPX | あり |  |
| 11E0 | DISPON | あり |  |
| 11E5 | DISPOFF | あり |  |
| 11E9 | BA2X | あり |  |
| 11EE | BA2Y | あり |  |
| 11F1 | BA2XM | あり |  |
| 11F5 | BA2YM | あり |  |
| 11F9 | TEXTBUF | あり |  |
| 1737 | F2I | あり | ★ |
| 1899 | X1C | あり |  |
| 18BB | EXBAY | あり |  |
| 18E7 | Y2DP | あり |  |
| 1ACF | EXX1C | あり |  |
| 1D0D | KEYWAIT0 | あり | ★ |
| 1D17 | KEYWAIT | あり | ★ |
| 1D23 | KEYWAIT2 | あり | ★ |
| 1F44 | KEYSCAN | あり | ★ |
| 1FB1 | SWAPC | あり |  |
| 1FB6 | COPYB | あり |  |
| 1FBC | GLYPH | あり | ★ |
| 400C | SHOWRAM | あり | ★ |
| 4018 | FRND | あり |  |
| 44E6 | FDEG | あり |  |
| 567C | PRINTBUF | あり | ★ |

## 系統 1261

| 番地 | 名前 | ROMなし(HLE) | J=1 |
| --- | --- | --- | --- |
| 0222 | BA2Y | あり |  |
| 0225 | BA2X | あり |  |
| 0226 | BA2RP | あり |  |
| 022C | B67XM | あり |  |
| 022E | BA2XM | あり |  |
| 0240 | B67YM | あり |  |
| 0242 | BA2YM | あり |  |
| 0248 | LCDYM | あり |  |
| 03C1 | KEYNUM | あり |  |
| 0437 | DISPOFF | あり |  |
| 043B | DISPON | あり |  |
| 0458 | POWEROFF | あり |  |
| 07C0 | INC66E1 | あり |  |
| 08CF | WAIT2MS | あり |  |
| 08D5 | WAIT2MSZ | あり |  |
| 0F30 | PEEKBA | あり |  |
| 0F65 | EXXR38 | あり |  |
| 0F7A | YINC2R15 | あり |  |
| 102E | PUSHX | あり | ★ |
| 1039 | POPX | あり |  |
| 1047 | COPYB | あり |  |
| 10A7 | CURSOR | あり |  |
| 1138 | INKEY | あり | ★ |
| 133B | R382X | あり |  |
| 134A | Y2RP | あり |  |
| 134E | X2R38 | あり |  |
| 1353 | DP203D | あり |  |
| 1357 | DP662B | あり |  |
| 135F | GLYPH | あり | ★ |
| 1367 | GLYPHX | あり |  |
| 13A3 | EXXR0C | あり |  |
| 13A4 | EXRPR0C | あり |  |
| 13BD | LDX66E1 | あり |  |
| 14E2 | SET662E | あり |  |
| 1541 | LDSUBY | あり |  |
| 1543 | SUBY | あり |  |
| 1549 | EXAY | あり |  |
| 154A | EXYRP | あり |  |
| 1559 | RCSLBA | あり |  |
| 155A | SLBA | あり |  |
| 156E | STYDP | あり |  |
| 18DA | MODESW | あり |  |
| 1953 | EXXR28 | あり |  |
| 19EE | SET662B | あり |  |
| 1A19 | R3A2X | あり |  |
| 1A1A | R3A2RP | あり |  |
| 1A26 | X2R3A | あり |  |
| 1B2F | CLR6650 | あり |  |
| 1B31 | FILL6650 | あり |  |
| 1B6A | MV6619 | あり |  |
| 1BA7 | FILL67B0 | あり |  |
| 1BE0 | Y664F | あり |  |
| 1BE2 | B66Y | あり |  |
| 1C05 | X664F | あり |  |
| 9695 | CLOAD | あり |  |
| C2CF | SKIPLINE | あり |  |

## 系統 1350

| 番地 | 名前 | ROMなし(HLE) | J=1 |
| --- | --- | --- | --- |
| 027D | BA2Y | あり |  |
| 0282 | BA2X | あり |  |
| 0297 | BA2XM | あり |  |
| 02B5 | BA2YM | あり |  |
| 0436 | KEYNUM | あり |  |
| 04B3 | SWAPC | あり |  |
| 09E8 | WAIT6MS | あり |  |
| 0AB8 | EVAL | あり |  |
| 115C | PUSHX | あり | ★ |
| 1167 | POPX | あり | ★ |
| 1175 | COPYB | あり |  |
| 140B | R382X | あり |  |
| 1410 | NUMCHK | あり |  |
| 141E | X2R38 | あり |  |
| 163A | F2I | あり | ★ |
| 1C1C | FILL6EB0 | あり |  |
| 1DB0 | COPY5R | あり |  |
| 1DD9 | SHOWTEXT | あり | ★ |

