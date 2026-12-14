"""Find filename collisions in a Git index or tree before checkout."""
import argparse
import json
import subprocess
import sys
import unicodedata


def key(name):
    return unicodedata.normalize('NFC', name.casefold())


def collisions(paths):
    """Compare full paths, including files nested under aliased directories."""
    groups = {}
    files = set(paths)
    for path in files:
        while path:
            group = groups.setdefault(key(path), set())
            if path in group:  # Its ancestors have already been visited.
                break
            group.add(path)
            path = path.rpartition('/')[0]

    results = []
    for names in groups.values():
        if len(names) < 2:
            continue
        # Art/UI and art/UI already share a reported parent. Report the
        # children too if they are files or have different spellings.
        if not files.isdisjoint(names) or len({p.rpartition('/')[2] for p in names}) > 1:
            results.append(sorted(names))
    return sorted(results)


def compare(paths, baseline=None):
    """An existing group can shrink without failing the check."""
    groups = collisions(paths)
    if baseline is None:
        return {'paths': len(paths), 'conflicts': groups}
    previous = {key(group[0]): set(group) for group in collisions(baseline)}
    introduced, existing = [], []
    for group in groups:
        known = previous.get(key(group[0]), set())
        (existing if known.issuperset(group) else introduced).append(group)
    return {'paths': len(paths), 'conflicts': introduced, 'existing': existing}


def tracked_paths(tree):
    if tree is None:
        cmd = ['git', 'ls-files', '--full-name', '-z', ':/']
    else:
        oid = subprocess.check_output([
            'git', 'rev-parse', '--verify', '--end-of-options', tree + '^{tree}'
        ]).strip().decode('ascii')
        cmd = ['git', 'ls-tree', '-r', '-z', '--full-tree', '--name-only', oid]
    raw = subprocess.check_output(cmd)
    return sorted({name.decode('utf-8', 'surrogateescape') for name in raw.split(b'\0') if name})


def demo():
    """Simulated review. No disk access or Git configuration required."""
    base = ['Art/Hero.png', 'Audio/intro.ogg', 'Scenes/menu.tscn',
            'UI/Start.svg', 'UI/start.svg', 'README.md']
    return compare(base + ['Art/hero.png', 'audio/theme.ogg'], base)


def markdown(report):
    """Keep arbitrary path names inside indented code blocks in a job summary."""
    conflicts = report['conflicts']
    label = 'New conflicts' if 'existing' in report else 'Conflicts'
    lines = ['## Git Casecheck', '',
             f"**{label}** {len(conflicts)} · **Tracked paths** {report['paths']}"]
    if 'existing' in report:
        lines[-1] += f" · **Existing groups** {len(report['existing'])}"
    if conflicts:
        lines.extend(['', 'Check the following spellings on a case-sensitive filesystem.', ''])
        # Bound the summary for large trees. JSON always contains every group.
        for group in conflicts[:20]:
            for path in group[:6]:
                name = repr(path)
                lines.append('    ' + (name if len(name) <= 512 else name[:509] + '...'))
            if len(group) > 6:
                lines.append(f'    ... and {len(group) - 6} more')
            lines.append('')
        if len(conflicts) > 20:
            lines.append('Only the first 20 groups are shown. Use `--json` for the full list.')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', metavar='REV', help='check a Git revision instead of the index')
    parser.add_argument('--base', metavar='REV', help='fail only on new or expanded conflicts')
    parser.add_argument('--demo', action='store_true', help='run an example without Git (exit 1)')
    output = parser.add_mutually_exclusive_group()
    output.add_argument('--json', action='store_true', help='print JSON')
    output.add_argument('--markdown', action='store_true', help='print a GitHub job summary')
    output.add_argument('--html', action='store_true', help='print an offline report (requires casecheck_html.py)')
    args = parser.parse_args()
    if args.demo and (args.base is not None or args.tree is not None):
        parser.error('--demo cannot be combined with --base or --tree')
    try:
        if args.demo:
            report = demo()
        else:
            report = compare(tracked_paths(args.tree),
                             tracked_paths(args.base) if args.base is not None else None)
    except OSError as error:
        print(error, file=sys.stderr)
        return 2
    except subprocess.CalledProcessError:
        return 2

    if args.json:
        print(json.dumps(report))
    elif args.markdown:
        print(markdown(report))
    elif args.html:
        try:
            from casecheck_html import render
        except ImportError:
            parser.error('place casecheck_html.py beside pathcheck.py to use --html')
        print(render(report, example=args.demo))
    else:
        for names in report['conflicts']:
            print('Case conflict:', ' / '.join(map(repr, names)))
        label = 'new conflict(s)' if 'existing' in report else 'conflict(s)'
        print(f"{len(report['conflicts'])} {label} in {report['paths']} tracked path(s)")
        if 'existing' in report:
            print(f"{len(report['existing'])} existing group(s) skipped")
    return int(bool(report['conflicts']))


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    sys.exit(main())
