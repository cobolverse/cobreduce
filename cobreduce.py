#!/usr/bin/env python3
"""cobreduce -- a test-case reducer for COBOL (C-Reduce, but for COBOL).

Give it a fixed-format COBOL program and an *interestingness test* (any
executable: exit 0 means "this candidate still shows the bug").  cobreduce
applies COBOL-aware passes until nothing more can be removed, and writes
back the smallest program that still passes the test.

    python cobreduce.py ./test.sh prog.cbl          # reduce prog.cbl in place
    python cobreduce.py ./test.sh prog.cbl -o min.cbl --jobs 8

The test runs in a fresh temporary directory that holds the candidate under
the original file name (exactly like C-Reduce), so a test script can just say
`cobc -x prog.cbl && ...`.  The original is kept as `prog.cbl.orig` when
reducing in place.

Passes (run round-robin to a fixed point):

    comments      drop comment lines and floating *> comments
    paragraphs    drop a paragraph/section together with every PERFORM/GO TO of it
    statements    delta-debug statement lists at every nesting depth
    collapse      IF -> then/else branch, EVALUATE -> one WHEN body, drop WHEN
                  arms, inline PERFORM loop -> its body, drop ELSE / AT END / ON
                  SIZE ERROR clauses
    data          drop WORKING-STORAGE entries (with subordinates), FD/SD + SELECT
    clauses       drop VALUE / OCCURS / USAGE / SIGN clauses
    pics          simplify PICTURE strings (drop S, V-part, shrink repeat counts)
    literals      shrink string and numeric literals
    rename        rename data items to D1, D2... and paragraphs to P1, P2...
    tokens        delete single tokens and token pairs
    lines         delta-debug raw source lines (structure-agnostic fallback)

Every candidate is re-rendered in fixed format: columns 1-6 blank, area A/B
indentation kept from the original line, nothing past column 72 (long
lines wrap, long literals use '-' continuation lines).

Single file, Python 3 standard library only.
"""

import argparse
import concurrent.futures as cf
import hashlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

__version__ = "0.1.0"

# --------------------------------------------------------------------------
# Lexing (fixed-format COBOL)
# --------------------------------------------------------------------------

LAST_COL = 72  # area B ends here; columns 73-80 are ignored


class Tok:
    """One source token.

    kind  : 'word' | 'num' | 'str' | 'pic' | 'punct' | 'period' | 'comment'
    line  : index of the (physical) line it started on, used to keep the
            original line structure when rendering
    col   : 1-based column of the first character
    gap   : True when whitespace (or a line break) preceded it in the source
    """
    __slots__ = ("text", "kind", "line", "col", "gap")

    def __init__(self, text, kind, line, col, gap):
        self.text, self.kind, self.line, self.col, self.gap = text, kind, line, col, gap

    @property
    def up(self):
        return self.text.upper()

    def __repr__(self):
        return "Tok(%r,%s,%d:%d)" % (self.text, self.kind, self.line, self.col)


class LexError(Exception):
    pass


_NUM_RE = re.compile(r"[+-]?(?:\d+\.\d+|\.\d+|\d+)(?![\w-])")
_WORD_RE = re.compile(r"[A-Za-z0-9_](?:[A-Za-z0-9_-]*[A-Za-z0-9_])?")
_PUNCT_RE = re.compile(r"\*\*|>=|<=|==|[()=<>+\-*/:&,;]")
_STR_START_RE = re.compile(r"(?:[XxNnZzBbGgUu][Xx]?)?(?=[\"'])")


def is_free_format(text):
    return bool(re.search(r">>\s*SOURCE\s+(FORMAT\s+)?(IS\s+)?FREE", text, re.I))


def lex(text):
    """Tokenize fixed-format COBOL into a flat Tok list.

    Handles: sequence area, indicator area ('*', '/', '-' continuation,
    'D' debug lines), floating '*>' comments, PICTURE strings, string
    literals with doubled quotes and continuation, X"..", N"..".
    """
    toks = []
    pending_lit = None  # (tok, quote) of an unterminated literal awaiting '-'
    expect_pic = False
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for li, raw in enumerate(lines):
        raw = raw.expandtabs(8)
        if len(raw) < 7:
            if raw.strip() and pending_lit is None:
                # short line with content in seq area only: ignore
                pass
            continue
        ind = raw[6]
        body = raw[7:LAST_COL]
        if ind in "*/":
            toks.append(Tok(raw[:LAST_COL].rstrip(), "comment", li, 1, True))
            continue
        if ind == "-":
            # continuation line
            stripped = body.lstrip()
            if pending_lit is not None and stripped[:1] in "\"'":
                tok, q = pending_lit
                rest = stripped[1:]
                # find closing quote
                j = 0
                closed = False
                while j < len(rest):
                    if rest[j] == q:
                        if j + 1 < len(rest) and rest[j + 1] == q:
                            j += 2
                            continue
                        closed = True
                        break
                    j += 1
                if closed:
                    tok.text += rest[: j + 1]
                    pending_lit = None
                    after = rest[j + 1:]
                    off = 7 + (len(body) - len(stripped)) + 1 + j + 1
                    _lex_body(after, li, off + 1, toks, False, [False])
                else:
                    tok.text += rest.rstrip("\n")
                continue
            # continued word / number: glue to previous token
            if toks and stripped:
                m = _WORD_RE.match(stripped)
                if m:
                    toks[-1].text += m.group(0)
                    stripped = stripped[m.end():]
                    _lex_body(stripped, li, LAST_COL, toks, True, [False])
                    continue
            _lex_body(body, li, 8, toks, True, [False])
            continue
        if pending_lit is not None:
            # literal ran to column 72 without a continuation line: close it
            tok, q = pending_lit
            tok.text = tok.text.rstrip() + q
            pending_lit = None
        if ind not in " Dd":
            ind = " "
        state = [expect_pic]
        pending_lit = _lex_body(body, li, 8, toks, True, state)
        expect_pic = state[0]
    if pending_lit is not None:
        tok, q = pending_lit
        tok.text += q
    return toks


