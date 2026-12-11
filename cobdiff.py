#!/usr/bin/env python3
"""cobdiff -- differential oracle: GnuCOBOL vs cobol2rust on one program.

Used as an interestingness test by cobreduce, and on its own to triage a
program.  Exit status 0 means "the symptom you asked for is present",
1 means it is not, 2 means a setup error.

Modes (--mode):

  diff        (default) both sides compile and run to exit 0, and their
              stdout differs (trailing spaces and CRLF ignored)
  reject      cobc accepts the program, cobol2rust rejects it
  rustc       cobol2rust emits Rust that rustc rejects
  crash       GnuCOBOL runs to exit 0, the Rust binary panics / exits
              non-zero / hangs

Symptom pinning (keeps a reduction from drifting onto a different bug):

  --match REGEX      reject/rustc/crash: regex the error text must match
  --gnu-line REGEX   diff: some GnuCOBOL output line must match
  --rust-line REGEX  diff: some Rust output line must match
  --same-diff FILE   diff: the *shape* of the first differing line pair
                     (digit runs -> 9, letter runs -> A) must equal the one
                     in FILE; write it with --save-diff FILE on the original

Validity (so a reduction can't drift into undefined behaviour): GnuCOBOL is
built with -debug (runtime subscript / reference-modification checks, so an
out-of-range access aborts instead of reading junk), and a cobc warning that
signals truncation or out-of-range data ("value size exceeds data size",
"... truncated", "out of bounds" ...) rejects the program.  --no-checks and
--allow-warnings turn these off; --strict-warnings rejects on any cobc warning.

Tools are found via flags or env: COBC (default `cobc`), COBOL2RUST (path to
cobol2rust.py; also looked for in ../cobol2rust/), RUSTC (default `rustc`).

  python cobdiff.py prog.cbl -v                     # triage
  python cobdiff.py prog.cbl --mode reject --match "REDEFINES"
"""

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

# cobc's own diagnostics look like  prog.cbl:12: warning: ...
COBC_WARN = re.compile(r":\d+: warning:")
UB_WARN = re.compile(r"value size exceeds|exceeds data size|truncat|out of (bounds|range)|"
                     r"subscript|overflow|not been initialized", re.I)

MODES = ("diff", "reject", "rustc", "crash")


def which_cobol2rust(cli=None):
    here = os.path.dirname(os.path.abspath(__file__))
    for c in (cli, os.environ.get("COBOL2RUST"),
              os.path.join(here, "..", "cobol2rust", "cobol2rust.py"),
              os.path.join(here, "cobol2rust.py"),
              shutil.which("cobol2rust.py")):
        if c and os.path.exists(c):
            return os.path.abspath(c)
    return None


def run(cmd, cwd, timeout):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout,
                           stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout.decode("latin-1"), p.stderr.decode("latin-1")
    except subprocess.TimeoutExpired as e:
        return "timeout", (e.stdout or b"").decode("latin-1"), ""
    except OSError as e:
        return "oserror", "", str(e)


