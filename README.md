# cobreduce

**[cobolverse.github.io/cobreduce](https://cobolverse.github.io/cobreduce/)**: watch 163 lines become 14.

A test-case reducer for COBOL, in the spirit of
[C-Reduce](https://github.com/csmith-project/creduce). Give it a program that
shows a bug and a script that says "yes, this still shows the bug", and it
hands back the smallest program it can find that still does.

It was built to shrink the programs where [crustsmith] or [cobsmith] find
GnuCOBOL and [cobol2rust] disagreeing, but the reducer itself knows nothing
about cobol2rust: any interestingness test works.

Single file, Python 3 standard library only (tested on 3.12 and 3.13).

```console
$ cd examples/fixed/compute-precision
$ python ../../../cobreduce.py ./test.sh prog.cbl -o prog.min.cbl
cobreduce 0.1.0: prog.cbl (173 lines)  test=./test.sh  jobs=4
  [comments  ] all comments                             ->  172 lines,   7655 bytes
  [paragraphs] paragraph P02-LOGIC                      ->  138 lines,   6275 bytes
  ...
done: 173 -> 11 lines, 7703 -> 328 bytes  (629 test runs, 125.2s)  -> prog.min.cbl
```

## Files

| File | What it is |
|---|---|
| `cobreduce.py` | the reducer |
| `cobdiff.py` | a ready-made interestingness test: GnuCOBOL vs cobol2rust on one program |
| `hunt.py` | runs a generator over many seeds, sorts what it finds by symptom, writes a test for each, and reduces them |
| `examples/` | real cobol2rust bugs, each as generated program, reduced program and test (`examples/fixed/`: ones cobol2rust has since fixed) |
| `tests/` | unit tests (`python -m unittest discover -s tests`) |

## Using cobreduce

```
python cobreduce.py TEST SOURCE [-o OUT] [-j N] [--timeout SECS]
                    [--passes LIST] [--no-rename] [--no-tidy] [--keep-tmp] [-q]
```

`TEST` is any executable (a `.py` file is run with the current Python). Exit
status 0 means "interesting". Like C-Reduce, every run happens in a fresh
temporary directory holding the candidate under the original file name, so a
test can simply say `cobc -x prog.cbl && ./prog | grep ...`.

Without `-o` the source is reduced in place and the original is kept as
`SOURCE.orig`. `-j` runs that many tests at once (default: CPU count); a test
that runs past `--timeout` (default 120 s) counts as not interesting.

cobreduce first checks that the original is interesting (exit 2 if not), then
runs its passes round-robin until a whole round removes nothing, re-indents
the result if that keeps it interesting, and checks the final file once more.

### Passes

| Pass | What it tries |
|---|---|
| `comments` | drop comment lines and floating `*>` comments |
| `paragraphs` | drop a paragraph or section together with every `PERFORM` / `GO TO` of it |
| `statements` | delta-debug statement lists at every nesting depth (halves, quarters, ... single statements), then whole sentences |
| `collapse` | `IF` → its THEN or ELSE branch, `EVALUATE` → one `WHEN` body, drop `WHEN` arms, inline `PERFORM` loop → its body, drop `ELSE`, `AT END`, `ON SIZE ERROR` and similar clauses |
| `data` | drop data entries with their subordinates (unreferenced ones only), `FD`/`SD` together with their `SELECT` |
| `clauses` | drop `VALUE`, `OCCURS`, `USAGE`, `SIGN` ... clauses |
| `pics` | simplify `PICTURE` strings: edited → `9`/`X`, drop `S`, drop the `V` part, shrink repeat counts |
| `literals` | shorten string literals, shrink numbers (`123.45` → `123` → `0`) |
| `rename` | rename data items to `D1, D2, ...` and paragraphs to `P1, P2, ...` |
| `tokens` | delete single tokens and token pairs |
| `lines` | delta-debug raw source lines (works on anything, used as a fallback) |

Every candidate is re-rendered as fixed-format COBOL: columns 1-6 blank,
area A/B indentation kept from the source line, nothing past column 72, long
lines wrapped into area B, long literals split into `-` continuation lines.
The renderer round-trips all 920 generated programs it was tested on
(800 cobsmith, 120 crustsmith): they compile under GnuCOBOL and print the
same output after rendering and after re-indenting.

If the re-rendered original is not interesting (the bug depends on layout),
cobreduce starts with the `lines` pass and tries rendering again after each
round.

## cobdiff: GnuCOBOL vs cobol2rust

```
python cobdiff.py prog.cbl -v                     # triage one program
python cobdiff.py prog.cbl --save-diff shape.txt  # record the symptom
python cobdiff.py prog.cbl --same-diff shape.txt  # ...and use it as a test
python cobdiff.py prog.cbl --mode reject --match "unknown data item"
```

It compiles the program with `cobc -x -debug`, translates it with
`cobol2rust.py` and `rustc`, runs both, and exits 0 when the chosen symptom
is there:

| `--mode` | Interesting when |
|---|---|
| `diff` (default) | both sides run to exit 0 and print different output |
| `reject` | cobc accepts the program, cobol2rust rejects it |
| `rustc` | cobol2rust emits Rust that rustc rejects |
| `crash` | GnuCOBOL runs fine, the Rust binary panics, fails or hangs |

Two things keep a reduction honest:

- **Same bug.** `--same-diff FILE` pins the shape of the first differing
  output lines (digit runs become `9`, letter runs `A`), and `--match REGEX`
  pins the error text, so a reduction can't wander off to an easier bug.
- **No undefined behaviour.** GnuCOBOL runs with `-debug`, so an
  out-of-range subscript aborts instead of reading junk, and a cobc warning
  about truncation ("value size exceeds data size", ...) rejects the
  candidate. Without this, reductions drifted into programs that index past
  a table and "disagree" only because both sides read garbage.

Tools are found from flags or the environment: `COBC` (default `cobc`),
`COBOL2RUST` (path to `cobol2rust.py`; also looked for in `../cobol2rust/`),
`RUSTC` (default `rustc`), plus `COBC_FLAGS` and `RUSTC_FLAGS`.

## hunt: generate, sort, reduce

```console
$ python hunt.py --gen cobsmith --seeds 801-1600 --statements 60 --reduce
$ python hunt.py --gen crustsmith --seeds 1-300 --gen-args="--no-files" --reduce -j 8
```

For each seed it generates a program, classifies it with cobdiff, keeps the
first seed of each distinct symptom and writes `found/<kind>-<gen>-<seed>/`
with `prog.cbl`, a `test.sh` and, with `--reduce`, `prog.min.cbl`. Programs
GnuCOBOL itself rejects or aborts on are listed separately as generator bugs.
The generator is found as `../crustsmith/target/release/crustsmith` or
`../cobsmith/cobsmith.py`, or given with `--generator`.

## What it found

All found with `hunt.py`, reduced with cobreduce, and kept in `examples/`.
`python examples/check.py` checks that each one still reproduces (it is
expected to start failing once cobol2rust fixes the bug). Fixed ones move to
`examples/fixed/`, which says which cobol2rust commit fixed each.

| Example | Lines | Bug |
|---|---|---|
| `fixed/string-into` | 108 → 16 | `STRING ... INTO` rebuilds and space-pads the whole target. COBOL only overwrites the characters it transfers, so GnuCOBOL prints `ACCTATUSA` and the Rust prints `ACCTATUS`. Fixed in cobol2rust 9102de4. |
| `fixed/compute-precision` | 173 → 11 | `COMPUTE` uses `f64`. The exact product is 1151807607729, f64 gives …728.9998, so the last digit comes out `8` instead of `9`. Fixed in cobol2rust 9102de4. |
| `fixed/compute-precision-2` | 150 → 11 | Same family: `+795282` instead of `+795283`. Fixed in cobol2rust 9102de4. |
| `divide-intermediate` | 163 → 14 | `D2 / 6 * 6` with `D2 = 1` into `PIC 9V9`: GnuCOBOL truncates the decimal intermediate and prints `0.9`, f64 gives `1.0`. |
| `fixed/reject-redefines` | 149 → 7 | `REDEFINES` is not supported (the most common reject in crustsmith output). Fixed in cobol2rust e12dd94, except for unnamed items (`reject-unnamed-redefines`). |
| `reject-unnamed-redefines` | 7 → 7 | An unnamed (implicit FILLER) `REDEFINES` item is rejected: `expected '.', found 'PIC'`. Split out of `reject-redefines`. |
| `fixed/reject-set-88-true` | 132 → 8 | `SET condition-name TO TRUE` is not supported. Fixed in cobol2rust e1a2e3c. |

The two reject examples came out of the reducer with unnamed (implicit
FILLER) items. At the time, putting a name back gave the same error, so the
bug was the feature itself. Now that cobol2rust has REDEFINES and level 88,
the unnamed `REDEFINES` item still fails, and that is
`reject-unnamed-redefines`.

A crustsmith run over seeds 1-300 (`--no-files`) gave 18 distinct reject
symptoms, each reduced to 7-16 lines. Most are level-88 condition names used
in conditions (`IF D2 AND ...`), which cobol2rust reports as "'X' used where an
operand was expected". With files left on, every crustsmith program is
rejected for `SD` (sort files), which cobol2rust lists as a non-goal.

Two smaller findings:

- cobol2rust rejects a floating `*>` comment after code on the same line,
  which GnuCOBOL accepts.
- cobsmith sometimes reuses a `PERFORM VARYING` subscript after the loop has
  left it one past the end of the table (14 of seeds 801-1600). That is a
  generator bug, and is why cobdiff runs GnuCOBOL with `-debug`.

## Limits

- Fixed-format source only. Free-format source (`>>SOURCE FORMAT FREE`) gets
  just the `lines` pass.
- `COPY` members are not expanded or reduced; reduce the expanded program.
- Tested on Linux with GnuCOBOL 3.1.2 and Python 3.13. The unit tests also
  run on Windows in CI, but cobdiff's tests are shell scripts.
- Reductions take a few minutes for a 150-line program at 4 jobs; the time
  is almost all cobc and rustc.

[crustsmith]: https://github.com/cobolverse/crustsmith
[cobsmith]: https://github.com/cobolverse/cobsmith
[cobol2rust]: https://github.com/cobolverse/cobol2rust
