"""HTTP compatibility contract for the seven V1 generator paths."""

import unittest
from unittest import mock

from test_identifier import app_module, get


class V1CompatibilityTests(unittest.TestCase):
    cases = (
        ('/v1/servicetag', ('delta',), 'delta-007'),
        ('/v1/new', ('delta',), 'delta-007'),
        ('/v1/simplepassword', ('delta', 'sierra'), 'Delta-Sierra-007'),
        ('/v1/simple-password', ('delta', 'sierra'), 'Delta-Sierra-007'),
        (
            '/v1/longpassword',
            ('delta', 'sierra', 'alfa', 'bravo', 'golf'),
            'Delta-Sierra-Alfa-Bravo-Golf-007',
        ),
        (
            '/v1/long-password',
            ('delta', 'sierra', 'alfa', 'bravo', 'golf'),
            'Delta-Sierra-Alfa-Bravo-Golf-007',
        ),
        ('/v1/short-token', 'A1B2C3D4E', '#A1B2C3D4E'),
    )

    def test_every_international_draw_ignores_wordlist(self):
        entries = app_module.wordlists.get_wordlist('international').entries
        for index, entry in enumerate(entries):
            for path, draws, _ in self.cases[:-1]:
                with self.subTest(path=path, symbol=entry.symbol), (
                    mock.patch.object(app_module.secrets, 'choice', side_effect=lambda pool: pool[index])
                ), mock.patch.object(app_module.secrets, 'randbelow', return_value=7):
                    status, headers, body = get(path, {'wordlist': 'unknown'})
                    word = entry.word.lower() if len(draws) == 1 else entry.word
                    self.assertEqual(status, 200)
                    self.assertEqual(headers['Content-Type'], 'text/html; charset=UTF-8')
                    self.assertEqual(body, '-'.join([word] * len(draws) + ['007']))

    def test_exact_response_for_each_path(self):
        for path, draws, expected_body in self.cases:
            with self.subTest(path=path):
                with mock.patch.object(app_module.secrets, 'choice', side_effect=draws), \
                     mock.patch.object(app_module.secrets, 'randbelow', return_value=7):
                    status, headers, body = get(path, {'wordlist': 'unknown'})

                self.assertEqual(status, 200)
                self.assertEqual(headers['Content-Type'], 'text/html; charset=UTF-8')
                self.assertEqual(body, expected_body)

    def test_v2_and_unknown_suffixes_return_404_for_each_path(self):
        for path, _, _ in self.cases:
            for suffix in ('.txt', '.text', '.json', '.xml', '.csv', '.html', '.invalid'):
                with self.subTest(path=path, suffix=suffix):
                    self.assertEqual(get(path + suffix)[0], 404)
