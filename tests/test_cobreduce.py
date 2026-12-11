"""Tests for cobreduce.  Standard library only:  python -m unittest -v

Tests that need GnuCOBOL (cobc) or the cobol2rust toolchain skip themselves
when those tools are missing.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import cobreduce as cr  # noqa: E402
import cobdiff  # noqa: E402

SAMPLE = os.path.join(HERE, "data", "sample.cbl")
COBC = shutil.which(os.environ.get("COBC", "cobc"))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def code_words(text):
    """The program's tokens, ignoring layout and comments."""
    return [t.text.upper() for t in cr.lex(text) if t.kind != "comment"]


def run_cobol(path, workdir):
    exe = os.path.join(workdir, "a.out")
    subprocess.run([COBC, "-x", "-o", exe, path], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return subprocess.run([exe], check=True, stdout=subprocess.PIPE,
                          universal_newlines=True).stdout


class LexRender(unittest.TestCase):
    def setUp(self):
        self.text = read(SAMPLE)

    def test_render_keeps_every_token(self):
        out = cr.render(cr.lex(self.text))
        self.assertEqual(code_words(out), code_words(self.text))

    def test_render_is_idempotent(self):
        once = cr.render(cr.lex(self.text))
        self.assertEqual(cr.render(cr.lex(once)), once)

    def test_fixed_format_columns(self):
        out = cr.render(cr.lex(self.text))
        for line in out.splitlines():
            self.assertLessEqual(len(line), 72, line)
            self.assertTrue(line[:6].strip() == "", line)
            if len(line) > 6 and line[6] not in " *-/D":
                self.fail("bad indicator column: %r" % line)

    def test_long_literal_is_continued(self):
        toks = cr.lex(self.text)
        lit = [t.text for t in toks if t.kind == "str" and "CONTINUATION" in t.text]
        self.assertEqual(len(lit), 1)
        self.assertIn("ENOUGH", lit[0])     # continuation joined while lexing
        out = cr.render(toks)
        self.assertIn('      -    "', out)
        # the period after the literal joins its last line
        cont = [l for l in out.splitlines() if l.startswith("      -")]
        self.assertTrue(cont[-1].endswith('".'), cont[-1])

    def test_floating_comment_stays_after_code(self):
        out = cr.render(cr.lex(self.text))
        self.assertIn('DISPLAY "SIX" *> the expected arm', out)

    def test_deleted_clause_keeps_period_glued(self):
        toks = cr.lex("       01 A PIC X VALUE \"Y\".\n")
        drop = {i for i, t in enumerate(toks) if t.text in ("VALUE", '"Y"')}
        self.assertEqual(cr.render(toks, drop), "       01 A PIC X.\n")

    def test_pic_with_trailing_period(self):
        toks = cr.lex("       01 A PIC 9(4)V99.\n")
        self.assertEqual([t.kind for t in toks][-2:], ["pic", "period"])
        self.assertEqual(toks[-2].text, "9(4)V99")

    def test_sequence_area_and_col73_ignored(self):
        line = "000100 01 A PIC X." + " " * 54 + "IGNORED\n"
        self.assertEqual(code_words(line), ["01", "A", "PIC", "X", "."])

    def test_free_format_detected(self):
        self.assertTrue(cr.is_free_format(">>SOURCE FORMAT IS FREE\nDISPLAY 1.\n"))
        self.assertFalse(cr.is_free_format(self.text))


class Structure(unittest.TestCase):
    def setUp(self):
        self.prog = cr.Program(read(SAMPLE))

    def test_parses(self):
        self.assertTrue(self.prog.ok)

    def test_paragraphs(self):
        names = [p[0] for p in self.prog.paragraphs if p[0]]
        self.assertEqual(names, ["MAIN-PARA", "INIT-PARA"])

    def test_statement_tree(self):
        verbs = [n.verb for n in self.prog.all_nodes()]
        for v in ("PERFORM", "IF", "EVALUATE", "COMPUTE", "SET", "STOP", "DISPLAY"):
            self.assertIn(v, verbs)
        ifs = [n for n in self.prog.all_nodes() if n.verb == "IF"]
        self.assertTrue(any("else" in n.marks for n in ifs))

    def test_every_pass_yields_candidates(self):
        text = cr.render(cr.lex(read(SAMPLE)))
        for name, fn in cr.PASSES:
            cands = list(cr.candidates_for(name, fn, text))
            self.assertTrue(cands, "pass %s produced nothing" % name)


class Variants(unittest.TestCase):
    def test_pics(self):
        self.assertIn("9", cr._pic_variants("S9(7)V99"))
        self.assertIn("9(7)V99", cr._pic_variants("S9(7)V99"))
        self.assertIn("S9(7)", cr._pic_variants("S9(7)V99"))
        self.assertIn("X(1)", cr._pic_variants("X(20)"))
        self.assertNotIn("9", cr._pic_variants("9"))
        self.assertEqual(cr._pic_variants("Z,ZZ9.99-")[:2], ["9", "X"])

    def test_literals(self):
        tok = cr.lex('       DISPLAY "HELLO".\n')[1]
        vs = cr._lit_variants(tok)
        self.assertIn('"H"', vs)
        dec = cr.lex("       MOVE 123.45 TO A.\n")[1]
        self.assertIn("123", cr._lit_variants(dec))
        num = cr.lex("       MOVE 123 TO A.\n")[1]
        self.assertIn("0", cr._lit_variants(num))


class GrepReduction(unittest.TestCase):
    """End to end without any COBOL toolchain: the 'bug' is a Python check
    on the text, so this runs everywhere (including CI on Windows)."""

    def test_reduces_to_the_interesting_statement(self):
        test = textwrap.dedent('''\
            import sys
            sys.path.insert(0, %r)
            import cobreduce as cr
            text = open("prog.cbl").read()
            prog = cr.Program(text)
            # still a parseable program, still prints the marker, and the
            # marker statement still sits inside an IF
            ok = prog.ok and '"BUG HERE "' in text and any(
                n.verb == "IF" and '"BUG HERE "' in cr.render(prog.toks[n.start:n.end])
                for n in prog.all_nodes())
            sys.exit(0 if ok else 1)
            ''') % ROOT
        with tempfile.TemporaryDirectory() as d:
            tpath = os.path.join(d, "test.py")
            with open(tpath, "w") as f:
                f.write(test)
            src = os.path.join(d, "prog.cbl")
            shutil.copy(SAMPLE, src)
            rc = cr.main([tpath, src, "-j", "2", "-q"])
            self.assertEqual(rc, 0)
            out = read(src)
            self.assertTrue(os.path.exists(src + ".orig"))
        before = cr.count_lines(read(SAMPLE))
        after = cr.count_lines(out)
        self.assertLess(after, before // 3, out)
        self.assertIn('"BUG HERE "', out)
        self.assertNotIn("INIT-PARA", out)
        self.assertNotIn("EVALUATE", out)

    def test_uninteresting_original_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            tpath = os.path.join(d, "test.py")
            with open(tpath, "w") as f:
                f.write("import sys; sys.exit(1)\n")
            src = os.path.join(d, "prog.cbl")
            shutil.copy(SAMPLE, src)
            self.assertEqual(cr.main([tpath, src, "-q"]), 2)
            self.assertEqual(read(src), read(SAMPLE))


@unittest.skipUnless(COBC, "GnuCOBOL (cobc) not installed")
class WithGnuCOBOL(unittest.TestCase):
    def test_render_and_tidy_run_the_same(self):
        text = read(SAMPLE)
        with tempfile.TemporaryDirectory() as d:
            paths = {}
            for name, body in (("orig", text), ("render", cr.render(cr.lex(text))),
                               ("tidy", cr.tidy(cr.render(cr.lex(text))))):
                paths[name] = os.path.join(d, name + ".cbl")
                with open(paths[name], "w") as f:
                    f.write(body)
            want = run_cobol(paths["orig"], d)
            self.assertIn("BUG HERE", want)
            self.assertEqual(run_cobol(paths["render"], d), want)
            self.assertEqual(run_cobol(paths["tidy"], d), want)


class CobdiffHelpers(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(cobdiff.shape("+0001234.50 TOTAL"), "+9.9 A")

    def test_first_diff(self):
        k, x, y = cobdiff.first_diff(["A", "B 1"], ["A", "B 2"])
        self.assertEqual((k, x, y), (1, "B 1", "B 2"))
        self.assertIsNone(cobdiff.first_diff(["A"], ["A"]))


if __name__ == "__main__":
    unittest.main()
