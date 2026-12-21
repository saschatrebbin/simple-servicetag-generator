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

from test_html import parse
from test_identifier import ENTRIES, app_module, get
import wordlists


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


# Synthetic entries deliberately share an initial. Only the explicit symbol
# identifies the draw, even when a spoken word contains spaces.
SAMPLE = wordlists.WordList('sample', 'Sample', tuple(
    wordlists.WordEntry(symbol, 'Prüf Wort ' + symbol)
    for symbol in 'ÄÖÜẞ' + string.ascii_uppercase
))
LISTS = {item.id: item for item in (
    *wordlists.WORDLISTS.values(), SAMPLE, wordlists.derive_ascii_wordlist(SAMPLE),
)}
WORD_GENERATORS = ('password', 'identifier')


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
                    meta = dict(params, wordlist='international', wordlist_size=26)
                data = [{key: PREFIX + value + SUFFIX for key, value in row.items()}
                        for row in RESULTS[generator][:count]]
                with (
                    mock.patch.object(app_module.secrets, 'choice', side_effect=[ENTRIES['A'], ENTRIES['B']]),
                    mock.patch.object(app_module.secrets, 'randbelow', side_effect=[7, 8]),
                    mock.patch.object(app_module.generators, '_nanoid_generate_one', side_effect=['a1', 'b2']),
                ):
                    status, headers, body = get(path, params)
                self.assertEqual(status, 200)
                self.assertEqual(headers['Content-Type'], MEDIA[suffix] + '; charset=utf-8')
                self.check_success(suffix, body, data, meta)

    @mock.patch.object(wordlists, 'WORDLISTS', LISTS)
    def test_selected_wordlists(self):
        for generator, base, name, suffix, count in product(WORD_GENERATORS, BASES, LISTS, MEDIA, (1, 2)):
            path = base + generator + suffix
            with self.subTest(path=path, name=name, count=count):
                settings = dict(count=count, words=4, numbers=3, separator=',', prefix=PREFIX, suffix=SUFFIX)
                entries = LISTS[name].entries
                meta = dict(settings, wordlist=name, wordlist_size=len(entries))
                expected = []
                for i in range(count):
                    group = entries[4 * i:4 * i + 4]
                    number = f',{7 + i:03d}'
                    value = PREFIX + ','.join(entry.word for entry in group) + number + SUFFIX
                    if generator == 'password':
                        expected.append({'password': value})
                    else:
                        short = PREFIX + ''.join(entry.symbol for entry in group) + number + SUFFIX
                        expected.append({'long': value, 'short': short})
                indices = iter(range(count * 4))
                with (
                    mock.patch.object(app_module.secrets, 'choice', new=lambda pool: pool[next(indices)]),
                    mock.patch.object(app_module.secrets, 'randbelow', side_effect=[7, 8]),
                ):
                    status, headers, body = get(path, dict(settings, wordlist=' ' + name.upper() + ' '))
                self.assertEqual(status, 200)
                self.assertEqual(headers['Content-Type'], MEDIA[suffix] + '; charset=utf-8')
                self.check_success(suffix, body, expected, meta)
                if suffix == '.html':
                    self.assertIn(f'Word list: {name}</p>', body)

    @mock.patch.object(wordlists, 'WORDLISTS', LISTS)
    def test_selected_pool_boundaries(self):
        for generator, name, words in product(WORD_GENERATORS, LISTS, (1, 2)):
            with self.subTest(generator=generator, name=name, words=words):
                path = '/v2/' + generator + '.json'
                size = 30 if name in ('sample', 'din5009-2022') else 26
                count = size ** words
                params = dict(wordlist=name, words=words, numbers=0, count=count, separator='')
                indices = (i for group in product(range(size), repeat=words) for i in group)
                with mock.patch.object(app_module.secrets, 'choice', new=lambda pool: pool[next(indices)]):
                    status, _, body = get(path, params)
                self.assertEqual(status, 200)
                rows = json.loads(body)['data']
                self.assertEqual(len(rows), count)
                for key in rows[0]:
                    self.assertEqual(len({row[key] for row in rows}), count)
                with mock.patch.object(app_module.secrets, 'choice') as draw:
                    status, _, body = get(path, dict(params, count=count + 1))
                    draw.assert_not_called()
                self.assertEqual(status, 400)
                self.assertEqual(json.loads(body)['error']['code'], 'invalid_combination')

    @mock.patch.object(wordlists, 'WORDLISTS', LISTS)
    def test_longest_selected_entries_at_combined_limits(self):
        for generator, name in product(WORD_GENERATORS, LISTS):
            with self.subTest(generator=generator, name=name):
                params = dict(wordlist=name, words=20, numbers=20, count=1000,
                              prefix='ä' * 64, suffix='ß' * 64, separator=' ')
                longest = max(LISTS[name].entries, key=lambda entry: len(entry.word))
                with (
                    mock.patch.object(app_module.secrets, 'choice',
                                      new=lambda pool: max(pool, key=lambda entry: len(entry.word))),
                    mock.patch.object(app_module.secrets, 'randbelow', side_effect=range(1000)),
                ):
                    status, _, body = get('/v2/' + generator + '.json', params)
                self.assertEqual(status, 200)
                rows = json.loads(body)['data']
                self.assertEqual(len(rows), 1000)
                for i, row in enumerate(rows):
                    tail = f'{i:020d}' + params['suffix']
                    value = params['prefix'] + (longest.word + ' ') * 20 + tail
                    if generator == 'password':
                        self.assertEqual(row, {'password': value})
                    else:
                        short = params['prefix'] + longest.symbol * 20 + ' ' + tail
                        self.assertEqual(row, {'long': value, 'short': short})

    def test_invalid_wordlist(self):
        for generator in WORD_GENERATORS:
            for name in ('', ' ', 'unknown'):
                self.check_errors(generator, {'wordlist': name}, 400, 'invalid_parameter',
                                  "'wordlist' must name an available word list.", 'wordlist')
            self.check_errors(generator, {'wordlist': b'\xff'}, 400, 'invalid_parameter',
                              "'wordlist' must be valid UTF-8.", 'wordlist')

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
            page = parse(body)
            self.assertEqual(list(page.results.items()), [
                (f'{key}-{i}', value)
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
        with mock.patch.object(app_module.generators, '_nanoid_generate_one', side_effect=RuntimeError('private-detail')):
            self.check_errors('nanoid', {}, 500, 'internal_error', 'An internal error occurred.')

    def test_exhaustion_hides_partial_results(self):
        # Exhaust a shortened retry budget with duplicate draws.
        with (
            mock.patch.object(app_module.generators, '_batch_attempts', return_value=range(2)),
            mock.patch.object(app_module.generators, 'generate_password', return_value='private-result'),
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
