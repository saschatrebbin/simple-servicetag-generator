"""Public catalogue projections and HTTP routing boundaries."""
import json
from unittest import TestCase, mock

from test_identifier import app_module, get

catalog = app_module.wordlist_catalog
BASES = ('/v2/wordlists', '/api/v2/wordlists')


class CatalogTests(TestCase):
    def test_summary_fields_and_details(self):
        rows, meta = catalog.catalog_overview()
        self.assertEqual(meta, {'count': 3, 'default': 'international'})
        self.assertEqual([row['id'] for row in rows],
                         ['international', 'din5009-2022', 'din5009-2022-ascii'])
        for row in rows:
            self.assertEqual(set(row), {'id', 'name', 'description', 'language', 'version',
                                        'size', 'ascii_only', 'derived_from'})
            pairs, details = catalog.catalog_detail(row['id'].upper())
            self.assertEqual(set(details), set(row) | {'source', 'license', 'attribution', 'changes'})
            self.assertEqual({k: details[k] for k in row}, row)
            self.assertEqual(len(pairs), row['size'])
            self.assertTrue(all(set(pair) == {'symbol', 'word'} for pair in pairs))

    def test_format_before_lookup_and_unknown_list(self):
        for base in BASES:
            for suffix in ('.pdf', '/unknown.pdf', '/international.csv.xml'):
                status, _, body = get(base + suffix)
                self.assertEqual(status, 400)
                self.assertEqual(json.loads(body)['error']['code'], 'unsupported_format')
            for suffix in ('/unknown', '/de', '/german', '/din'):
                status, _, body = get(base + suffix)
                self.assertEqual(status, 404)
                self.assertEqual(json.loads(body)['error']['code'], 'not_found')
            for path in ('/', '/international/extra', '/../wordlists.json'):
                self.assertEqual(get(base + path)[0], 404)

    def test_defaults_ignore_query_parameters(self):
        for base in BASES:
            for path in ('', '/INTERNATIONAL'):
                self.assertEqual(get(base + path, {'count': 1, 'words': 5, 'format': 'csv'})[2],
                                 get(base + path.lower() + '.json')[2])

    def test_internal_error_redacted(self):
        with mock.patch.object(catalog, 'catalog_overview', side_effect=ValueError('private detail')):
            status, _, body = get(BASES[0])
        self.assertEqual(status, 500)
        self.assertEqual(json.loads(body)['error']['code'], 'internal_error')
        self.assertNotIn('private detail', body)
