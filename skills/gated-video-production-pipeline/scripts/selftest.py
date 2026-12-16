#!/usr/bin/env python3
"""Self-test for gate_state.py. Run: python selftest.py     prints SELFTEST OK n/n."""

import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate_state  # noqa: E402



class GateStateTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.state = os.path.join(self.folder, "ep.json")
        self.cli("init", self.state)

    def cli(self, *argv):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = gate_state.main(list(argv))
        self.last = out.getvalue() + err.getvalue()
        return code

    def file(self, name, text="x"):
        path = os.path.join(self.folder, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def pass_step(self, step):
        self.assertEqual(self.cli("start", self.state, step), 0, self.last)
        path = self.file(step + ".md", step)
        self.assertEqual(self.cli("submit", self.state, step, "--output", path), 0, self.last)
        self.assertEqual(self.cli("approve", self.state, step, "--note", "ok"), 0, self.last)
        return path

    def status_of(self, step):
        return gate_state.load(self.state)["steps"][step]["status"]

    def test_cannot_skip_a_gate(self):
        for command in ("start", "check"):
            self.assertEqual(self.cli(command, self.state, "A2"), 3, self.last)
        self.cli("start", self.state, "A1")
        self.cli("submit", self.state, "A1", "--output", self.file("card.md"))
        self.assertEqual(self.cli("start", self.state, "A2"), 3, "submitted is not approved")

    def test_approve_needs_submission_and_words(self):
        self.assertEqual(self.cli("approve", self.state, "A1", "--note", "ok"), 3)
        self.cli("start", self.state, "A1")
        self.assertEqual(self.cli("approve", self.state, "A1", "--note", "ok"), 3)
        self.cli("submit", self.state, "A1", "--output", self.file("card.md"))
        self.assertEqual(self.cli("approve", self.state, "A1"), 2)
        self.assertEqual(self.cli("approve", self.state, "A1", "--note", "  "), 2)
        self.assertEqual(self.status_of("A1"), "submitted")

    def test_submit_needs_start_and_real_file(self):
        self.assertEqual(self.cli("submit", self.state, "A1", "--output", self.file("a.md")), 3)
        self.cli("start", self.state, "A1")
        self.assertEqual(self.cli("submit", self.state, "A1"), 2)
        self.assertEqual(self.cli("submit", self.state, "A1", "--output", os.path.join(self.folder, "no")), 2)

    def test_edited_file_blocks_the_next_step(self):
        card = self.pass_step("A1")
        self.assertEqual(self.cli("check", self.state, "A2"), 0)
        self.file("A1.md", "edited after approval")
        self.assertEqual(self.cli("start", self.state, "A2"), 3)
        self.cli("status", self.state)
        self.assertIn("FILE CHANGED", self.last)
        os.remove(card)
        self.assertEqual(self.cli("check", self.state, "A2"), 3)

    def test_edit_between_submit_and_approve_is_refused(self):
        self.cli("start", self.state, "A1")
        path = self.file("card.md")
        self.cli("submit", self.state, "A1", "--output", path)
        self.file("card.md", "different")
        self.assertEqual(self.cli("approve", self.state, "A1", "--note", "ok"), 3)

    def test_reject_resets_later_steps(self):
        for step in ("A1", "A2", "A3"):
            self.pass_step(step)
        self.assertEqual(self.cli("reject", self.state, "A1", "--note", "new angle"), 0)
        self.assertEqual([self.status_of(s) for s in ("A1", "A2", "A3")], ["started", "pending", "pending"])
        self.assertEqual(self.cli("check", self.state, "A2"), 3)

    def test_full_run(self):
        for step in gate_state.IDS:
            self.pass_step(step)
        self.cli("status", self.state)
        self.assertEqual(self.last.count("approved"), len(gate_state.IDS))

    def test_file_errors(self):
        self.assertEqual(self.cli("init", self.state), 2, "init must not overwrite")
        self.assertEqual(self.cli("start", self.state, "Z9"), 2)
        self.assertEqual(self.cli("status", os.path.join(self.folder, "missing.json")), 2)
        self.assertEqual(self.cli("status", self.file("broken.json", "{not json")), 2)
        self.assertEqual(self.cli("status", self.file("empty.json", "{}")), 2)

    def test_reject_and_restart_rules(self):
        self.assertEqual(self.cli("reject", self.state, "A1", "--note", "x"), 3, "nothing to reject")
        self.pass_step("A1")
        self.assertEqual(self.cli("start", self.state, "A1"), 3, "approved steps reopen only by reject")
        self.assertEqual(self.cli("reject", self.state, "A1"), 2, "reject needs a reason")
        self.assertEqual(self.status_of("A1"), "approved")

    def test_new_version_resets_later_steps(self):
        self.pass_step("A1")
        self.pass_step("A2")
        self.assertEqual(self.cli("submit", self.state, "A1", "--output", self.file("card2.md")), 0, self.last)
        self.assertEqual([self.status_of("A1"), self.status_of("A2")], ["submitted", "pending"])


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(GateStateTest)
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=0).run(suite)
    total = result.testsRun
    passed = total - len(result.failures) - len(result.errors)
    print("SELFTEST %s %d/%d" % ("OK" if result.wasSuccessful() else "FAIL", passed, total))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    if sys.argv[1:]:
        print(__doc__)
        sys.exit(0 if sys.argv[1] in ("-h", "--help") else 2)
    sys.exit(main())
