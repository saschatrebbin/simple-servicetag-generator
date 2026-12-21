"""Compare the published lists with bundled data and actual full-pool draws."""
import json
import string
import unittest
from unittest.mock import patch

from test_identifier import APP_DIR, app_module, get


class WordListConsistencyTests(unittest.TestCase):
    def test_catalogue_matches_bundled_data(self):
        overview = json.loads(get('/v2/wordlists')[2])
        self.assertEqual(overview['meta'], {'default': 'international', 'count': 3})
        self.assertEqual([(r['id'], r['language'], r['version'], r['size'], r['derived_from'])
                          for r in overview['data']], [
            ('international', 'en', '1', 26, None),
            ('din5009-2022', 'de', '2022-06', 30, None),
            ('din5009-2022-ascii', 'de', '2022-06-project-1', 26, 'din5009-2022'),
        ])
        for row in overview['data']:
            name = row['id']
            with self.subTest(name=name):
                source = row['derived_from'] or name
                resource = APP_DIR / 'wordlists' / (source + '.json')
                raw = json.loads(resource.read_text(encoding='utf-8'))
                expected = raw['entries']
                if row['derived_from']:
                    umlauts = str.maketrans(dict(zip('äöüÄÖÜ', ('ae', 'oe', 'ue', 'Ae', 'Oe', 'Ue'))))
                    expected = [dict(symbol=e['symbol'], word=e['word'].translate(umlauts))
                                for e in expected if e['symbol'] in string.ascii_uppercase]
                detail = json.loads(get('/v2/wordlists/' + name)[2])
                self.assertEqual(detail['data'], expected)
                self.assertEqual(row['size'], len(expected))
                self.assertIs(row['ascii_only'], all(v.isascii() for e in expected for v in e.values()))
                meta = detail['meta']
                self.assertEqual({k: meta[k] for k in row}, row)
                for key in ('source', 'attribution', 'license'):
                    self.assertEqual(meta[key], raw.get(key))
                if raw.get('changes'):
                    self.assertIn(raw['changes'], meta['changes'])

    def test_full_generator_pools_match_the_catalogue(self):
        for name in app_module.wordlists.available_wordlists():
            entries = json.loads(get('/v2/wordlists/' + name)[2])['data']
            params = dict(words=1, numbers=0, wordlist=name, count=len(entries))
            for generator in ('identifier', 'password'):
                # Choose from the actual generator pool, without injecting catalogue values.
                indices = iter(reversed(range(len(entries))))
                with self.subTest(name=name, generator=generator), patch.object(
                    app_module.secrets, 'choice', new=lambda pool: pool[next(indices)]
                ):
                    status, _, body = get('/v2/' + generator + '.json', params)
                    self.assertEqual(status, 200)
                    rows = json.loads(body)['data']
                    if generator == 'identifier':
                        self.assertCountEqual([(r['short'], r['long']) for r in rows],
                                              [(e['symbol'], e['word']) for e in entries])
                    else:
                        self.assertCountEqual([r['password'] for r in rows], [e['word'] for e in entries])
