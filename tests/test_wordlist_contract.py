"""Cross-format HTTP contracts for the public catalogue."""
import csv
from html.parser import HTMLParser
import io
from itertools import product
import json
import unittest
from urllib.parse import unquote_to_bytes
from wsgiref.util import setup_testing_defaults
from xml.etree import ElementTree

from test_identifier import app_module, get


BASES = ('/v2/wordlists', '/api/v2/wordlists')
PATHS = ('', '/international', '/din5009-2022', '/din5009-2022-ascii')
MEDIA = {'': 'application/json', '.json': 'application/json', '.xml': 'application/xml',
         '.csv': 'text/csv', '.txt': 'text/plain', '.text': 'text/plain', '.html': 'text/html'}


def request(path, method='GET'):
    # Model the decoded WSGI path, including UTF-8 bytes transported via Latin-1.
    env = dict(PATH_INFO=unquote_to_bytes(path).decode('latin-1'), REQUEST_METHOD=method,
               HTTP_ORIGIN='https://client.example', HTTP_IF_NONE_MATCH='*')
    setup_testing_defaults(env)
    result = {}

    def start_response(status, headers, exc_info=None):
        result.update(status=int(status.split()[0]), headers=dict(headers))

    stream = app_module.bottle.default_app()(env, start_response)
    try:
        body = b''.join(stream).decode('utf-8')
    finally:
        if hasattr(stream, 'close'):
            stream.close()
    return result['status'], result['headers'], body


class Table(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.rows = []
        self.cell = None
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.rows.append([])
        elif tag in ('td', 'th'):
            self.cell = ''

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data

    def handle_endtag(self, tag):
        if tag in ('td', 'th'):
            self.rows[-1].append(' '.join(self.cell.split()))
            self.cell = None


def scalar(value):
    if value is None:
        return ''
    return value if isinstance(value, str) else json.dumps(value)


class WordListContractTests(unittest.TestCase):
    def test_all_representations_agree_with_json(self):
        for path in PATHS:
            reference = json.loads(get(BASES[0] + path)[2])
            rows, meta = reference['data'], reference['meta']
            for base, suffix in product(BASES, MEDIA):
                url = base + path + suffix
                with self.subTest(url=url):
                    status, headers, body = request(url)
                    self.assertEqual(status, 200)
                    self.assertEqual(headers['Content-Type'], MEDIA[suffix] + '; charset=utf-8')
                    self.assertFalse({'etag', 'cache-control', 'access-control-allow-origin'}
                                     .intersection(key.lower() for key in headers))
                    if suffix in ('.csv', '.txt', '.text'):
                        self.assertTrue(body.endswith('\n'))
                        self.assertNotIn('\r', body)
                        self.assertIn('/docs/wordlists.md>; rel="describedby"', headers['Link'])
                        if meta.get('license'):
                            self.assertIn(f'<{meta["license"]}>; rel="license"', headers['Link'])
                    if suffix in ('', '.json'):
                        self.assertEqual(json.loads(body), reference)
                    elif suffix == '.xml':
                        root = ElementTree.fromstring(body)
                        self.assertEqual(root.tag, 'response')
                        self.assertEqual([{v.tag: v.text or '' for v in node}
                                          for node in root.findall('data/item')],
                                         [{k: scalar(v) for k, v in row.items()} for row in rows])
                        self.assertEqual({v.tag: v.text or '' for v in root.find('meta')},
                                         {k: scalar(v) for k, v in meta.items()})
                    elif suffix == '.csv':
                        fields = ['symbol', 'word'] if path else [
                            'id', 'name', 'language', 'size', 'version', 'ascii_only', 'derived_from']
                        self.assertEqual(list(csv.reader(io.StringIO(body, newline=''))),
                                         [fields] + [[scalar(row[k]) for k in fields] for row in rows])
                    elif suffix == '.html':
                        if path:
                            expected = [[r['symbol'], r['word']] for r in rows]
                        else:
                            expected = [
                                [r['name'] + (' (default)' if r['id'] == meta['default'] else ''),
                                 {'en': 'English', 'de': 'German'}[r['language']], str(r['size']),
                                 'Yes' if r['ascii_only'] else 'No'] for r in rows]
                        self.assertEqual(Table(body).rows[1:], expected)
                    else:
                        fields = ['symbol', 'word'] if path else ['id']
                        self.assertEqual(body.splitlines(), ['\t'.join(r[k] for k in fields) for r in rows])

    def test_read_only(self):
        for base, path, method in product(BASES, PATHS, ('POST', 'PUT', 'DELETE')):
            with self.subTest(base=base, path=path, method=method):
                self.assertEqual(request(base + path, method)[0], 405)

    def test_missing_resource_formats_and_decoded_paths(self):
        for base, suffix in product(BASES, MEDIA):
            with self.subTest(base=base, suffix=suffix):
                status, headers, body = request(base + '/%C3%84' + suffix)
                self.assertEqual(status, 404)
                self.assertIn('not_found', body)
                self.assertEqual(headers['Content-Type'].split(';')[0],
                                 'text/plain' if suffix == '.csv' else MEDIA[suffix])
                self.assertNotIn('Traceback', body)
        for base in BASES:
            self.assertEqual(request(base + '/..%2Fapi-help.json')[0], 404)
            self.assertEqual(request(base + '/%69nternational')[2], get(base + '/international')[2])
