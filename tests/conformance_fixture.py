#!/usr/bin/env python3
"""Fixtures for ci/conformance.py (docs/CLI-STANDARD.md E8): prints one JSON line with the cases, then waits for stdin to close.
Local files only: this tool does not touch the network."""
import json
import os
import sys

work = sys.argv[1]
os.makedirs(work, exist_ok=True)


def write(name, doc):
    path = os.path.join(work, name)
    with open(path, "w") as f:
        json.dump(doc, f)
    return path


old = write("old.json", {"type": "object", "properties": {"a": {"type": "string"}}})
breaking = write("new-breaking.json", {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]})
cases = {
    "clean": {"args": [old, old]},
    "findings": {"args": [old, breaking]},
    "bad_input": {"args": [old, os.path.join(work, "does-not-exist.json")]},
}
print(json.dumps({"cases": cases}), flush=True)
sys.stdin.read()
