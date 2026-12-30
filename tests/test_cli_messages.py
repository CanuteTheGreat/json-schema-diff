"""The words of json-schema-diff's own parser (the shared parser's are in test_errant_parser.py): the description,
groups, and every option's help and default, plus the wiring of _main (root path, JSON layout). In process, no network."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import schema_diff as sd  # noqa: E402


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = sd.main(argv)
        except SystemExit as e:
            rc = e.code
    return rc, out.getvalue(), err.getvalue()


def write(obj):
    fd, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump(obj, f)
    return path


class TestParser(unittest.TestCase):
    def setUp(self):
        self.ap = sd.build_parser()
        self.by = {a.dest: a for a in self.ap._actions}

    def test_description_and_groups(self):
        self.assertEqual(self.ap.description, "Compare two JSON Schema or OpenAPI files and report breaking changes.")
        self.assertEqual([g.title for g in self.ap._action_groups][2:], ["Target", "Output", "Failing"])

    def test_help_texts(self):
        want = {
            "old_schema": "path to the previous/baseline JSON Schema or OpenAPI (JSON) file",
            "new_schema": "path to the new/candidate JSON Schema or OpenAPI (JSON) file",
            "json": "print one JSON document instead of text",
            "markdown": "print a Markdown changelog section",
            "quiet_info": "leave informational findings out of the text output",
            "quiet": "print nothing on stdout; the exit code (and errors on stderr) are the result",
            "fail_on": "exit 1 when a change is at or above this severity; never = always exit 0 for findings "
                       "(default high). Also accepted: breaking (= high), compatible (= medium).",
        }
        for dest, text in want.items():
            self.assertEqual(self.by[dest].help, text, dest)

    def test_defaults_and_flags(self):
        d = self.ap.parse_args(["a", "b"])
        self.assertEqual((d.fail_on, d.json, d.markdown, d.quiet_info, d.quiet), ("high", False, False, False, False))
        self.assertEqual(self.by["quiet"].option_strings, ["-q", "--quiet"])


class TestMain(unittest.TestCase):
    def test_unreadable_file(self):
        missing = os.path.join(tempfile.mkdtemp(), "nope.json")
        rc, out, err = run([missing, missing])
        self.assertEqual((rc, out), (2, ""))
        self.assertTrue(err.startswith("json-schema-diff: error: "), err)
        self.assertTrue(err.endswith(" (check that both files exist, can be read and hold valid JSON)\n"), err)

    def test_one_openapi_one_schema(self):
        api = write({"openapi": "3.0.0", "info": {"title": "t", "version": "1"}, "paths": {}})
        plain = write({"type": "object"})
        rc, out, err = run([api, plain])
        self.assertEqual((rc, out), (2, ""))
        self.assertEqual(err, "json-schema-diff: error: one file is an OpenAPI/Swagger spec and the other a plain JSON "
                              "Schema (compare two specs or two schemas)\n")

    def test_json_layout_and_paths(self):
        old = write({"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]})
        new = write({"type": "object", "properties": {"a": {"type": "integer"}}, "required": ["a"]})
        rc, out, err = run([old, new, "--json"])
        self.assertEqual((rc, err), (1, ""))
        doc = json.loads(out)
        self.assertEqual(doc["mode"], "schema")
        self.assertEqual(out, json.dumps(doc, indent=2) + "\n")
        self.assertEqual([x["path"] for x in doc["breaking"]], ["a"])
        self.assertEqual(doc["summary"]["breaking"], len(doc["breaking"]))

    def test_a_change_at_the_root_is_reported_at_dollar(self):
        rc, out, err = run([write({"type": "string"}), write({"type": "integer"}), "--json"])
        self.assertEqual((rc, err), (1, ""))
        self.assertEqual([x["path"] for x in json.loads(out)["breaking"]], ["$"])


if __name__ == "__main__":
    unittest.main()
