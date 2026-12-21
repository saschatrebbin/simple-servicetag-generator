"""HTTP response contracts for the non-CSV Nano-ID formats."""

from html import unescape
from itertools import product
import json
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

from test_html import parse
from test_identifier import app_module, get


ROUTES = ('/v2/nanoid', '/api/v2/nanoid')


class NanoIdResponseTests(unittest.TestCase):
    def test_single_and_multiple_ids_on_both_routes(self):
        formats = {
            '': ('text/plain; charset=utf-8', self.assert_text_response),
            '.text': ('text/plain; charset=utf-8', self.assert_text_response),
            '.txt': ('text/plain; charset=utf-8', self.assert_text_response),
            '.json': ('application/json; charset=utf-8', self.assert_json_response),
            '.xml': ('application/xml; charset=utf-8', self.assert_xml_response),
            '.html': ('text/html; charset=utf-8', self.assert_html_response),
        }
        prefix, suffix = '  <&" ', " >'  "
        for route, count, extension in product(ROUTES, (1, 2), formats):
            path = route + extension
            content_type, assert_response = formats[extension]
            values = ['0123', '4567'][:count]
            expected_ids = [prefix + value + suffix for value in values]
            with self.subTest(path=path, count=count):
                with mock.patch.object(app_module.generators, '_nanoid_generate_one', side_effect=values):
                    status, headers, body = get(path, {
                        'count': count, 'length': 4, 'lower': 'false', 'upper': 'false',
                        'prefix': prefix, 'suffix': suffix,
                    })
                self.assertEqual(status, 200)
                self.assertEqual(headers['Content-Type'], content_type)
                meta = {'count': count, 'length': 4, 'alphabet_size': 10,
                        'prefix': prefix, 'suffix': suffix}
                assert_response(body, expected_ids, meta)

    def test_all_formats_reject_disallowed_affixes_before_generation(self):
        extensions = ('', '.text', '.txt', '.json', '.xml', '.html', '.csv')
        invalid_values = ('\rEnd', '\nEnd', '\r\nEnd', '\x00', '\ufffe', '\uffff', '終', 'é')
        for route, extension, key, value in product(ROUTES, extensions, ('prefix', 'suffix'), invalid_values):
            path = route + extension
            with self.subTest(path=path, key=key, value=value), mock.patch.object(
                app_module.generators, '_nanoid_generate_one'
            ) as generate:
                self.assertEqual(get(path, {key: value})[0], 400)
                generate.assert_not_called()

    def assert_text_response(self, body, ids, meta):
        self.assertEqual(body, '\n'.join(ids) + '\n')

    def assert_json_response(self, body, ids, meta):
        self.assertEqual(json.loads(body), {'data': [{'id': value} for value in ids], 'meta': meta})

    def assert_xml_response(self, body, ids, meta):
        root = ET.fromstring(body)
        self.assertEqual(root.tag, 'response')
        self.assertEqual([element.tag for element in root], ['data', 'meta'])
        entries = root.find('data')
        self.assertEqual([entry.tag for entry in entries], ['item'] * len(ids))
        self.assertEqual([[(field.tag, field.text) for field in entry] for entry in entries],
                         [[('id', value)] for value in ids])
        self.assertEqual({element.tag: element.text for element in root.find('meta')},
                         {key: str(value) for key, value in meta.items()})

    def assert_html_response(self, body, ids, meta):
        count = meta['count']
        label = 'ID' if count == 1 else 'IDs'
        length, alphabet_size = meta['length'], meta['alphabet_size']
        self.assertRegex(
            unescape(body),
            rf'<p class="meta">\s*{count} {label}\s+\|\s+Length: {length}\s+\|\s+'
            rf'Alphabet size: {alphabet_size}\s*</p>',
        )
        self.assertNotIn('Kollisionswahrsch.', body)
        page = parse(body)
        self.assertEqual(page.results, {f'id-{index}': value for index, value in enumerate(ids)})
        self.assertIn(f'<title>Generated Nano {label}</title>', body)
        self.assertEqual(body.count('>Copy</button>'), count)
        self.assertEqual(body.count('>Copy all</button>'), int(count > 1))


if __name__ == '__main__':
    unittest.main()
