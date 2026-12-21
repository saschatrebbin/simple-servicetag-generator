"""Bundled spelling alphabets and synthetic ASCII derivation cases."""
import json
from pathlib import Path
import string
import subprocess
import sys
import tempfile
import unittest

APP_DIR = Path(__file__).resolve().parents[1] / 'app'
sys.path.append(str(APP_DIR))
import wordlists
from wordlists import WordEntry, WordList, derive_ascii_wordlist, load_wordlists


class WordListTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'test.json'
        self.paths = (APP_DIR / 'wordlists' / 'international.json',
                      APP_DIR / 'wordlists' / 'din5009-2022.json', self.path)
        self.sample = dict(id='test', name='Test', source='Synthetic', version='1',
                           entries=[dict(symbol='Ä', word='Two words')])

    def write(self, data):
        self.path.write_text(json.dumps(data), encoding='utf-8')

    def test_bundled_words_are_prefix_free_even_without_separator(self):
        for wordlist in wordlists.WORDLISTS.values():
            words = sorted(entry.word for entry in wordlist.entries)
            for left, right in zip(words, words[1:]):
                self.assertFalse(right.startswith(left), (wordlist.id, left, right))

    def test_international_compatibility(self):
        expected = ('Alfa Bravo Charlie Delta Echo Foxtrot Golf Hotel India Juliett Kilo Lima '
                    'Mike November Oscar Papa Quebec Romeo Sierra Tango Uniform Victor Whiskey '
                    'Xray Yankee Zulu').split()
        alphabet = wordlists.get_wordlist('international')
        self.assertEqual(alphabet.entries, tuple(WordEntry(s, w)
                                                 for s, w in zip(string.ascii_uppercase, expected)))
        self.assertIn('international', wordlists.available_wordlists())
        self.assertIsNone(wordlists.get_wordlist('../test.json'))

    def test_german_mapping_and_ascii(self):
        german = wordlists.get_wordlist('din5009-2022')
        words = {entry.symbol: entry.word for entry in german.entries}
        self.assertEqual(len(words), 30)
        self.assertEqual([words[k] for k in 'ÄÖÜẞY'],
                         ['Umlaut Aachen', 'Umlaut Offenbach', 'Umlaut Unna', 'Eszett', 'Ypsilon'])
        ascii_list = wordlists.get_wordlist('din5009-2022-ascii')
        self.assertEqual(''.join(e.symbol for e in ascii_list.entries), string.ascii_uppercase)
        self.assertEqual([e.word for e in ascii_list.entries if e.word != words[e.symbol]],
                         ['Duesseldorf', 'Koeln', 'Muenchen', 'Nuernberg', 'Tuebingen', 'Voelklingen'])

    def test_missing_or_incomplete_german_list_stops_startup(self):
        with self.assertRaisesRegex(ValueError, 'German alphabet'):
            load_wordlists(self.paths[:1])
        self.write(dict(self.sample, id='din5009-2022'))
        with self.assertRaisesRegex(ValueError, 'German alphabet'):
            load_wordlists([self.paths[0], self.path])

    def test_load_from_another_working_directory(self):
        subprocess.run([sys.executable, '-c',
                        'import sys; sys.path.append(sys.argv[1]); import wordlists',
                        str(APP_DIR)], cwd=self.path.parent, check=True)

    def test_multiword_entry_and_explicit_symbol(self):
        self.write(self.sample)
        self.assertEqual(load_wordlists(self.paths)['test'].entries, (WordEntry('Ä', 'Two words'),))

    def test_invalid_files_and_missing_default(self):
        for content in (None, b'{', b'{"name":"\xff"}'):
            with self.subTest(content=content), self.assertRaisesRegex(ValueError, 'test.json'):
                if content is not None:
                    self.path.write_bytes(content)
                load_wordlists(self.paths)
        self.write(self.sample)
        with self.assertRaises(ValueError):
            load_wordlists([self.path])

    def test_invalid_metadata_and_duplicate_ids(self):
        bad = [None, [], dict(self.sample, id='international'),
               dict(self.sample, id='INTERNATIONAL'), dict(self.sample, id='MixedCase'),
               dict(self.sample, id='din5009-2022-ascii')]
        for key in self.sample:
            partial = self.sample.copy()
            del partial[key]
            bad.extend([partial, dict(self.sample, **{key: 1}), dict(self.sample, **{key: ''})])
        for data in bad:
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.write(data)
                load_wordlists(self.paths)

    def test_invalid_entries(self):
        entry = self.sample['entries'][0]
        bad = [[], [None], [{}], [{'symbol': 'A'}], [{'word': 'Test'}],
               [entry, dict(entry, word='Other')], [entry, dict(entry, symbol='A')],
               [dict(entry, symbol='AB')]]
        for key in ('symbol', 'word'):
            for value in (True, None, '', ' A', 'A ', '\t', 'A\nB', '\x00', '\u200b'):
                bad.append([dict(entry, **{key: value})])
        for entries in bad:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                self.write(dict(self.sample, entries=entries))
                load_wordlists(self.paths)

    def test_ascii_selection_and_transliteration(self):
        source = WordList('test', 'Test', tuple(WordEntry(s, s + ' ÄÖÜäöü')
                                                 for s in string.ascii_uppercase + 'ÄÖÜẞ'))
        result = derive_ascii_wordlist(source)
        self.assertEqual(result.id, 'test-ascii')
        self.assertEqual(result.entries, tuple(WordEntry(s, s + ' AeOeUeaeoeue')
                                               for s in string.ascii_uppercase))

    def test_invalid_ascii_derivation(self):
        rest = tuple(WordEntry(s, 'Test' + s) for s in string.ascii_uppercase[2:])
        for words in (('A',), ('A', 'Bß'), ('Ä', 'Ae')):
            with self.subTest(words=words), self.assertRaises(ValueError):
                start = tuple(WordEntry(s, w) for s, w in zip('AB', words))
                derive_ascii_wordlist(WordList('test', 'Test', start + rest))