def _lex_body(s, li, col0, toks, first_gap, state):
    """Lex one line's area A+B text. Returns (tok, quote) if a literal is
    left open at the end of the line (continued on the next line)."""
    i = 0
    n = len(s)
    gap = first_gap
    while i < n:
        c = s[i]
        if c == " ":
            gap = True
            i += 1
            continue
        col = col0 + i
        if s.startswith("*>", i):
            toks.append(Tok(s[i:].rstrip(), "comment", li, col, True))
            return None
        if state[0]:
            # PICTURE character-string: up to whitespace; a trailing '.' or
            # ',' followed by space/EOL is a separator, not part of the PIC.
            j = i
            while j < n and s[j] != " ":
                j += 1
            pic = s[i:j]
            trail = ""
            while pic and pic[-1] in ".,;" and (len(pic) == 1 or True):
                trail = pic[-1] + trail
                pic = pic[:-1]
            if pic.upper() == "IS":
                toks.append(Tok(pic, "word", li, col, gap))
                gap = False
                i += len(pic)
                continue
            toks.append(Tok(pic, "pic", li, col, gap))
            state[0] = False
            gap = False
            i += len(pic)
            continue
        m = _STR_START_RE.match(s, i)
        if m is not None and i + len(m.group(0)) < n and s[i + len(m.group(0))] in "\"'":
            pre = m.group(0)
            q = s[i + len(pre)]
            j = i + len(pre) + 1
            closed = False
            while j < n:
                if s[j] == q:
                    if j + 1 < n and s[j + 1] == q:
                        j += 2
                        continue
                    closed = True
                    break
                j += 1
            if closed:
                toks.append(Tok(s[i:j + 1], "str", li, col, gap))
                gap = False
                i = j + 1
                continue
            t = Tok(s[i:].rstrip("\n"), "str", li, col, gap)
            # keep trailing spaces of an open literal: they are significant
            t.text = s[i:]
            toks.append(t)
            return (t, q)
        if c == ".":
            if i + 1 < n and s[i + 1].isdigit():
                m = _NUM_RE.match(s, i)
                if m:
                    toks.append(Tok(m.group(0), "num", li, col, gap))
                    gap = False
                    i = m.end()
                    continue
            toks.append(Tok(".", "period", li, col, gap))
            gap = False
            i += 1
            continue
        m = _NUM_RE.match(s, i)
        if m and (c.isdigit() or (c in "+-" and (gap or not toks))):
            toks.append(Tok(m.group(0), "num", li, col, gap))
            gap = False
            i = m.end()
            continue
        m = _WORD_RE.match(s, i)
        if m:
            w = m.group(0)
            kind = "num" if w.isdigit() else "word"
            toks.append(Tok(w, kind, li, col, gap))
            if w.upper() in ("PIC", "PICTURE"):
                state[0] = True
            gap = False
            i = m.end()
            continue
        m = _PUNCT_RE.match(s, i)
        if m:
            toks.append(Tok(m.group(0), "punct", li, col, gap))
            gap = False
            i = m.end()
            continue
        # unknown character: keep it as punctuation so nothing is lost
        toks.append(Tok(c, "punct", li, col, gap))
        gap = False
        i += 1
    return None


# --------------------------------------------------------------------------
# Rendering back to fixed format
# --------------------------------------------------------------------------

def render(toks, deleted=frozenset(), repl=None, indents=None):
    """Render tokens (minus `deleted` indices, with `repl` text overrides)
    as fixed-format COBOL that respects columns 7/8/12/72."""
    repl = repl or {}
    out = []
    cur = None        # current output line (list of str pieces)
    cur_len = 0       # current column length (chars, incl. 7 lead)
    cur_src = None    # source line index of current output line
    indent = 8
    prev_idx = None   # index of previous *rendered* token

    def flush():
        nonlocal cur, cur_len
        if cur is not None:
            line = "".join(cur).rstrip()
            if line.strip():
                out.append(line)
        cur, cur_len = None, 0

    def start(col):
        nonlocal cur, cur_len
        flush()
        col = max(8, min(col, 40))
        cur = [" " * (col - 1)]
        cur_len = col - 1

    # Group adjacency (no-gap runs such as  TBL(I)  or  X(1:2)) so wrapping
    # never splits them.
    i = 0
    n = len(toks)
    while i < n:
        if i in deleted:
            i += 1
            continue
        t = toks[i]
        text = repl.get(i, t.text)
        if t.kind == "comment" and t.col == 1:
            flush()
            out.append(text)
            prev_idx = i
            cur_src = None
            i += 1
            continue
        # collect a glued run: following tokens with gap=False whose
        # predecessor in the source is the previous token of the run
        run = [text]
        j = i + 1
        last = i
        while j < n and toks[j].kind != "comment":
            if j in deleted:
                break
            if toks[j].gap or toks[j].line != toks[last].line:
                break
            run.append(repl.get(j, toks[j].text))
            last = j
            j += 1
        piece = "".join(run)
        glued_to_prev = cur is not None and prev_idx is not None and not t.gap and (
            (prev_idx == i - 1 and toks[prev_idx].line == t.line)
            # a separator period/comma/paren stays glued across deletions
            or (t.kind == "period" or t.text in (",", ";", ")")))
        if t.kind == "comment":
            # floating *> comment: keep only the part that fits by column 72
            # (a lone '*' left at column 72 would be a multiply operator)
            if cur is None or t.line != cur_src:
                start(t.col)        # a comment on its own line stays there
                cur_src = t.line
                sep = ""
            else:
                sep = " "
            room = LAST_COL - cur_len - len(sep)
            if room >= 2:
                cur.append(sep + piece[:room])
            cur_len = LAST_COL  # force a new line after a floating comment
            prev_idx = last
            i = j
            continue
        if cur is None or t.line != cur_src and not glued_to_prev:
            # first surviving token of a source line: keep that line's indent
            first_on_line = (indents or {}).get(t.line) or _line_first_col(toks, t.line)
            indent = first_on_line if first_on_line else t.col
            start(indent if indent >= 8 else 8)
            cur_src = t.line
            sep = ""
        else:
            sep = "" if glued_to_prev else " "
        if cur_len + len(sep) + len(piece) > LAST_COL and cur_len > indent:
            # wrap: continuation in area B
            start(max(12, min(indent + 4, 36)))
            sep = ""
        if cur_len + len(sep) + len(piece) > LAST_COL and t.kind == "str":
            tail = _emit_long_literal(out, cur, cur_len, sep, piece)
            # keep the last continuation line open so a following period
            # (or anything else on the same source line) can join it
            cur, cur_len = [tail], len(tail)
            cur_src = toks[last].line
            prev_idx = last
            i = j
            continue
        cur.append(sep + piece)
        cur_len += len(sep) + len(piece)
        prev_idx = last
        i = j
    flush()
    return "\n".join(out) + "\n"


_line_first_cache = {}


def _line_first_col(toks, line):
    key = (id(toks), line)
    v = _line_first_cache.get(key)
    if v is None:
        v = 0
        for t in toks:
            if t.line == line and t.kind != "comment":
                v = t.col
                break
        _line_first_cache[key] = v
    return v


