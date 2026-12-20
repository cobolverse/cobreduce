       IDENTIFICATION DIVISION.
       PROGRAM-ID. COBRAND-00000011-30.
      *> crustsmith seed=11
       DATA DIVISION.
       WORKING-STORAGE SECTION.
            01 WS-NUM-PUU86 PIC S9(5) VALUE 6630.
               88 WS-CND-QEF34 VALUE 8 THRU 14.
            01 WS-NUM-XJU57 PIC 9(7) VALUE 892957.
               88 WS-CND-VUK96 VALUE 2 THRU 10.
            01 WS-NUM-PYS79 PIC 9(3) VALUE 805.
            01 WS-NUM-EUT12 PIC 9(2) VALUE 93.
            01 WS-CTR-XXA61 PIC 9(5) VALUE 0.
            01 WS-CTR-BGE31 PIC 9(5) VALUE 0.
            01 WS-CTR-CGA38 PIC 9(5) VALUE 0.
            01 WS-TXT-DYQ10 PIC X(10) VALUE "FIELD".
            01 WS-TXT-KUQ96 PIC X(15) VALUE "TOTAL".
            01 WS-TXT-GMU76 PIC X(20) VALUE "RUN".
            01 WS-GRP-LZZ5.
               05 WS-ARR-PLA89-ITEM PIC 99999V9 OCCURS 10 TIMES.
            01 WS-SUB-QVC69 PIC 9(3) VALUE 0.
            01 WS-GRP-PVE95.
               05 WS-ARR-XHN61-ITEM PIC 9(5) OCCURS 6 TIMES.
            01 WS-SUB-QGC76 PIC 9(3) VALUE 0.
       PROCEDURE DIVISION.
            MOVE WS-NUM-PYS79 TO WS-NUM-PYS79.
            IF WS-NUM-PUU86 <= WS-NUM-PUU86 OR WS-NUM-EUT12 <
                    WS-NUM-PUU86
                PERFORM UNTIL WS-CTR-XXA61 > 9
                    EVALUATE WS-NUM-PYS79
                        WHEN 56
                            DISPLAY 476 82
                        WHEN 6
                            DISPLAY WS-NUM-PUU86 7
                        WHEN 7
                            ADD WS-NUM-EUT12 WS-NUM-XJU57 TO
                                    WS-NUM-EUT12
                        WHEN OTHER
                            ADD WS-CTR-XXA61 TO WS-NUM-PUU86 GIVING
                                    WS-NUM-PYS79
                    END-EVALUATE
                    INSPECT WS-TXT-DYQ10 TALLYING WS-NUM-XJU57 FOR ALL
                            "0"
                    COMPUTE WS-NUM-EUT12 = 4 - 4 + WS-NUM-PUU86
                    ADD 1 TO WS-CTR-XXA61
                END-PERFORM
                PERFORM P01-LOGIC
                ELSE
                ADD 528 TO WS-NUM-XJU57
                MOVE WS-NUM-PUU86 TO WS-NUM-XJU57
            END-IF
            ADD WS-NUM-PUU86 TO WS-NUM-XJU57.
            PERFORM VARYING WS-SUB-QVC69 FROM 1 BY 1 UNTIL WS-SUB-QVC69
                    > 10
                PERFORM VARYING WS-SUB-QGC76 FROM 1 BY 1 UNTIL
                        WS-SUB-QGC76 > 6
                    DISPLAY WS-TXT-DYQ10 542
                END-PERFORM
                IF WS-TXT-KUQ96 IS NOT EQUAL TO "FLAG"
                    PERFORM UNTIL WS-CTR-BGE31 > 6
                        STRING WS-TXT-KUQ96 DELIMITED BY SIZE
                               "SUM" DELIMITED BY SIZE
                               INTO WS-TXT-GMU76
                        END-STRING
                        UNSTRING WS-TXT-DYQ10 DELIMITED BY SPACE
                               INTO WS-TXT-DYQ10 WS-TXT-KUQ96
                                       WS-TXT-GMU76
                        END-UNSTRING
                        ADD 1 TO WS-CTR-BGE31
                    END-PERFORM
                    SET WS-CND-QEF34 TO TRUE
                    MOVE "NAME" TO WS-TXT-GMU76
                END-IF
            END-PERFORM
            PERFORM UNTIL WS-CTR-CGA38 > 2
                DISPLAY WS-NUM-PYS79
                ADD 1 TO WS-CTR-CGA38
            END-PERFORM.
        P01-LOGIC.
            MOVE 52 TO WS-NUM-EUT12.
            MULTIPLY 9 BY WS-CTR-CGA38 GIVING WS-NUM-PYS79.
            UNSTRING WS-TXT-GMU76 DELIMITED BY SPACE
                   INTO WS-TXT-KUQ96 WS-TXT-DYQ10 WS-TXT-GMU76
            END-UNSTRING
            COMPUTE WS-NUM-PUU86 = ((WS-NUM-EUT12 / 5400) - WS-CTR-BGE31
                    - WS-NUM-PUU86).
            STRING WS-TXT-KUQ96 DELIMITED BY SIZE
                   "NAME" DELIMITED BY SIZE
                   INTO WS-TXT-GMU76
            END-STRING
            PERFORM P02-LOGIC.
            COMPUTE WS-NUM-PYS79 = (WS-NUM-PYS79 - WS-CTR-XXA61) + 42 *
                    89.
            DISPLAY 90.
            EVALUATE WS-CTR-CGA38
                WHEN 2
                    DIVIDE 1 BY 4 GIVING WS-NUM-PUU86
                WHEN 593
                    DISPLAY WS-NUM-PYS79
                WHEN OTHER
                    MULTIPLY WS-NUM-EUT12 BY WS-NUM-PUU86
            END-EVALUATE
            COMPUTE WS-NUM-XJU57 = WS-NUM-PUU86.
            SET WS-CND-QEF34 TO TRUE.
            COMPUTE WS-NUM-XJU57 = WS-CTR-CGA38 * WS-CTR-BGE31 +
                    WS-NUM-EUT12 * WS-NUM-EUT12.
        *> edge case
            EVALUATE WS-CTR-CGA38
                WHEN 8
                    MOVE WS-CTR-BGE31 TO WS-NUM-EUT12
                WHEN 191
                    MOVE "ORDER" TO WS-TXT-GMU76
                WHEN 426
                    DIVIDE WS-NUM-EUT12 BY 5 GIVING WS-NUM-XJU57
                WHEN OTHER
                    ADD WS-CTR-CGA38 TO WS-NUM-PYS79
            END-EVALUATE
            MOVE 979 TO WS-NUM-PYS79.
            PERFORM VARYING WS-SUB-QVC69 FROM 1 BY 1 UNTIL WS-SUB-QVC69
                    > 10
                PERFORM P03-LOGIC
            END-PERFORM.
        *> odd corner
        P02-LOGIC.
            STRING WS-TXT-KUQ96 DELIMITED BY SIZE
                   "DETAIL" DELIMITED BY SIZE
                   INTO WS-TXT-KUQ96
            END-STRING.
        P03-LOGIC.
            ADD WS-CTR-CGA38 TO WS-NUM-PUU86 GIVING WS-NUM-PUU86.
            MOVE "HEADER" TO WS-TXT-DYQ10.
            MULTIPLY WS-NUM-PYS79 BY WS-NUM-PYS79.
            STOP RUN.
