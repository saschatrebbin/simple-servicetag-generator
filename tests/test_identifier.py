"""End-to-end tests for identifier and existing password routes, without a server."""
import csv
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from unittest import mock
from urllib.parse import urlencode
from wsgiref.util import setup_testing_defaults
import xml.etree.ElementTree as ET

APP_DIR = Path(__file__).resolve().parents[1] / 'app'
# Resolve sibling application modules after installed packages, including Bottle.
sys.path.append(str(APP_DIR))
spec = importlib.util.spec_from_file_location('generator_app', APP_DIR / 'simple-servicetag-generator.py')
app_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_module)


ENTRIES = {entry.symbol: entry for entry in app_module.wordlists.get_wordlist('international').entries}


def get(path, params=None):
    environ = {}
    setup_testing_defaults(environ)
    environ['PATH_INFO'] = path
    environ['QUERY_STRING'] = urlencode(params or {})
    status_headers = {}

    def start_response(status, headers, exc_info=None):
        status_headers['status'] = int(status.split()[0])
        status_headers['headers'] = dict(headers)

    body_iter = app_module.bottle.default_app()(environ, start_response)
    try:
        body = b''.join(body_iter).decode('utf-8')
    finally:
        if hasattr(body_iter, 'close'):
            body_iter.close()
    return status_headers['status'], status_headers['headers'], body