def _emit_long_literal(out, cur, cur_len, sep, lit):
    """Split a literal that does not fit into '-' continuation lines.
    Appends all but the last line to `out` and returns the last one."""
    q_pos = 0
    while lit[q_pos] not in "\"'":
        q_pos += 1
    q = lit[q_pos]
    head = "".join(cur) + sep
    room = LAST_COL - len(head)
    if room < q_pos + 2:
        if head.strip():
            out.append(head.rstrip())
        head = " " * 11
        room = LAST_COL - len(head)
    body = lit[q_pos + 1:-1] if lit.endswith(q) else lit[q_pos + 1:]
    first = lit[:q_pos + 1] + body[: room - q_pos - 1]
    out.append(head + first)
    rest = body[room - q_pos - 1:]
    while True:
        prefix = "      -    " + q
        room = LAST_COL - len(prefix)
        if len(rest) + 1 <= room:
            return prefix + rest + q
        out.append(prefix + rest[:room])
        rest = rest[room:]


# --------------------------------------------------------------------------
# Structure: divisions, paragraphs, statements, data entries
# --------------------------------------------------------------------------

VERBS = set("""
ACCEPT ADD ALLOCATE ALTER CALL CANCEL CLOSE COMMIT COMPUTE CONTINUE DELETE
DISABLE DISPLAY DIVIDE ENABLE ENTRY EVALUATE EXEC EXIT FREE GENERATE GO GOBACK
IF INITIALIZE INITIATE INSPECT INVOKE MERGE MOVE MULTIPLY NEXT OPEN PERFORM
PURGE RAISE READ RECEIVE RELEASE RESUME RETURN REWRITE ROLLBACK SEARCH SEND
SET SORT START STOP STRING SUBTRACT SUPPRESS TERMINATE TRANSFORM UNLOCK
UNSTRING VALIDATE WRITE
""".split())

# imperative-clause headers inside a statement (body follows)
CLAUSE_HEADS = [
    ("ON", "SIZE", "ERROR"), ("SIZE", "ERROR"),
    ("NOT", "ON", "SIZE", "ERROR"), ("NOT", "SIZE", "ERROR"),
    ("AT", "END"), ("NOT", "AT", "END"), ("END",),
    ("AT", "END-OF-PAGE"), ("AT", "EOP"), ("END-OF-PAGE",), ("EOP",),
    ("NOT", "AT", "END-OF-PAGE"), ("NOT", "AT", "EOP"),
    ("INVALID", "KEY"), ("INVALID",), ("NOT", "INVALID", "KEY"), ("NOT", "INVALID"),
    ("ON", "OVERFLOW"), ("OVERFLOW",), ("NOT", "ON", "OVERFLOW"), ("NOT", "OVERFLOW"),
    ("ON", "EXCEPTION"), ("EXCEPTION",), ("NOT", "ON", "EXCEPTION"),
    ("NOT", "EXCEPTION"),
]
CLAUSE_HEADS.sort(key=len, reverse=True)

CODE_KINDS = ("word", "num", "str", "pic", "punct", "period")


class Node:
    """A statement.  `start`/`end` are indices into the code-token list
    (end exclusive, no trailing period).  `bodies` maps a part name to a
    list of child Nodes; `marks` holds token indices of structural keywords
    (ELSE, END-IF, WHEN ...)."""
    __slots__ = ("verb", "start", "end", "parts", "marks", "target")

    def __init__(self, verb, start):
        self.verb = verb
        self.start = start
        self.end = start
        self.parts = []    # list of (label, header_range(a,b), [Node])
        self.marks = {}
        self.target = None  # PERFORM / GO TO target names

    def children(self):
        for _lbl, _hdr, body in self.parts:
            for c in body:
                yield c


