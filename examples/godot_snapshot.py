"""Read a GitHub Trees response from stdin and check a controlled change."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pathcheck import compare


def main():
    data = json.load(sys.stdin)
    if data['truncated']:
        raise SystemExit('The tree is incomplete.')
    paths = [item['path'] for item in data['tree'] if item['type'] != 'tree']
    if len(paths) != 4104 or 'README.md' not in paths:
        raise SystemExit('Check the snapshot revision in README.md.')
    original = compare(paths)
    modified = compare(paths + ['readme.md'], paths)
    print(json.dumps({'original': original, 'with_extra_path': modified}, indent=2))
    if original['conflicts'] or modified['conflicts'] != [['README.md', 'readme.md']]:
        raise SystemExit('The result differs from the reference run.')


if __name__ == '__main__':
    main()
