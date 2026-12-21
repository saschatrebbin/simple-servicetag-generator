"""V2 batches from validated parameters, shared by HTTP and diagnostics."""
import secrets

import wordlists
from errors import ApiError


def _batch_attempts(count):
    """Bound retries even when a batch nearly fills its result space."""
    return range(max(1000, count * 100))


def _generate_word_parts(entries, word_count, number_count):
    """Choose the words and number block once for all representations."""
    selected = [secrets.choice(entries) for _ in range(word_count)]
    number = (str(secrets.randbelow(10 ** number_count)).zfill(number_count)
              if number_count > 0 else None)
    return selected, number


def generate_password(entries, word_count, number_count, separator):
    """Generate a password with the specified parameters."""
    selected, number = _generate_word_parts(entries, word_count, number_count)
    words = [entry.word for entry in selected]
    return separator.join(words + ([number] if number is not None else []))


def password_result(params):
    """Build a distinct password batch from validated V2 parameters."""
    count, words, numbers = params['count'], params['words'], params['numbers']
    entries = wordlists.get_wordlist(params['wordlist']).entries
    # Bundled words are prefix-free, so even an empty separator preserves
    # distinct sequences. The digit block has a fixed width.
    if count > len(entries) ** words * 10 ** numbers:
        raise ApiError('invalid_combination',
                       "'count' exceeds the number of possible passwords.", 'count')

    data, seen = [], set()
    # Match the identifier draw limit even when the pool is nearly exhausted.
    for _ in _batch_attempts(count):
        password = generate_password(entries, words, numbers, params['separator'])
        value = params['prefix'] + password + params['suffix']
        if value not in seen:
            seen.add(value)
            data.append({'password': value})
            if len(data) == count:
                return data, dict(params, wordlist_size=len(entries))
    raise ApiError('generation_exhausted',
                   'Unable to generate enough distinct passwords. Try again or reduce count.')


# ---------------------------------------------------------------------------
# Identifier: one set of random components, two related representations.
# ---------------------------------------------------------------------------

def _identifier_generate_one(entries, word_count, number_count, separator, prefix, suffix):
    selected, number = _generate_word_parts(entries, word_count, number_count)
    words = [entry.word for entry in selected]
    long_parts = words + ([number] if number is not None else [])
    short_parts = ["".join(entry.symbol for entry in selected)]
    if number is not None:
        short_parts.append(number)
    return {
        "long": prefix + separator.join(long_parts) + suffix,
        "short": prefix + separator.join(short_parts) + suffix,
    }


def identifier_result(params):
    """Build identifier pairs with distinct short forms from validated parameters."""
    count, words, numbers = params['count'], params['words'], params['numbers']
    separator, prefix, suffix = params['separator'], params['prefix'], params['suffix']
    entries = wordlists.get_wordlist(params['wordlist']).entries
    pool_size = len(entries) ** words * 10 ** numbers
    if count > pool_size:
        raise ApiError('invalid_combination',
                       "'count' exceeds the number of possible short identifiers.", 'count')
    data, seen = [], set()
    # Limit work even when the requested count nearly exhausts the available pool.
    for _ in _batch_attempts(count):
        item = _identifier_generate_one(entries, words, numbers, separator, prefix, suffix)
        if item["short"] not in seen:
            data.append(item)
            seen.add(item["short"])
            if len(data) == count:
                return data, dict(params, wordlist_size=len(entries))
    raise ApiError('generation_exhausted',
                   'Unable to generate enough distinct short identifiers. Reduce count or increase words or numbers.')


# ---------------------------------------------------------------------------
# Nano ID  –  Hilfsfunktionen
# ---------------------------------------------------------------------------

_NANOID_DIGITS = "0123456789"
_NANOID_LOWER = "abcdefghijklmnopqrstuvwxyz"
_NANOID_UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_NANOID_SPECIAL = "-_"


def _nanoid_build_alphabet(digits, lower, upper, special):
    """Combine the enabled character groups."""
    parts = []
    if digits:
        parts.append(_NANOID_DIGITS)
    if lower:
        parts.append(_NANOID_LOWER)
    if upper:
        parts.append(_NANOID_UPPER)
    if special:
        parts.append(_NANOID_SPECIAL)
    return "".join(parts)


def _nanoid_generate_one(size, alphabet):
    """Draw one Nano ID with unbiased, cryptographically secure sampling."""
    alphabet_len = len(alphabet)
    mask = (1 << (alphabet_len - 1).bit_length()) - 1
    # More than half of masked indices are valid. Allow extra draws even for
    # short IDs, but bound the work if every byte is rejected.
    result = []
    for byte in secrets.token_bytes(4 * size + 128):
        idx = byte & mask
        if idx < alphabet_len:
            result.append(alphabet[idx])
            if len(result) == size:
                return "".join(result)
    raise ApiError('generation_exhausted',
                   'Unable to draw enough valid random characters. Try again.')


def nanoid_result(params):
    """Build a distinct Nano ID batch from validated V2 parameters."""
    count, length = params['count'], params['length']
    prefix, suffix = params['prefix'], params['suffix']
    alphabet = _nanoid_build_alphabet(params['digits'], params['lower'],
                                     params['upper'], params['special'])
    if not alphabet:
        raise ApiError('invalid_combination', 'Enable at least one alphabet group.')

    alphabet_size = len(alphabet)
    # Fixed affixes preserve uniqueness and add no choices to the ID pool.
    if count > alphabet_size ** length:
        raise ApiError('invalid_combination',
                       "'count' exceeds the number of possible Nano IDs.", 'count')

    meta = dict(count=count, length=length, alphabet_size=alphabet_size,
                prefix=prefix, suffix=suffix)
    data, seen = [], set()
    # Bound retries when the requested batch nearly fills the ID pool.
    for _ in _batch_attempts(count):
        raw = _nanoid_generate_one(length, alphabet)
        if raw not in seen:
            seen.add(raw)
            data.append({'id': prefix + raw + suffix})
            if len(data) == count:
                return data, meta
    raise ApiError('generation_exhausted',
                   'Unable to generate enough distinct Nano IDs. Reduce count or increase length.')
