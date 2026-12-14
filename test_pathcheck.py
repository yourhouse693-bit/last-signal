import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pathcheck import collisions


class Paths(unittest.TestCase):
    def test_file(self):
        self.assertEqual(collisions(['a/A.png', 'a/a.png']), [['a/A.png', 'a/a.png']])

    def test_directory_once(self):
        self.assertEqual(collisions(['Art/a', 'art/b', 'Art/c', 'art/d']), [['Art', 'art']])

    def test_separate(self):
        self.assertEqual(collisions(['a/icon', 'b/Icon', 'a/icon']), [])

    def test_unicode(self):
        self.assertEqual(collisions(['Ёж', 'ёж']), [['Ёж', 'ёж']])

    def test_unicode_normalization(self):
        self.assertEqual(collisions(['é', 'e\u0301']), [['e\u0301', 'é']])

    def test_file_directory(self):
        self.assertEqual(collisions(['Art', 'art/logo']), [['Art', 'art']])


class GitIndex(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git('init', '-q')
        self.git('config', 'core.ignorecase', 'false')

    def check(self, *args, cwd=None):
        script = Path(__file__).resolve().with_name('pathcheck.py')
        return subprocess.run([sys.executable, str(script), *args], cwd=cwd or self.root,
                              capture_output=True, encoding="utf-8")

    def git(self, *args, data=b''):
        return subprocess.check_output(['git', *args], cwd=self.root, input=data).strip().decode()

    def add(self, name):
        # Create index entries without relying on the host filesystem's case rules.
        oid = self.git('hash-object', '-w', '--stdin')
        self.git('update-index', '--add', '--cacheinfo', '100644', oid, name)

    def test_outside_repository(self):
        with tempfile.TemporaryDirectory() as external:
            self.assertEqual(self.check(cwd=external).returncode, 2)

    def test_index_from_subdirectory(self):
        self.add('Hero icon.png')
        self.assertEqual(self.check().returncode, 0)
        self.add('hero icon.png')
        nested = self.root / 'nested'
        nested.mkdir()
        result = self.check(cwd=nested)
        self.assertEqual(result.returncode, 1)
        self.assertIn("'Hero icon.png' / 'hero icon.png'", result.stdout)

    def test_revision_independent_of_index(self):
        self.add('Textures/a')
        clean = self.git('write-tree')
        self.add('textures/b')
        self.assertEqual(self.check('--tree', clean).returncode, 0)
        tree = self.git('write-tree')
        result = self.check('--json', '--tree', tree)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), {'paths': 2, 'conflicts': [['Textures', 'textures']]})
        self.assertEqual(self.git('write-tree'), tree)

    def test_missing_revision(self):
        result = self.check('--tree', 'missing', '--json')
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)

    def test_untracked_files_ignored(self):
        (self.root / 'ignored.txt').touch()
        result = self.check('--json')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {'paths': 0, 'conflicts': []})

    def test_newlines_in_paths(self):
        # Git for Windows rejects line feeds in index entries. A repository
        # can still contain these names in a tree created on another OS.
        blob = self.git('hash-object', '-w', '--stdin')
        entries = ''.join(f'100644 blob {blob}\t{name}\0' for name in ['a\nb.txt', 'a\nB.txt'])
        tree = self.git('mktree', '-z', data=entries.encode())
        result = self.check('--json', '--tree', tree)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)['conflicts'], [['a\nB.txt', 'a\nb.txt']])

    def test_base_allows_existing_group(self):
        self.add('Icon')
        self.add('icon')
        base = self.git('write-tree')
        self.add('docs/readme')
        result = self.check('--json', '--base', base)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout),
                         {'paths': 3, 'conflicts': [], 'existing': [['Icon', 'icon']]})

    def test_conflict_inside_existing_directory_pair(self):
        self.add('Art/a')
        self.add('art/b')
        base = self.git('write-tree')
        self.add('art/A')
        tree = self.git('write-tree')
        self.git('read-tree', base)
        result = self.check('--json', '--base', base, '--tree', tree)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)['conflicts'], [['Art/a', 'art/A']])
        self.assertEqual(self.git('write-tree'), base)

    def test_bad_base(self):
        self.assertEqual(self.check('--base', 'not-here').returncode, 2)

    def test_demo(self):
        with tempfile.TemporaryDirectory() as external:
            result = self.check('--demo', '--json', cwd=external)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), {
            'paths': 8, 'conflicts': [['Art/Hero.png', 'Art/hero.png'], ['Audio', 'audio']],
            'existing': [['UI/Start.svg', 'UI/start.svg']]
        })

    def test_html_report(self):
        result = self.check('--demo', '--html')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Art/<mark>H</mark>ero.png', result.stdout)
        self.assertIn('<details>', result.stdout)
        self.assertIn('Sample review', result.stdout)

    def test_options(self):
        for args in [('--demo', '--tree', 'HEAD'), ('--markdown', '--json')]:
            with self.subTest(args=args):
                self.assertEqual(self.check(*args).returncode, 2)


class Review(unittest.TestCase):
    def test_alias_leaf(self):
        self.assertEqual(collisions(['Art/UI/a', 'art/UI/a']),
                         [['Art', 'art'], ['Art/UI/a', 'art/UI/a']])

    def test_mixed_file_and_directory(self):
        self.assertEqual(collisions(['Art/UI', 'art/UI/a']),
                         [['Art', 'art'], ['Art/UI', 'art/UI']])

    def test_expanding_group(self):
        from pathcheck import compare
        self.assertEqual(compare(['logo', 'Logo', 'LOGO'], ['logo', 'Logo'])['conflicts'],
                         [['LOGO', 'Logo', 'logo']])

    def test_shrinking_group(self):
        from pathcheck import compare
        self.assertEqual(compare(['logo', 'Logo'], ['logo', 'Logo', 'LOGO'])['conflicts'], [])

    def test_html_escapes_paths(self):
        from casecheck_html import render
        body = render({'paths': 2, 'conflicts': [['<tag>A\n', '<tag>a\n']]})
        self.assertNotIn('<tag>', body)
        self.assertIn('&lt;tag&gt;', body)
        self.assertIn(r'\n', body)

    def test_markdown_newline(self):
        from pathcheck import markdown
        body = markdown({'paths': 2, 'conflicts': [['x\n# Title', 'X\n# Title']]})
        self.assertNotIn('\n# Title', body)
        self.assertIn(r'\n# Title', body)

    def test_summary_limit(self):
        from pathcheck import markdown
        report = {'paths': 42, 'conflicts': [[str(i)+'A', str(i)+'a'] for i in range(21)]}
        self.assertIn('first 20', markdown(report))
