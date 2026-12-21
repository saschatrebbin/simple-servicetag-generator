"""Decode and validate Bottle query parameters for the V2 generators."""
import string

import wordlists
from errors import ApiError


_WORD_DEFAULTS = {'password': 2, 'identifier': 5}
_NANOID_FLAGS = {'digits': True, 'lower': True, 'upper': True, 'special': False}
_AFFIX_LIMIT = 64
_EXTRA_LETTERS = 'ÄÖÜäöüßẞ'
_AFFIX_CHARACTERS = frozenset(string.ascii_letters + string.digits + string.punctuation + ' ' + _EXTRA_LETTERS)


def _value(query, name, default):
    # Bottle's getunicode returns None for both missing and malformed values.
    # Only an absent parameter may use the default without decoding.
    if name not in query:
        return default
    value = query.getunicode(name, encoding='utf-8')
    if value is None:
        raise ApiError('invalid_parameter', f"'{name}' must be valid UTF-8.", name)
    return value


def _integer(query, name, default, minimum, maximum):
    raw = _value(query, name, default)
    try:
        value = int(raw)
    except ValueError:
        raise ApiError('invalid_parameter', f"'{name}' must be an integer.", name) from None
    if not minimum <= value <= maximum:
        raise ApiError('invalid_parameter', f"'{name}' must be between {minimum} and {maximum}.", name)
    return value


def _affix(query, name):
    value = _value(query, name, '')
    if len(value) > _AFFIX_LIMIT:
        raise ApiError('invalid_parameter', f"'{name}' must be at most {_AFFIX_LIMIT} characters.", name)
    if not _AFFIX_CHARACTERS.issuperset(value):
        raise ApiError('invalid_parameter',
                       f"'{name}' may contain only printable ASCII characters and {_EXTRA_LETTERS}.", name)
    return value


def _separator(query):
    value = _value(query, 'separator', '-')
    if value and (len(value) != 1 or value not in string.punctuation + ' '):
        raise ApiError('invalid_parameter',
                       "'separator' must be empty, one space or one ASCII punctuation character.",
                       'separator')
    return value


def _wordlist(query):
    value = _value(query, 'wordlist', wordlists.DEFAULT_ID).strip().lower()
    if wordlists.get_wordlist(value) is None:
        raise ApiError('invalid_parameter', "'wordlist' must name an available word list.", 'wordlist')
    return value


def _boolean(query, name, default):
    value = _value(query, name, '').strip().lower()
    if value in ('true', '1', 'yes'):
        return True
    if value in ('false', '0', 'no'):
        return False
    return default


def parse(generator, query):
    """Return effective values for the parameters used by this generator."""
    params = {
        'count': _integer(query, 'count', 1, 1, 1000),
        'prefix': _affix(query, 'prefix'),
        'suffix': _affix(query, 'suffix'),
    }
    if generator == 'nanoid':
        params['length'] = _integer(query, 'length', 21, 1, 256)
        for name, default in _NANOID_FLAGS.items():
            params[name] = _boolean(query, name, default)
    else:
        params['words'] = _integer(query, 'words', _WORD_DEFAULTS[generator], 1, 20)
        params['numbers'] = _integer(query, 'numbers', 3, 0, 20)
        params['separator'] = _separator(query)
        params['wordlist'] = _wordlist(query)
    return params
