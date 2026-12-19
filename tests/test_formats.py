"""Success response contracts for the V2 generators."""
import csv
import io
import json
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

from test_identifier import APP_DIR, app_module
from errors import ApiError
from formats import render, resolve_format


DATA = {
    'password': [{'password': 'Ä<&,"Delta'}, {'password': 'Sierraß'}],
    # Deliberately reverse the keys to check the wire order independently.
    'identifier': [
        {'short': 'Ä<&,"D', 'long': 'Ä<&,"Delta'},
        {'short': 'Sß', 'long': 'Sierraß'},
    ],
    'nanoid': [{'id': 'Ä<&,"7'}, {'id': 'Aß'}],
}
META = {'count': 2, 'prefix': 'Ä<&,"', 'suffix': ''}


class FormatTests(unittest.TestCase):
    def test_default_and_alias(self):
        self.assertEqual(resolve_format(), 'text')
        for suffix in (None, '', 'txt'):
            with self.subTest(suffix=suffix):
                self.assertEqual(resolve_format(suffix), 'text')

    def test_canonical_formats(self):
        for suffix in ('text', 'json', 'xml', 'html', 'csv'):
            with self.subTest(suffix=suffix):
                self.assertEqual(resolve_format(suffix), suffix)

    def test_unsupported_format(self):
        with self.assertRaises(ApiError) as error:
            resolve_format('yaml')
        self.assertEqual(error.exception.code, 'unsupported_format')
        self.assertTrue(error.exception.message)

    def render_body(self, generator, fmt, content_type):
        response = render(generator, DATA[generator], META, fmt)
        self.assertIsInstance(response, app_module.bottle.HTTPResponse)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, content_type + '; charset=utf-8')
        return response.body

    def test_text_lines(self):
        for generator, expected in (
            ('password', 'Ä<&,"Delta\nSierraß\n'),
            ('identifier', 'Ä<&,"Delta (Ä<&,"D)\nSierraß (Sß)\n'),
            ('nanoid', 'Ä<&,"7\nAß\n'),
        ):
            with self.subTest(generator=generator):
                self.assertEqual(self.render_body(generator, 'text', 'text/plain'), expected)

    def test_json_round_trip(self):
        for generator, data in DATA.items():
            with self.subTest(generator=generator):
                body = self.render_body(generator, 'json', 'application/json')
                self.assertEqual(json.loads(body), {'data': data, 'meta': META})

    def test_single_result_keeps_collection_structure(self):
        data = DATA['password'][:1]
        meta = {'count': 1}
        body = render('password', data, meta, 'json').body
        self.assertEqual(json.loads(body), {'data': data, 'meta': meta})
        root = ET.fromstring(render('password', data, meta, 'xml').body)
        self.assertEqual([item.findtext('password') for item in root.findall('data/item')],
                         [data[0]['password']])

    def test_xml_round_trip(self):
        for generator, data in DATA.items():
            with self.subTest(generator=generator):
                root = ET.fromstring(self.render_body(generator, 'xml', 'application/xml'))
                self.assertEqual(root.tag, 'response')
                self.assertEqual([child.tag for child in root], ['data', 'meta'])
                entries = root.find('data')
                self.assertEqual([entry.tag for entry in entries], ['item', 'item'])
                self.assertEqual([{field.tag: field.text for field in entry} for entry in entries], data)
                self.assertEqual({field.tag: field.text or '' for field in root.find('meta')},
                                 {name: str(value) for name, value in META.items()})

    def test_csv_preserves_line_breaks_from_internal_values(self):
        for value in ('a\rb', 'a\nb', 'a\r\nb'):
            with self.subTest(value=value):
                body = render('nanoid', [{'id': value}], {'count': 1}, 'csv').body
                self.assertEqual(list(csv.reader(io.StringIO(body, newline=''))), [['id'], [value]])

    def test_csv_fields_and_lf_endings(self):
        for generator, header in (
            ('password', ['password']),
            ('identifier', ['long', 'short']),
            ('nanoid', ['id']),
        ):
            with self.subTest(generator=generator):
                body = self.render_body(generator, 'csv', 'text/csv')
                self.assertNotIn('\r', body)
                self.assertTrue(body.endswith('\n'))
                reader = csv.DictReader(io.StringIO(body, newline=''))
                self.assertEqual(reader.fieldnames, header)
                self.assertEqual(list(reader), DATA[generator])

    def test_html_uses_generator_template(self):
        for generator, data in DATA.items():
            with self.subTest(generator=generator), mock.patch('formats.template', return_value='<p>Ä</p>') as page:
                self.assertEqual(self.render_body(generator, 'html', 'text/html'), '<p>Ä</p>')
                page.assert_called_once_with(generator, data=data, meta=META,
                                             template_lookup=[str(APP_DIR / 'templates')])
