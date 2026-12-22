#!/usr/bin/env python3
"""Record a reduction for the site: python3 site/record.py [EXAMPLE]

Runs cobreduce on examples/EXAMPLE (default divide-intermediate) and writes every program it
kept on the way to site/reduction.json, which build.py reads. A run takes minutes and stops
working once the bug is fixed, so the recording is committed. Needs what cobdiff.py needs.
"""
import json
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import cobdiff  # noqa: E402
import cobreduce  # noqa: E402

name = sys.argv[1] if len(sys.argv) > 1 else "divide-intermediate"
steps = []
start = time.time()
original_reduce = cobreduce.reduce
testers = []


def outputs(path):
    """The first line where the two compilers' programs differ, as cobdiff reports it."""
    run = subprocess.run([sys.executable, str(ROOT / "cobdiff.py"), str(path), "-v"], capture_output=True, text=True)
    return dict(re.findall(r"^  (gnucobol|rust): +'(.*)'$", run.stdout + run.stderr, re.M))


def reduce(text, tester, passes, say, **kw):
    testers.append(tester)

    def kept(pname, label, new):
        steps.append({"pass": pname, "what": label, "text": new, "runs": tester.runs, "t": round(time.time() - start, 1)})
        say(pname, label, new)
    steps.append({"pass": "", "what": "the generated program", "text": text, "runs": tester.runs, "t": round(time.time() - start, 1)})
    return original_reduce(text, tester, passes, kept, **kw)


cobreduce.reduce = reduce
example = ROOT / "examples" / name
out = pathlib.Path("/tmp/reduced.cbl")
code = cobreduce.main([str(example / "test.sh"), str(example / "prog.cbl"), "-o", str(out)])
if code:
    sys.exit(code)
c2r = pathlib.Path(cobdiff.which_cobol2rust()).resolve().parent
commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=c2r, capture_output=True, text=True, check=True).stdout.strip()
(ROOT / "site/reduction.json").write_text(json.dumps({
    "example": name, "date": time.strftime("%Y-%m-%d"), "seconds": round(time.time() - start), "cobol2rust": commit,
    "runs": testers[0].runs, "before": outputs(example / "prog.cbl"), "after": outputs(out),
    "steps": steps, "final": out.read_text()}, indent=1) + "\n")
