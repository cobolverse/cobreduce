#!/usr/bin/env python3
"""hunt -- generate random COBOL, find GnuCOBOL/cobol2rust disagreements,
and shrink each one with cobreduce.

    python hunt.py --gen crustsmith --seeds 1-500 --reduce
    python hunt.py --gen cobsmith   --seeds 1-2000 --statements 60 --reduce

For every seed it generates a program (crustsmith binary or cobsmith.py),
classifies it with cobdiff (same / diff / reject / rustc / crash / invalid),
keeps the first seed of each distinct symptom, writes

    <out>/<kind>-<gen>-<seed>/prog.cbl        the generated program
    <out>/<kind>-<gen>-<seed>/test.sh         ready-made interestingness test
    <out>/<kind>-<gen>-<seed>/prog.min.cbl    reduced program (with --reduce)

and prints a summary.  Symptoms are deduplicated by mode plus a loosened
error message (reject/rustc/crash) or by the shape of the first differing
output line (diff).  `invalid` means GnuCOBOL itself rejected or aborted the
generated program (e.g. an out-of-range subscript under -debug), which is a
generator bug, not a cobol2rust one; those are listed separately.
"""

import argparse
import collections
import concurrent.futures as cf
import os
import re
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cobdiff  # noqa: E402


def find_generator(kind, cli):
    if cli:
        return os.path.abspath(cli)
    env = os.environ.get(kind.upper())
    if env:
        return env
    cands = {
        "crustsmith": [os.path.join(HERE, "..", "crustsmith", "target", "release", "crustsmith"),
                       shutil.which("crustsmith")],
        "cobsmith": [os.path.join(HERE, "..", "cobsmith", "cobsmith.py"),
                     shutil.which("cobsmith.py")],
    }[kind]
    for c in cands:
        if c and os.path.exists(c):
            return os.path.abspath(c)
    return None


def gen_cmd(kind, path, seed, statements, extra):
    if kind == "cobsmith":
        cmd = [sys.executable, path]
    else:
        cmd = [path]
    return cmd + ["--seed", str(seed), "--statements", str(statements)] + extra


def parse_seeds(s):
    out = []
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def symptom_key(res):
    st = res["status"]
    if st == "diff":
        return "diff:" + res["shape"].replace("\n", "|")
    if st in ("reject", "rustc", "crash"):
        return st + ":" + (cobdiff.symptom_pattern(res) or "")
    return st


