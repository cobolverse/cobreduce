#!/usr/bin/env python3
"""Check that every example still reproduces: both the generated program
(prog.cbl) and the reduced one (prog.min.cbl) pass the example's test.

    python examples/check.py

Needs GnuCOBOL, rustc and cobol2rust.py (see cobdiff.py for how they are
found).  An example "fails" once cobol2rust fixes the bug it shows, which is
the point: rerun this after a cobol2rust change to see which repros are fixed.
"""

import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import cobdiff  # noqa: E402


def interesting(example, source):
    test = os.path.join(example, "test.sh")
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(source, os.path.join(d, "prog.cbl"))
        return subprocess.call(["sh", test], cwd=d, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL) == 0


def main():
    if not (shutil.which(os.environ.get("COBC", "cobc")) and cobdiff.which_cobol2rust()):
        print("skip: needs cobc and cobol2rust.py (set COBOL2RUST)")
        return 0
    bad = 0
    for name in sorted(os.listdir(HERE)):
        ex = os.path.join(HERE, name)
        if not os.path.isfile(os.path.join(ex, "test.sh")):
            continue
        for f in ("prog.cbl", "prog.min.cbl"):
            ok = interesting(ex, os.path.join(ex, f))
            bad += not ok
            print("%-28s %-13s %s" % (name, f, "reproduces" if ok else "DOES NOT reproduce"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
