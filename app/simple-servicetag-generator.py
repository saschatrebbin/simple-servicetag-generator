import datetime
import time
import random
import string
import secrets
import os
import json
from pathlib import Path

import bottle
from bottle import route, run, request, response

import formats
import validation
import wordlists
from errors import ApiError, render_error

secure_random = random.SystemRandom()
start_time = time.time()
request_count = 0
# Resolve templates from this module, independently of the process working directory.
TEMPLATE_LOOKUP = [str(Path(__file__).resolve().parent / 'templates')]
# The help file is a runtime resource, resolved independently of the working directory.
HELP_DATA_PATH = Path(__file__).resolve().parent / 'api-help.json'

# V1 ServiceTag historically emits the international words in lowercase.
prefixlist_international = tuple(
    entry.word.lower() for entry in wordlists.get_wordlist(wordlists.DEFAULT_ID).entries
)
upper_limit = 999
padding = 3

@route('/health')
def health_check():
    global request_count

    uptime = time.time() - start_time
    
    response.content_type = 'application/json'
    return json.dumps({
        'status': 'healthy',
        'timestamp': datetime.datetime.now().isoformat(),
        'uptime_seconds': round(uptime, 2),
        'requests_processed': request_count
    })

# Middleware zum Zählen der Anfragen
@bottle.hook('after_request')
def count_request():
    global request_count
    request_count += 1


def _read_help_data():
    """Read the maintained help data when needed, without blocking generators."""
    with HELP_DATA_PATH.open(encoding='utf-8') as source:
        data = json.load(source)
    if not isinstance(data, dict) or not data:
        raise ValueError('Help data must contain endpoint entries')
    paths = set()
    for identifier, entry in data.items():
        if not isinstance(identifier, str) or not isinstance(entry, dict):
            raise ValueError('Invalid help entry')
        if any(not isinstance(entry.get(key), str) or not entry[key]
               for key in ('name', 'summary', 'method', 'path')):
            raise ValueError('Invalid help entry fields')
        aliases = entry.get('aliases', [])
        if not isinstance(aliases, list) or any(not isinstance(path, str) for path in aliases):
            raise ValueError('Invalid help aliases')
        if not isinstance(entry.get('parameters'), dict):
            raise ValueError('Invalid help parameters')
        if not isinstance(entry.get('generator_formats'), list) or not isinstance(entry.get('examples'), list):
            raise ValueError('Invalid help formats or examples')
        for path in [entry['path'], *aliases]:
            if not path.startswith('/') or path in paths:
                raise ValueError('Invalid or duplicate help path')
            paths.add(path)
    return data


def _help_error(status, message):
    response.status = status
    response.content_type = 'application/json; charset=utf-8'
    return json.dumps({'error': message})


@route('/help')
@route('/help.html')
def help_overview():
    try:
        data = _read_help_data()
    except (OSError, ValueError, TypeError):
        return _help_error(500, 'Help information unavailable.')
    endpoints = []
    for identifier, entry in data.items():
        endpoints.append({
            'id': identifier,
            'name': entry['name'],
            'summary': entry['summary'],
            'method': entry['method'],
            'path': entry['path'],
            'aliases': entry.get('aliases', []),
            'help': entry['path'] + '/help',
        })
    if request.path == '/help.html':
        response.content_type = 'text/html; charset=utf-8'
        return bottle.template('help_overview', endpoints=endpoints, template_lookup=TEMPLATE_LOOKUP)
    response.content_type = 'application/json; charset=utf-8'
    return json.dumps({'endpoints': endpoints})


@route('/<endpoint_path:path>/help')
@route('/<endpoint_path:path>/help.html')
def endpoint_help(endpoint_path):
    try:
        data = _read_help_data()
    except (OSError, ValueError, TypeError):
        return _help_error(500, 'Help information unavailable.')
    requested = '/' + endpoint_path
    for identifier, entry in data.items():
        if requested in [entry['path'], *entry.get('aliases', [])]:
            if request.path.endswith('/help.html'):
                response.content_type = 'text/html; charset=utf-8'
                return bottle.template('help_detail', entry=entry, format_value=json.dumps,
                                       template_lookup=TEMPLATE_LOOKUP)
            response.content_type = 'application/json; charset=utf-8'
            return json.dumps(dict(entry, id=identifier, help=entry['path'] + '/help'))
    return _help_error(404, 'Help information not found.')


