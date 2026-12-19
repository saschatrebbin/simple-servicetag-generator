"""HTTP response contracts for the non-CSV Nano-ID formats."""

from html import unescape
from itertools import product
import json
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

from test_html import parse
from test_identifier import app_module, get


class NanoIdResponseTests(unittest.TestCase):
    def test_single_and_multiple_ids_on_both_routes(self):
        formats = {
            '': ('text/plain; charset=utf-8', self.assert_text_response),
            '.text': ('text/plain; charset=utf-8', self.assert_text_response),
            '.json': ('application/json', self.assert_json_response),
            '.xml': ('application/xml', self.assert_xml_response),
            '.html': ('text/html; charset=utf-8', self.assert_html_response),
        }
        prefix, suffix = '  <&" ', " >'  "
        routes = ('/v2/nanoid', '/api/v2/nanoid')
        for route, count, extension in product(routes, (1, 2), formats):
            path = route + extension
            content_type, assert_response = formats[extension]
            values = ['0123', '4567'][:count]
            expected_ids = [prefix + value + suffix for value in values]
            with self.subTest(path=path, count=count):
                with mock.patch.object(app_module, '_nanoid_generate_one', side_effect=values):
                    status, headers, body = get(path, {
                        'count': count, 'length': 4, 'lower': 'false', 'upper': 'false',
                        'prefix': prefix, 'suffix': suffix,
                    })
                self.assertEqual(status, 200)
                self.assertEqual(headers['Content-Type'], content_type)
                assert_response(body, expected_ids)

    def test_xml_rejects_unrepresentable_affixes_before_generation(self):
        for route, key, value in product(
            ('/v2/nanoid', '/api/v2/nanoid'), ('prefix', 'suffix'), ('\ufffe', '\uffff', '\x00')
        ):
            with self.subTest(route=route, key=key, value=value), mock.patch.object(
                app_module, '_nanoid_generate_one'
            ) as generate:
                self.assertEqual(get(route + '.xml', {key: value})[0], 400)
                generate.assert_not_called()

    def assert_text_response(self, body, ids):
        self.assertEqual(body, '\n'.join(ids) + '\n')

    def assert_json_response(self, body, ids):
        self.assertEqual(json.loads(body), {
            'ids': ids, 'count': len(ids), 'length': 4, 'alphabet_size': 10,
        })

    def assert_xml_response(self, body, ids):
        root = ET.fromstring(body)
        self.assertEqual(root.tag, 'response')
        self.assertEqual([element.tag for element in root], ['count', 'length', 'alphabet_size', 'ids'])
        self.assertEqual(root.findtext('count'), str(len(ids)))
        self.assertEqual(root.findtext('length'), '4')
        self.assertEqual(root.findtext('alphabet_size'), '10')
        self.assertEqual([(element.tag, element.text) for element in root.find('ids')],
                         [('id', value) for value in ids])

    def assert_html_response(self, body, ids):
        count = len(ids)
        label = 'ID' if count == 1 else 'IDs'
        self.assertRegex(
            unescape(body),
            rf'<p class="meta">\s*{count} {label}\s+\|\s+Länge: 4\s+\|\s+Alphabet: 10 Zeichen\s*</p>',
        )
        self.assertNotIn('Kollisionswahrsch.', body)
        page = parse(body)
        self.assertEqual(page.results, {f'id-{index}': value for index, value in enumerate(ids)})
        expected_buttons = [f'copyOne({index})' for index in range(count)]
        if count > 1:
            expected_buttons.append('copyAllNano()')
        self.assertEqual(page.buttons, expected_buttons)


if __name__ == '__main__':
    unittest.main()
