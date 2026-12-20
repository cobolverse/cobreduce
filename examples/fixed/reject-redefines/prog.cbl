       IDENTIFICATION DIVISION.
       PROGRAM-ID. COBRAND-00000002-17.
      *> crustsmith seed=2
       DATA DIVISION.
       WORKING-STORAGE SECTION.
            01 WS-NUM-YAG46 PIC 99999 VALUE 1546.
               88 WS-CND-KWM44 VALUE 6 THRU 9.
            01 WS-NUM-VDF52 PIC 999 VALUE 333.
            01 WS-NUM-RLK78 PIC 9(2)V9 VALUE 40.5.
            01 WS-NUM-ANR94 PIC 9(5) VALUE 22471.
            01 WS-CTR-YUK25 PIC 9(5) VALUE 0.
            01 WS-CTR-PXQ57 PIC 9(5) VALUE 0.
            01 WS-CTR-AEA50 PIC 9(5) VALUE 0.
            01 WS-CTR-TVX4 PIC 9(5) VALUE 0.
            01 WS-CTR-MCY93 PIC 9(5) VALUE 0.
            01 WS-CTR-WBW18 PIC 9(5) VALUE 0.
            01 WS-CTR-MHG23 PIC 9(5) VALUE 0.
            01 WS-TXT-FRP6 PIC X(20) VALUE "LINE".
            01 WS-TXT-VXL50 PIC X(10) VALUE "ITEM".
            01 WS-TXT-HSR83 PIC X(12) VALUE "REPORT".
            01 WS-GRP-WRW73.
               05 WS-ARR-AXH27-ITEM PIC 9(2) OCCURS 10 TIMES.
            01 WS-SUB-LCD29 PIC 9(3) VALUE 0.
            01 WS-GRP-ERW86.
               05 WS-NUM-NDX71 PIC 9(3) VALUE 706.
               05 WS-RED-DSL71 REDEFINES WS-NUM-NDX71 PIC X(3).
       PROCEDURE DIVISION.
            PERFORM UNTIL WS-CTR-YUK25 > 10
                MOVE "COUNT" TO WS-TXT-FRP6
                STRING WS-RED-DSL71 DELIMITED BY SIZE
                       "PAYMENT" DELIMITED BY SIZE
                       INTO WS-TXT-FRP6
                END-STRING
                IF WS-TXT-HSR83 IS EQUAL TO "BATCH"
                    DISPLAY 2822 WS-TXT-VXL50
                    PERFORM VARYING WS-SUB-LCD29 FROM 1 BY 2 UNTIL
                            WS-SUB-LCD29 > 10
                        IF WS-NUM-NDX71 >= 395
                            DIVIDE WS-ARR-AXH27-ITEM(WS-SUB-LCD29) BY
                                    852 GIVING WS-NUM-NDX71 REMAINDER
                                    WS-NUM-YAG46
                            UNSTRING WS-RED-DSL71 DELIMITED BY ALL "T"
                                   INTO WS-RED-DSL71 WS-TXT-HSR83
                                           WS-TXT-FRP6 WS-TXT-VXL50
                            END-UNSTRING
                        END-IF
                    END-PERFORM
                END-IF
                ADD 1 TO WS-CTR-YUK25
            END-PERFORM
            IF WS-NUM-VDF52 <= WS-NUM-VDF52
                COMPUTE WS-NUM-ANR94 = (WS-NUM-VDF52 - 1626 / 887)
                SET WS-CND-KWM44 TO TRUE
                ELSE
                INSPECT WS-TXT-HSR83 TALLYING WS-NUM-VDF52 FOR ALL "6"
                DISPLAY WS-NUM-NDX71
            END-IF
            PERFORM UNTIL WS-CTR-PXQ57 > 11
                EVALUATE WS-NUM-YAG46
                    WHEN 5
                        MOVE "AMO" TO WS-RED-DSL71
                    WHEN 9612
                        DISPLAY WS-NUM-RLK78
                    WHEN 102
                        DISPLAY WS-CTR-YUK25 20
                    WHEN OTHER
                        DISPLAY 65 WS-RED-DSL71
                END-EVALUATE
                ADD 1 TO WS-CTR-PXQ57
            END-PERFORM
            PERFORM P03-LOGIC.
            MOVE WS-NUM-RLK78 TO WS-NUM-YAG46.
            INSPECT WS-TXT-FRP6 TALLYING WS-NUM-ANR94 FOR ALL "4".
            MOVE "ACCOUNT" TO WS-TXT-VXL50.
        P01-LOGIC.
            IF WS-TXT-VXL50 IS EQUAL TO "BALANCE"
                IF WS-TXT-VXL50 = "PARTS"
                    PERFORM UNTIL WS-CTR-AEA50 > 3
                        COMPUTE WS-NUM-VDF52 = (WS-CTR-YUK25 + 1 * 55)
                        DISPLAY 55
                        PERFORM UNTIL WS-CTR-TVX4 > 12
                            PERFORM VARYING WS-SUB-LCD29 FROM 1 BY 2
                                    UNTIL WS-SUB-LCD29 > 10
                                DIVIDE 6 BY 8341 GIVING WS-NUM-YAG46
                                IF NOT WS-CND-KWM44 AND WS-NUM-RLK78 =
                                        WS-CTR-TVX4
                                    MOVE 97702 TO WS-NUM-ANR94
                                    MOVE WS-NUM-RLK78 TO WS-NUM-RLK78
                                    ELSE
                                    MOVE 768 TO WS-NUM-NDX71
                                    MOVE WS-RED-DSL71 TO WS-TXT-FRP6
                                END-IF
                                MOVE "BAT" TO WS-RED-DSL71
                            END-PERFORM
                            PERFORM UNTIL WS-CTR-MCY93 > 9
                                IF WS-CTR-AEA50 IS GREATER THAN
                                        WS-CTR-PXQ57 OR WS-NUM-NDX71 IS
                                        GREATER THAN 3846
                                    MOVE 109 TO WS-NUM-NDX71
                                    ELSE
                                    MOVE WS-NUM-VDF52 TO WS-NUM-YAG46
                                END-IF
                                COMPUTE WS-NUM-NDX71 = (WS-CTR-MCY93 /
                                        5179 - WS-NUM-RLK78)
                                PERFORM UNTIL WS-CTR-WBW18 > 6
                                    MOVE "LINE" TO WS-TXT-FRP6
                                    ADD 1 TO WS-CTR-WBW18
                                END-PERFORM
                                ADD 1 TO WS-CTR-MCY93
                            END-PERFORM
                            ADD 1 TO WS-CTR-TVX4
                        END-PERFORM
                        ADD 1 TO WS-CTR-AEA50
                    END-PERFORM
                    ELSE
                    MOVE WS-NUM-YAG46 TO WS-NUM-ANR94
                END-IF
            END-IF.
        P02-LOGIC.
            PERFORM VARYING WS-SUB-LCD29 FROM 1 BY 1 UNTIL WS-SUB-LCD29
                    > 10
                MULTIPLY WS-NUM-RLK78 BY WS-ARR-AXH27-ITEM(WS-SUB-LCD29)
                        GIVING WS-NUM-VDF52
            END-PERFORM.
        P03-LOGIC.
            PERFORM UNTIL WS-CTR-MHG23 > 6
                DISPLAY WS-CTR-TVX4 WS-NUM-NDX71
                ADD 1 TO WS-CTR-MHG23
            END-PERFORM.
        P04-LOGIC.
            STRING WS-TXT-VXL50 DELIMITED BY SIZE
                   "REPORT" DELIMITED BY SIZE
                   INTO WS-TXT-HSR83
            END-STRING
            UNSTRING WS-TXT-FRP6 DELIMITED BY SPACE
                   INTO WS-TXT-FRP6 WS-TXT-HSR83
            END-UNSTRING
            SET WS-CND-KWM44 TO TRUE.
            MULTIPLY WS-NUM-NDX71 BY 2821 GIVING WS-NUM-RLK78.
            MOVE 927 TO WS-NUM-VDF52.
            EVALUATE WS-NUM-YAG46
                WHEN 74
                    MOVE WS-RED-DSL71 TO WS-RED-DSL71
                WHEN 7
                    DISPLAY WS-CTR-YUK25
                WHEN OTHER
                    SUBTRACT 15 FROM WS-NUM-VDF52
            END-EVALUATE.
            STOP RUN.
