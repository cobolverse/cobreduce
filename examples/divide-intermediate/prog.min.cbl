       IDENTIFICATION DIVISION.
       PROGRAM-ID. COBRAND-00001558-29.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 D1 PIC 9(1)V9.
       01 D2 PIC 9.
       01 D3 PIC X(1).
       PROCEDURE DIVISION.
           ADD 1 TO D2
           PERFORM P1
           MOVE "A" TO D3
           DISPLAY D1 D3.
       P1.
           COMPUTE D1 = D2 / 6 * 6.
