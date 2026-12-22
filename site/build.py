#!/usr/bin/env python3
"""Build the GitHub Pages site: python3 site/build.py [--out _site]

The reduction on the page is a recording, reduction.json, made by record.py.
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import cobreduce  # noqa: E402

PAGE = ["index.html", "kit.css", "theme.css", "kit.js", "app.js", "fonts"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="_site")
    out = pathlib.Path(ap.parse_args().out).resolve()
    shutil.rmtree(out, ignore_errors=True)
    (out / "data").mkdir(parents=True)
    for name in PAGE:
        (shutil.copytree if (HERE / name).is_dir() else shutil.copy)(HERE / name, out / name)

    data = json.loads((HERE / "reduction.json").read_text())
    data["passes"] = [name for name, _ in cobreduce.PASSES] + ["lines"]
    unknown = {s["pass"] for s in data["steps"]} - {"", "render", *data["passes"]}
    if unknown:
        sys.exit(f"reduction.json has passes cobreduce no longer has: {unknown}. Run site/record.py again.")
    for s in data["steps"]:
        s["lines"] = cobreduce.count_lines(s["text"])
    data["commit"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    (out / "data/site.json").write_text(json.dumps(data))
    print(f"built {out}: {len(data['steps'])} steps, {data['steps'][0]['lines']} to {cobreduce.count_lines(data['final'])} lines")


if __name__ == "__main__":
    main()
