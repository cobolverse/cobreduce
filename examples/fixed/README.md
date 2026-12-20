# Fixed examples

These bugs were real when cobreduce reduced them, and cobol2rust has fixed
them since. They are kept here for the record, with the commit that fixed
each one. `examples/check.py` only looks at the top level of `examples/`, so
CI checks live bugs only. Each `test.sh` still works by hand, against a
cobol2rust from before the fix.

| Example | Fixed in cobol2rust | How we know |
|---|---|---|
| `string-into` | [`9102de4`](https://github.com/cobolverse/cobol2rust/commit/9102de42b9635ff88374b5d123b614180cf3a861) "Keep STRING's receiver tail and compute + - * exactly in i128" (PR #11) | `prog.min.cbl` prints `ACCTATUS` at `9102de4~1` and `ACCTATUSA` (GnuCOBOL's answer) at `9102de4` |
| `compute-precision` | [`9102de4`](https://github.com/cobolverse/cobol2rust/commit/9102de42b9635ff88374b5d123b614180cf3a861), same commit | `8` before, `9` after |
| `compute-precision-2` | [`9102de4`](https://github.com/cobolverse/cobol2rust/commit/9102de42b9635ff88374b5d123b614180cf3a861), same commit | `+795282` before, `+795283` after |
| `reject-redefines` | [`e12dd94`](https://github.com/cobolverse/cobol2rust/commit/e12dd9450b0d630544746053a11761ed03f9003e) "REDEFINES: byte storage for records that use it" (PR #4) | `prog.cbl` is rejected at `e12dd94~1` ("REDEFINES is not supported") and compiles at `e12dd94` |
| `reject-set-88-true` | [`e1a2e3c`](https://github.com/cobolverse/cobol2rust/commit/e1a2e3c7a251d2744d91320896de85e3df756352) "Level-88 condition names, SET TO TRUE/FALSE..." (PR #2) | `prog.cbl` is rejected at `e1a2e3c~1` and compiles at `e1a2e3c` |

Two of the reduced programs showed that a narrower bug was still there:

- `reject-redefines/prog.min.cbl` uses an unnamed (implicit FILLER)
  `REDEFINES` item, and cobol2rust still rejects it with
  `expected '.', found 'PIC'`. That bug is now the live example
  `examples/reject-unnamed-redefines`.
- `reject-set-88-true/prog.min.cbl` has an unnamed `01 PIC 9` with a level
  88 under it. cobol2rust now rejects that with a different error ("level 88
  D2 on group item PIC"), so the old test no longer matches it.
