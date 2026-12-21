"""HTTP response contracts for both V2 password routes."""

import csv
from html import unescape
import io
from itertools import product
import json
import re
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

from test_identifier import ENTRIES, app_module, get


ROUTES = ('/v2/password', '/api/v2/password')


class PasswordResponseTests(unittest.TestCase):
    def test_default_single_password(self):
        for route, extension in product(ROUTES, ('', '.txt', '.text', '.json')):
            with self.subTest(route=route, extension=extension), mock.patch.object(
                app_module.secrets, 'choice', side_effect=[ENTRIES['A'], ENTRIES['B']]
            ), mock.patch.object(app_module.secrets, 'randbelow', return_value=7):
                status, headers, body = get(route + extension)
            self.assertEqual(status, 200)
            if extension == '.json':
                self.assertEqual(headers['Content-Type'], 'application/json; charset=utf-8')
                self.assertEqual(json.loads(body), {
                    'data': [{'password': 'Alfa-Bravo-007'}],
                    'meta': {
                        'wordlist': 'international', 'wordlist_size': 26,
                        'count': 1, 'words': 2, 'numbers': 3, 'separator': '-',
                        'prefix': '', 'suffix': '',
                    },
                })
            else:
                self.assertEqual(headers['Content-Type'], 'text/plain; charset=utf-8')
                self.assertEqual(body, 'Alfa-Bravo-007\n')

    def test_batch_with_empty_separator(self):
        params = {
            'count': 2, 'words': 2, 'numbers': 0, 'separator': '',
            'prefix': 'Ä-', 'suffix': '!',
        }
        passwords = ['Ä-AlfaBravo!', 'Ä-CharlieDelta!']
        for route, extension in product(ROUTES, ('', '.json', '.xml')):
            with self.subTest(route=route, extension=extension), mock.patch.object(
                app_module.secrets, 'choice', side_effect=[ENTRIES['A'], ENTRIES['B'], ENTRIES['C'], ENTRIES['D']]
            ):
                status, headers, body = get(route + extension, params)
            self.assertEqual(status, 200)
            if extension == '.json':
                self.assertEqual(headers['Content-Type'], 'application/json; charset=utf-8')
                self.assertEqual(json.loads(body), {
                    'data': [{'password': password} for password in passwords],
                    'meta': dict(params, wordlist='international', wordlist_size=26),
                })
            elif extension == '.xml':
                self.assertEqual(headers['Content-Type'], 'application/xml; charset=utf-8')
                root = ET.fromstring(body)
                self.assertEqual(root.tag, 'response')
                self.assertEqual([item.text for item in root.findall('./data/item/password')],
                                 passwords)
                self.assertEqual({element.tag: element.text or '' for element in root.find('meta')},
                                 {key: str(value) for key, value in dict(params, wordlist='international', wordlist_size=26).items()})
            else:
                self.assertEqual(headers['Content-Type'], 'text/plain; charset=utf-8')
                self.assertEqual(body, '\n'.join(passwords) + '\n')

    def test_csv_quotes_commas_and_double_quotes(self):
        for route, separator in product(ROUTES, (',', '"')):
            with self.subTest(route=route, separator=separator), mock.patch.object(
                app_module.secrets, 'choice', side_effect=[ENTRIES['A'], ENTRIES['B'], ENTRIES['C'], ENTRIES['D']]
            ):
                status, headers, body = get(route + '.csv', {
                    'count': 2, 'numbers': 0, 'separator': separator,
                })
            self.assertEqual(status, 200)
            self.assertEqual(headers['Content-Type'], 'text/csv; charset=utf-8')
            self.assertEqual(list(csv.reader(io.StringIO(body), strict=True)), [
                ['password'], [f'Alfa{separator}Bravo'], [f'Charlie{separator}Delta'],
            ])

    def test_html_renders_multiple_escaped_passwords(self):
        prefix, suffix = '  <b>&"', "'</b>  "
        for route in ROUTES:
            with self.subTest(route=route), mock.patch.object(
                app_module.secrets, 'choice', side_effect=[ENTRIES['A'], ENTRIES['B']]
            ):
                status, headers, body = get(route + '.html', {
                    'count': 2, 'words': 1, 'numbers': 0, 'prefix': prefix, 'suffix': suffix,
                })
            self.assertEqual(status, 200)
            self.assertEqual(headers['Content-Type'], 'text/html; charset=utf-8')
            self.assertIn('<title>Generated Passwords</title>', body)
            self.assertIn('<body class="password-page">', body)
            self.assertIn('<p class="meta">2 passwords</p>', body)
            values = re.findall(r'<div class="password" id="password-\d+">([^<]*)</div>', body)
            self.assertEqual([unescape(value) for value in values],
                             [prefix + word + suffix for word in ('Alfa', 'Bravo')])
            self.assertEqual(body.count('data-copy="password"'), 3)
            self.assertIn('>Copy all</button>', body)
            self.assertNotIn('<b>', body)

    def test_json_errors(self):
        cases = (
            ('.json', {'words': 'invalid'}, 400, 'invalid_parameter', 'words'),
            ('.json', {'count': 1001}, 400, 'invalid_parameter', 'count'),
            ('.json', {'count': 27, 'words': 1, 'numbers': 0},
             400, 'invalid_combination', 'count'),
            ('.json', {'count': 2}, 503, 'generation_exhausted', None),
            ('.invalid', {}, 400, 'unsupported_format', None),
        )
        for route in ROUTES:
            for extension, params, expected_status, code, parameter in cases:
                with self.subTest(route=route, code=code, params=params), mock.patch.object(
                    app_module.generators, 'generate_password', return_value='Alfa-Bravo-007'
                ) as generate:
                    status, headers, body = get(route + extension, params)
                self.assertEqual(status, expected_status)
                self.assertEqual(headers['Content-Type'], 'application/json; charset=utf-8')
                payload = json.loads(body)
                self.assertEqual(set(payload), {'error'})
                self.assertEqual(payload['error']['code'], code)
                self.assertEqual(payload['error'].get('parameter'), parameter)
                if code == 'generation_exhausted':
                    self.assertNotIn('Alfa-Bravo-007', body)
                else:
                    generate.assert_not_called()

    def test_csv_errors_use_plain_text(self):
        for route in ROUTES:
            with self.subTest(route=route):
                status, headers, body = get(route + '.csv', {'separator': '--'})
                self.assertEqual(status, 400)
                self.assertEqual(headers['Content-Type'], 'text/plain; charset=utf-8')
                self.assertTrue(body.startswith('invalid_parameter (separator): '))


if __name__ == '__main__':
    unittest.main()
