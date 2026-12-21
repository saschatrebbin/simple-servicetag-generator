"""Focused local checks with controlled resources and generator output."""
import os
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.append(str(Path(__file__).resolve().parents[1] / 'app'))
import app_resources
import diagnostic_checks as checks
import generators


class DiagnosticCheckTests(unittest.TestCase):
    def test_configuration(self):
        for host, port in (('localhost', '1'), ('::1', '65535'), ('127.0.0.1', '3000')):
            with mock.patch.dict(os.environ, APP_IP=host, APP_PORT=port, APP_DEBUG='yes'):
                checks.CHECKS['configuration']()
        for key, value in (('APP_PORT', '0'), ('APP_PORT', '65536'), ('APP_PORT', '3_000'),
                           ('APP_IP', 'http://127.0.0.1:3000'), ('APP_IP', '/tmp/socket'),
                           ('APP_IP', 'localhost:3000'), ('APP_IP', ''), ('APP_IP', 'bad host'), ('APP_DEBUG', 'unknown')):
            with self.subTest(key=key, value=value), mock.patch.dict(os.environ, {key: value}, clear=True):
                with self.assertRaises(ValueError):
                    checks.CHECKS['configuration']()

    def test_help_requires_all_routes(self):
        data = app_resources.read_help_data(checks._ROOT / 'api-help.json')
        for key in data:
            incomplete = data.copy()
            del incomplete[key]
            with self.subTest(key=key), mock.patch.object(app_resources, 'read_help_data',
                                                           return_value=incomplete):
                with self.assertRaises(ValueError):
                    checks.CHECKS['help']()

    def test_bad_resources_do_not_block_independent_checks(self):
        def load(name):
            if name == 'wordlists':
                raise ValueError('bad resource')
            return __import__(name)

        with mock.patch.object(checks, 'import_module', side_effect=load):
            checks.CHECKS['runtime']()
            checks.CHECKS['templates']()
            with self.assertRaises(ValueError):
                checks.CHECKS['wordlists']()
            with self.assertRaises(checks.Unavailable):
                checks.CHECKS['generators']()

    def test_catalogue_must_match_registry(self):
        with mock.patch('wordlist_catalog.catalog_detail', return_value=([], {})):
            with self.assertRaises((ValueError, KeyError)):
                checks.CHECKS['wordlists']()

    def test_generator_integrity(self):
        for method, rows in (
            ('password_result', []),
            ('password_result', [{'password': 'Alfa-Bravo-007'}] * 2),
            ('password_result', [{'password': 'Alfa-Bravo-007'}, {'password': 'Alfa-Bravo-1'}]),
            ('identifier_result', [{'long': 'Alfa-Bravo-007', 'short': 'AB-007'},
                                   {'long': 'Alfa-Bravo-008', 'short': 'BA-008'}]),
            ('nanoid_result', [{'id': 'a' * 12}, {'id': 'B' * 12}]),
            ('nanoid_result', [{'id': 'a' * 12}, {'id': 'b' * 11}]),
        ):
            with self.subTest(method=method), mock.patch.object(generators, method,
                                                                return_value=(rows, {})):
                with self.assertRaises(ValueError):
                    checks.CHECKS['generators']()
