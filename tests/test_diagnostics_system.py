"""Exercise the real diagnostics process against isolated installation copies."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


APP = Path(__file__).resolve().parents[1] / 'app'
GROUPS = ('runtime', 'configuration', 'help', 'templates', 'wordlists', 'generators')
PRIVATE = 'PrivateTestMarker'


class DiagnosticsSystemTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.app = shutil.copytree(APP, self.root / 'app', ignore=shutil.ignore_patterns('__pycache__'))

    def invoke(self, *args, **config):
        # Exclude site packages and PYTHONPATH so removing the local Bottle copy
        # reliably simulates a missing dependency even in the CI environment.
        env = {k: os.environ[k] for k in ('PATH', 'SYSTEMROOT') if k in os.environ}
        result = subprocess.run(
            [sys.executable, '-E', '-S', '-B', str(self.app / 'diagnostics.py'), *args],
            cwd=self.root, env=dict(env, **config), text=True, capture_output=True, timeout=10,
        )
        for forbidden in (PRIVATE, str(self.root), 'Traceback'):
            self.assertNotIn(forbidden, result.stdout + result.stderr)
        return result

    def check_reports(self, failures, group=None, **config):
        names = (group,) if group else GROUPS
        args = ('--check', group) if group else ()
        expected = [(name, failures.get(name, 'ok')) for name in names]
        failed = any(status != 'ok' for _, status in expected)
        overall = 'unhealthy' if failed else 'healthy'
        for flags in ((), ('--json',)):
            with self.subTest(group=group, flags=flags):
                result = self.invoke(*args, *flags, **config)
                self.assertEqual((result.returncode, result.stderr), (int(failed), ''))
                if flags:
                    report = json.loads(result.stdout)
                    self.assertEqual(report['status'], overall)
                    checks = report['checks']
                    self.assertEqual([(c['name'], c['status']) for c in checks], expected)
                    for item in checks:
                        if item['status'] != 'ok':
                            self.assertTrue(item.get('message'))
                else:
                    lines = result.stdout.splitlines()
                    self.assertEqual(lines[-1], f'Status: {overall}')
                    self.assertEqual([line.partition(' - ')[0] for line in lines[:-1]],
                                     [f'{name}: {status}' for name, status in expected])

    def test_all_and_individual_groups(self):
        for group in (None, *GROUPS):
            self.check_reports({}, group)

    def test_help_and_invalid_arguments(self):
        result = self.invoke('--help')
        self.assertEqual((result.returncode, result.stderr), (0, ''))
        self.assertIn('--check', result.stdout)
        for args in (('--check', PRIVATE), ('--' + PRIVATE,)):
            result = self.invoke(*args)
            self.assertEqual((result.returncode, result.stdout), (2, ''))
            self.assertTrue(result.stderr)

    def test_missing_and_broken_resources(self):
        for path, broken, failures in (
            ('templates/wordlists.tpl', PRIVATE, {'templates': 'failed'}),
            ('templates/wordlist_detail.tpl', PRIVATE, {'templates': 'failed'}),
            ('api-help.json', PRIVATE, {'help': 'failed'}),
            ('templates/partials/header.tpl', f'% raise ValueError("{PRIVATE}")', {'templates': 'failed'}),
            ('wordlists/din5009-2022.json', PRIVATE, {'wordlists': 'failed', 'generators': 'skipped'}),
        ):
            with self.subTest(path=path):
                target = self.app / path
                target.unlink()
                self.check_reports(failures)
                target.write_text(broken, encoding='utf-8')
                self.check_reports(failures)
                target.write_bytes((APP / path).read_bytes())

    def test_missing_bottle(self):
        (self.app / 'bottle.py').unlink()
        self.check_reports({'runtime': 'failed', 'templates': 'skipped', 'generators': 'skipped'})

    def test_configuration_independent_of_broken_import(self):
        (self.app / 'generators.py').write_text(
            f'import sys\nprint("{PRIVATE}")\nprint("{PRIVATE}", file=sys.stderr)\n'
            f'raise RuntimeError("{PRIVATE}")\n', encoding='utf-8')
        failures = {'runtime': 'failed', 'generators': 'skipped', 'configuration': 'failed'}
        for group in (None, 'configuration', 'generators', 'templates'):
            self.check_reports(failures, group, APP_PORT=PRIVATE)

    def test_generated_values_stay_private_on_failure(self):
        with (self.app / 'generators.py').open('a', encoding='utf-8') as module:
            module.write(f"""
def password_result(params):
    return [dict(password='{PRIVATE}-Bravo-007'), dict(password='Delta-Alfa-008')], {{}}
""")
        self.check_reports({'generators': 'failed'})
