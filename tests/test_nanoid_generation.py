"""Request limits and bounded Nano ID generation on both V2 routes."""
import json
import unittest
from unittest import mock

from test_identifier import app_module, get


ROUTES = ('/v2/nanoid.json', '/api/v2/nanoid.json')


class NanoIDGenerationTests(unittest.TestCase):
    def test_defaults(self):
        for path in ROUTES:
            with self.subTest(path=path):
                status, _, body = get(path)
                self.assertEqual(status, 200)
                data = json.loads(body)
                self.assertEqual((data['length'], data['count']), (21, 1))
                self.assertEqual(len(data['ids']), 1)
                self.assertRegex(data['ids'][0], r'^[0-9a-zA-Z]{21}$')

    def test_maximum_length_and_affixes_count_characters(self):
        prefix, suffix = 'ä' * 64, '界' * 64
        for path in ROUTES:
            with self.subTest(path=path), mock.patch.object(
                app_module.secrets, 'token_bytes', side_effect=bytes
            ):
                status, _, body = get(path, {'length': 256, 'prefix': prefix, 'suffix': suffix})
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)['ids'], [prefix + '0' * 256 + suffix])

    def test_invalid_requests_fail_before_drawing(self):
        cases = [
            {'length': 0}, {'length': 257}, {'length': '1.5'},
            {'count': 0}, {'count': 1001}, {'count': 'oops'},
            {'prefix': 'p' * 65}, {'suffix': 's' * 65},
            {'digits': 0, 'lower': 0, 'upper': 0, 'special': 0},
            {'length': 1, 'lower': 0, 'upper': 0, 'count': 11, 'prefix': 'P', 'suffix': 'S'},
        ]
        for path in ROUTES:
            for params in cases:
                with self.subTest(path=path, params=params), mock.patch.object(
                    app_module.secrets, 'token_bytes', side_effect=AssertionError
                ) as draw:
                    self.assertEqual(get(path, params)[0], 400)
                    draw.assert_not_called()

    def test_full_single_digit_pool_rejects_invalid_indices_and_retries_duplicates(self):
        params = {'length': 1, 'count': 10, 'lower': 0, 'upper': 0, 'prefix': 'P', 'suffix': 'S'}
        for path in ROUTES:
            # Mask 0xff to 15 (invalid), then use the low four bits of the next byte.
            draws = [bytes([0xff, 0x10 + i]) for i in [0, *range(10)]]
            with self.subTest(path=path), mock.patch.object(
                app_module.secrets, 'token_bytes', side_effect=draws
            ):
                status, _, body = get(path, params)
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)['ids'], [f'P{i}S' for i in range(10)])

    def test_maximum_count_can_fill_three_digit_pool(self):
        params = {'length': 3, 'count': 1000, 'lower': 0, 'upper': 0}
        expected = [f'{i:03d}' for i in range(1000)]
        for path in ROUTES:
            with self.subTest(path=path), mock.patch.object(
                app_module, '_nanoid_generate_one', side_effect=expected
            ):
                status, _, body = get(path, params)
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)['ids'], expected)

    def test_duplicate_budget_exhaustion_returns_no_partial_result(self):
        for path in ROUTES:
            for count, budget in ((2, 1000), (11, 1100)):
                with self.subTest(path=path, count=count), mock.patch.object(
                    app_module, '_nanoid_generate_one', side_effect=['A'] * budget
                ) as draw:
                    status, _, body = get(path, {'length': 1, 'count': count, 'prefix': 'partial-'})
                    self.assertEqual(status, 503)
                    self.assertEqual(draw.call_count, budget)
                    self.assertNotIn('partial-A', body)

    def test_character_budget_exhaustion_returns_no_partial_result(self):
        for path in ROUTES:
            with self.subTest(path=path), mock.patch.object(
                app_module.secrets, 'token_bytes', side_effect=[b'\x00', b'\xff' * 132]
            ) as draw:
                status, _, body = get(path, {'length': 1, 'count': 2, 'prefix': 'partial-'})
                self.assertEqual(status, 503)
                self.assertEqual(draw.call_count, 2)
                self.assertNotIn('partial-0', body)


if __name__ == '__main__':
    unittest.main()
