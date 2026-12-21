"""Word list response formats with controlled catalogue data."""
import csv
import io
import json
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

from test_identifier import APP_DIR
from formats import render, resolve_format


BASE = dict(id='sample', name='A, "B"', description='Ä < Ö & Ü', language='de',
            size=2, version='1', ascii_only=False, derived_from=None)
DERIVED = dict(BASE, id='sample-ascii', name='ASCII', description='A & B',
               size=1, ascii_only=True, derived_from='sample')
OVERVIEW = ('wordlists', [BASE, DERIVED], dict(count=2, default='sample'))
DETAIL = ('wordlist_detail', [dict(symbol='Ä', word='Two words'), dict(symbol='ẞ', word='A, "B"')],
          dict(BASE, source='a&b', attribution=None, license=None, changes=None))


class WordListFormatTests(unittest.TestCase):
    def test_json_default_keeps_explicit_text(self):
        for suffix in (None, ''):
            self.assertEqual(resolve_format(suffix, default='json'), 'json')
            self.assertEqual(resolve_format(suffix), 'text')
        for suffix in ('txt', 'text'):
            self.assertEqual(resolve_format(suffix, default='json'), 'text')

    def test_json_types(self):
        for resource, data, meta in (OVERVIEW, DETAIL):
            body = render(resource, data, meta, 'json').body
            self.assertEqual(json.loads(body), dict(data=data, meta=meta))
            self.assertIn('Ä', body)

    def test_xml_fields_and_metadata(self):
        root = ET.fromstring(render(*OVERVIEW, 'xml').body)
        first, second = root.findall('data/item')
        self.assertEqual(first.findtext('description'), BASE['description'])
        self.assertEqual(first.findtext('size'), '2')
        self.assertEqual(first.findtext('ascii_only'), 'false')
        self.assertEqual(first.findtext('derived_from'), '')
        self.assertEqual(second.findtext('ascii_only'), 'true')
        self.assertEqual(second.findtext('derived_from'), 'sample')
        root = ET.fromstring(render(*DETAIL, 'xml').body)
        self.assertEqual([item.findtext('symbol') for item in root.findall('data/item')], ['Ä', 'ẞ'])
        self.assertEqual(root.findtext('meta/attribution'), '')
        self.assertEqual(root.findtext('meta/ascii_only'), 'false')
        self.assertEqual(root.findtext('meta/source'), 'a&b')

    def test_text_rows(self):
        self.assertEqual(render(*OVERVIEW, 'text').body, 'sample\nsample-ascii\n')
        self.assertEqual(render(*DETAIL, 'text').body, 'Ä\tTwo words\nẞ\tA, "B"\n')

    def test_csv_rows(self):
        for args, expected in (
            (OVERVIEW, [
                ['id', 'name', 'language', 'size', 'version', 'ascii_only', 'derived_from'],
                ['sample', 'A, "B"', 'de', '2', '1', 'false', ''],
                ['sample-ascii', 'ASCII', 'de', '1', '1', 'true', 'sample'],
            ]),
            (DETAIL, [['symbol', 'word'], ['Ä', 'Two words'], ['ẞ', 'A, "B"']]),
        ):
            body = render(*args, 'csv').body
            self.assertNotIn('\r', body)
            self.assertTrue(body.endswith('\n'))
            self.assertEqual(list(csv.reader(io.StringIO(body, newline=''))), expected)

    def test_template_context(self):
        for resource, data, meta in (OVERVIEW, DETAIL):
            with mock.patch('formats.template', return_value='<p>Ä</p>') as page:
                response = render(resource, data, meta, 'html')
                self.assertEqual(response.body, '<p>Ä</p>')
                page.assert_called_once_with(resource, data=data, meta=meta,
                                             template_lookup=[str(APP_DIR / 'templates')])
