"""docs/CLI-STANDARD.md: --fail-on (new values and the old ones as aliases), errors, help, no-arguments, legacy flag.

Local files only; the tool has no network code."""
import json
import os
import shutil
import tempfile
import unittest

import contract_support as cs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "schema_diff.py")
PROG = "json-schema-diff"


def cli(*args, **env):
    return cs.run_cli(TOOL, args, env=env or None)


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def doc(self, name, schema):
        path = os.path.join(self.tmp, name)
        with open(path, "w") as f:
            json.dump(schema, f)
        return path

    def pair(self, kind):
        """(old, new) files whose only findings are of one kind: breaking, compatible, info or none."""
        base = {"type": "object", "properties": {"a": {"type": "string"}}}
        new = {
            "breaking": dict(base, required=["a"]),
            "compatible": {"type": "object", "properties": {"a": {"type": "string"}, "b": {"type": "string"}}},
            "info": {"type": "object", "properties": {"a": {"type": "string", "format": "email"}}},
            "none": base,
        }[kind]
        return self.doc("old.json", base), self.doc("new-%s.json" % kind, new)


class TestFailOn(Files):
    # kind of the only finding -> exit code per --fail-on value. The old values (breaking, compatible, never and
    # --fail-on-breaking) give exactly the codes 1.4.0 gave (tests/test_contract.py::test_exit_codes pins the same table).
    TABLE = {
        "breaking": {"high": 1, "medium": 1, "low": 1, "never": 0, "breaking": 1, "compatible": 1},
        "compatible": {"high": 0, "medium": 1, "low": 1, "never": 0, "breaking": 0, "compatible": 1},
        "info": {"high": 0, "medium": 0, "low": 1, "never": 0, "breaking": 0, "compatible": 0},
        "none": {"high": 0, "medium": 0, "low": 0, "never": 0, "breaking": 0, "compatible": 0},
    }

    def test_every_value_for_every_kind_of_finding(self):
        for kind, expect in sorted(self.TABLE.items()):
            old, new = self.pair(kind)
            for value, code in sorted(expect.items()):
                rc, out, err = cli(old, new, "--fail-on", value)
                self.assertEqual(rc, code, (kind, value, out, err))

    def test_default_is_high_which_is_the_old_breaking(self):
        for kind, expect in self.TABLE.items():
            old, new = self.pair(kind)
            self.assertEqual(cli(old, new)[0], expect["breaking"], kind)

    def test_old_flag_fail_on_breaking_keeps_its_exit_codes(self):
        for kind, expect in self.TABLE.items():
            old, new = self.pair(kind)
            self.assertEqual(cli(old, new, "--fail-on-breaking")[0], expect["breaking"], kind)
            # 1.x: it gates on BREAKING even with --fail-on never, and does not narrow --fail-on compatible
            self.assertEqual(cli(old, new, "--fail-on", "never", "--fail-on-breaking")[0], expect["breaking"], kind)
            self.assertEqual(cli(old, new, "--fail-on", "compatible", "--fail-on-breaking")[0],
                             expect["compatible"], kind)

    def test_the_old_flag_is_hidden_from_the_options_but_documented(self):
        out = cli("--help")[1]
        options = out.split("Examples:")[0]
        self.assertNotIn("--fail-on-breaking", options)
        self.assertIn("--fail-on-breaking still works", " ".join(out.split()))

    def test_wrong_value_is_suggested(self):
        old, new = self.pair("none")
        rc, out, err = cli(old, new, "--fail-on", "hgh")
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("did you mean 'high'", err)
        self.assertIn("%s: error:" % PROG, err)

    def test_json_exit_code_follows_the_gate(self):
        old, new = self.pair("compatible")
        for value, code in (("medium", 1), ("compatible", 1), ("high", 0)):
            rc, out, err = cli("--json", old, new, "--fail-on", value)
            self.assertEqual((rc, json.loads(out)["exit_code"]), (code, code), value)


class TestStandardBehaviour(Files):
    def test_no_arguments_print_help_on_stderr_and_exit_2(self):
        rc, out, err = cli()
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("usage: %s" % PROG, err)
        self.assertIn("Exit codes:", err)

    def test_one_argument_is_a_missing_argument_error_with_help(self):
        old, _ = self.pair("none")
        rc, out, err = cli(old)
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("missing required argument: new_schema", err)

    def test_typo_in_a_flag_is_suggested(self):
        old, new = self.pair("none")
        rc, out, err = cli(old, new, "--markdwon")
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("did you mean --markdown", err)

    def test_abbreviations_are_refused(self):
        old, new = self.pair("none")
        rc, out, err = cli(old, new, "--fail", "never")
        self.assertEqual(rc, 2)
        self.assertIn("unknown option --fail", err)

    def test_help_is_at_most_80_columns_even_on_a_wide_terminal(self):
        rc, out, err = cli("--help", COLUMNS="200", NO_COLOR="1")
        self.assertEqual(rc, 0)
        self.assertLessEqual(max(len(l) for l in out.splitlines()), 80)
        for group in ("Target:", "Output:", "Failing:", "Examples:", "Exit codes:"):
            self.assertIn(group, out)
        self.assertNotIn("Network:", out)  # offline tool: no --timeout
        self.assertEqual(sum(1 for l in out.splitlines() if l.startswith("  $ ")), 4)
        self.assertIn("breaking (= high)", out)

    def test_errors_use_the_one_style(self):
        old, _ = self.pair("none")
        bad = self.doc("bad.json", {})
        with open(bad, "w") as f:
            f.write("{not json")
        for args in ((old, bad), (old, os.path.join(self.tmp, "missing.json"))):
            rc, out, err = cli(*args)
            self.assertEqual((rc, out), (2, ""))
            self.assertEqual(len(err.strip().splitlines()), 1, err)
            self.assertTrue(err.startswith("%s: error: " % PROG), err)
            self.assertTrue(err.rstrip().endswith(")"), err)
            self.assertNotIn("exit 2 (legacy", err)  # no network, nothing legacy

    def test_unexpected_error_is_one_line_exit_3(self):
        old, new = self.pair("none")
        rc, out, err = cli(old, new, ERRANT_SELFTEST_CRASH="1")
        self.assertEqual((rc, out), (3, ""))
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertTrue(err.startswith("%s: error: unexpected RuntimeError" % PROG), err)
        self.assertNotIn("Traceback", err)

    def test_no_timeout_option_because_nothing_is_fetched(self):
        old, new = self.pair("none")
        self.assertEqual(cli(old, new, "--timeout", "5")[0], 2)

    def test_download_name_is_the_command_name_in_the_readme(self):
        with open(os.path.join(ROOT, "README.md")) as f:
            readme = f.read()
        self.assertIn("https://errant.solutions/downloads/json-schema-diff.py", readme)
        self.assertNotIn("downloads/schema_diff.py", readme)


if __name__ == "__main__":
    unittest.main()
