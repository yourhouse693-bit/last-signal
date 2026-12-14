![Git Casecheck — Catch filename collisions before checkout](docs/cover.svg)

# Last Signal · Git Casecheck

[![Tests on Linux, macOS and Windows](https://github.com/yourhouse693-bit/last-signal/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/yourhouse693-bit/last-signal/actions/workflows/test.yml)

A pull request adds `Art/hero.png`. The project already tracks `Art/Hero.png`.
Git can store both files, but a case-insensitive checkout can put them in
the same location. **Git Casecheck flags the pair before you merge.**

Run a single Python script on your Git index or a local revision. If the
project already has collisions, compare against a base revision to flag
only new or expanded groups.

[Quick start](#quick-start) · [Pull requests](#pull-requests) · [Reproduce a check](#reproduce-a-check) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

## Quick start

Use Python 3.8+ and Git 2.30+. No Python packages or API keys are needed.
Copy [pathcheck.py](pathcheck.py) into your project. For HTML reports,
also copy [casecheck_html.py](casecheck_html.py) alongside it.

```sh
python3 pathcheck.py                    # Git index, including staged changes
python3 pathcheck.py --tree HEAD        # last commit
python3 pathcheck.py --base HEAD        # new conflicts in the index
python3 pathcheck.py --tree HEAD --base origin/main --json
```

On Windows use `py -3` in place of `python3`. Revisions must exist locally.
You can also run the script by absolute path inside another working tree.

### See a review without touching a repository

```sh
python3 pathcheck.py --demo
python3 pathcheck.py --demo --html > review.html
```

Open `review.html` locally. The report highlights the letters that differ
and folds existing conflicts into a separate section. Neither command
reads your repository. Both intentionally exit with code 1.

```text
Case conflict: 'Art/Hero.png' / 'Art/hero.png'
Case conflict: 'Audio' / 'audio'
2 new conflict(s) in 8 tracked path(s)
1 existing group(s) skipped
```

| Change compared with the base | Result |
| --- | --- |
| A new `hero.png` next to `Hero.png` | Fail |
| New file collision inside an existing `Art` and `art` pair | Fail |
| A third spelling added to a known pair | Fail |
| An existing group is unchanged or shrinks | Pass |
| A case-only rename leaves a single spelling | Pass |

## Pull requests

Save the following as `.github/workflows/paths.yml` in a project containing
`pathcheck.py`. The default GitHub pull request checkout is a test merge.
Its first parent is the base branch, so two levels of history are enough.

```yaml
name: Path review
on: pull_request
permissions:
  contents: read
jobs:
  paths:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 2
          persist-credentials: false
      - run: python3 pathcheck.py --tree HEAD --base HEAD^1 --markdown >> "$GITHUB_STEP_SUMMARY"
```

The check writes a GitHub job summary. It never posts a comment. If you
check out the feature branch directly, supply the fetched base revision
instead of `HEAD^1`.

| Output | Purpose |
| --- | --- |
| Default | Read the flagged groups in a terminal |
| `--markdown` | Show up to 20 groups in a job summary |
| `--html` | Open a self-contained, script-free report offline |
| `--json` | Read `paths`, `conflicts` and, with `--base`, `existing` |

Exit codes are **0** for a pass, **1** for reportable conflicts and
**2** for a Git or argument error. Reports include path names. Check
them before sharing a report from a private repository.

## Reproduce a check

The [Godot demo projects snapshot](https://github.com/godotengine/godot-demo-projects/tree/64e8cd6dd1495acf1dfa1461d632b9b18abeab0e)
is a public test fixture. We checked its file and submodule names, then
added a single path to an in-memory copy of that list.

| Input | Paths | Conflicts |
| --- | ---: | --- |
| Original snapshot | 4,104 | None |
| Copy with `readme.md` added | 4,105 | `README.md` and `readme.md` |

Run from this directory. Only the download uses the network. The script
rejects a truncated tree and checks both results. No game assets are needed.

```sh
curl -fsSL 'https://api.github.com/repos/godotengine/godot-demo-projects/git/trees/64e8cd6dd1495acf1dfa1461d632b9b18abeab0e?recursive=1' -o tree.json
python3 examples/godot_snapshot.py < tree.json
```

## Fix a conflict

On a case-sensitive filesystem inspect both paths, rename distinct assets
with `git mv`, and update references. Run the default check before committing.
For a directory conflict, settle on one spelling first, then recheck its
children.

## Scope

The detector compares full paths using Unicode case folding and NFC
normalization. A group can contain files, directories or both. The check
reads Git path names and never opens asset contents or renames anything.
It does not inspect untracked files, submodule contents, references in source
code or Windows reserved names. Filesystem rules differ, so use the result
as a review aid. A clean report cannot guarantee checkout compatibility.
