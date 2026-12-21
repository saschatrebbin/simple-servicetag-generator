"""Batch generation from validated V2 password parameters."""
import unittest
from unittest import mock

from test_identifier import ENTRIES, app_module
from test_validation import query
from errors import ApiError
from validation import parse


class PasswordGenerationTests(unittest.TestCase):
    def test_default_result_and_metadata(self):
        params = parse('password', query())
        with mock.patch.object(app_module.secrets, 'choice', side_effect=[ENTRIES['A'], ENTRIES['B']]), \
             mock.patch.object(app_module.secrets, 'randbelow', return_value=7):
            data, meta = app_module.generators.password_result(params)
        self.assertEqual(data, [{'password': 'Alfa-Bravo-007'}])
        self.assertEqual(meta, dict(params, wordlist_size=26))

    def test_full_word_pool_retries_duplicates_and_preserves_affixes(self):
        words = tuple(ENTRIES.values())
        params = parse('password', query(count=len(words), words=1, numbers=0,
                                         prefix='Ä ', suffix='ß'))
        with mock.patch.object(app_module.secrets, 'choice', side_effect=[words[0], *words]), \
             mock.patch.object(app_module.secrets, 'randbelow', side_effect=AssertionError):
            data, meta = app_module.generators.password_result(params)
        self.assertEqual(data, [{'password': 'Ä ' + word.word + 'ß'} for word in words])
        self.assertEqual(meta, dict(params, wordlist_size=26))

    def test_impossible_count_fails_before_generation(self):
        for words, numbers, count in ((1, 0, 27), (1, 1, 261), (2, 0, 677)):
            params = parse('password', query(count=count, words=words, numbers=numbers,
                                             prefix='P', suffix='S'))
            with self.subTest(count=count), mock.patch.object(
                app_module.generators, 'generate_password', side_effect=AssertionError
            ) as draw:
                with self.assertRaises(ApiError) as error:
                    app_module.generators.password_result(params)
                draw.assert_not_called()
                self.assertEqual(error.exception.code, 'invalid_combination')
                self.assertEqual(error.exception.parameter, 'count')

    def test_repeated_values_exhaust_draw_budget_without_partial_result(self):
        for count, budget in ((2, 1000), (11, 1100)):
            params = parse('password', query(count=count))
            with self.subTest(count=count), mock.patch.object(
                app_module.generators, 'generate_password', return_value='Alfa-Bravo-007'
            ) as draw:
                with self.assertRaises(ApiError) as error:
                    app_module.generators.password_result(params)
                self.assertEqual(error.exception.code, 'generation_exhausted')
                self.assertEqual(draw.call_count, budget)
                self.assertNotIn('Alfa-Bravo-007', error.exception.message)

    def test_maximum_workload_with_empty_separator(self):
        prefix, suffix = 'P' * 64, 'S' * 64
        params = parse('password', query(count=1000, words=20, numbers=20, separator='',
                                         prefix=prefix, suffix=suffix))
        with mock.patch.object(app_module.secrets, 'choice', new=lambda words: words[0]), \
             mock.patch.object(app_module.secrets, 'randbelow', side_effect=range(1000)):
            data, meta = app_module.generators.password_result(params)
        self.assertEqual(data, [
            {'password': prefix + 'Alfa' * 20 + f'{i:020d}' + suffix} for i in range(1000)
        ])
        self.assertEqual(meta, dict(params, wordlist_size=26))


if __name__ == '__main__':
    unittest.main()
