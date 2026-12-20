"""V2 generator contracts through the WSGI application, including both route aliases."""

import csv
from html import unescape
import io
from itertools import product
import json
import string
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

from test_html import ResultParser
from test_identifier import app_module, get


BASES = ('/v2/', '/api/v2/')
MEDIA = {
    '': 'text/plain', '.txt': 'text/plain', '.text': 'text/plain',
    '.json': 'application/json', '.xml': 'application/xml',
    '.csv': 'text/csv', '.html': 'text/html',
}
# get() URL-encodes the query, including literal +, %, &, # and multibyte letters.
PREFIX = ' ÄÖÜäöüßẞ<b>'
SUFFIX = string.punctuation + ' '
RESULTS = {
    'password': [{'password': 'Alfa+007'}, {'password': 'Bravo+008'}],
    'identifier': [{'long': 'Alfa+007', 'short': 'A+007'},
                   {'long': 'Bravo+008', 'short': 'B+008'}],
    'nanoid': [{'id': 'a1'}, {'id': 'b2'}],
}


class BatchParser(ResultParser):
    """Keep each result in document order, even when passwords share a key."""

    def __init__(self):
        super().__init__()
        self.values = []

    def handle_endtag(self, tag):
        if self.current is not None and tag in ('div', 'span'):
            self.values.append((self.current, self.results[self.current]))
        super().handle_endtag(tag)


class V2ContractTests(unittest.TestCase):
    def test_success(self):
        for generator, base, suffix, count in product(RESULTS, BASES, MEDIA, (1, 2)):
            path = base + generator + suffix
            with self.subTest(path=path, count=count):
                params = dict(count=count, prefix=PREFIX, suffix=SUFFIX)
                if generator == 'nanoid':
                    params.update(length=2)
                    meta = dict(params, alphabet_size=62)
                else:
                    params.update(words=1, numbers=3, separator='+')
                    meta = params
                data = [{key: PREFIX + value + SUFFIX for key, value in row.items()}
                        for row in RESULTS[generator][:count]]
                with (
                    mock.patch.object(app_module.secrets, 'choice', side_effect=['alfa', 'bravo']),
                    mock.patch.object(app_module.secrets, 'randbelow', side_effect=[7, 8]),
                    mock.patch.object(app_module, '_nanoid_generate_one', side_effect=['a1', 'b2']),
                ):
                    status, headers, body = get(path, params)
                self.assertEqual(status, 200)
                self.assertEqual(headers['Content-Type'], MEDIA[suffix] + '; charset=utf-8')
                self.check_success(suffix, body, data, meta)

    def check_success(self, suffix, body, data, meta):
        if suffix == '.json':
            self.assertEqual(json.loads(body), {'data': data, 'meta': meta})
        elif suffix == '.xml':
            root = ET.fromstring(body)
            self.assertEqual(root.tag, 'response')
            self.assertEqual([node.tag for node in root], ['data', 'meta'])
            self.assertEqual([node.tag for node in root[0]], ['item'] * len(data))
            for node, row in zip(root[0], data):
                self.assertEqual([(field.tag, field.text) for field in node], list(row.items()))
            self.assertCountEqual([(field.tag, field.text) for field in root[1]],
                                  [(key, str(value)) for key, value in meta.items()])
        elif suffix == '.csv':
            self.assertNotIn('\r', body)
            self.assertTrue(body.endswith('\n'))
            rows = csv.reader(io.StringIO(body), strict=True)
            self.assertEqual(next(rows), list(data[0]))
            self.assertEqual(list(rows), [list(row.values()) for row in data])
        elif suffix == '.html':
            page = BatchParser()
            page.feed(body)
            page.close()
            self.assertEqual(page.values, [
                (key if key == 'password' else f'{key}-{i}', value)
                for i, row in enumerate(data) for key, value in row.items()
            ])
        else:
            lines = [f"{row['long']} ({row['short']})" if 'long' in row else next(iter(row.values()))
                     for row in data]
            self.assertEqual(body, '\n'.join(lines) + '\n')

    def test_client_errors(self):
        cases = (
            ('password', {'words': 'bad'}, 400, 'invalid_parameter',
             "'words' must be an integer.", 'words'),
            ('nanoid', {'prefix': b'\xff'}, 400, 'invalid_parameter',
             "'prefix' must be valid UTF-8.", 'prefix'),
            ('identifier', {'count': 27, 'words': 1, 'numbers': 0}, 400, 'invalid_combination',
             "'count' exceeds the number of possible short identifiers.", 'count'),
            ('unknown', {}, 404, 'not_found', 'Unknown generator.'),
        )
        for case in cases:
            self.check_errors(*case)

    def test_internal_error_hides_exception_details(self):
        with mock.patch.object(app_module, '_nanoid_generate_one', side_effect=RuntimeError('private-detail')):
            self.check_errors('nanoid', {}, 500, 'internal_error', 'An internal error occurred.')

    def test_exhaustion_hides_partial_results(self):
        # Exhaust a shortened retry budget with duplicate draws.
        with (
            mock.patch.object(app_module, '_batch_attempts', return_value=range(2)),
            mock.patch.object(app_module, 'generate_password', return_value='private-result'),
        ):
            self.check_errors('password', {'count': 2}, 503, 'generation_exhausted',
                              'Unable to generate enough distinct passwords. Try again or reduce count.')

    def test_unknown_suffix_takes_precedence_over_unknown_generator(self):
        for generator in (*RESULTS, 'unknown'):
            self.check_errors(generator, {}, 400, 'unsupported_format',
                              'The requested format is unsupported.')

    def check_errors(self, generator, params, status, code, message, parameter=None):
        suffixes = ('.invalid',) if code == 'unsupported_format' else MEDIA
        for base, suffix in product(BASES, suffixes):
            path = base + generator + suffix
            with self.subTest(path=path, code=code):
                actual, headers, body = get(path, params)
                self.assertEqual(actual, status)
                fmt = {'.invalid': '.json', '.csv': '.txt'}.get(suffix, suffix)
                self.assertEqual(headers['Content-Type'], MEDIA[fmt] + '; charset=utf-8')
                self.assertNotIn('private-', body)
                self.check_error_body(fmt, body, code, message, parameter)

    def check_error_body(self, suffix, body, code, message, parameter):
        fields = dict(code=code, message=message)
        if parameter:
            fields['parameter'] = parameter
        if suffix == '.json':
            self.assertEqual(json.loads(body), {'error': fields})
        elif suffix == '.xml':
            root = ET.fromstring(body)
            self.assertEqual(root.tag, 'response')
            self.assertEqual([node.tag for node in root], ['error'])
            self.assertCountEqual([(field.tag, field.text) for field in root[0]], fields.items())
        elif suffix == '.html':
            self.assertIn(f'<code>{code}</code>', body)
            self.assertIn(f'<p>{message}</p>', unescape(body))
            if parameter:
                self.assertIn(f'<code>{parameter}</code>', body)
        else:
            label = f'{code} ({parameter})' if parameter else code
            self.assertEqual(body, f'{label}: {message}\n')
