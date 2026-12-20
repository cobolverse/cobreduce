       IDENTIFICATION DIVISION.
       PROGRAM-ID. COBRAND-00000123-16.
       AUTHOR. cobsmith.
      *> cobsmith seed=123
       DATA DIVISION.
       WORKING-STORAGE SECTION.
            01 WS-NUM-CPJ14 PIC 9(5) VALUE 19883.
            01 WS-NUM-BFE44 PIC 9(3)V99 VALUE 117.59.
            01 WS-NUM-VNC1 PIC 9(2)V9 VALUE 89.1.
            01 WS-NUM-AKP74 PIC 9(2) VALUE 17.
            01 WS-NUM-RGV82 PIC 9(4)V999 VALUE 674.367.
            01 WS-CTR-DTZ48 PIC 9(5) VALUE 0.
            01 WS-TXT-TWX77 PIC X(20) VALUE "FLAG".
            01 WS-TXT-RSX54 PIC X(8) VALUE "HEADER".
            01 WS-TXT-SBW24 PIC X(15) VALUE "TRAILER".
            01 WS-TXT-CRX34 PIC X(6) VALUE "PRICE".
            01 WS-GRP-NTS93.
               05 WS-ARR-GUC81-ITEM PIC 9(5) OCCURS 3 TIMES.
            01 WS-SUB-MAM30 PIC 9(3) VALUE 0.
            01 WS-GRP-EQG3.
               05 WS-ARR-FET57-ITEM PIC 9(7) OCCURS 7 TIMES.
            01 WS-SUB-NQB2 PIC 9(3) VALUE 0.
       PROCEDURE DIVISION.
            STRING WS-TXT-SBW24 DELIMITED BY SIZE
                   "QTY" DELIMITED BY SIZE
                   INTO WS-TXT-CRX34
            END-STRING
            MOVE WS-TXT-TWX77 TO WS-TXT-SBW24.
            MOVE "ACCOUN" TO WS-TXT-CRX34.
            MOVE WS-TXT-TWX77 TO WS-TXT-SBW24.
            DISPLAY WS-NUM-VNC1 1052.
            STRING WS-TXT-RSX54 DELIMITED BY SIZE
                   "PAYMENT" DELIMITED BY SIZE
                   INTO WS-TXT-SBW24
            END-STRING
            MOVE WS-TXT-CRX34 TO WS-TXT-TWX77.
            MULTIPLY WS-NUM-VNC1 BY WS-NUM-RGV82.
            DIVIDE WS-NUM-BFE44 BY 6 GIVING WS-NUM-AKP74.
            STRING WS-TXT-CRX34 DELIMITED BY SIZE
                   "STATUS" DELIMITED BY SIZE
                   INTO WS-TXT-SBW24
            END-STRING
            MOVE 65.8 TO WS-NUM-VNC1.
            PERFORM UNTIL WS-CTR-DTZ48 > 5
                DISPLAY WS-TXT-SBW24
                SUBTRACT 407 FROM WS-NUM-RGV82
                SUBTRACT 3 FROM WS-NUM-RGV82
                ADD 1 TO WS-CTR-DTZ48
            END-PERFORM
            MOVE WS-NUM-RGV82 TO WS-NUM-RGV82.
            IF WS-NUM-AKP74 > WS-NUM-RGV82
                DISPLAY "TAX"
                EVALUATE WS-NUM-CPJ14
                    WHEN 712
                        ADD 882 TO WS-NUM-AKP74
                    WHEN 5169
                        DISPLAY 23
                    WHEN 1023
                        DISPLAY "PARTS" 6037
                    WHEN OTHER
                        MOVE WS-TXT-SBW24 TO WS-TXT-TWX77
                END-EVALUATE
                ELSE
                MOVE "RATE" TO WS-TXT-SBW24
                PERFORM P02-LOGIC
            END-IF.
        P01-LOGIC.
            IF WS-NUM-VNC1 <= 8208
                DISPLAY WS-NUM-CPJ14
                IF WS-CTR-DTZ48 >= WS-NUM-CPJ14
                    MULTIPLY 76 BY 722 GIVING WS-NUM-CPJ14
                    PERFORM VARYING WS-SUB-MAM30 FROM 1 BY 1 UNTIL
                            WS-SUB-MAM30 > 3
                        DISPLAY 291
                        DIVIDE WS-NUM-CPJ14 BY 8 GIVING WS-NUM-RGV82
                        ADD WS-ARR-GUC81-ITEM(WS-SUB-MAM30) TO
                                WS-NUM-VNC1 GIVING WS-NUM-RGV82
                    END-PERFORM
                    IF WS-NUM-RGV82 < 6658 OR WS-NUM-AKP74 <
                            WS-NUM-AKP74
                        IF WS-NUM-BFE44 IS EQUAL TO WS-NUM-BFE44
                            SUBTRACT WS-NUM-CPJ14 FROM WS-NUM-AKP74
                                    GIVING WS-NUM-CPJ14
                        END-IF
                        MOVE WS-TXT-CRX34 TO WS-TXT-RSX54
                        PERFORM P03-LOGIC
                    END-IF
                    ELSE
                    STRING WS-TXT-SBW24 DELIMITED BY SIZE
                           "CODE" DELIMITED BY SIZE
                           INTO WS-TXT-RSX54
                    END-STRING
                    MOVE "STATUS" TO WS-TXT-RSX54
                END-IF
                ELSE
                DISPLAY WS-TXT-RSX54
                MOVE 13 TO WS-NUM-AKP74
            END-IF.
        P02-LOGIC.
            IF WS-NUM-VNC1 > WS-NUM-VNC1
                DISPLAY WS-NUM-BFE44
            END-IF
            MOVE WS-TXT-RSX54 TO WS-TXT-RSX54.
        P03-LOGIC.
            IF WS-TXT-TWX77 = "HEADER"
                MOVE WS-NUM-BFE44 TO WS-NUM-BFE44
            END-IF.
            STOP RUN.