# v1 routes
@route('/v1/servicetag')
@route('/v1/new')
def generate_servicetag():
    basic_id_parts = []
    basic_id_parts.append(secrets.choice(prefixlist_international))
    basic_id_parts.append("-")
    basic_id_parts.append(str(secrets.randbelow(1000)).zfill(3))
    basic_id = "".join(basic_id_parts)
    return "{0}".format(basic_id)

@route('/v1/simplepassword')
@route('/v1/simple-password')
def generate_simple_password():
    basic_id_parts = []
    basic_id_parts.append(secrets.choice(prefixlist_international).capitalize())
    basic_id_parts.append("-")
    basic_id_parts.append(secrets.choice(prefixlist_international).capitalize())
    basic_id_parts.append("-")
    basic_id_parts.append(str(secrets.randbelow(1000)).zfill(3))
    basic_id = "".join(basic_id_parts)
    return "{0}".format(basic_id)

@route('/v1/longpassword')
@route('/v1/long-password')
def generate_long_password():
    basic_id_parts = []
    basic_id_parts.append(secrets.choice(prefixlist_international).capitalize())
    basic_id_parts.append("-")
    basic_id_parts.append(secrets.choice(prefixlist_international).capitalize())
    basic_id_parts.append("-")
    basic_id_parts.append(secrets.choice(prefixlist_international).capitalize())
    basic_id_parts.append("-")
    basic_id_parts.append(secrets.choice(prefixlist_international).capitalize())
    basic_id_parts.append("-")
    basic_id_parts.append(secrets.choice(prefixlist_international).capitalize())
    basic_id_parts.append("-")
    basic_id_parts.append(str(secrets.randbelow(1000)).zfill(3))
    basic_id = "".join(basic_id_parts)
    return "{0}".format(basic_id)

@route('/v1/short-token')
def generate_short_token():
    return "{0}".format("#" + ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(9)))

# V2 generators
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


def _password_result(params):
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


def _identifier_result(params):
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


def _nanoid_result(params):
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


# Register the V2 generator namespace after the independent help routes.
# This keeps generator errors local to V2, including unknown generator names.
# Bottle registers decorators bottom-up. Match a suffix before the bare name.
@route('/v2/<generator>')
@route('/api/v2/<generator>')
@route('/v2/<generator>.<format_type>')
@route('/api/v2/<generator>.<format_type>')
def v2_generator(generator, format_type='text'):
    handlers = {
        'password': _password_result,
        'identifier': _identifier_result,
        'nanoid': _nanoid_result,
    }
    fmt = 'json'
    try:
        fmt = formats.resolve_format(format_type)
        if generator not in handlers:
            raise ApiError('not_found', 'Unknown generator.')
        params = validation.parse(generator, request.query)
        data, meta = handlers[generator](params)
        return formats.render(generator, data, meta, fmt)
    except ApiError as error:
        return render_error(error, fmt)
    except Exception:
        # Keep tracebacks out of generator responses even in debug mode.
        return render_error(ApiError('internal_error', 'Internal server error.'), fmt)


def _parse_debug(value: str) -> bool:
    """Interpret APP_DEBUG explicitly so non-empty false values do not enable debugging."""
    normalized = value.strip().lower()
    if normalized in {'true', '1', 'yes', 'on'}:
        return True
    if normalized in {'false', '0', 'no', 'off', ''}:
        return False
    raise ValueError(
        'Invalid APP_DEBUG value: use true/1/yes/on, false/0/no/off, or an empty value.'
    )


if __name__ == '__main__':
    run(
        host=os.getenv('APP_IP', '0.0.0.0'),
        port=os.getenv('APP_PORT', '3000'),
        debug=_parse_debug(os.getenv('APP_DEBUG', 'false')),
    )

