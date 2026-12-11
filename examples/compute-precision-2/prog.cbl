       IDENTIFICATION DIVISION.
       PROGRAM-ID. COBRAND-00000838-75.
       AUTHOR. cobsmith.
      *> cobsmith seed=838
       DATA DIVISION.
       WORKING-STORAGE SECTION.
            01 WS-NUM-LUY37 PIC 99999 VALUE 14029.
            01 WS-NUM-VJJ62 PIC 999999 VALUE 722183.
            01 WS-NUM-ADD28 PIC S9(6) VALUE 537225.
            01 WS-NUM-SCW67 PIC S9(6) VALUE 56572.
            01 WS-NUM-FDN99 PIC 9(6)V99 COMP-3 VALUE 879228.36.
            01 WS-NUM-QJZ14 PIC 999V9 VALUE 455.3.
            01 WS-NUM-XDC9 PIC 9(7)V99 VALUE 3593532.79.
            01 WS-CTR-TYP99 PIC 9(5) VALUE 0.
            01 WS-CTR-EQX8 PIC 9(5) VALUE 0.
            01 WS-CTR-FET5 PIC 9(5) VALUE 0.
            01 WS-TXT-BNM61 PIC X(6) VALUE "TRAILE".
            01 WS-TXT-QXS65 PIC X(10) VALUE "TAX".
            01 WS-GRP-QSS55.
               05 WS-ARR-BYH39-ITEM PIC 99V999 OCCURS 3 TIMES.
            01 WS-SUB-QGU71 PIC 9(3) VALUE 0.
            01 WS-GRP-UKP12.
               05 WS-ARR-BAU85-ITEM PIC 9999 OCCURS 9 TIMES.
            01 WS-SUB-SJU4 PIC 9(3) VALUE 0.
       PROCEDURE DIVISION.
            DISPLAY 2227.
            MOVE WS-NUM-ADD28 TO WS-NUM-SCW67.
            PERFORM VARYING WS-SUB-SJU4 FROM 1 BY 1 UNTIL WS-SUB-SJU4 >
                    9
                SUBTRACT WS-NUM-QJZ14 FROM WS-NUM-XDC9
                MOVE 63196 TO WS-NUM-LUY37
            END-PERFORM
            COMPUTE WS-NUM-LUY37 = (WS-NUM-XDC9 + WS-NUM-FDN99 *
                    (WS-NUM-SCW67 / 1)).
            STRING WS-TXT-QXS65 DELIMITED BY SIZE
                   "LINE" DELIMITED BY SIZE
                   INTO WS-TXT-BNM61
            END-STRING
            COMPUTE WS-NUM-ADD28 = (WS-NUM-FDN99 * WS-NUM-VJJ62) *
                    WS-NUM-ADD28 - WS-NUM-QJZ14.
            COMPUTE WS-NUM-FDN99 = (WS-NUM-LUY37 + WS-NUM-SCW67 + 2982 /
                    363).
            IF WS-NUM-SCW67 < 298
                COMPUTE WS-NUM-LUY37 = (WS-NUM-LUY37 * 355 / 12)
            END-IF
            DISPLAY "QTY".
            MOVE WS-NUM-SCW67 TO WS-NUM-VJJ62.
            MOVE 33436 TO WS-NUM-LUY37.
            DISPLAY WS-NUM-LUY37.
            PERFORM UNTIL WS-CTR-TYP99 > 4
                MOVE "ACCOUN" TO WS-TXT-BNM61
                MOVE WS-TXT-QXS65 TO WS-TXT-QXS65
                ADD 1 TO WS-CTR-TYP99
            END-PERFORM
            IF WS-TXT-QXS65 IS NOT EQUAL TO "PAYMENT"
                DISPLAY "AMOUNT" WS-NUM-VJJ62
                IF WS-NUM-QJZ14 < WS-NUM-ADD28
                    EVALUATE WS-NUM-XDC9
                        WHEN 43
                            ADD WS-NUM-QJZ14 TO WS-NUM-QJZ14 GIVING
                                    WS-NUM-ADD28
                        WHEN 816
                            MOVE 328644.57 TO WS-NUM-XDC9
                        WHEN 3
                            DIVIDE WS-NUM-QJZ14 BY 15 GIVING WS-NUM-XDC9
                        WHEN OTHER
                            SUBTRACT 6 FROM WS-NUM-VJJ62
                    END-EVALUATE
                    DISPLAY WS-TXT-QXS65
                    IF WS-CTR-TYP99 < 6
                        COMPUTE WS-NUM-VJJ62 = WS-NUM-FDN99 -
                                WS-NUM-QJZ14 - (WS-NUM-FDN99 -
                                WS-NUM-LUY37)
                    END-IF
                END-IF
            END-IF
            COMPUTE WS-NUM-SCW67 = (WS-CTR-TYP99 - WS-NUM-SCW67 / 865).
            MOVE "PAYMENT" TO WS-TXT-QXS65.
            IF WS-NUM-FDN99 IS GREATER THAN WS-NUM-QJZ14
                ADD WS-NUM-XDC9 TO WS-NUM-LUY37
                COMPUTE WS-NUM-XDC9 = WS-NUM-FDN99
                DISPLAY WS-NUM-LUY37
            END-IF
            PERFORM P02-LOGIC.
        P01-LOGIC.
            PERFORM VARYING WS-SUB-SJU4 FROM 1 BY 1 UNTIL WS-SUB-SJU4 >
                    9
                MOVE WS-NUM-ADD28 TO WS-NUM-XDC9
            END-PERFORM
            MOVE 79686 TO WS-NUM-LUY37.
            PERFORM UNTIL WS-CTR-EQX8 > 5
                COMPUTE WS-NUM-QJZ14 = (WS-NUM-FDN99 * 653 - 5673)
                ADD 1 TO WS-CTR-EQX8
            END-PERFORM
            MULTIPLY WS-CTR-EQX8 BY WS-CTR-TYP99 GIVING WS-NUM-FDN99.
        *> defensive path
            MOVE 693674.87 TO WS-NUM-FDN99.
            COMPUTE WS-NUM-LUY37 = WS-CTR-EQX8.
            IF WS-TXT-BNM61 IS EQUAL TO "TRAILE"
                MOVE WS-CTR-EQX8 TO WS-NUM-VJJ62
                SUBTRACT 99 FROM WS-NUM-QJZ14
                DISPLAY "CUSTOMER"
                ELSE
                PERFORM VARYING WS-SUB-QGU71 FROM 1 BY 2 UNTIL
                        WS-SUB-QGU71 > 3
                    STRING WS-TXT-QXS65 DELIMITED BY SIZE
                           "AMOUNT" DELIMITED BY SIZE
                           INTO WS-TXT-BNM61
                    END-STRING
                    MOVE "DETAIL" TO WS-TXT-BNM61
                END-PERFORM
                PERFORM VARYING WS-SUB-QGU71 FROM 1 BY 1 UNTIL
                        WS-SUB-QGU71 > 3
                    DISPLAY "VALUE" WS-TXT-BNM61
                    DISPLAY 1 WS-NUM-SCW67
                END-PERFORM
            END-IF
            MOVE WS-TXT-BNM61 TO WS-TXT-BNM61.
            COMPUTE WS-NUM-FDN99 = (WS-NUM-XDC9 / 5 + (WS-CTR-EQX8 *
                    814)).
            MOVE 37362 TO WS-NUM-LUY37.
            INSPECT WS-TXT-QXS65 TALLYING WS-NUM-QJZ14 FOR ALL "9".
            DISPLAY "RATE" 2.
            PERFORM VARYING WS-SUB-SJU4 FROM 1 BY 1 UNTIL WS-SUB-SJU4 >
                    9
                MOVE WS-NUM-LUY37 TO WS-NUM-SCW67
            END-PERFORM
            DISPLAY WS-NUM-QJZ14 65.
        P02-LOGIC.
            PERFORM UNTIL WS-CTR-FET5 > 2
                IF WS-CTR-TYP99 < 538
                    IF WS-NUM-LUY37 > WS-NUM-XDC9 OR WS-TXT-QXS65 IS NOT
                            EQUAL TO "PRICE"
                        COMPUTE WS-NUM-XDC9 = (WS-NUM-QJZ14 *
                                WS-CTR-FET5 / 539)
                    END-IF
                    ELSE
                    MOVE 5803695.00 TO WS-NUM-XDC9
                END-IF
                ADD 1 TO WS-CTR-FET5
            END-PERFORM.
        P03-LOGIC.
            PERFORM VARYING WS-SUB-SJU4 FROM 1 BY 1 UNTIL WS-SUB-SJU4 >
                    9
                DISPLAY WS-NUM-ADD28
            END-PERFORM
        *> fuzz surface
            DIVIDE WS-NUM-FDN99 BY 164 GIVING WS-NUM-XDC9 REMAINDER
                    WS-NUM-ADD28.
            STOP RUN.