def test_script(res, fname, c2r=None):
    """A /bin/sh interestingness test.  expected.shape is looked up next to
    the script, so the directory can be moved; cobol2rust is passed only if
    it was given explicitly (otherwise cobdiff finds it the usual way)."""
    st = res["status"]
    args = ["--mode", st]
    if st in ("reject", "rustc", "crash"):
        args += ["--match", cobdiff.symptom_pattern(res)]
    cmd = ["python3", os.path.join(HERE, "cobdiff.py"), fname] + args
    if c2r:
        cmd += ["--cobol2rust", c2r]
    body = "#!/bin/sh\n# interestingness test written by hunt.py: exit 0 = still shows the bug\n"
    body += 'here=$(cd "$(dirname "$0")" && pwd)\n'
    body += "exec " + " ".join(shlex.quote(c) for c in cmd)
    if st == "diff":
        body += ' --same-diff "$here/expected.shape"'
    return body + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="hunt", description=__doc__.split("\n\n")[0])
    ap.add_argument("--gen", choices=["crustsmith", "cobsmith"], default="crustsmith")
    ap.add_argument("--generator", help="path to the crustsmith binary / cobsmith.py")
    ap.add_argument("--seeds", default="1-100", help="e.g. 1-500 or 3,7,9-12")
    ap.add_argument("--statements", type=int, default=40)
    ap.add_argument("--gen-args", default="", help="extra generator flags, e.g. --no-files")
    ap.add_argument("--out", default="found")
    ap.add_argument("--want", default="diff,rustc,crash,reject",
                    help="symptom kinds to keep (default: all)")
    ap.add_argument("--reduce", action="store_true", help="run cobreduce on each finding")
    ap.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--cobol2rust", help="path to cobol2rust.py")
    ap.add_argument("--max-per-kind", type=int, default=0,
                    help="stop keeping a kind after this many distinct symptoms (0 = no cap)")
    a = ap.parse_args(argv)

    gpath = find_generator(a.gen, a.generator)
    if not gpath:
        ap.error("cannot find %s (use --generator)" % a.gen)
    c2r = cobdiff.which_cobol2rust(a.cobol2rust)
    if not c2r:
        ap.error("cannot find cobol2rust.py (use --cobol2rust or $COBOL2RUST)")
    want = set(a.want.split(","))
    seeds = parse_seeds(a.seeds)
    os.makedirs(a.out, exist_ok=True)
    scratch = os.path.join(a.out, ".gen")
    os.makedirs(scratch, exist_ok=True)
    extra = shlex.split(a.gen_args)

    def one(seed):
        r = subprocess.run(gen_cmd(a.gen, gpath, seed, a.statements, extra),
                           capture_output=True, text=True)
        if r.returncode != 0:
            return seed, None, {"status": "genfail", "msg": r.stderr}
        path = os.path.join(scratch, "%s-%d.cbl" % (a.gen, seed))
        with open(path, "w", newline="\n") as f:
            f.write(r.stdout)
        return seed, path, cobdiff.classify(path, cobdiff.Opts(cobol2rust=c2r))

    counts = collections.Counter()
    first = {}
    invalid = []
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for seed, path, res in ex.map(one, seeds):
            st = res["status"]
            counts[st] += 1
            if st == "setup":
                print("hunt: " + res["msg"], file=sys.stderr)
                return 2
            if st == "invalid":
                lines = res["msg"].strip().splitlines()
                errs = [l for l in lines if "error" in l] or lines[-1:]
                invalid.append((seed, errs[:1]))
            if st not in want:
                continue
            key = symptom_key(res)
            if key in first:
                first[key]["seeds"].append(seed)
                continue
            if a.max_per_kind and sum(1 for k in first if k.startswith(st)) >= a.max_per_kind:
                continue
            first[key] = {"seed": seed, "path": path, "res": res, "seeds": [seed]}

    print("%s seeds %s: %s" % (a.gen, a.seeds, ", ".join(
        "%s=%d" % kv for kv in sorted(counts.items()))))
    if invalid:
        print("\n%d generated program(s) are invalid under GnuCOBOL -debug "
              "(generator bug, not cobol2rust):" % len(invalid))
        for seed, msg in invalid[:10]:
            print("  seed %d: %s" % (seed, " ".join(m.strip() for m in msg)[:150]))
    if not first:
        print("\nno disagreements found")
        return 0
    print("\n%d distinct symptom(s):" % len(first))
    results = []
    for key, f in sorted(first.items(), key=lambda kv: kv[1]["seed"]):
        res = f["res"]
        st = res["status"]
        d = os.path.join(a.out, "%s-%s-%d" % (st, a.gen, f["seed"]))
        os.makedirs(d, exist_ok=True)
        shutil.copyfile(f["path"], os.path.join(d, "prog.cbl"))
        with open(os.path.join(d, "test.sh"), "w", newline="\n") as fh:
            fh.write(test_script(res, "prog.cbl", a.cobol2rust and c2r))
        os.chmod(os.path.join(d, "test.sh"), 0o755)
        if st == "diff":
            with open(os.path.join(d, "expected.shape"), "w") as fh:
                fh.write(res["shape"])
        if st == "diff":
            k, x, y = res["first_diff"]
            what = "output line %d: gnucobol %r vs rust %r" % (k + 1, x[:40], y[:40])
        else:
            what = (res.get("msg") or "").strip().splitlines()[-1:] or [""]
            what = what[0][:110]
        print("  %-6s seed %-5d (%d seed%s)  %s" % (
            st, f["seed"], len(f["seeds"]), "" if len(f["seeds"]) == 1 else "s", what))
        results.append((d, st))

    if a.reduce:
        print("\nreducing...")
        for d, st in results:
            p = subprocess.run([sys.executable, os.path.join(HERE, "cobreduce.py"),
                                os.path.join(d, "test.sh"), os.path.join(d, "prog.cbl"),
                                "-o", os.path.join(d, "prog.min.cbl"), "-q",
                                "-j", str(a.jobs)], capture_output=True, text=True)
            if p.returncode == 0:
                n0 = _lines(os.path.join(d, "prog.cbl"))
                n1 = _lines(os.path.join(d, "prog.min.cbl"))
                print("  %-45s %4d -> %3d lines" % (d, n0, n1))
            else:
                print("  %-45s reduce failed: %s" % (d, (p.stderr or "").strip()[-200:]))
    return 0


def _lines(p):
    with open(p) as f:
        return sum(1 for l in f if l.strip())


if __name__ == "__main__":
    sys.exit(main())
