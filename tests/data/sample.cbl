      * Hand-written test program: a bit of everything cobreduce parses.
       IDENTIFICATION DIVISION.
       PROGRAM-ID. SAMPLE.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-COUNT            PIC 9(4) VALUE 0.
       01  WS-TOTAL            PIC S9(7)V99 COMP-3 VALUE 0.
       01  WS-NAME             PIC X(20) VALUE "SAMPLE PROGRAM".
       01  WS-EDIT             PIC Z,ZZ9.99-.
       01  WS-TABLE.
           05  WS-ITEM         PIC 9(3) OCCURS 5 TIMES.
       01  WS-FLAG             PIC X VALUE "N".
           88  WS-DONE         VALUE "Y".
       01  WS-LONG             PIC X(80) VALUE "THIS LITERAL IS LONG ENO
      -    "UGH TO NEED A CONTINUATION LINE IN FIXED FORMAT".
       01  WS-UNUSED           PIC X(5) VALUE "XXXXX".
       PROCEDURE DIVISION.
       MAIN-PARA.
           PERFORM INIT-PARA
           PERFORM VARYING WS-COUNT FROM 1 BY 1 UNTIL WS-COUNT > 5
               MOVE WS-COUNT TO WS-ITEM (WS-COUNT)
               ADD WS-ITEM (WS-COUNT) TO WS-TOTAL
           END-PERFORM
           IF WS-TOTAL > 10
               DISPLAY "BIG " WS-TOTAL
           ELSE
               DISPLAY "SMALL"
           END-IF
           EVALUATE WS-COUNT
               WHEN 1 DISPLAY "ONE"
               WHEN 6 DISPLAY "SIX"  *> the expected arm
               WHEN OTHER DISPLAY "OTHER"
           END-EVALUATE
           MOVE WS-TOTAL TO WS-EDIT
           DISPLAY "EDIT " WS-EDIT
           COMPUTE WS-TOTAL ROUNDED = WS-TOTAL / 3
               ON SIZE ERROR DISPLAY "OVERFLOW"
           END-COMPUTE
           DISPLAY WS-NAME
           DISPLAY WS-LONG
           SET WS-DONE TO TRUE
           IF WS-DONE
               DISPLAY "BUG HERE " WS-TOTAL
           END-IF
           STOP RUN.
       INIT-PARA.
           MOVE 0 TO WS-TOTAL
           DISPLAY "INIT".