class Program:
    """Parsed view of the token stream used by the passes."""

    def __init__(self, text):
        self.text = text
        self.toks = lex(text)
        _line_first_cache.clear()
        # indices of code tokens (comments excluded) for structural parsing
        self.code = [i for i, t in enumerate(self.toks) if t.kind != "comment"]
        self.divisions = {}      # name -> (code_pos start, end)
        self.paragraphs = []     # (name, hdr_start, hdr_end, body_end, is_section)
        self.sentences = []      # (paragraph index, [Node], period code pos or None)
        self.entries = []        # data entries
        self.selects = []        # (name, code_start, code_end_incl_period)
        self.bodies = []         # every statement list: [Node]
        self.para_names = set()
        self.ok = True
        try:
            self._parse()
        except Exception:  # parser is best-effort; passes fall back
            self.ok = False

    # -- helpers ---------------------------------------------------------
    def ct(self, p):
        """code token at code position p"""
        return self.toks[self.code[p]]

    def up(self, p):
        if 0 <= p < len(self.code):
            return self.toks[self.code[p]].up
        return ""

    def tok_range(self, a, b):
        """source-token indices covering code positions [a, b)"""
        if a >= b:
            return set()
        lo, hi = self.code[a], self.code[b - 1]
        return {i for i in range(lo, hi + 1) if self.toks[i].kind != "comment"}

    # -- parse -----------------------------------------------------------
    def _parse(self):
        n = len(self.code)
        # divisions
        marks = []
        for p in range(n - 1):
            if self.up(p + 1) == "DIVISION" and self.ct(p).kind == "word":
                marks.append((self.up(p), p))
        for k, (name, p) in enumerate(marks):
            end = marks[k + 1][1] if k + 1 < len(marks) else n
            self.divisions[name] = (p, end)
        if "DATA" in self.divisions:
            self._parse_data(*self.divisions["DATA"])
        if "ENVIRONMENT" in self.divisions:
            self._parse_env(*self.divisions["ENVIRONMENT"])
        if "PROCEDURE" in self.divisions:
            self._parse_proc(*self.divisions["PROCEDURE"])

    def _after_period(self, p):
        return p == 0 or self.ct(p - 1).kind == "period"

    def _parse_env(self, a, b):
        p = a
        while p < b:
            if self.up(p) == "SELECT" and self._after_period(p):
                q = p + 1
                if self.up(q) == "OPTIONAL":
                    q += 1
                name = self.up(q)
                e = p
                while e < b and self.ct(e).kind != "period":
                    e += 1
                self.selects.append((name, p, min(e + 1, b)))
                p = e + 1
                continue
            p += 1

    def _parse_data(self, a, b):
        p = a
        section = None
        fd = None
        while p < b:
            t = self.ct(p)
            u = t.up
            if self.up(p + 1) == "SECTION" and self._after_period(p):
                section = u
                fd = None
                p += 2
                continue
            if u in ("FD", "SD", "RD") and self._after_period(p):
                e = p
                while e < b and self.ct(e).kind != "period":
                    e += 1
                fd = {"kind": "fd", "name": self.up(p + 1), "start": p,
                      "hdr_end": min(e + 1, b), "end": min(e + 1, b),
                      "level": 0, "names": {self.up(p + 1)}, "section": section,
                      "clauses": []}
                self.entries.append(fd)
                p = e + 1
                continue
            if t.kind == "num" and self._after_period(p) and u.isdigit():
                lvl = int(u)
                e = p
                while e < b and self.ct(e).kind != "period":
                    e += 1
                name = self.up(p + 1) if self.ct(p + 1).kind == "word" else ""
                ent = {"kind": "item", "name": name, "start": p,
                       "hdr_end": min(e + 1, b), "end": min(e + 1, b),
                       "level": lvl, "names": {name} if name and name != "FILLER" else set(),
                       "section": section, "fd": fd, "clauses": self._clauses(p + 2, e)}
                self.entries.append(ent)
                if fd is not None:
                    fd["end"] = ent["end"]
                p = e + 1
                continue
            p += 1
        # subordinate extents: an item covers following items of higher level
        items = [e for e in self.entries if e["kind"] == "item"]
        for k, e in enumerate(items):
            lvl = e["level"]
            if lvl in (66, 77, 88):
                continue
            end = e["end"]
            for f in items[k + 1:]:
                if f["section"] != e["section"]:
                    break
                fl = f["level"]
                if fl in (1, 77) or (fl not in (66, 88) and fl <= lvl):
                    break
                if f.get("fd") is not e.get("fd"):
                    break
                end = f["end"]
                e["names"] |= f["names"]
            e["end"] = end

    def _clauses(self, a, e):
        """Locate removable clauses in a data entry between code pos a..e."""
        out = []
        p = a
        heads = {"VALUE": None, "VALUES": None, "OCCURS": None, "USAGE": None,
                 "COMP": None, "COMP-3": None, "COMP-5": None, "BINARY": None,
                 "PACKED-DECIMAL": None, "COMPUTATIONAL": None,
                 "COMPUTATIONAL-3": None, "DISPLAY": None, "SIGN": None,
                 "JUSTIFIED": None, "JUST": None, "SYNCHRONIZED": None,
                 "SYNC": None, "BLANK": None, "INDEXED": None,
                 "ASCENDING": None, "DESCENDING": None, "GLOBAL": None,
                 "EXTERNAL": None, "REDEFINES": None}
        starts = [q for q in range(a, e) if self.up(q) in heads
                  or self.up(q) in ("PIC", "PICTURE")]
        for k, q in enumerate(starts):
            end = starts[k + 1] if k + 1 < len(starts) else e
            if self.up(q) in ("PIC", "PICTURE"):
                continue
            out.append((self.up(q), q, end))
        return out

    def _parse_proc(self, a, b):
        n = b
        p = a
        # skip "PROCEDURE DIVISION [USING ...] ."
        while p < n and self.ct(p).kind != "period":
            p += 1
        p += 1
        # paragraph headers: word '.' at area A, or word SECTION '.'
        heads = []
        q = p
        while q < n:
            t = self.ct(q)
            if (t.kind in ("word", "num") and self._after_period(q) and t.up not in VERBS
                    and t.up not in ("END", "DECLARATIVES")):
                if self.up(q + 1) == "SECTION" and self.up(q + 2) == ".":
                    heads.append((t.up, q, q + 3, True))
                    q += 3
                    continue
                if q + 1 < n and self.ct(q + 1).kind == "period" and t.col <= 11:
                    heads.append((t.up, q, q + 2, False))
                    q += 2
                    continue
            q += 1
        self.para_names = {h[0] for h in heads}
        # the region before the first header is an unnamed paragraph
        regions = []
        first = heads[0][1] if heads else n
        regions.append((None, p, p, first, False))
        for k, (name, hs, he, sec) in enumerate(heads):
            end = heads[k + 1][1] if k + 1 < len(heads) else n
            regions.append((name, hs, he, end, sec))
        for name, hs, he, end, sec in regions:
            pi = len(self.paragraphs)
            self.paragraphs.append((name, hs, he, end, sec))
            q = he
            while q < end:
                stmts, q = self._parse_seq(q, end, set())
                period = None
                if q < end and self.ct(q).kind == "period":
                    period = q
                    q += 1
                elif q < end:
                    # junk we could not parse: attach to a raw node
                    nd = Node("?", q)
                    while q < end and self.ct(q).kind != "period" and self.up(q) not in VERBS:
                        q += 1
                    nd.end = q
                    stmts.append(nd)
                if stmts or period is not None:
                    self.sentences.append((pi, stmts, period))
                    if stmts:
                        self.bodies.append(stmts)

    def _clause_head(self, p, end):
        for h in CLAUSE_HEADS:
            if all(self.up(p + k) == w for k, w in enumerate(h)) and p + len(h) <= end:
                return len(h)
        return 0

    def _is_stmt_start(self, p):
        u = self.up(p)
        if u not in VERBS:
            return False
        if u == "NEXT":
            return self.up(p + 1) == "SENTENCE"
        return True

    def _parse_seq(self, p, end, stops):
        out = []
        while p < end:
            t = self.ct(p)
            if t.kind == "period":
                break
            if self._is_stmt_start(p):
                nd, p = self._parse_stmt(p, end, stops)
                out.append(nd)
                continue
            break
        return out, p

    def _cond_end(self, p, end, extra=()):
        while p < end:
            if self.ct(p).kind == "period" or self._is_stmt_start(p) or self.up(p) in extra:
                break
            p += 1
        return p

    def _parse_stmt(self, p, end, stops):
        u = self.up(p)
        nd = Node(u, p)
        if u == "IF":
            q = self._cond_end(p + 1, end, ("THEN", "END-IF", "ELSE"))
            hdr = (p, q)
            if self.up(q) == "THEN":
                q += 1
            body, q = self._parse_seq(q, end, stops | {"ELSE", "END-IF"})
            nd.parts.append(("then", hdr, body))
            if self.up(q) == "ELSE":
                nd.marks["else"] = q
                body2, q = self._parse_seq(q + 1, end, stops | {"END-IF"})
                nd.parts.append(("else", (q, q), body2))
            if self.up(q) == "END-IF":
                nd.marks["endif"] = q
                q += 1
            nd.end = q
        elif u == "EVALUATE":
            q = p + 1
            while q < end and self.up(q) != "WHEN" and self.ct(q).kind != "period":
                q += 1
            whens = []
            while self.up(q) == "WHEN":
                ws = q
                q += 1
                # stacked WHENs share a body
                while True:
                    q = self._cond_end(q, end, ("WHEN",))
                    if self.up(q) == "WHEN" and not self._is_stmt_start(q):
                        q += 1
                        continue
                    break
                body, q = self._parse_seq(q, end, stops | {"WHEN", "END-EVALUATE"})
                nd.parts.append(("when", (ws, ws), body))
                whens.append((ws, q))
            nd.marks["whens"] = whens
            if self.up(q) == "END-EVALUATE":
                nd.marks["end"] = q
                q += 1
            nd.end = q
        elif u == "PERFORM":
            nxt = self.up(p + 1)
            if nxt in self.para_names and nxt not in ("UNTIL", "VARYING", "WITH", "TEST"):
                nd.target = [nxt]
                q = p + 2
                if self.up(q) in ("THRU", "THROUGH"):
                    nd.target.append(self.up(q + 1))
                    q += 2
                q = self._cond_end(q, end, ("ELSE", "WHEN") + tuple(
                    w for w in ("END-IF", "END-EVALUATE", "END-PERFORM", "END-READ",
                                "END-SEARCH")))
                nd.end = q
            else:
                q = self._cond_end(p + 1, end, ("END-PERFORM",))
                hdr = (p, q)
                body, q = self._parse_seq(q, end, stops | {"END-PERFORM"})
                nd.parts.append(("loop", hdr, body))
                if self.up(q) == "END-PERFORM":
                    nd.marks["end"] = q
                    q += 1
                nd.end = q
        elif u == "GO":
            q = p + 1
            if self.up(q) == "TO":
                q += 1
            tg = []
            while q < end and self.ct(q).kind == "word" and self.up(q) in self.para_names:
                tg.append(self.up(q))
                q += 1
            nd.target = tg
            q = self._cond_end(q, end, ("ELSE", "WHEN", "END-IF", "END-EVALUATE",
                                        "END-PERFORM"))
            nd.end = q
        elif u == "SEARCH":
            q = self._cond_end(p + 1, end, ("AT", "WHEN", "END-SEARCH"))
            while True:
                if self.up(q) == "AT" and self.up(q + 1) == "END":
                    cs = q
                    body, q = self._parse_seq(q + 2, end, stops | {"WHEN", "END-SEARCH"})
                    nd.parts.append(("clause", (cs, cs + 2), body))
                    continue
                if self.up(q) == "WHEN":
                    ws = q
                    q = self._cond_end(q + 1, end, ())
                    body, q = self._parse_seq(q, end, stops | {"WHEN", "END-SEARCH"})
                    nd.parts.append(("when", (ws, ws), body))
                    continue
                break
            if self.up(q) == "END-SEARCH":
                nd.marks["end"] = q
                q += 1
            nd.end = q
        elif u == "EXIT":
            q = p + 1
            if self.up(q) in ("PERFORM", "PARAGRAPH", "SECTION", "PROGRAM", "FUNCTION",
                              "METHOD"):
                q += 1
                if self.up(q) == "CYCLE":
                    q += 1
            nd.end = q
        elif u == "NEXT":
            nd.end = p + 2
        else:
            endw = "END-" + u
            q = p + 1
            while q < end:
                t = self.ct(q)
                if t.kind == "period" or self._is_stmt_start(q):
                    break
                w = t.up
                if w == endw:
                    nd.marks["end"] = q
                    q += 1
                    break
                if w in stops or (w.startswith("END-") and w != endw):
                    break
                k = self._clause_head(q, end)
                if k and u not in ("PERFORM",):
                    cs = q
                    body, q = self._parse_seq(q + k, end, stops | {endw})
                    nd.parts.append(("clause", (cs, cs + k), body))
                    continue
                q += 1
            nd.end = q
        return nd, nd.end

    # -- queries ----------------------------------------------------------
    def all_nodes(self):
        def walk(nodes):
            for nd in nodes:
                yield nd
                for c in walk(list(nd.children())):
                    yield c
        for _pi, stmts, _per in self.sentences:
            for x in walk(stmts):
                yield x

    def all_bodies(self):
        """Every statement list (top-level sentences and nested bodies),
        outermost first."""
        res = []
        for _pi, stmts, _per in self.sentences:
            res.append(stmts)
        for nd in self.all_nodes():
            for _lbl, _hdr, body in nd.parts:
                if body:
                    res.append(body)
        return res


