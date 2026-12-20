#!/bin/sh
# Interestingness test: exit 0 while GnuCOBOL and cobol2rust still print
# different output, with the same kind of first differing line as the original.
here=$(cd "$(dirname "$0")" && pwd)
exec python3 "$here/../../../cobdiff.py" prog.cbl --same-diff "$here/expected.shape"
