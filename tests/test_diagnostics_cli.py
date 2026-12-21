"""CLI coordination and redaction, independent of installed application resources."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.append(str(Path(__file__).resolve().parents[1] / 'app'))
import diagnostics


class Unavailable(Exception):
    pass


class DiagnosticsCliTests(unittest.TestCase):
    def setUp(self):
        self.checks = {name: Mock() for name in
                       ('runtime', 'configuration', 'help', 'templates', 'wordlists', 'generators')}
        self.module = SimpleNamespace(CHECKS=self.checks, Unavailable=Unavailable)

    def invoke(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(sys.modules, diagnostic_checks=self.module), redirect_stdout(out), redirect_stderr(err):
            try:
                code = diagnostics.main(args)
            except SystemExit as exc:
                code = exc.code
        self.assertNotIn('private-detail', out.getvalue() + err.getvalue())
        return code, out.getvalue(), err.getvalue()

    def test_isolated_failures_and_output(self):
        def noisy():
            print('private-detail')
            print('private-detail', file=sys.stderr)
            raise RuntimeError('private-detail')

        self.checks['help'].side_effect = noisy
        self.checks['wordlists'].side_effect = SystemExit('private-detail')
        self.checks['generators'].side_effect = Unavailable('private-detail')
        code, output, err = self.invoke('--json')
        self.assertEqual((code, err), (1, ''))
        report = json.loads(output)
        self.assertEqual(report['status'], 'unhealthy')
        self.assertEqual([item['name'] for item in report['checks']], list(self.checks))
        self.assertEqual([item['status'] for item in report['checks']],
                         ['ok', 'ok', 'failed', 'ok', 'failed', 'skipped'])
        code, text, err = self.invoke()
        self.assertEqual((code, err), (1, ''))
        for item in report['checks']:
            self.assertIn(f"{item['name']}: {item['status']}", text)
            if 'message' in item:
                self.assertIn(item['message'], text)

    def test_single_skipped_check_is_unhealthy(self):
        self.checks['generators'].side_effect = Unavailable('private-detail')
        code, output, err = self.invoke('--check', 'generators', '--json')
        self.assertEqual((code, err), (1, ''))
        self.assertEqual(json.loads(output)['status'], 'unhealthy')
        self.checks['wordlists'].assert_not_called()

    def test_module_import_failure(self):
        self.module = None
        code, output, err = self.invoke('--json', '--check', 'runtime')
        self.assertEqual((code, err), (1, ''))
        self.assertEqual(json.loads(output)['checks'][0]['status'], 'failed')

    def test_bad_arguments_are_redacted_before_running_checks(self):
        for args in (('--check', 'private-detail'), ('--private-detail',), ('--js',),
                     ('--check', 'runtime', '--check', 'help'), ('--check',)):
            with self.subTest(args=args):
                code, output, err = self.invoke(*args)
                self.assertEqual((code, output), (2, ''))
                self.assertIn('--help', err)
        for check in self.checks.values():
            check.assert_not_called()
