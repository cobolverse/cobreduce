       IDENTIFICATION DIVISION.
       PROGRAM-ID. COBRAND-00000550-70.
       AUTHOR. cobsmith.
      *> cobsmith seed=550
       DATA DIVISION.
       WORKING-STORAGE SECTION.
            01 WS-NUM-GYM5 PIC S999999 VALUE -903032.
            01 WS-NUM-ZAS89 PIC 999999 VALUE 404672.
            01 WS-NUM-RUK11 PIC S9(6) VALUE -421730.
            01 WS-NUM-AHP55 PIC S99V999 VALUE 85.491.
            01 WS-NUM-WRN62 PIC 9(5)V9 VALUE 35774.1.
            01 WS-NUM-TYM5 PIC 9(4) VALUE 6970.
            01 WS-CTR-XZA50 PIC 9(5) VALUE 0.
            01 WS-CTR-LVC95 PIC 9(5) VALUE 0.
            01 WS-CTR-PTW30 PIC 9(5) VALUE 0.
            01 WS-CTR-XHD46 PIC 9(5) VALUE 0.
            01 WS-CTR-GJK44 PIC 9(5) VALUE 0.
            01 WS-CTR-YPG10 PIC 9(5) VALUE 0.
            01 WS-CTR-RYR46 PIC 9(5) VALUE 0.
            01 WS-CTR-AKT98 PIC 9(5) VALUE 0.
            01 WS-CTR-GEF58 PIC 9(5) VALUE 0.
            01 WS-CTR-ZNH96 PIC 9(5) VALUE 0.
            01 WS-TXT-UFD40 PIC X(6) VALUE "REPORT".
            01 WS-TXT-AQK89 PIC X(5) VALUE "ACCOU".
            01 WS-TXT-FFE99 PIC X(8) VALUE "PARTS".
            01 WS-TXT-MKV2 PIC X(6) VALUE "LINE".
            01 WS-GRP-HEZ8.
               05 WS-ARR-LVX94-ITEM PIC S9(2)V9 OCCURS 4 TIMES.
            01 WS-SUB-MCJ32 PIC 9(3) VALUE 0.
       PROCEDURE DIVISION.
            COMPUTE WS-NUM-TYM5 = (WS-NUM-WRN62 * WS-NUM-GYM5 *
                    WS-NUM-WRN62 * WS-NUM-GYM5).
            PERFORM VARYING WS-SUB-MCJ32 FROM 1 BY 2 UNTIL WS-SUB-MCJ32
                    > 4
                COMPUTE WS-NUM-GYM5 = (1 + (9066 + WS-NUM-TYM5))
            END-PERFORM
            MOVE -672155 TO WS-NUM-GYM5.
            IF WS-TXT-UFD40 IS EQUAL TO "QTY"
                PERFORM P02-LOGIC
                DISPLAY WS-TXT-AQK89
            END-IF
            MOVE "RECORD" TO WS-TXT-FFE99.
            DISPLAY "CODE" 709.
            DISPLAY WS-NUM-TYM5.
            DISPLAY 63.
            IF WS-NUM-WRN62 IS EQUAL TO WS-NUM-AHP55
                SUBTRACT WS-NUM-RUK11 FROM WS-NUM-AHP55 GIVING
                        WS-NUM-GYM5
                DISPLAY 2396 WS-NUM-GYM5
                ELSE
                COMPUTE WS-NUM-WRN62 = (5598 * WS-NUM-WRN62) *
                        WS-NUM-AHP55 + 9060
            END-IF
            DISPLAY WS-TXT-AQK89 WS-NUM-AHP55.
            PERFORM UNTIL WS-CTR-XZA50 > 11
                INSPECT WS-TXT-FFE99 TALLYING WS-NUM-GYM5 FOR ALL "8"
                ADD 8 WS-NUM-GYM5 TO WS-NUM-TYM5
                MOVE "DETAIL" TO WS-TXT-MKV2
                ADD 1 TO WS-CTR-XZA50
            END-PERFORM
            PERFORM VARYING WS-SUB-MCJ32 FROM 1 BY 2 UNTIL WS-SUB-MCJ32
                    > 4
                IF WS-NUM-GYM5 IS GREATER THAN
                        WS-ARR-LVX94-ITEM(WS-SUB-MCJ32)
                    PERFORM UNTIL WS-CTR-LVC95 > 4
                        MOVE WS-TXT-UFD40 TO WS-TXT-AQK89
                        ADD 225 WS-NUM-WRN62 TO WS-NUM-WRN62
                        ADD 1 TO WS-CTR-LVC95
                    END-PERFORM
                END-IF
                PERFORM UNTIL WS-CTR-PTW30 > 10
                    SUBTRACT WS-NUM-ZAS89 FROM WS-NUM-RUK11 GIVING
                            WS-NUM-AHP55
                    IF WS-NUM-ZAS89 IS EQUAL TO WS-NUM-AHP55 AND
                            WS-TXT-UFD40 IS NOT EQUAL TO "TRAILE"
                        MOVE 7791 TO WS-NUM-TYM5
                        MOVE "TAX" TO WS-TXT-UFD40
                    END-IF
                    IF WS-NUM-ZAS89 >= WS-NUM-WRN62
                        DIVIDE WS-ARR-LVX94-ITEM(WS-SUB-MCJ32) BY 257
                                GIVING WS-NUM-TYM5
                        PERFORM UNTIL WS-CTR-XHD46 > 3
                            MOVE "VALUE" TO WS-TXT-FFE99
                            DIVIDE 748 BY 97 GIVING WS-NUM-TYM5
                            PERFORM P01-LOGIC
                            ADD 1 TO WS-CTR-XHD46
                        END-PERFORM
                        DISPLAY 88
                        ELSE
                        IF WS-CTR-XZA50 < 789
                            PERFORM UNTIL WS-CTR-GJK44 > 3
                                EVALUATE WS-CTR-XZA50
                                    WHEN 8
                                        SUBTRACT WS-NUM-ZAS89 FROM
                                                WS-NUM-TYM5 GIVING
                                                WS-NUM-GYM5
                                    WHEN 2
                                        DISPLAY WS-NUM-TYM5 9314
                                    WHEN OTHER
                                        MOVE 557599 TO WS-NUM-RUK11
                                END-EVALUATE
                                ADD 1 TO WS-CTR-GJK44
                            END-PERFORM
                        END-IF
                    END-IF
                    ADD 1 TO WS-CTR-PTW30
                END-PERFORM
                PERFORM P02-LOGIC
            END-PERFORM.
        P01-LOGIC.
            SUBTRACT WS-CTR-XZA50 FROM WS-NUM-GYM5 GIVING WS-NUM-AHP55.
            COMPUTE WS-NUM-AHP55 = WS-NUM-WRN62 - WS-CTR-XHD46 *
                    WS-CTR-GJK44 * WS-CTR-LVC95.
            PERFORM UNTIL WS-CTR-YPG10 > 4
                DISPLAY WS-CTR-LVC95
                IF WS-NUM-WRN62 <= WS-CTR-YPG10
                    PERFORM UNTIL WS-CTR-RYR46 > 4
                        DIVIDE 814 BY 1 GIVING WS-NUM-TYM5
                        ADD 1 TO WS-CTR-RYR46
                    END-PERFORM
                    EVALUATE WS-NUM-GYM5
                        WHEN 5142
                            DISPLAY WS-TXT-AQK89
                        WHEN 5
                            MOVE "NAME" TO WS-TXT-MKV2
                        WHEN OTHER
                            MOVE 57586.4 TO WS-NUM-WRN62
                    END-EVALUATE
                END-IF
                ADD 1 TO WS-CTR-YPG10
            END-PERFORM
            COMPUTE WS-NUM-TYM5 = 42 - WS-CTR-YPG10.
            IF WS-TXT-AQK89 IS NOT EQUAL TO "FIELD" AND WS-CTR-XHD46 IS
                    EQUAL TO WS-NUM-TYM5
                COMPUTE WS-NUM-TYM5 = WS-CTR-YPG10 - 9 / 28
                ELSE
                DIVIDE 67 BY 4828 GIVING WS-NUM-AHP55 REMAINDER
                        WS-NUM-ZAS89
                INSPECT WS-TXT-UFD40 TALLYING WS-NUM-RUK11 FOR ALL "X"
            END-IF
            PERFORM P02-LOGIC.
            MOVE WS-CTR-XHD46 TO WS-NUM-WRN62.
        P02-LOGIC.
            PERFORM UNTIL WS-CTR-AKT98 > 10
                DISPLAY "BALANCE" WS-TXT-FFE99
                ADD 1 TO WS-CTR-AKT98
            END-PERFORM
            MOVE WS-CTR-AKT98 TO WS-NUM-TYM5.
            MOVE WS-NUM-GYM5 TO WS-NUM-AHP55.
            PERFORM UNTIL WS-CTR-GEF58 > 2
                IF WS-TXT-FFE99 IS EQUAL TO "DETAIL"
                    MULTIPLY WS-NUM-GYM5 BY WS-NUM-GYM5
                END-IF
                ADD 1 TO WS-CTR-GEF58
            END-PERFORM
            COMPUTE WS-NUM-RUK11 = (WS-NUM-ZAS89 * WS-CTR-GEF58 / 585).
            PERFORM UNTIL WS-CTR-ZNH96 > 6
                IF WS-NUM-GYM5 <= WS-CTR-AKT98
                    IF WS-CTR-XZA50 IS GREATER THAN 21
                        IF WS-TXT-FFE99 = "HEADER" OR WS-CTR-PTW30 IS
                                LESS THAN WS-CTR-GJK44
                            INSPECT WS-TXT-UFD40 TALLYING WS-NUM-TYM5
                                    FOR ALL "U"
                        END-IF
                        ELSE
                        MOVE 905312 TO WS-NUM-ZAS89
                    END-IF
                    ELSE
                    MOVE "BALAN" TO WS-TXT-AQK89
                END-IF
                ADD 1 TO WS-CTR-ZNH96
            END-PERFORM.
            STOP RUN.
