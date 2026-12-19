import datetime
import time
import random
import string
import secrets
import os
import json
import csv
import io
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom

import bottle
from bottle import route, run, request, response, HTTPError

secure_random = random.SystemRandom()
start_time = time.time()
request_count = 0
# Resolve templates from this module, independently of the process working directory.
TEMPLATE_LOOKUP = [str(Path(__file__).resolve().parent / 'templates')]
# The help file is a runtime resource, resolved independently of the working directory.
HELP_DATA_PATH = Path(__file__).resolve().parent / 'api-help.json'

prefixlist_international = ("alfa", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliett", "kilo", "lima", "mike", "november", "oscar", "papa", "quebec", "romeo", "sierra", "tango", "uniform", "victor", "whiskey", "xray", "yankee", "zulu")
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

# v2 routes
def _generate_word_parts(word_count, number_count):
    """Choose the words and number block once for all representations."""
    words = [secrets.choice(prefixlist_international).capitalize()
             for _ in range(word_count)]
    number = (str(secrets.randbelow(10 ** number_count)).zfill(number_count)
              if number_count > 0 else None)
    return words, number


def generate_password(word_count=2, number_count=3, separator="-"):
    """Generate a password with the specified parameters."""
    words, number = _generate_word_parts(word_count, number_count)
    return separator.join(words + ([number] if number is not None else []))


def _password_result(params):
    """Build a distinct password batch from validated V2 parameters."""
    from errors import ApiError

    count, words, numbers = params['count'], params['words'], params['numbers']
    # Fixed affixes and separators add no choices to the rendered password.
    word_choices = len({word.capitalize() for word in prefixlist_international})
    if count > word_choices ** words * 10 ** numbers:
        raise ApiError('invalid_combination',
                       "'count' exceeds the number of possible passwords.", 'count')

    data, seen = [], set()
    # Match the identifier draw limit even when the pool is nearly exhausted.
    for _ in range(max(1000, count * 100)):
        password = generate_password(words, numbers, params['separator'])
        value = params['prefix'] + password + params['suffix']
        if value not in seen:
            seen.add(value)
            data.append({'password': value})
            if len(data) == count:
                return data, params
    raise ApiError('generation_exhausted',
                   'Unable to generate enough distinct passwords. Try again or reduce count.')


def format_response(password, format_type):
    """Format the password according to the requested format"""
    if format_type == 'json':
        response.content_type = 'application/json'
        return json.dumps({'password': password})

    elif format_type == 'xml':
        response.content_type = 'application/xml'
        root = Element('response')
        password_elem = SubElement(root, 'password')
        password_elem.text = password
        xml_str = minidom.parseString(tostring(root)).toprettyxml(indent="  ")
        return xml_str

    elif format_type == 'csv':
        response.content_type = 'text/csv'
        return f"password\n{password}"

    elif format_type == 'html':
        response.content_type = 'text/html; charset=utf-8'
        return bottle.template('password', password=password, template_lookup=TEMPLATE_LOOKUP)

    else:  # Default to plain text
        response.content_type = 'text/plain'
        return password

@route('/v2/password')
@route('/v2/password.<format_type>')
def v2_password(format_type='text'):
    """Generate a password with customizable parameters"""
    # Get query parameters with defaults
    word_count = int(request.query.get('words', 2))
    number_count = int(request.query.get('numbers', 3))
    separator = request.query.get('separator', '-')

    # Validate parameters
    if word_count < 1:
        return HTTPError(400, "Word count must be at least 1")

    if number_count < 0:
        return HTTPError(400, "Number count must be non-negative")

    if len(separator) != 1 or not all(c in string.punctuation for c in separator):
        return HTTPError(400, "Separator must be a single punctuation character")

    # Generate password
    password = generate_password(word_count, number_count, separator)

    # Format response according to requested format
    return format_response(password, format_type)

@route('/api/v2/password')
@route('/api/v2/password.<format_type>')
def api_v2_password(format_type='text'):
    """Alternative route with /api prefix"""
    return v2_password(format_type)


# ---------------------------------------------------------------------------
# Identifier: one set of random components, two related representations.
# ---------------------------------------------------------------------------

def _identifier_generate_one(word_count, number_count, separator, prefix):
    words, number = _generate_word_parts(word_count, number_count)
    long_parts = words + ([number] if number is not None else [])
    short_parts = ["".join(word[0].upper() for word in words)]
    if number is not None:
        short_parts.append(number)
    return {
        "long": prefix + separator.join(long_parts),
        "short": prefix + separator.join(short_parts),
    }


class IdentifierGenerationExhausted(Exception):
    """The bounded random retry budget was exhausted."""


def _identifier_generate_unique(count, words, numbers, separator, prefix):
    # Distinct initials determine the short form, even if the word list changes.
    pool_size = len({word[0].upper() for word in prefixlist_international}) ** words * 10 ** numbers
    if count > pool_size:
        raise ValueError("'count' exceeds the number of possible short identifiers.")
    identifiers, seen = [], set()
    # Limit work even when the requested count nearly exhausts the available pool.
    for _ in range(max(1000, count * 100)):
        item = _identifier_generate_one(words, numbers, separator, prefix)
        if item["short"] not in seen:
            identifiers.append(item)
            seen.add(item["short"])
            if len(identifiers) == count:
                return identifiers
    raise IdentifierGenerationExhausted("Unable to generate enough distinct short identifiers; reduce count or increase words or numbers.")


def _identifier_format_response(identifiers, meta, format_type):
    if format_type == 'json':
        response.content_type = 'application/json'
        return json.dumps(dict(identifiers=identifiers, **meta))
    if format_type == 'xml':
        response.content_type = 'application/xml'
        root = Element('response')
        SubElement(root, 'count').text = str(len(identifiers))
        entries = SubElement(root, 'identifiers')
        for item in identifiers:
            entry = SubElement(entries, 'identifier')
            SubElement(entry, 'long').text = item['long']
            SubElement(entry, 'short').text = item['short']
        return minidom.parseString(tostring(root)).toprettyxml(indent='  ')
    if format_type == 'csv':
        response.content_type = 'text/csv; charset=utf-8'
        output = io.StringIO(newline='')
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(['long', 'short'])
        for item in identifiers:
            writer.writerow([item['long'], item['short']])
        return output.getvalue()
    if format_type == 'html':
        response.content_type = 'text/html; charset=utf-8'
        return bottle.template('identifier', identifiers=identifiers, template_lookup=TEMPLATE_LOOKUP)
    response.content_type = 'text/plain; charset=utf-8'
    return ''.join(item['long'] + ' (' + item['short'] + ')\n' for item in identifiers)


@route('/v2/identifier')
@route('/v2/identifier.<format_type>')
@route('/api/v2/identifier')
@route('/api/v2/identifier.<format_type>')
def v2_identifier(format_type='text'):
    if format_type not in ('text', 'json', 'html', 'csv', 'xml'):
        return HTTPError(400, "Unsupported format; use text, json, html, csv or xml.")
    try:
        words = int(request.query.get('words', 5))
        numbers = int(request.query.get('numbers', 3))
        count = int(request.query.get('count', 1))
    except (ValueError, TypeError):
        return HTTPError(400, "'words', 'numbers' and 'count' must be integers.")
    if not 1 <= words <= 20 or not 0 <= numbers <= 20 or not 1 <= count <= 1000:
        return HTTPError(400, "'words' must be 1-20, 'numbers' 0-20 and 'count' 1-1000.")
    separator = request.query.get('separator', '-')
    if len(separator) != 1 or separator not in string.punctuation:
        return HTTPError(400, "'separator' must be a single punctuation character.")
    prefix = request.query.get('prefix', '')
    # Control characters would make line-oriented text and XML ambiguous or invalid.
    if len(prefix) > 64 or any(ord(c) < 32 or 127 <= ord(c) <= 159 or 0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in prefix):
        return HTTPError(400, "'prefix' must be at most 64 characters without control characters.")
    try:
        identifiers = _identifier_generate_unique(count, words, numbers, separator, prefix)
    except ValueError as exc:
        return HTTPError(400, str(exc))
    except IdentifierGenerationExhausted as exc:
        return HTTPError(503, str(exc))
    meta = dict(count=count, words=words, numbers=numbers, separator=separator, prefix=prefix)
    return _identifier_format_response(identifiers, meta, format_type)


# ---------------------------------------------------------------------------
# Nano ID  –  Hilfsfunktionen
# ---------------------------------------------------------------------------

_NANOID_DIGITS  = "0123456789"
_NANOID_LOWER   = "abcdefghijklmnopqrstuvwxyz"
_NANOID_UPPER   = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_NANOID_SPECIAL = "-_"

def _nanoid_bool_param(name, default):
    """Liest einen Query-Parameter als Boolean (true/false/1/0)."""
    val = request.query.get(name, "").strip().lower()
    if val in ("true",  "1", "yes"): return True
    if val in ("false", "0", "no"):  return False
    return default

def _nanoid_build_alphabet(digits, lower, upper, special):
    """Setzt das Alphabet aus den gewählten Gruppen zusammen."""
    parts = []
    if digits:  parts.append(_NANOID_DIGITS)
    if lower:   parts.append(_NANOID_LOWER)
    if upper:   parts.append(_NANOID_UPPER)
    if special: parts.append(_NANOID_SPECIAL)
    return "".join(parts)


class NanoIDGenerationExhausted(Exception):
    """The character or unique-ID draw budget was exhausted."""


def _nanoid_generate_one(size, alphabet):
    """
    Erzeugt eine einzelne Nano-ID.
    Bias-freie Zeichenauswahl mit kryptografisch sicherem Zufallsgenerator.
    """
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
    raise NanoIDGenerationExhausted("Zu wenige gültige Zufallszeichen. Bitte erneut versuchen.")


def _nanoid_generate_unique(count, size, alphabet, prefix, suffix):
    """Erzeugt `count` garantiert eindeutige IDs; Duplikate werden nachgeneriert."""
    # Fixed affixes do not increase the number of distinct IDs.
    if count > len(alphabet) ** size:
        raise ValueError("'count' übersteigt die Anzahl möglicher Nano-IDs für dieses Alphabet und diese Länge.")
    seen = set()
    ids  = []
    for _ in range(max(1000, count * 100)):
        raw = _nanoid_generate_one(size, alphabet)
        if raw not in seen:
            seen.add(raw)
            ids.append(f"{prefix}{raw}{suffix}")
            if len(ids) == count:
                return ids
    raise NanoIDGenerationExhausted("Zu viele doppelte Nano-IDs. Bitte 'count' verringern oder 'length' erhöhen.")


def _nanoid_format_response(ids, meta, format_type):
    """Format the IDs and the length and alphabet size used to generate them."""
    count = len(ids)

    if format_type == 'json':
        response.content_type = 'application/json'
        return json.dumps({
            "ids": ids,
            "count": count,
            "length": meta["length"],
            "alphabet_size": meta["alphabet_size"],
        })

    elif format_type == 'xml':
        response.content_type = 'application/xml'
        root = Element('response')
        SubElement(root, 'count').text = str(count)
        SubElement(root, 'length').text = str(meta["length"])
        SubElement(root, 'alphabet_size').text = str(meta["alphabet_size"])
        ids_elem = SubElement(root, 'ids')
        for id_val in ids:
            SubElement(ids_elem, 'id').text = id_val
        return minidom.parseString(tostring(root)).toprettyxml(indent="  ")

    elif format_type == 'csv':
        response.content_type = 'text/csv; charset=utf-8'
        output = io.StringIO(newline='')
        writer = csv.writer(output, lineterminator='\n')
        # With LF row endings, minimal quoting does not escape a bare CR.
        cr_writer = csv.writer(output, lineterminator='\n', quoting=csv.QUOTE_ALL)
        writer.writerow(['id'])
        for id_val in ids:
            row_writer = cr_writer if '\r' in id_val else writer
            row_writer.writerow([id_val])
        return output.getvalue()

    elif format_type == 'html':
        response.content_type = 'text/html; charset=utf-8'
        return bottle.template('nanoid', ids=ids, count=count, meta=meta,
                               template_lookup=TEMPLATE_LOOKUP)

    else:  # plain text
        response.content_type = 'text/plain; charset=utf-8'
        return "\n".join(ids) + "\n"


# ---------------------------------------------------------------------------
# Nano ID  –  Route
#
# Query-Parameter:
#   length   – Länge der ID (ohne Präfix/Suffix), Default 21, 1 bis 256
#   count    – Anzahl der IDs, Default 1, max 1000
#   digits   – Ziffern 0-9 einschließen          (Default: true)
#   lower    – Kleinbuchstaben a-z               (Default: true)
#   upper    – Großbuchstaben A-Z                (Default: true)
#   special  – Sonderzeichen - _                 (Default: false)
#   prefix   – Präfix für jede ID, max. 64 Zeichen (Default: "")
#   suffix   – Suffix für jede ID, max. 64 Zeichen (Default: "")
#
# Beispiele:
#   /api/v2/nanoid?length=12&upper=true&lower=false&count=50
#   /api/v2/nanoid.json?length=8&prefix=DOC-&count=10
#   /api/v2/nanoid.html?length=10&upper=true&lower=false&count=5
# ---------------------------------------------------------------------------

@route('/v2/nanoid')
@route('/v2/nanoid.<format_type>')
@route('/api/v2/nanoid')
@route('/api/v2/nanoid.<format_type>')
def api_v2_nanoid(format_type='text'):
    """Nano-ID-Generator mit konfigurierbarem Alphabet, Länge und Menge."""

    # --- Parameter einlesen & validieren ---
    try:
        length = int(request.query.get('length', 21))
        count  = int(request.query.get('count',   1))
    except ValueError:
        return HTTPError(400, "Parameter 'length' und 'count' müssen ganzzahlig sein.")

    if not 1 <= length <= 256:
        return HTTPError(400, "'length' muss zwischen 1 und 256 liegen.")

    if count < 1 or count > 1000:
        return HTTPError(400, "'count' muss zwischen 1 und 1000 liegen.")

    digits  = _nanoid_bool_param('digits',  default=True)
    lower   = _nanoid_bool_param('lower',   default=True)
    upper   = _nanoid_bool_param('upper',   default=True)
    special = _nanoid_bool_param('special', default=False)

    # Count decoded characters, preserving Bottle's raw value for legacy encodings.
    prefix = request.query.getunicode('prefix', request.query.get('prefix', ''))
    suffix = request.query.getunicode('suffix', request.query.get('suffix', ''))
    if len(prefix) > 64 or len(suffix) > 64:
        return HTTPError(400, "'prefix' und 'suffix' dürfen jeweils höchstens 64 Zeichen lang sein.")

    # XML 1.0 cannot represent these characters, even as escaped text.
    if format_type == 'xml' and any(
        (ord(c) < 32 and c not in '\t\n\r') or c in '\ufffe\uffff'
        for c in prefix + suffix
    ):
        return HTTPError(400, "'prefix' oder 'suffix' enthält ein für XML ungültiges Zeichen.")

    alphabet = _nanoid_build_alphabet(digits, lower, upper, special)
    if not alphabet:
        return HTTPError(400, "Mindestens eine Alphabet-Gruppe muss aktiviert sein.")

    # --- IDs generieren ---
    try:
        ids = _nanoid_generate_unique(count, length, alphabet, prefix, suffix)
    except ValueError as exc:
        return HTTPError(400, str(exc))
    except NanoIDGenerationExhausted as exc:
        return HTTPError(503, str(exc))

    meta = {
        "length":        length,
        "alphabet_size": len(alphabet),
    }

    return _nanoid_format_response(ids, meta, format_type)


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

