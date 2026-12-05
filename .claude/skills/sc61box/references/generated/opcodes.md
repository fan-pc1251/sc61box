# SC61860 オペコード表(自動生成)

生成: `scripts/gen_tables.py`。名前は `sc61box/disasm.py`、サイクル数は `sc61box/sc61860.py` で1命令を実際に実行して測った値(I=J=0、オペランド00)。ブロック命令は I/J に比例。
サイクルは命令サイクル(PC-1251系 192kHz、PC-1261系/PC-1350 は 256kHz)。
「アセンブラ未対応」は `tools/asm61860.py` にニーモニックがないもの。

| op | 命令 | バイト | サイクル | 備考 |
| --- | --- | --- | --- | --- |
| 00 | LII n | 2 | 4 |  |
| 01 | LIJ n | 2 | 4 |  |
| 02 | LIA n | 2 | 4 |  |
| 03 | LIB n | 2 | 4 |  |
| 04 | IX | 1 | 6 |  |
| 05 | DX | 1 | 6 |  |
| 06 | IY | 1 | 6 |  |
| 07 | DY | 1 | 6 |  |
| 08 | MVW | 1 | 5 + 2×n (n=I or J) |  |
| 09 | EXW | 1 | 6 + 3×n (n=I or J) |  |
| 0A | MVB | 1 | 5 + 2×n (n=I or J) |  |
| 0B | EXB | 1 | 6 + 3×n (n=I or J) |  |
| 0C | ADN | 1 | 7 + 3×n (n=I or J) |  |
| 0D | SBN | 1 | 7 + 3×n (n=I or J) |  |
| 0E | ADW | 1 | 7 + 3×n (n=I or J) |  |
| 0F | SBW | 1 | 7 + 3×n (n=I or J) |  |
| 10 | LIDP nm | 3 | 8 |  |
| 11 | LIDL n | 2 | 5 |  |
| 12 | LIP n | 2 | 4 |  |
| 13 | LIQ n | 2 | 4 |  |
| 14 | ADB | 1 | 5 |  |
| 15 | SBB | 1 | 5 |  |
| 18 | MVWD | 1 | 5 + 4×n (n=I or J) |  |
| 19 | EXWD | 1 | 7 + 6×n (n=I or J) |  |
| 1A | MVBD | 1 | 5 + 4×n (n=I or J) |  |
| 1B | EXBD | 1 | 7 + 6×n (n=I or J) |  |
| 1C | SRW | 1 | 5 + 1×n (n=I or J) |  |
| 1D | SLW | 1 | 5 + 1×n (n=I or J) |  |
| 1E | FILM | 1 | 5 + 1×n (n=I or J) |  |
| 1F | FILD | 1 | 4 + 3×n (n=I or J) |  |
| 20 | LDP | 1 | 2 |  |
| 21 | LDQ | 1 | 2 |  |
| 22 | LDR | 1 | 2 |  |
| 23 | CLRA | 1 | 2 |  |
| 24 | IXL | 1 | 7 |  |
| 25 | DXL | 1 | 7 |  |
| 26 | IYS | 1 | 6 |  |
| 27 | DYS | 1 | 6 |  |
| 28 | JRNZ +d | 2 | 7/7 (不成立/成立) |  |
| 29 | JRNZ -d | 2 | 7/7 (不成立/成立) |  |
| 2A | JRNC +d | 2 | 7/7 (不成立/成立) |  |
| 2B | JRNC -d | 2 | 7/7 (不成立/成立) |  |
| 2C | JR +d | 2 | 7/7 (不成立/成立) |  |
| 2D | JR -d | 2 | 7/7 (不成立/成立) |  |
| 2F | LOOP -d | 2 | 10 続行 / 7 抜ける |  |
| 30 | STP | 1 | 2 |  |
| 31 | STQ | 1 | 2 |  |
| 32 | STR | 1 | 2 |  |
| 34 | PUSH | 1 | 3 |  |
| 35 | DATA | 1 | 11 + 4×n (n=I or J) | アセンブラ未対応(DB で書く) |
| 37 | RTN | 1 | 4 |  |
| 38 | JRZ +d | 2 | 4/7 (不成立/成立) |  |
| 39 | JRZ -d | 2 | 4/7 (不成立/成立) |  |
| 3A | JRC +d | 2 | 4/7 (不成立/成立) |  |
| 3B | JRC -d | 2 | 4/7 (不成立/成立) |  |
| 40 | INCI | 1 | 4 |  |
| 41 | DECI | 1 | 4 |  |
| 42 | INCA | 1 | 4 |  |
| 43 | DECA | 1 | 4 |  |
| 44 | ADM | 1 | 3 |  |
| 45 | SBM | 1 | 3 |  |
| 46 | ANMA | 1 | 3 |  |
| 47 | ORMA | 1 | 3 |  |
| 48 | INCK | 1 | 4 |  |
| 49 | DECK | 1 | 4 |  |
| 4A | INCM | 1 | 4 |  |
| 4B | DECM | 1 | 4 |  |
| 4C | INA | 1 | 2 |  |
| 4D | NOPW | 1 | 2 |  |
| 4E | WAIT n | 2 | 6 + n |  |
| 4F | CUP | 1 | 可変(Xinを待つ) | アセンブラ未対応(DB で書く) |
| 50 | INCP | 1 | 2 |  |
| 51 | DECP | 1 | 2 |  |
| 52 | STD | 1 | 2 |  |
| 53 | MVDM | 1 | 3 |  |
| 54 | READM | 1 | 3 |  |
| 55 | MVMD | 1 | 3 |  |
| 56 | READ | 1 | 3 | アセンブラ未対応(DB で書く) |
| 57 | LDD | 1 | 3 |  |
| 58 | SWP | 1 | 2 |  |
| 59 | LDM | 1 | 2 |  |
| 5A | SL | 1 | 2 |  |
| 5B | POP | 1 | 2 |  |
| 5D | OUTA | 1 | 3 |  |
| 5F | OUTF | 1 | 3 |  |
| 60 | ANIM n | 2 | 4 |  |
| 61 | ORIM n | 2 | 4 |  |
| 62 | TSIM n | 2 | 4 |  |
| 63 | CPIM n | 2 | 4 |  |
| 64 | ANIA n | 2 | 4 |  |
| 65 | ORIA n | 2 | 4 |  |
| 66 | TSIA n | 2 | 4 |  |
| 67 | CPIA n | 2 | 4 |  |
| 69 | DTC | 1 | 5 + 7×h (h=PTCの件数) |  |
| 6B | TEST n | 2 | 4 |  |
| 6F | CDN | 1 | 可変(Xinを待つ) | アセンブラ未対応(DB で書く) |
| 70 | ADIM n | 2 | 4 |  |
| 71 | SBIM n | 2 | 4 |  |
| 72 | LIIH n | 2 | 2 | アセンブラ未対応(DB で書く) |
| 73 | LIIH n | 2 | 2 | アセンブラ未対応(DB で書く) |
| 74 | ADIA n | 2 | 4 |  |
| 75 | SBIA n | 2 | 4 |  |
| 76 | LIIH n | 2 | 2 | アセンブラ未対応(DB で書く) |
| 77 | LIIH n | 2 | 2 | アセンブラ未対応(DB で書く) |
| 78 | CALL nm | 3 | 8 |  |
| 79 | JP nm | 3 | 6 |  |
| 7A | PTC h,nm | 4 | 8 |  |
| 7C | JPNZ nm | 3 | 6 |  |
| 7D | JPNC nm | 3 | 6 |  |
| 7E | JPZ nm | 3 | 6 |  |
| 7F | JPC nm | 3 | 6 |  |
| 80 | LP l (80h+l) | 1 | 2 |  |
| C0 | INCJ | 1 | 4 |  |
| C1 | DECJ | 1 | 4 |  |
| C2 | INCB | 1 | 4 |  |
| C3 | DECB | 1 | 4 |  |
| C4 | ADCM | 1 | 3 |  |
| C5 | SBCM | 1 | 3 |  |
| C6 | TSMA | 1 | 3 |  |
| C7 | CPMA | 1 | 3 |  |
| C8 | INCL | 1 | 4 |  |
| C9 | DECL | 1 | 4 |  |
| CA | INCN | 1 | 4 |  |
| CB | DECN | 1 | 4 |  |
| CC | INB | 1 | 2 |  |
| CE | NOPT | 1 | 3 |  |
| D0 | SC | 1 | 2 |  |
| D1 | RC | 1 | 2 |  |
| D2 | SR | 1 | 2 |  |
| D4 | ANID n | 2 | 6 |  |
| D5 | ORID n | 2 | 6 |  |
| D6 | TSID n | 2 | 6 |  |
| D8 | LEAVE | 1 | 2 |  |
| DA | EXAB | 1 | 3 |  |
| DB | EXAM | 1 | 3 |  |
| DD | OUTB | 1 | 2 |  |
| DF | OUTC | 1 | 2 |  |
| E0 | CAL nnnn (E0h+上位5ビット, 下位) | 2 | 7 |  |
