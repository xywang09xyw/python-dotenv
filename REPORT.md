# EC602 Track 1 — Choosing where python-dotenv starts its search

Xuanyang Wang · Individual project · [python-dotenv issue #494](https://github.com/theskumar/python-dotenv/issues/494)

## Problem and result

A script that manages several projects can know which project it is working on
without knowing where that project keeps its `.env`. Suppose the script runs
from a directory with its own `.env`, while the service it is inspecting keeps
another one in `project/.env`. Before this change, passing `project/src` as
the starting directory raised a `TypeError`. The caller could change the
process's working directory temporarily, but that would also change how other
relative paths in the process are resolved.

In this fork, `find_dotenv(dir=Path("project/src"))` checks `project/src`
first, then `project`, then each parent up to the filesystem root. In the
example it returns the absolute path to `project/.env` and leaves the working
directory alone. The checkpoint test creates both files, so returning the
script's own configuration would fail the assertion.

## Two design decisions

1. **Give the starting directory its own keyword.** The first positional
   argument already names the file to look for, and the next two control
   error handling and the use of the working directory. Adding a keyword-only
   `dir` preserves all three positions. A caller can ask for a custom filename
   and a starting directory together. An explicit directory takes priority
   even with `usecwd=True`. Omitting `dir` or passing `None` follows the
   existing rules for scripts, interactive sessions and debuggers. Only the
   choice of starting directory changes. The existing upward search still
   chooses the nearest match. [Implementation](src/dotenv/main.py)

2. **Distinguish an invalid starting directory from an unsuccessful search.**
   The existing directory walker accepts a regular file and starts from its
   parent. For the new public argument, accepting a typo such as
   `dir="settings.toml"` could silently load a nearby project's configuration.
   The implementation checks the supplied path before walking. A missing
   starting directory raises `FileNotFoundError`, and a regular file raises
   `NotADirectoryError` with the offending path. For a valid directory with no
   matching configuration, the function returns an empty string by default
   and raises an `OSError` when `raise_error_if_not_found=True`.

## Verification

| Revision and check                                            | Observed result                                                                                                                                                  |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Original suite on my machine at the checkpoint, Python 3.14.4 | 291 passed, 1 skipped                                                                                                                                            |
| Checkpoint regression on that same machine                    | 1 failed with an unexpected `dir` keyword                                                                                                                        |
| Final tests specific to this change                           | 10 passed                                                                                                                                                        |
| Final full suite on Linux, Python 3.12.16 and 3.14.4          | 301 passed, 1 skipped on each                                                                                                                                    |
| Project lint and type checks                                  | Ruff lint and format passed. Mypy passed for all six configured Python targets, 3.10 through 3.15.                                                               |
| Packaging and documentation                                   | The source manifest matched Git. The wheel installed in a fresh environment and selected the expected service configuration. The MkDocs site built successfully. |

The explicit-directory cases exercise strings and `Path` objects with both
relative and absolute paths, a custom filename, a leading `~`, two competing
configuration files, and invalid input. The full suite includes the original
tests of caller and interactive lookup. On Linux the skipped test covers
Windows command lookup. The 32 warnings are from the existing Click test
fixture and also appeared at the checkpoint. [Checkpoint](CHECKPOINT.md) · [Regression tests](tests/test_find_dotenv_start_dir.py)

These commands repeat the checks from the root of a fresh clone on Linux or WSL.

```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt -e .
python -m pytest -q tests/test_find_dotenv_start_dir.py
python -m pytest -q
tox -e lint,manifest
python -m build --wheel
```

## Individual contribution and AI use

I chose issue #494, set up the fork, built the original wheel, and ran the
original suite and failing regression in my own environment. Those results
are preserved in the checkpoint. I used ChatGPT to help draft the proposal and
the reproduction test. For the final change, Codex drafted the implementation,
extended the tests, updated the usage documentation and changelog, and ran the
final checks recorded above.

One Codex draft passed the starting path straight to the existing walker.
Eight focused cases passed, but two failed. The file-input test showed that
passing `settings.toml` let the search continue in its parent. The
missing-directory test exposed a generic `OSError`. Those results led to the
explicit directory check in the final version. Both tests now pass.