# --------------------------------------------------------------------------
# Passes: each yields candidate edits as (deleted_tok_set, repl_dict, label)
# --------------------------------------------------------------------------

def _del(prog, a, b):
    return prog.tok_range(a, b)


def pass_comments(prog):
    cms = [i for i, t in enumerate(prog.toks) if t.kind == "comment"]
    if not cms:
        return
    yield set(cms), {}, "all comments"
    for i in cms:
        yield {i}, {}, "comment"


def _refs(prog, names, exclude=()):
    """code positions whose token matches any of `names`"""
    ex = set()
    for a, b in exclude:
        ex.update(range(a, b))
    return [p for p in range(len(prog.code)) if prog.up(p) in names and p not in ex
            and prog.ct(p).kind == "word"]


def pass_paragraphs(prog):
    if not prog.ok:
        return
    # every PERFORM/GO TO node, by target
    nodes = list(prog.all_nodes())
    for name, hs, he, end, sec in reversed(prog.paragraphs):
        if name is None:
            continue
        dele = _del(prog, hs, end)
        for nd in nodes:
            if nd.target and name in nd.target:
                dele |= _del(prog, nd.start, nd.end)
        yield dele, {}, "paragraph %s" % name
    # empty the unnamed leading region / bodies (keeps headers)
    for name, hs, he, end, sec in prog.paragraphs:
        if end - he > 1:
            yield _del(prog, he, end), {}, "body of %s" % (name or "<main>")


