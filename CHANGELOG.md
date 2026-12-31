# Changelog

All notable changes. Versions are git tags; each tag has a Forgejo release with checksums.

## 1.5.1 - 2026-12-30

- Published on PyPI as `errant-json-schema-diff` (`pipx install errant-json-schema-diff`). Only the distribution name changes: the command, the module, the repository and the download name stay `json-schema-diff`. No change of behaviour.
- The licence text names Errant Solutions as the copyright holder, like the other tools.

## 1.5.0 - 2026-12-29

- Errant CLI standard (docs/CLI-STANDARD.md in the Errant Solutions web repo): the same help layout (Target, Output, Failing, Examples, Exit codes, at most 80 columns), `did you mean` hints for a mistyped option or value, no abbreviated options (`--fail` is an error), and every error as `json-schema-diff: error: <what> (<what to do>)` (it was `error: <what>`).
- `--fail-on` takes `high|medium|low|never` (default `high`). The old values stay as aliases with the same exit codes: `breaking` = `high`, `compatible` = `medium`. `low` is new: it also fails on informational findings. `--fail-on-breaking` still works (hidden from the option list, named in `--help` under Failing).
- Running with no arguments prints the help on stderr and exits 2 (it was a usage error with the short usage line); a single file argument now also prints the help.
- An unexpected error is one `error:` line, exit 3.
- The download name is the command name: `json-schema-diff.py` (the repository file is still `schema_diff.py`).

## 1.4.0 - 2026-11-23

- Shared CLI contract across the Errant Solutions tools ([docs/CLI-CONTRACT.md](docs/CLI-CONTRACT.md)): exit 0 clean, 1 findings, 2 usage/input error, 3 unexpected runtime error (an uncaught exception used to be a traceback with exit 1). Exit codes this tool already documented for other cases are kept and marked legacy in the README.
- New `--quiet` / `-q`: no stdout, exit code only (errors stay on stderr).
- `--json` now carries `schema_version` (1), `tool` and `exit_code` next to the existing keys (nothing removed or renamed).
- The JSON Schema of the `--json` output is in `schema/`; contract tests (exit codes, JSON against the schema, quiet, stderr) run on every push, and the push trigger now covers every branch.

## 1.3.1 - 2026-10-28

- `--fail-on-breaking` (the 1.x flag) is now listed in `--help` as a documented alias for the default gate; behaviour unchanged.

## 1.3.0 - 2026-10-18

- **`$ref`s to other local files** (`common.json#/$defs/Id`, `./schemas/user.json`, refs between those files,
  loops included): they're resolved relative to the file that contains them, so a schema or OpenAPI spec split
  across files is compared as a whole and a change in a shared file is reported where it's used. A missing
  referenced file exits 2. Remote `http(s)://` refs are still never fetched (the tool stays offline).

## 1.2.2 - 2026-10-17

- Swagger 2.0: renaming the `in: body` parameter (its name never goes over the wire) is no longer reported as a
  "new parameter" -- with `required: true` it was a false BREAKING "new required parameter". Request bodies are
  compared as bodies, as before.
- Tests: contract suite pinning every OpenAPI 3 / Swagger 2 operation-level finding, oneOf/anyOf/allOf variant
  pairing (by `$ref`, title, const, discriminator, type) and the text/Markdown/JSON outputs and exit codes.

## 1.2.1 - 2026-10-17

- `minimum`/`exclusiveMinimum` and `maximum`/`exclusiveMaximum` are judged together: `exclusiveMinimum: 0` -> `minimum: 0` is a relaxation (was reported BREAKING as "minimum newly added"), and a rewrite with the same effect is info.
- Tests: oracle-based accuracy suite (~30 edits x request/response/undo, judged by `jsonschema` against a document pool), mutation testing (nightly), claims ledger.

## 1.2.0 - 2026-10-16

- **OpenAPI 3.x and Swagger 2.0 input**: paths, operations, parameters, request bodies and responses are compared,
  with request schemas judged from the client's side and response schemas from the consumer's side.
- **`oneOf`/`anyOf`/`allOf`/`not`**, `const`, `nullable`, `dependentRequired`/`dependencies`, exclusive bounds and
  min/maxProperties; composition variants are paired by `$ref` name, title, const or type so changes inside
  them are reported.
- `--markdown` changelog output.
- **Exit codes now follow the shared convention:** BREAKING changes exit 1 by default (`--fail-on`, default
  `breaking`; `never` for report-only). 1.x exited 0 unless `--fail-on-breaking` was given.
- MIT license and pay-what-you-want sections in the README.
- Installable as a package: `pipx install git+https://git.canutethegreat.com/CanuteTheGreat/json-schema-diff.git`
  puts a `json-schema-diff` command on PATH (pyproject.toml, MIT license metadata).
- `--version` flag.
- Exit codes follow the shared convention: 0 = clean, 1 = findings at/above the gate, 2 = error or bad usage.
- Every tag now publishes a Forgejo release with this changelog, the wheel, the sdist and SHA256SUMS.
- CI installs the package with pip in a clean venv and checks `--version`/`--help` on every push.

## 1.1.0 - 2026-10-16

- Follow local $refs (incl. recursive), integer->number is a widening, type added/removed, optional-field removal from closed objects is breaking, '$' root path; add CI tests validated with jsonschema
- Add MIT license

## 1.0.0 - 2026-09-17

- First public release.
