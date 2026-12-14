# Contributing to Git Casecheck

## Report a mismatch

Include the operating system, Git version, Python version, command and
expected result. Show the smallest path list that reproduces the problem.
For a comparison, include both the old and new lists. Substitute fictional
names for private paths.

## Run the checks

```sh
python3 -m unittest -v
python3 pathcheck.py --tree HEAD --json
```

The integration tests build temporary Git indexes. This lets you test
case-only collisions on a case-insensitive filesystem. Tests require no
network connection. The optional snapshot example in the README is separate.

## Submit a change

Add a regression test for a new matching rule. Include a nearby example
that should pass. Preserve the existing exit codes and document any changes
to the JSON fields. For changes to the report, inspect the output of
`python3 pathcheck.py --demo --html > review.html` in a browser. The demo
contains conflicts, so exit code 1 is expected.
