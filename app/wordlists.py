"""Load the bundled spelling alphabets once, before accepting requests."""
from dataclasses import dataclass, replace
import json
from pathlib import Path
import re
import string
from types import MappingProxyType
from urllib.parse import urlsplit


DEFAULT_ID = 'international'
_DIRECTORY = Path(__file__).resolve().parent / 'wordlists'
_GERMAN_ID = 'din5009-2022'
_FILES = (_DIRECTORY / 'international.json', _DIRECTORY / 'din5009-2022.json')
_UMLAUTS = str.maketrans({'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue',
                          'ä': 'ae', 'ö': 'oe', 'ü': 'ue'})


@dataclass(frozen=True)
class WordEntry:
    symbol: str
    word: str


@dataclass(frozen=True)
class WordList:
    id: str
    name: str
    entries: tuple[WordEntry, ...]
    description: str = ''
    language: str = ''
    version: str = ''
    source: str = ''
    attribution: str | None = None
    license: str | None = None
    changes: str | None = None
    derived_from: str | None = None

    @property
    def size(self):
        return len(self.entries)

    @property
    def ascii_only(self):
        return all(entry.symbol.isascii() and entry.word.isascii() for entry in self.entries)


def _text(value):
    if not isinstance(value, str) or not value or value.strip() != value or not value.isprintable():
        raise ValueError('Expected non-empty printable text without surrounding whitespace')
    return value


def _validate(wordlist):
    if not wordlist.entries:
        raise ValueError('Empty word list')
    symbols = set()
    words = set()
    for entry in wordlist.entries:
        if len(_text(entry.symbol)) != 1 or entry.symbol in symbols:
            raise ValueError('Expected a unique single-character symbol')
        if _text(entry.word) in words:
            raise ValueError('Duplicate word')
        symbols.add(entry.symbol)
        words.add(entry.word)
    return wordlist


def _read(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or not isinstance(data.get('entries'), list):
        raise ValueError('Expected an object with an entries array')
    metadata = {key: _text(data.get(key))
                for key in ('id', 'name', 'description', 'language', 'source', 'version')}
    # Reserve the help path and keep format suffixes distinct from IDs.
    if data['id'] == 'help' or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', data['id']):
        raise ValueError('Invalid or reserved word list ID')
    for key in ('attribution', 'license', 'changes'):
        if data.get(key) is not None:
            metadata[key] = _text(data[key])
    for key in ('source', 'attribution', 'license'):
        if key in metadata:
            url = urlsplit(metadata[key])
            if url.scheme != 'https' or not url.hostname or any(c.isspace() for c in metadata[key]):
                raise ValueError('Expected an HTTPS link')
    entries = []
    for item in data['entries']:
        if not isinstance(item, dict):
            raise ValueError('Expected a symbol and word object')
        entries.append(WordEntry(item.get('symbol'), item.get('word')))
    return _validate(WordList(entries=tuple(entries), **metadata))


def derive_ascii_wordlist(source):
    """Select by symbol, preserving order and spelling apart from umlauts."""
    entries = tuple(WordEntry(entry.symbol, entry.word.translate(_UMLAUTS))
                    for entry in _validate(source).entries
                    if entry.symbol in string.ascii_uppercase)
    if len(entries) != 26 or not all(entry.word.isascii() for entry in entries):
        raise ValueError('Expected ASCII words for all symbols A–Z')
    # Transliteration can introduce duplicate words even for a valid source.
    changes = 'The project ASCII variant keeps symbols A-Z and transliterates umlauts in words.'
    return _validate(replace(
        source, id=source.id + '-ascii', name=source.name + ' (ASCII)', entries=entries,
        description='Project ASCII variant of the ' + source.name + '.',
        version=source.version + '-project-1', derived_from=source.id,
        changes=f'{source.changes} {changes}' if source.changes else changes,
    ))


def load_wordlists(paths=_FILES):
    """Fail startup if any explicitly bundled resource is missing or invalid."""
    lists = {}
    for path in paths:
        try:
            wordlist = _read(path)
        except (OSError, ValueError) as error:
            raise ValueError(f'Cannot load word list {path}: {error}') from error
        if wordlist.id in lists:
            raise ValueError(f'Duplicate word list ID: {wordlist.id}')
        lists[wordlist.id] = wordlist
    default = lists.get(DEFAULT_ID)
    if not default or ''.join(entry.symbol for entry in default.entries) != string.ascii_uppercase:
        raise ValueError('Expected the international alphabet in A–Z order')
    german = lists.get(_GERMAN_ID)
    if not german or {entry.symbol for entry in german.entries} != set(string.ascii_uppercase + 'ÄÖÜẞ'):
        raise ValueError('Expected the German alphabet with Ä, Ö, Ü and ẞ')
    ascii_list = derive_ascii_wordlist(german)
    if ascii_list.id in lists:
        raise ValueError(f'Duplicate word list ID: {ascii_list.id}')
    lists[ascii_list.id] = ascii_list
    return MappingProxyType(lists)


WORDLISTS = load_wordlists()


def get_wordlist(list_id):
    return WORDLISTS.get(list_id)


def available_wordlists():
    return tuple(WORDLISTS)