def _chunks(seq, label):
    """ddmin-style chunks: halves, quarters, ..., singles"""
    n = len(seq)
    size = n
    seen = set()
    while size >= 1:
        for i in range(0, n, size):
            key = (i, min(n, i + size))
            if key in seen:
                continue
            seen.add(key)
            yield seq[i:i + size]
        if size == 1:
            break
        size = max(1, size // 2)


def pass_statements(prog):
    if not prog.ok:
        return
    for body in prog.all_bodies():
        for chunk in _chunks(body, "stmts"):
            dele = set()
            for nd in chunk:
                dele |= _del(prog, nd.start, nd.end)
            if dele:
                yield dele, {}, "%d statement(s) from %s" % (len(chunk), chunk[0].verb)
    # whole sentences including their period (keeps paragraph headers)
    for pi, stmts, per in prog.sentences:
        if per is not None and stmts:
            yield _del(prog, stmts[0].start, per + 1), {}, "sentence"
    # stray periods: a period with nothing before it in its sentence
    for pi, stmts, per in prog.sentences:
        if per is not None and not stmts:
            yield _del(prog, per, per + 1), {}, "empty sentence"


def pass_collapse(prog):
    if not prog.ok:
        return
    for nd in prog.all_nodes():
        whole = _del(prog, nd.start, nd.end)
        for lbl, hdr, body in nd.parts:
            if body:
                keep = _del(prog, body[0].start, body[-1].end)
                yield whole - keep, {}, "%s -> %s body" % (nd.verb, lbl)
        if nd.verb == "IF" and "else" in nd.marks:
            then = nd.parts[0][2]
            els = nd.parts[1][2] if len(nd.parts) > 1 else []
            a = nd.marks["else"]
            b = (els[-1].end if els else a + 1)
            yield _del(prog, a, b), {}, "drop ELSE"
        if nd.verb == "EVALUATE":
            whens = nd.marks.get("whens", [])
            if len(whens) > 1:
                for ws, we in whens:
                    yield _del(prog, ws, we), {}, "drop WHEN"
        if nd.verb not in ("IF", "EVALUATE", "PERFORM"):
            for lbl, hdr, body in nd.parts:
                if lbl == "clause":
                    b = body[-1].end if body else hdr[1]
                    yield _del(prog, hdr[0], b), {}, "drop %s clause" % nd.verb
        if nd.verb == "PERFORM" and nd.parts:
            # PERFORM n TIMES -> PERFORM 1 TIMES ; shrink UNTIL bounds left to literals pass
            pass


def pass_data(prog):
    if not prog.ok:
        return
    proc = prog.divisions.get("PROCEDURE", (len(prog.code), len(prog.code)))
    ents = prog.entries
    # largest first (group items before their children)
    order = sorted(range(len(ents)), key=lambda k: -(ents[k]["end"] - ents[k]["start"]))
    for k in order:
        e = ents[k]
        names = set(e["names"])
        dele = _del(prog, e["start"], e["end"])
        if e["kind"] == "fd":
            for nm, s, t in prog.selects:
                if nm == e["name"]:
                    dele |= _del(prog, s, t)
        # quick filter: skip if names are referenced outside the entry itself
        if names:
            refs = _refs(prog, names, exclude=[(e["start"], e["end"])])
            refs = [r for r in refs if not any(s <= r < t for nm, s, t in prog.selects
                                                if nm in names)]
            if refs:
                continue
        yield dele, {}, "data %s" % (e["name"] or "entry")


def pass_clauses(prog):
    if not prog.ok:
        return
    for e in prog.entries:
        for name, a, b in e.get("clauses", []):
            yield _del(prog, a, b), {}, "%s clause of %s" % (name, e["name"])


_PIC_REP = re.compile(r"([A-Za-z9])\((\d+)\)")


def _pic_variants(pic):
    """Simpler PICTURE strings, most aggressive first."""
    u = pic.upper()
    out = []
    numeric = bool(re.fullmatch(r"S?[9P()\d]*(V[9P()\d]*)?", u)) and "9" in u
    edited = not numeric and not re.fullmatch(r"[XA()\d]+", u)
    if edited:
        out += ["9", "X"]          # an edited picture -> plain numeric/alnum
    if numeric:
        out.append("9")
    if u.startswith("S"):
        out.append(pic[1:])
    if "V" in u:
        out.append(pic[:u.index("V")])
    for m in _PIC_REP.finditer(pic):
        n = int(m.group(2))
        for nn in (1, n // 2):
            if 1 <= nn < n:
                out.append(pic[:m.start()] + "%s(%d)" % (m.group(1), nn) + pic[m.end():])
    m = re.search(r"9{2,}|X{2,}|A{2,}", u)
    if m:
        out.append(pic[:m.start()] + pic[m.start()] + pic[m.end():])
    res = []
    for o in out:
        if o and o.upper() != u and o not in res:
            res.append(o)
    return res


def pass_pics(prog):
    for i, t in enumerate(prog.toks):
        if t.kind == "pic":
            for v in _pic_variants(t.text):
                yield set(), {i: v}, "PIC %s -> %s" % (t.text, v)


def _lit_variants(t):
    """Smaller / plainer versions of a string or numeric literal."""
    s = t.text
    out = []
    if t.kind == "str":
        q_pos = 0
        while s[q_pos] not in "\"'":
            q_pos += 1
        pre, q = s[:q_pos], s[q_pos]
        inner = s[q_pos + 1:-1] if s.endswith(q) and len(s) > q_pos + 1 else s[q_pos + 1:]
        if pre.upper().startswith(("X", "B", "Z")):   # hex/boolean/zero-terminated
            return []
        if len(inner) > 1:
            out += [inner[:1], inner[: len(inner) // 2], inner[1:], inner[:-1]]
        if inner != "A" and inner.strip():
            out.append("A")         # canonical one-character literal
        out = [pre + q + x + q for x in out]
        return [o for o in dict.fromkeys(out) if o != s and
                (len(o) < len(s) or o.endswith("A" + q))]
    if t.kind == "num":
        sign = s[0] if s[0] in "+-" else ""
        body = s[len(sign):]
        if sign:
            out.append(body)
        if "." in body:
            ip, fp = body.split(".", 1)
            out.append(sign + (ip or "0"))
            if len(fp) > 1:
                out.append(sign + ip + "." + fp[:1])
        else:
            if body not in ("0", "1"):
                out += [sign + "0", sign + "1"]
            if len(body) > 1:
                out.append(sign + body[: len(body) // 2])
                out.append(sign + (body[1:].lstrip("0") or "0"))
        return [o for o in dict.fromkeys(out) if o and o != s]
    return []


def pass_literals(prog):
    if not prog.ok:
        return
    # don't touch level numbers or division/section structure
    level_pos = {e["start"] for e in prog.entries}
    code_index = {ci: p for p, ci in enumerate(prog.code)}
    for i, t in enumerate(prog.toks):
        if t.kind not in ("str", "num"):
            continue
        p = code_index.get(i)
        if p in level_pos:
            continue
        prev = prog.up(p - 1) if p is not None else ""
        if prev in ("PROGRAM-ID", "ASSIGN", "TO") and t.kind == "str" and \
                prog.up(p - 2) in ("ASSIGN", "SELECT") or prev == "ASSIGN":
            continue
        for v in _lit_variants(t):
            yield set(), {i: v}, "literal %s -> %s" % (t.text, v)


def pass_rename(prog):
    if not prog.ok:
        return
    used = {t.up for t in prog.toks if t.kind == "word"}
    data_names = []
    for e in prog.entries:
        nm = e["name"]
        if nm and nm != "FILLER" and nm not in data_names:
            data_names.append(nm)
    for e in prog.entries:
        for nm in sorted(e["names"]):
            if nm not in data_names:
                data_names.append(nm)
    paras = [p[0] for p in prog.paragraphs if p[0]]
    plan = {}
    old_names = set(data_names) | set(paras)
    taken = used - old_names
    for prefix, names in (("D", data_names), ("P", paras)):
        k = 1
        for nm in names:
            while "%s%d" % (prefix, k) in taken:
                k += 1
            new = "%s%d" % (prefix, k)
            k += 1
            if new != nm:
                plan[nm] = new
    if not plan:
        return
    # file names inside ASSIGN literals are untouched (strings are skipped)
    def mk(names):
        repl = {}
        for i, t in enumerate(prog.toks):
            if t.kind == "word" and t.up in names:
                repl[i] = names[t.up]
        return repl
    yield set(), mk(plan), "rename all (%d names)" % len(plan)
    for nm, new in plan.items():
        if new not in used:
            yield set(), mk({nm: new}), "rename %s -> %s" % (nm, new)


def pass_tokens(prog):
    idx = [i for i, t in enumerate(prog.toks) if t.kind != "comment"]
    if len(idx) > 4000:
        return
    for w in (2, 1):
        for k in range(len(idx) - w + 1):
            yield set(idx[k:k + w]), {}, "%d token(s)" % w


PASSES = [
    ("comments", pass_comments),
    ("paragraphs", pass_paragraphs),
    ("statements", pass_statements),
    ("collapse", pass_collapse),
    ("data", pass_data),
    ("clauses", pass_clauses),
    ("pics", pass_pics),
    ("literals", pass_literals),
    ("rename", pass_rename),
    ("tokens", pass_tokens),
]


def line_candidates(text):
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    for chunk in _chunks(list(range(len(lines))), "lines"):
        cs = set(chunk)
        yield "\n".join(l for k, l in enumerate(lines) if k not in cs) + "\n", \
            "%d line(s) at %d" % (len(chunk), chunk[0] + 1)


# --------------------------------------------------------------------------
# Cosmetic: re-indent a reduced program by its structure
# --------------------------------------------------------------------------

def tidy(text):
    """Re-indent: headers in area A, statements at column 12 + 4 per nesting
    level, continuation lines 4 further.  Purely cosmetic; the driver keeps
    it only if the test still passes."""
    prog = Program(text)
    if not prog.ok:
        return text
    toks = prog.toks
    first_tok = {}
    for i, t in enumerate(toks):
        if t.kind != "comment" and t.line not in first_tok:
            first_tok[t.line] = i
    want = {}

    def put(code_pos, col):
        if code_pos is None or code_pos >= len(prog.code):
            return
        i = prog.code[code_pos]
        if first_tok.get(toks[i].line) == i:
            want.setdefault(toks[i].line, col)

    def walk(nodes, depth):
        for nd in nodes:
            col = 12 + 4 * depth
            put(nd.start, col)
            for k in ("else", "endif", "end"):
                if k in nd.marks:
                    put(nd.marks[k], col)
            for lbl, hdr, body in nd.parts:
                if lbl == "when":
                    put(hdr[0], col + 4)
                    walk(body, depth + 2)
                elif lbl == "clause":
                    put(hdr[0], col + 4)
                    walk(body, depth + 2)
                else:
                    walk(body, depth + 1)

    for name, (a, b) in prog.divisions.items():
        put(a, 8)
    for e in prog.entries:
        lvl = e["level"]
        put(e["start"], 8 if e["kind"] == "fd" or lvl in (1, 77, 66) else 12)
    for p in range(len(prog.code) - 1):
        if prog.up(p + 1) == "SECTION" and prog._after_period(p):
            put(p, 8)
    for name, hs, he, end, sec in prog.paragraphs:
        if name:
            put(hs, 8)
    for name, a, b in prog.selects:
        put(a, 12)
    for pi, stmts, per in prog.sentences:
        walk(stmts, 0)
        if per is not None:
            put(per, 12)
    # lines nobody claimed: inside PROCEDURE they are continuations
    proc_start = prog.divisions.get("PROCEDURE", (None,))[0]
    proc_line = toks[prog.code[proc_start]].line if proc_start is not None else 10 ** 9
    last = 12
    for line in sorted(first_tok):
        if line in want:
            last = want[line]
        elif line > proc_line:
            want[line] = min(last + 4, 36)
    # ID-division paragraphs (PROGRAM-ID. ...) and anything else: area A
    for line, i in first_tok.items():
        if line not in want and line <= proc_line:
            want[line] = 8
    return render(toks, frozenset(), {}, want)


# --------------------------------------------------------------------------
# Test runner
# --------------------------------------------------------------------------

class Tester:
    def __init__(self, test, filename, timeout, jobs, keep_tmp=False, verbose=0):
        self.test = os.path.abspath(test)
        self.filename = filename
        self.timeout = timeout
        self.jobs = max(1, jobs)
        self.cache = {}
        self.runs = 0
        self.keep_tmp = keep_tmp
        self.verbose = verbose
        self.root = tempfile.mkdtemp(prefix="cobreduce-")
        self.seq = 0

    def close(self):
        if not self.keep_tmp:
            shutil.rmtree(self.root, ignore_errors=True)

    def _run_one(self, text):
        self.seq += 1
        d = os.path.join(self.root, "t%d" % self.seq)
        os.mkdir(d)
        with open(os.path.join(d, self.filename), "w", newline="\n") as f:
            f.write(text)
        cmd = [self.test]
        if self.test.endswith(".py"):
            cmd = [sys.executable, self.test]
        try:
            p = subprocess.Popen(cmd, cwd=d, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL,
                                 start_new_session=(os.name != "nt"))
            try:
                rc = p.wait(timeout=self.timeout)
            except subprocess.TimeoutExpired:
                _kill_tree(p)
                rc = -1
        finally:
            if not self.keep_tmp:
                shutil.rmtree(d, ignore_errors=True)
        return rc == 0

    def interesting(self, text):
        return self.first_interesting([text]) == 0

    def first_interesting(self, texts):
        """Index of the first interesting text, or None.  Tests up to
        `jobs` uncached candidates in parallel."""
        keys = [hashlib.sha1(t.encode("utf-8", "surrogateescape")).hexdigest()
                for t in texts]
        todo = [k for k, h in enumerate(keys) if h not in self.cache]
        if todo:
            # keep order: anything before the first cached-True is relevant
            if len(todo) == 1 or self.jobs == 1:
                for k in todo:
                    self.runs += 1
                    self.cache[keys[k]] = self._run_one(texts[k])
                    if self.cache[keys[k]]:
                        break
            else:
                with cf.ThreadPoolExecutor(self.jobs) as ex:
                    futs = {k: ex.submit(self._run_one, texts[k]) for k in todo}
                    for k in todo:
                        self.cache[keys[k]] = futs[k].result()
                        self.runs += 1
        for k, h in enumerate(keys):
            if self.cache.get(h):
                return k
        return None


def _kill_tree(p):
    try:
        if os.name != "nt":
            os.killpg(p.pid, signal.SIGKILL)
        else:
            p.kill()
    except Exception:
        pass
    try:
        p.wait(timeout=5)
    except Exception:
        pass


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------

def count_lines(text):
    return sum(1 for l in text.split("\n") if l.strip())


def candidates_for(pname, fn, text):
    """Yield (candidate_text, label) for one pass over `text`."""
    if pname == "lines":
        for c in line_candidates(text):
            yield c
        return
    prog = Program(text)
    seen = set()
    for dele, repl, label in fn(prog):
        if not dele and not repl:
            continue
        cand = render(prog.toks, frozenset(dele), repl)
        if cand == text or cand in seen:
            continue
        seen.add(cand)
        yield cand, label


def run_pass(pname, fn, text, tester, log):
    """Apply one pass to a local fixed point.  Returns new text."""
    changed = True
    skip = 0
    while changed:
        changed = False
        batch = []
        gen = candidates_for(pname, fn, text)
        # resume roughly where we left off: earlier candidates already failed
        for _ in range(skip):
            if next(gen, None) is None:
                break
        idx = skip
        for cand, label in gen:
            if len(cand) >= len(text) and pname not in ("rename", "literals", "pics"):
                idx += 1
                continue
            batch.append((cand, label, idx))
            idx += 1
            if len(batch) >= tester.jobs:
                k = tester.first_interesting([c for c, _, _ in batch])
                if k is not None:
                    text = batch[k][0]
                    skip = batch[k][2]
                    log(pname, batch[k][1], text)
                    changed = True
                    break
                batch = []
        if not changed and batch:
            k = tester.first_interesting([c for c, _, _ in batch])
            if k is not None:
                text = batch[k][0]
                skip = batch[k][2]
                log(pname, batch[k][1], text)
                changed = True
    return text


def reduce(text, tester, passes, log, max_rounds=50, structural=True):
    """Run all passes round-robin until a whole round changes nothing.

    When the re-rendered source is not interesting (`structural` False) only
    the raw line pass runs, and re-rendering is retried after every round:
    the line that made rendering matter is often gone by then."""
    for rnd in range(1, max_rounds + 1):
        before = text
        if not structural:
            norm = render(lex(text))
            if norm == text or tester.interesting(norm):
                text, structural = norm, True
                log("render", "structural passes enabled", text)
        for pname, fn in passes:
            if not structural and pname != "lines":
                continue
            text = run_pass(pname, fn, text, tester, log)
        if text == before:
            break
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="cobreduce",
        description="Reduce a COBOL program while an interestingness test keeps passing.")
    ap.add_argument("test", help="interestingness test (executable; exit 0 = interesting). "
                    "Runs in a temp dir holding the candidate under the original file name.")
    ap.add_argument("source", help="COBOL source file (fixed format)")
    ap.add_argument("-o", "--output", help="write result here instead of reducing in place")
    ap.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 1,
                    help="parallel test runs (default: CPU count)")
    ap.add_argument("--timeout", type=float, default=120,
                    help="seconds before a test run counts as not interesting")
    ap.add_argument("--passes", default=",".join(p for p, _ in PASSES) + ",lines",
                    help="comma-separated pass list (default: all)")
    ap.add_argument("--no-rename", action="store_true", help="skip the rename pass")
    ap.add_argument("--no-tidy", dest="tidy", action="store_false",
                    help="don't re-indent the result")
    ap.add_argument("--keep-tmp", action="store_true", help="keep temp test dirs")
    ap.add_argument("-q", "--quiet", action="store_true")
    ap.add_argument("--version", action="version", version="cobreduce " + __version__)
    a = ap.parse_args(argv)

    with open(a.source, encoding="utf-8", errors="surrogateescape") as f:
        original = f.read()
    if is_free_format(original):
        print("cobreduce: free-format source detected; only the 'lines' pass "
              "will run", file=sys.stderr)
        a.passes = "lines"

    table = dict(PASSES)
    table["lines"] = None
    names = [p.strip() for p in a.passes.split(",") if p.strip()]
    if a.no_rename:
        names = [p for p in names if p != "rename"]
    for p in names:
        if p not in table:
            ap.error("unknown pass %r (known: %s)" % (p, ", ".join(table)))
    passes = [(p, table[p]) for p in names]

    if not os.access(a.test, os.X_OK) and not a.test.endswith(".py"):
        ap.error("test %s is not executable (chmod +x it)" % a.test)

    tester = Tester(a.test, os.path.basename(a.source), a.timeout, a.jobs, a.keep_tmp)
    t0 = time.time()

    def say(msg):
        if not a.quiet:
            print(msg, file=sys.stderr, flush=True)

    def log(pname, label, text):
        say("  [%-10s] %-40s -> %4d lines, %6d bytes" % (
            pname, label[:40], count_lines(text), len(text)))

    try:
        say("cobreduce %s: %s (%d lines)  test=%s  jobs=%d" % (
            __version__, a.source, count_lines(original), a.test, tester.jobs))
        if not tester.interesting(original):
            print("cobreduce: the original file is not interesting "
                  "(test exits non-zero) -- nothing to do", file=sys.stderr)
            return 2
        text = original
        structural = any(p != "lines" for p, _ in passes)
        if structural:
            norm = render(lex(original))
            if norm != original:
                if tester.interesting(norm):
                    text = norm
                else:
                    say("note: re-rendered source is not interesting; starting with "
                        "the line pass and retrying after each round")
                    structural = False
                    if not any(p == "lines" for p, _ in passes):
                        passes = passes + [("lines", None)]
        text = reduce(text, tester, passes, log, structural=structural)
        if a.tidy:
            pretty = tidy(text)
            if pretty != text and tester.interesting(pretty):
                text = pretty
        if not tester.interesting(text):  # paranoia
            print("cobreduce: internal error: result not interesting", file=sys.stderr)
            return 3
        if a.output:
            out = a.output
        else:
            shutil.copyfile(a.source, a.source + ".orig")
            out = a.source
        with open(out, "w", newline="\n", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)
        say("done: %d -> %d lines, %d -> %d bytes  (%d test runs, %.1fs)  -> %s" % (
            count_lines(original), count_lines(text), len(original), len(text),
            tester.runs, time.time() - t0, out))
        return 0
    except KeyboardInterrupt:
        print("\ncobreduce: interrupted", file=sys.stderr)
        return 130
    finally:
        tester.close()


if __name__ == "__main__":
    sys.exit(main())
