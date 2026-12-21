"""V2 parameter validation using Bottle's actual WSGI query decoding."""
import string
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from test_identifier import app_module
from errors import ApiError
from validation import parse


WORD_GENERATORS = ('password', 'identifier')
GENERATORS = (*WORD_GENERATORS, 'nanoid')


def query(**params):
    return app_module.bottle.BaseRequest({'QUERY_STRING': urlencode(params)}).query


class ValidationTests(unittest.TestCase):
    def assert_invalid(self, generator, name, value):
        with self.subTest(generator=generator, parameter=name, value=value):
            with self.assertRaises(ApiError) as error:
                parse(generator, query(**{name: value}))
            self.assertEqual(error.exception.code, 'invalid_parameter')
            self.assertEqual(error.exception.parameter, name)
            self.assertTrue(error.exception.message)

    def test_defaults(self):
        common = dict(count=1, prefix='', suffix='')
        for generator, words in (('password', 2), ('identifier', 5)):
            self.assertEqual(parse(generator, query()),
                             dict(common, words=words, numbers=3, separator='-', wordlist='international'))
        self.assertEqual(parse('nanoid', query()),
                         dict(common, length=21, digits=True, lower=True, upper=True, special=False))

    def test_wordlist_selection(self):
        for generator in WORD_GENERATORS:
            for value in ('international', 'INTERNATIONAL', '  InTerNaTioNal\t'):
                self.assertEqual(parse(generator, query(wordlist=value)), parse(generator, query()))
            for value in ('', ' \t', 'de', 'german', 'din', 'unknown', '../international'):
                self.assert_invalid(generator, 'wordlist', value)

    def test_wordlist_uses_registered_ids_and_preserves_affixes(self):
        registry = {'test-2022': object(), 'test-2022-ascii': object()}
        with patch('wordlists.get_wordlist', side_effect=registry.get):
            for generator in WORD_GENERATORS:
                for name in ('test-2022', 'test-2022-ascii'):
                    params = dict(words=3, numbers=0, count=2, separator='', prefix=' Ä ', suffix=' ß ')
                    result = parse(generator, query(wordlist=f' {name.upper()} ', **params))
                    self.assertEqual(result, dict(params, wordlist=name))

    def test_nanoid_ignores_wordlist(self):
        for value in ('', 'unknown', b'\xff', 'international'):
            self.assertEqual(parse('nanoid', query(wordlist=value)), parse('nanoid', query()))

    def test_integer_bounds_and_invalid_values(self):
        for generators, name, low, high in (
            (GENERATORS, 'count', 1, 1000),
            (WORD_GENERATORS, 'words', 1, 20),
            (WORD_GENERATORS, 'numbers', 0, 20),
            (('nanoid',), 'length', 1, 256),
        ):
            for generator in generators:
                for value in (low, high):
                    with self.subTest(generator=generator, parameter=name, value=value):
                        result = parse(generator, query(**{name: value}))
                        self.assertIs(type(result[name]), int)
                        self.assertEqual(result[name], value)
                for value in (low - 1, high + 1, '', 'abc', '1.5', '1e1'):
                    self.assert_invalid(generator, name, value)

    def test_all_103_affix_characters(self):
        allowed = ''.join(map(chr, range(32, 127))) + 'ÄÖÜäöüßẞ'
        for generator in GENERATORS:
            for char in allowed:
                with self.subTest(generator=generator, char=char):
                    result = parse(generator, query(prefix=char, suffix=char))
                    self.assertEqual((result['prefix'], result['suffix']), (char, char))

    def test_affix_limits_count_decoded_characters_and_preserve_spaces(self):
        for generator in GENERATORS:
            for value in ('', ' Äß+%20 ', 'ẞ' * 64):
                result = parse(generator, query(prefix=value, suffix=value))
                self.assertEqual((result['prefix'], result['suffix']), (value, value))
            for name in ('prefix', 'suffix'):
                for value in ('ä' * 65, '\t', '\r', '\n', '\x00', '\x7f', '\xa0', 'é', '🙂'):
                    self.assert_invalid(generator, name, value)

    def test_word_separators(self):
        for generator in WORD_GENERATORS:
            for value in ('', ' ', *string.punctuation):
                self.assertEqual(parse(generator, query(separator=value))['separator'], value)
            for value in ('a', '0', 'ä', '—', '\t', '\r', '\n', '\x00', '  ', '!-', '!!'):
                self.assert_invalid(generator, 'separator', value)

    def test_malformed_utf8_is_never_a_default_or_a_latin1_character(self):
        # urlencode sends the raw byte as %E4, which would be an allowed ä in Latin-1.
        for generator in GENERATORS:
            for name in parse(generator, query()):
                self.assert_invalid(generator, name, b'\xe4')

    def test_nanoid_flags_keep_case_whitespace_and_fallback_behavior(self):
        for name, default in (('digits', True), ('lower', True), ('upper', True), ('special', False)):
            for values, expected in (((' TrUe ', '1', 'YES'), True),
                                     ((' FALSE ', '0', 'No'), False),
                                     (('', 'unknown', 'on', 'off'), default)):
                for value in values:
                    with self.subTest(parameter=name, value=value):
                        self.assertIs(parse('nanoid', query(**{name: value}))[name], expected)

    def test_unrelated_parameters_are_ignored(self):
        self.assertEqual(parse('nanoid', query(words='bad', separator='abc')), parse('nanoid', query()))
        for generator in WORD_GENERATORS:
            self.assertEqual(parse(generator, query(length='bad', extra='x')), parse(generator, query()))
