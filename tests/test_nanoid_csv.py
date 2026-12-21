"""WSGI tests for the Nano-ID CSV export."""
import csv
import io
import unittest
from unittest import mock

from test_identifier import app_module, get


class NanoIdCsvTests(unittest.TestCase):
    def test_csv_rows_on_both_routes(self):
        cases = (
            (['abc'], {}, 'id\nabc\n', [['id'], ['abc']]),
            (['abc'], {'prefix': ' A,B', 'suffix': '  '}, 'id\n" A,Babc  "\n', [['id'], [' A,Babc  ']]),
            (['b'], {'prefix': 'ÄÖÜä', 'suffix': 'öüßẞ'}, 'id\nÄÖÜäböüßẞ\n', [['id'], ['ÄÖÜäböüßẞ']]),
            (
                ['abc', 'xyz'],
                {'prefix': ',"', 'suffix': 'End'},
                'id\n",""abcEnd"\n",""xyzEnd"\n',
                [['id'], [',"abcEnd'], [',"xyzEnd']],
            ),
        )
        for path in ('/v2/nanoid.csv', '/api/v2/nanoid.csv'):
            for generated_ids, params, expected_body, expected_rows in cases:
                with self.subTest(path=path, params=params):
                    with mock.patch.object(
                        app_module.generators, '_nanoid_generate_one', side_effect=generated_ids
                    ):
                        status, headers, body = get(
                            path, dict(params, count=len(generated_ids), length=3)
                        )

                    self.assertEqual(status, 200)
                    self.assertEqual(headers['Content-Type'], 'text/csv; charset=utf-8')
                    self.assertEqual(body, expected_body)
                    self.assertEqual(
                        list(csv.reader(io.StringIO(body, newline=''), strict=True)),
                        expected_rows,
                    )


if __name__ == '__main__':
    unittest.main()