def normalize(text):
    lines = [l.rstrip() for l in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def shape(line):
    """Abstract a line: digit runs -> 9, letter runs -> A."""
    return re.sub(r"[A-Za-z]+", "A", re.sub(r"[0-9]+", "9", line))


def first_diff(a, b):
    for k in range(max(len(a), len(b))):
        x = a[k] if k < len(a) else "<EOF>"
        y = b[k] if k < len(b) else "<EOF>"
        if x != y:
            return k, x, y
    return None


class Opts:
    """Defaults for classify(); argparse namespaces work too."""
    cobc = os.environ.get("COBC", "cobc")
    cobc_flags = os.environ.get("COBC_FLAGS", "")
    rustc = os.environ.get("RUSTC", "rustc")
    rustc_flags = os.environ.get("RUSTC_FLAGS", "-C opt-level=0")
    cobol2rust = None
    no_checks = False
    allow_warnings = False
    strict_warnings = False
    timeout = 10.0
    stop_after = None   # "reject" / "rustc": skip the later, slower stages

    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


def classify(src, o=None):
    """Run both pipelines on `src`.  Returns a dict with
    status: invalid | reject | rustc | crash | diff | same | setup
    (or accepted / compiled when stop_after cut it short),
    plus detail fields (msg, gnu, rust, first_diff, shape)."""
    o = o or Opts()
    src = os.path.abspath(src)
    c2r = which_cobol2rust(o.cobol2rust)
    if not c2r:
        return {"status": "setup",
                "msg": "cannot find cobol2rust.py (use --cobol2rust or $COBOL2RUST)"}
    work = tempfile.mkdtemp(prefix="cobdiff-")
    try:
        gdir, rdir = os.path.join(work, "g"), os.path.join(work, "r")
        os.mkdir(gdir)
        os.mkdir(rdir)
        exe_g = os.path.join(work, "g.exe")
        exe_r = os.path.join(work, "r.exe")
        rs = os.path.join(work, "prog.rs")

        checks = [] if o.no_checks else ["-debug"]
        rc, out, err = run([o.cobc, "-x"] + checks + shlex.split(o.cobc_flags) +
                           ["-o", exe_g, src], work, 120)
        if rc == "oserror":
            return {"status": "setup", "msg": "cannot run cobc: " + err}
        if rc != 0:
            return {"status": "invalid", "msg": "cobc rejected the program:\n" + out + err}
        warns = [l for l in (out + err).splitlines() if COBC_WARN.search(l)]
        if warns and o.strict_warnings:
            return {"status": "invalid", "msg": "cobc warnings:\n" + "\n".join(warns)}
        bad = [l for l in warns if UB_WARN.search(l)]
        if bad and not o.allow_warnings:
            return {"status": "invalid",
                    "msg": "cobc warns about invalid data:\n" + "\n".join(bad)}

        rc, out, err = run([sys.executable, c2r, src, "-o", rs], work, 120)
        if rc != 0:
            return {"status": "reject", "msg": (out + err).strip()}
        if o.stop_after == "reject":
            return {"status": "accepted"}
        rc, out, err = run([o.rustc] + shlex.split(o.rustc_flags) + ["-o", exe_r, rs],
                           work, 300)
        if rc == "oserror":
            return {"status": "setup", "msg": "cannot run rustc: " + err}
        if rc != 0:
            return {"status": "rustc", "msg": (out + err).strip()}
        if o.stop_after == "rustc":
            return {"status": "compiled"}
        grc, gout, gerr = run([exe_g], gdir, o.timeout)
        if grc != 0:
            return {"status": "invalid",
                    "msg": "GnuCOBOL run failed (exit %s):\n%s" % (grc, gerr.strip())}
        rrc, rout, rerr = run([exe_r], rdir, o.timeout)
        if rrc != 0:
            return {"status": "crash",
                    "msg": "exit=%s\n%s" % (rrc, rerr.strip()), "gnu": gout, "rust": rout}
        g, r = normalize(gout), normalize(rout)
        fd = first_diff(g, r)
        if fd is None:
            return {"status": "same", "gnu": gout, "rust": rout}
        return {"status": "diff", "gnu": gout, "rust": rout, "first_diff": fd,
                "shape": "%s\n%s\n" % (shape(fd[1]), shape(fd[2]))}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def symptom_pattern(res):
    """A regex that pins a reject/rustc/crash finding to the same symptom,
    tolerant of line numbers and identifier names changing as it shrinks."""
    msg = res.get("msg", "")
    if res["status"] == "rustc":
        m = re.search(r"error\[(E\d+)\]", msg)
        return r"error\[%s\]" % m.group(1) if m else r"error"
    if res["status"] == "crash":
        m = re.search(r"panicked at [^\n]*\n([^\n]+)", msg)
        return _loose(m.group(1)) if m else r"exit="
    if res["status"] == "reject":
        line = msg.strip().splitlines()[-1] if msg.strip() else ""
        line = re.sub(r"^error:\s*", "", line)
        line = re.sub(r"^line \d+:\s*", "", line)
        return _loose(line)
    return None


_VARYING = re.compile(r"('[^']*'|\"[^\"]*\"|\b[A-Z][A-Z0-9]*-[A-Z0-9-]+\b|\b\d+\b)")


def _loose(text):
    """Escape `text` as a regex, letting quoted names, hyphenated data names
    and numbers vary (they get renamed/shrunk during reduction)."""
    out = []
    for k, p in enumerate(_VARYING.split(text)):
        if k % 2 == 0:
            out.append(re.escape(p))
        elif p[:1] in "'\"":
            keep = p[1:-1].upper()
            # keep COBOL keywords inside quotes ('PIC', 'TRUE'), vary names
            if re.fullmatch(r"[A-Z]+", keep) and "-" not in keep:
                out.append(re.escape(p))
            else:
                out.append(p[0] + "[^" + p[0] + "]*" + p[0])
        else:
            out.append(r"\S+")
    return "".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cobdiff", description=__doc__.split("\n\n")[0],
                                 epilog="see the module docstring for details")
    ap.add_argument("source")
    ap.add_argument("--mode", choices=MODES, default="diff")
    ap.add_argument("--match", help="regex the error text must match")
    ap.add_argument("--gnu-line", help="regex some GnuCOBOL output line must match")
    ap.add_argument("--rust-line", help="regex some Rust output line must match")
    ap.add_argument("--same-diff", help="file holding the first-diff shape to preserve")
    ap.add_argument("--save-diff", help="write the first-diff shape of this program here")
    ap.add_argument("--cobc", default=Opts.cobc)
    ap.add_argument("--cobc-flags", default=Opts.cobc_flags)
    ap.add_argument("--cobol2rust", help="path to cobol2rust.py")
    ap.add_argument("--rustc", default=Opts.rustc)
    ap.add_argument("--rustc-flags", default=Opts.rustc_flags)
    ap.add_argument("--no-checks", action="store_true",
                    help="build GnuCOBOL without -debug runtime checks")
    ap.add_argument("--allow-warnings", action="store_true",
                    help="accept cobc warnings that indicate truncation/out-of-range data")
    ap.add_argument("--strict-warnings", action="store_true",
                    help="reject the program on any cobc warning")
    ap.add_argument("--timeout", type=float, default=Opts.timeout, help="per-run timeout (s)")
    ap.add_argument("-v", "--verbose", action="store_true", help="say what happened")
    a = ap.parse_args(argv)
    a.stop_after = {"reject": "reject", "rustc": "rustc"}.get(a.mode)

    res = classify(a.source, a)
    st = res["status"]
    if a.verbose:
        print("status: %s" % st, file=sys.stderr)
        if res.get("msg"):
            print(res["msg"][:3000], file=sys.stderr)
        if st == "diff":
            k, x, y = res["first_diff"]
            print("first difference at output line %d:\n  gnucobol: %r\n  rust:     %r"
                  % (k + 1, x, y), file=sys.stderr)
    if st == "setup":
        print("cobdiff: " + res["msg"], file=sys.stderr)
        return 2
    if st != a.mode:
        return 1
    if a.match and not re.search(a.match, res.get("msg", "")):
        return 1
    if st == "diff":
        if a.save_diff:
            with open(a.save_diff, "w") as f:
                f.write(res["shape"])
        if a.same_diff:
            with open(a.same_diff) as f:
                if f.read() != res["shape"]:
                    return 1
        g, r = normalize(res["gnu"]), normalize(res["rust"])
        if a.gnu_line and not any(re.search(a.gnu_line, l) for l in g):
            return 1
        if a.rust_line and not any(re.search(a.rust_line, l) for l in r):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
