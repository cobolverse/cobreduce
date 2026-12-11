       IDENTIFICATION DIVISION.
       PROGRAM-ID. COBRAND-00001558-29.
       AUTHOR. cobsmith.
      *> cobsmith seed=1558
       DATA DIVISION.
       WORKING-STORAGE SECTION.
            01 WS-NUM-LUD96 PIC 9(4)V999 VALUE 1433.919.
            01 WS-NUM-LKL33 PIC 9999 VALUE 5894.
            01 WS-NUM-MSN41 PIC 9(7)V99 VALUE 2559217.14.
            01 WS-CTR-ZVR54 PIC 9(5) VALUE 0.
            01 WS-CTR-GZC68 PIC 9(5) VALUE 0.
            01 WS-CTR-FVH89 PIC 9(5) VALUE 0.
            01 WS-CTR-UBX85 PIC 9(5) VALUE 0.
            01 WS-CTR-UYC10 PIC 9(5) VALUE 0.
            01 WS-CTR-RLX36 PIC 9(5) VALUE 0.
            01 WS-CTR-EBA51 PIC 9(5) VALUE 0.
            01 WS-CTR-ZLN68 PIC 9(5) VALUE 0.
            01 WS-TXT-NJG4 PIC X(10) VALUE "DETAIL".
            01 WS-TXT-WTZ16 PIC X(5) VALUE "RECOR".
            01 WS-GRP-YGY13.
               05 WS-ARR-NUT63-ITEM PIC 999 OCCURS 5 TIMES.
            01 WS-SUB-EFZ57 PIC 9(3) VALUE 0.
            01 WS-GRP-UWE15.
               05 WS-ARR-ZTK60-ITEM PIC 9(4)V9 OCCURS 6 TIMES.
            01 WS-SUB-UBV2 PIC 9(3) VALUE 0.
       PROCEDURE DIVISION.
            MULTIPLY WS-NUM-MSN41 BY WS-NUM-LUD96 GIVING WS-NUM-LUD96.
            EVALUATE WS-NUM-LUD96
                WHEN 646
                    SUBTRACT 185 FROM WS-NUM-MSN41
                WHEN 1
                    DISPLAY 65 WS-NUM-LKL33
                WHEN OTHER
                    SUBTRACT WS-NUM-MSN41 FROM WS-NUM-LKL33 GIVING
                            WS-NUM-LUD96
            END-EVALUATE
            EVALUATE WS-NUM-LUD96
                WHEN 46
                    DIVIDE WS-NUM-MSN41 BY 5605 GIVING WS-NUM-LUD96
                WHEN 52
                    DIVIDE 1496 BY 680 GIVING WS-NUM-LUD96
                WHEN 7851
                    MOVE WS-TXT-NJG4 TO WS-TXT-NJG4
                WHEN OTHER
                    MULTIPLY WS-NUM-MSN41 BY WS-NUM-LUD96
            END-EVALUATE
            PERFORM UNTIL WS-CTR-ZVR54 > 12
                PERFORM UNTIL WS-CTR-GZC68 > 7
                    STRING WS-TXT-NJG4 DELIMITED BY SIZE
                           "QTY" DELIMITED BY SIZE
                           INTO WS-TXT-WTZ16
                    END-STRING
                    ADD 1 TO WS-CTR-GZC68
                END-PERFORM
                ADD 1 TO WS-CTR-ZVR54
            END-PERFORM
            MULTIPLY WS-CTR-ZVR54 BY 7132 GIVING WS-NUM-MSN41.
            COMPUTE WS-NUM-LUD96 = 1662 * WS-NUM-LUD96 / 4965.
            MOVE WS-TXT-WTZ16 TO WS-TXT-WTZ16.
            DISPLAY "PARTS" WS-NUM-LUD96.
            DIVIDE WS-NUM-LKL33 BY 48 GIVING WS-NUM-LKL33.
            MOVE WS-TXT-NJG4 TO WS-TXT-WTZ16.
            MOVE WS-NUM-LUD96 TO WS-NUM-LKL33.
            COMPUTE WS-NUM-LUD96 = 36 + WS-NUM-LKL33 - WS-CTR-GZC68 /
                    19.
            ADD 64 WS-NUM-MSN41 TO WS-NUM-LKL33.
            MULTIPLY WS-NUM-LUD96 BY WS-NUM-MSN41.
            MOVE "CODE" TO WS-TXT-WTZ16.
            COMPUTE WS-NUM-LUD96 = 5 - WS-NUM-MSN41 - (89 * 95).
        *> tolerance
            MOVE 1921110.20 TO WS-NUM-MSN41.
            PERFORM P02-LOGIC.
            PERFORM VARYING WS-SUB-UBV2 FROM 1 BY 1 UNTIL WS-SUB-UBV2 >
                    6
                MOVE "DETAIL" TO WS-TXT-NJG4
            END-PERFORM
            DISPLAY 5030 1.
            PERFORM UNTIL WS-CTR-FVH89 > 3
                COMPUTE WS-NUM-LKL33 = ((WS-NUM-LUD96 - 4) * 3 -
                        WS-CTR-ZVR54)
                MOVE "FIELD" TO WS-TXT-NJG4
                PERFORM UNTIL WS-CTR-UBX85 > 4
                    DISPLAY WS-CTR-ZVR54 1561
                    PERFORM VARYING WS-SUB-UBV2 FROM 1 BY 1 UNTIL
                            WS-SUB-UBV2 > 6
                        IF WS-TXT-NJG4 IS NOT EQUAL TO "FIELD"
                            MOVE 5539767.98 TO WS-NUM-MSN41
                            DISPLAY "REPORT" WS-NUM-LUD96
                            DISPLAY WS-CTR-GZC68 WS-CTR-UBX85
                        END-IF
                        EVALUATE WS-NUM-LKL33
                            WHEN 1584
                                DISPLAY "LINE" 416
                            WHEN 75
                                DIVIDE WS-ARR-ZTK60-ITEM(WS-SUB-UBV2) BY
                                        9420 GIVING WS-NUM-LKL33
                            WHEN OTHER
                                DISPLAY WS-CTR-UBX85 WS-NUM-LKL33
                        END-EVALUATE
                    END-PERFORM
                    DISPLAY 928
                    ADD 1 TO WS-CTR-UBX85
                END-PERFORM
                ADD 1 TO WS-CTR-FVH89
            END-PERFORM.
        P01-LOGIC.
            MOVE WS-TXT-WTZ16 TO WS-TXT-NJG4.
            IF WS-CTR-FVH89 IS LESS THAN 3
                MOVE "ORDER" TO WS-TXT-NJG4
                DISPLAY WS-CTR-UBX85 5414
                ELSE
                IF WS-NUM-MSN41 > WS-CTR-ZVR54
                    DISPLAY WS-NUM-MSN41 WS-TXT-NJG4
                END-IF
                MOVE WS-CTR-ZVR54 TO WS-NUM-MSN41
            END-IF
            MOVE "RECORD" TO WS-TXT-NJG4.
            DIVIDE 8737 BY 1 GIVING WS-NUM-LUD96.
            PERFORM UNTIL WS-CTR-UYC10 > 8
                IF WS-TXT-WTZ16 IS NOT EQUAL TO "ORDER"
                    IF WS-TXT-NJG4 IS NOT EQUAL TO "PRICE" OR
                            WS-CTR-ZVR54 = 2781
                        DISPLAY WS-CTR-GZC68
                    END-IF
                END-IF
                INSPECT WS-TXT-WTZ16 TALLYING WS-NUM-LUD96 FOR ALL "4"
                IF WS-CTR-GZC68 = 10
                    COMPUTE WS-NUM-LUD96 = 149 - WS-CTR-UYC10 * 700
                END-IF
                ADD 1 TO WS-CTR-UYC10
            END-PERFORM
            MOVE "RATE" TO WS-TXT-NJG4.
            PERFORM UNTIL WS-CTR-RLX36 > 7
                PERFORM VARYING WS-SUB-EFZ57 FROM 1 BY 1 UNTIL
                        WS-SUB-EFZ57 > 5
                    MOVE WS-CTR-RLX36 TO WS-NUM-LKL33
                    DISPLAY WS-TXT-WTZ16
                END-PERFORM
                COMPUTE WS-NUM-LUD96 = WS-CTR-ZVR54 + WS-CTR-ZVR54 +
                        (9198 * WS-CTR-GZC68)
                SUBTRACT WS-CTR-ZVR54 FROM WS-NUM-LUD96
                ADD 1 TO WS-CTR-RLX36
            END-PERFORM.
        P02-LOGIC.
            COMPUTE WS-NUM-MSN41 = WS-CTR-GZC68 / 56 * 6090 +
                    WS-NUM-LKL33.
        P03-LOGIC.
            IF WS-CTR-ZVR54 = WS-CTR-UBX85
                PERFORM UNTIL WS-CTR-EBA51 > 7
                    PERFORM VARYING WS-SUB-EFZ57 FROM 1 BY 1 UNTIL
                            WS-SUB-EFZ57 > 5
                        PERFORM UNTIL WS-CTR-ZLN68 > 2
                            IF WS-CTR-RLX36 IS LESS THAN WS-CTR-ZLN68 OR
                                    WS-TXT-NJG4 IS NOT EQUAL TO "RUN"
                                MOVE 214 TO WS-NUM-LKL33
                            END-IF
                            ADD 1 TO WS-CTR-ZLN68
                        END-PERFORM
                    END-PERFORM
                    ADD 1 TO WS-CTR-EBA51
                END-PERFORM
            END-IF.
            STOP RUN.
