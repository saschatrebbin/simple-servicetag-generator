"""Catalogue navigation, accessible tables, provenance and output escaping."""
from html import unescape
import unittest
from unittest.mock import patch

from test_identifier import app_module, get


class WordListHtmlTests(unittest.TestCase):
    def page(self, path):
        status, headers, body = get(path + '.html')
        self.assertEqual(status, 200)
        self.assertIn('text/html', headers['Content-Type'])
        self.assertIn('<html lang="en">', body)
        self.assertIn('href="/v2/wordlists/help.html"', body)
        self.assertNotIn('<script', body)
        self.assertNotIn('<button', body)
        for ext in ('json', 'xml', 'csv', 'txt'):
            self.assertIn(f'href="{path}.{ext}"', body)
            self.assertEqual(get(path + '.' + ext)[0], 200)
        return body

    def test_overview_and_detail_navigation(self):
        overview = self.page('/v2/wordlists')
        self.assertIn('<h1>Available word lists</h1>', overview)
        self.assertEqual(overview.count('(default)'), 1)
        self.assertEqual(overview.count('scope="row"'), 3)
        for key in app_module.wordlists.available_wordlists():
            with self.subTest(key=key):
                item = app_module.wordlists.get_wordlist(key)
                path = '/v2/wordlists/' + key
                self.assertIn(f'href="{path}.html">{item.name}</a>', overview)
                detail = self.page(path)
                self.assertIn('href="/v2/wordlists.html"', detail)
                self.assertIn(f'<h1>{item.name}</h1>', detail)
                self.assertIn(f'<dd>{item.version}</dd>', detail)
                self.assertEqual(detail.count('scope="row"'), item.size)
                self.assertIn(f'href="{item.source}"', unescape(detail))
                if item.derived_from:
                    self.assertIn(f'href="/v2/wordlists/{item.derived_from}.html"', detail)
                else:
                    self.assertNotIn('Derived from', detail)
                if item.attribution:
                    self.assertIn(f'href="{item.attribution}"', unescape(detail))
                    self.assertIn(f'href="{item.license}"', detail)
                    self.assertIn('Wikipedia contributors', detail)
                else:
                    self.assertNotIn('Contributor history', detail)
                    self.assertNotIn('None', detail)
                for entry in item.entries:
                    self.assertIn(f'>{entry.symbol}</th>', detail)
                    self.assertIn(f'>{entry.word}</td>', detail)

    def test_markup_and_unsafe_links(self):
        catalog = app_module.wordlist_catalog
        pairs, meta = catalog.catalog_detail('international')
        dangerous = '<img src=x>'
        pairs[0]['word'] = dangerous
        meta.update(name=dangerous, description=dangerous, changes=dangerous,
                    source='javascript:alert(1)', attribution='data:text/plain,x',
                    license='http://example.org')
        with patch.object(catalog, 'catalog_detail', return_value=(pairs, meta)):
            status, _, page = get('/v2/wordlists/international.html')
        self.assertEqual(status, 200)
        self.assertNotIn(dangerous, page)
        self.assertIn('&lt;img src=x&gt;', page)
        for value in ('javascript:', 'data:text', 'http://example.org'):
            self.assertNotIn(value, page)
