#!/bin/sh
# Interestingness test: exit 0 while GnuCOBOL accepts the program and
# cobol2rust rejects it with the same error.
here=$(cd "$(dirname "$0")" && pwd)
exec python3 "$here/../../../cobdiff.py" prog.cbl --mode reject --match 'expected\ '"'"'[^'"'"']*'"'"',\ found\ '"'"'PIC'"'"''