class IdentifierTests(unittest.TestCase):
    def test_default_result_and_alias(self):
        for path in ('/v2/identifier.json', '/api/v2/identifier.json'):
            with self.subTest(path=path):
                status, headers, body = get(path)
                self.assertEqual(status, 200)
                self.assertIn('application/json', headers['Content-Type'])
                result = json.loads(body)
                self.assertEqual(set(result), {'data', 'meta'})
                self.assertEqual(result['meta'], {
                    'wordlist': 'international', 'wordlist_size': 26,
                    'count': 1, 'words': 5, 'numbers': 3, 'separator': '-', 'prefix': '', 'suffix': '',
                })
                self.assertEqual(len(result['data']), 1)
                item = result['data'][0]
                words_and_number = item['long'].split('-')
                self.assertEqual(len(words_and_number), 6)
                self.assertEqual(len(words_and_number[-1]), 3)
                self.assertTrue(words_and_number[-1].isdigit())
                self.assertEqual(item['short'], ''.join(w[0].upper() for w in words_and_number[:-1]) + '-' + words_and_number[-1])

    def test_leading_zeroes_affixes_and_custom_separator(self):
        params = {'words': 2, 'numbers': 3, 'separator': '_', 'prefix': 'Ä-', 'suffix': '-ß'}
        for path in ('/v2/identifier.json', '/api/v2/identifier.json'):
            with self.subTest(path=path), \
                 mock.patch.object(app_module.secrets, 'choice', side_effect=[ENTRIES['D'], ENTRIES['S']]), \
                 mock.patch.object(app_module.secrets, 'randbelow', return_value=7):
                status, _, body = get(path, params)
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body), {
                    'data': [{'long': 'Ä-Delta_Sierra_007-ß', 'short': 'Ä-DS_007-ß'}],
                    'meta': dict(params, count=1, wordlist='international', wordlist_size=26),
                })

    def test_empty_separator(self):
        with mock.patch.object(app_module.secrets, 'choice', side_effect=[ENTRIES['D'], ENTRIES['S']]), \
             mock.patch.object(app_module.secrets, 'randbelow', return_value=7):
            status, _, body = get('/api/v2/identifier.json', {'words': 2, 'separator': ''})
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result['data'], [{'long': 'DeltaSierra007', 'short': 'DS007'}])
        self.assertEqual(result['meta']['separator'], '')

    def test_without_numbers(self):
        with mock.patch.object(app_module.secrets, 'choice', side_effect=[ENTRIES['D'], ENTRIES['S']]):
            status, _, body = get('/v2/identifier.json', {'words': 2, 'numbers': 0})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['data'], [{'long': 'Delta-Sierra', 'short': 'DS'}])

    def test_duplicate_short_form_is_regenerated(self):
        with mock.patch.object(app_module.secrets, 'choice', side_effect=[ENTRIES['A'], ENTRIES['A'], ENTRIES['B']]):
            status, _, body = get('/v2/identifier.json', {'words': 1, 'numbers': 0, 'count': 2})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['data'],
                         [{'long': 'Alfa', 'short': 'A'}, {'long': 'Bravo', 'short': 'B'}])

    def test_count_exceeding_short_pool_fails_before_drawing(self):
        with mock.patch.object(app_module.secrets, 'choice') as choice:
            status, _, body = get('/v2/identifier.json', {'words': 1, 'numbers': 0, 'count': 27})
        self.assertEqual(status, 400)
        error = json.loads(body)['error']
        self.assertEqual(error['code'], 'invalid_combination')
        self.assertEqual(error['parameter'], 'count')
        choice.assert_not_called()

    def test_excessive_duplicate_draws_fail_cleanly(self):
        with mock.patch.object(app_module.secrets, 'choice', return_value=ENTRIES['A']) as choice:
            status, _, body = get('/v2/identifier.json', {'words': 1, 'numbers': 0, 'count': 2})
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)['error']['code'], 'generation_exhausted')
        self.assertEqual(choice.call_count, 1000)

    def test_invalid_parameters(self):
        cases = [
            {'words': 'abc'}, {'words': 0}, {'words': 21},
            {'numbers': -1}, {'numbers': 21}, {'numbers': '1.5'},
            {'count': 0}, {'count': 1001}, {'count': 'oops'},
            {'separator': 'ab'}, {'separator': 'a'},
            {'prefix': 'a' * 65}, {'suffix': 'a' * 65}, {'suffix': '\n'},
        ]
        for params in cases:
            with self.subTest(params=params):
                status, _, body = get('/v2/identifier.json', params)
                self.assertEqual(status, 400)
                error = json.loads(body)['error']
                self.assertEqual(error['code'], 'invalid_parameter')
                self.assertIn(error['parameter'], params)
        status, _, body = get('/v2/identifier.invalid')
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(body)['error']['code'], 'unsupported_format')

    def test_text_and_csv_are_parseable(self):
        with mock.patch.object(app_module.secrets, 'choice', return_value=ENTRIES['D']), \
             mock.patch.object(app_module.secrets, 'randbelow', return_value=7):
            status, headers, text = get('/v2/identifier', {'words': 1})
            self.assertEqual(status, 200)
            self.assertIn('text/plain', headers['Content-Type'])
            self.assertEqual(text, 'Delta-007 (D-007)\n')
            status, headers, body = get('/v2/identifier.csv', {'words': 1, 'prefix': 'X,"'})
        self.assertEqual(status, 200)
        self.assertIn('text/csv', headers['Content-Type'])
        self.assertEqual(list(csv.DictReader(io.StringIO(body))), [{'long': 'X,"Delta-007', 'short': 'X,"D-007'}])

    def test_xml_round_trip(self):
        with mock.patch.object(app_module.secrets, 'choice', return_value=ENTRIES['D']), \
             mock.patch.object(app_module.secrets, 'randbelow', return_value=7):
            status, headers, body = get('/v2/identifier.xml', {'words': 1, 'prefix': 'A&B-'})
        self.assertEqual(status, 200)
        self.assertIn('application/xml', headers['Content-Type'])
        root = ET.fromstring(body)
        result = root.find('./data/item')
        self.assertEqual(result.findtext('long'), 'A&B-Delta-007')
        self.assertEqual(result.findtext('short'), 'A&B-D-007')
        self.assertEqual(root.findtext('./meta/count'), '1')
        self.assertEqual(root.findtext('./meta/prefix'), 'A&B-')
        self.assertEqual(root.findtext('./meta/suffix'), '')

    def test_html_escapes_user_input_and_offers_copy(self):
        params = {'count': 2, 'words': 1, 'numbers': 0, 'prefix': '<script>', 'suffix': '</script>'}
        with mock.patch.object(app_module.secrets, 'choice', side_effect=[ENTRIES['D'], ENTRIES['S']]):
            status, headers, body = get('/v2/identifier.html', params)
        self.assertEqual(status, 200)
        self.assertIn('text/html', headers['Content-Type'])
        self.assertNotIn('<script>Delta</script>', body)
        self.assertIn('&lt;script&gt;Delta&lt;/script&gt;', body)
        self.assertIn('&lt;script&gt;S&lt;/script&gt;', body)
        self.assertIn('2 identifiers', body)
        self.assertIn('<title>Generated Identifiers</title>', body)
        for label in ('Copy long form', 'Copy short form', 'Copy both'):
            self.assertEqual(body.count(f'>{label}</button>'), 2)
        self.assertEqual(body.count('>Copy all</button>'), 1)

    def test_golf_present(self):
        self.assertIn('golf', app_module.prefixlist_international)
        self.assertEqual(len(app_module.prefixlist_international), 26)


class PasswordRegressionTests(unittest.TestCase):
    def test_password_route_existing_format_and_parameters(self):
        with mock.patch.object(app_module.secrets, 'choice', side_effect=[ENTRIES['D'], ENTRIES['S']]), \
             mock.patch.object(app_module.secrets, 'randbelow', return_value=7):
            status, _, body = get('/api/v2/password.json', {'words': 2, 'numbers': 3, 'separator': '_'})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['data'], [{'password': 'Delta_Sierra_007'}])

    def test_password_without_numbers(self):
        with mock.patch.object(app_module.secrets, 'choice', return_value=ENTRIES['D']):
            status, _, body = get('/v2/password', {'words': 1, 'numbers': 0})
        self.assertEqual((status, body), (200, 'Delta\n'))


if __name__ == '__main__':
    unittest.main()
