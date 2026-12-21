"""Local checks. Keep application imports inside the groups that need them."""
from importlib import import_module
import ipaddress
import json
import os
from pathlib import Path
import string


_ROOT = Path(__file__).resolve().parent


class Unavailable(Exception):
    """The check cannot run because a prerequisite is unavailable."""


def _require(name):
    try:
        return import_module(name)
    except Exception as exc:
        raise Unavailable from exc


def _runtime():
    # Compiling the entry point checks its presence and syntax without registering routes.
    source = _ROOT / 'simple-servicetag-generator.py'
    compile(source.read_bytes(), source.name, 'exec')
    for name in ('bottle', 'app_resources', 'errors', 'formats'):
        import_module(name)
    try:
        import_module('wordlists')
    except ValueError:
        # Resource validation runs during import. Report bad data under wordlists
        # and still check the modules that depend on the registry for syntax.
        for name in ('generators.py', 'validation.py', 'wordlist_catalog.py'):
            compile((_ROOT / name).read_bytes(), name, 'exec')
    else:
        import_module('generators')
        import_module('validation')
        import_module('wordlist_catalog')


def _configuration():
    resources = _require('app_resources')
    resources.parse_debug(os.getenv('APP_DEBUG', 'false'))
    port = os.getenv('APP_PORT', '3000')
    if not port.isascii() or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise ValueError
    host = os.getenv('APP_IP', '0.0.0.0')
    if not host or any(c.isspace() or c in '/\\' for c in host):
        raise ValueError
    # The port is separate. Only a bare IPv6 address may contain colons.
    if ':' in host:
        ipaddress.IPv6Address(host)


def _help():
    resources = _require('app_resources')
    data = resources.read_help_data(_ROOT / 'api-help.json')
    required = {'health', 'v1.servicetag', 'v1.simple-password', 'v1.long-password',
                'v1.short-token', 'v2.password', 'v2.identifier', 'v2.nanoid', 'v2.wordlists'}
    if not required.issubset(data):
        raise ValueError


def _templates():
    bottle = _require('bottle')
    lookup = [str(_ROOT / 'templates')]

    def render(name, **context):
        html = bottle.template(name, template_lookup=lookup, **context)
        if 'Sample' not in html or '<html' not in html or '</html>' not in html:
            raise ValueError

    # Fixtures keep rendering independent of both api-help.json and the generators.
    entry = dict(name='Sample', summary='Example', method='GET', path='/sample',
                 aliases=[], help='/sample/help', parameters={'count': {'default': 1}},
                 generator_formats=['text'], examples=[])
    render('help_overview', endpoints=[entry])
    render('help_detail', entry=entry, format_value=json.dumps)
    summary = dict(id='sample', name='Sample', description='Example', language='en',
                   size=1, version='1', ascii_only=True, derived_from=None)
    render('wordlists', data=[summary], meta=dict(default='sample', count=1))
    render('wordlist_detail', data=[dict(symbol='S', word='Sample')],
           meta=dict(summary, source='https://example.org/', attribution=None,
                     license=None, changes=None))
    render('error', error=dict(code='example', message='Sample'))
    meta = dict(count=1, wordlist='example')
    render('password', data=[dict(password='Sample')], meta=meta)
    render('identifier', data=[dict(long='Sample', short='S')], meta=meta)
    render('nanoid', data=[dict(id='Sample')], meta=dict(count=1, length=6, alphabet_size=52))


def _wordlists():
    # Import runs the same startup validation and ASCII derivation as the service.
    lists = import_module('wordlists')
    catalog = _require('wordlist_catalog')
    rows, meta = catalog.catalog_overview()
    if (meta != dict(count=len(lists.WORDLISTS), default=lists.DEFAULT_ID)
            or [row['id'] for row in rows] != list(lists.available_wordlists())
            or rows[0]['id'] != lists.DEFAULT_ID):
        raise ValueError
    for row in rows:
        item = lists.get_wordlist(row['id'])
        pairs, details = catalog.catalog_detail(item.id)
        if (row['size'] != len(item.entries) or row['version'] != item.version
                or not row.items() <= details.items() or details['source'] != item.source
                or pairs != [dict(symbol=e.symbol, word=e.word) for e in item.entries]):
            raise ValueError


def _generators():
    lists = _require('wordlists')
    generators = _require('generators')
    common = dict(count=2, prefix='', suffix='')
    params = dict(common, words=2, numbers=3, separator='-', wordlist=lists.DEFAULT_ID)
    symbols = {entry.word: entry.symbol for entry in lists.get_wordlist(lists.DEFAULT_ID).entries}

    def short_form(value):
        first, second, digits = value.split('-')
        if len(digits) != 3 or not digits.isascii() or not digits.isdecimal():
            raise ValueError
        return symbols[first] + symbols[second] + '-' + digits

    passwords, _ = generators.password_result(params)
    identifiers, _ = generators.identifier_result(params)
    ids, _ = generators.nanoid_result(dict(common, length=12, digits=True, lower=True,
                                           upper=False, special=False))
    for rows, field in ((passwords, 'password'), (identifiers, 'short'), (ids, 'id')):
        if len(rows) != common['count'] or len({row[field] for row in rows}) != len(rows):
            raise ValueError
    for row in passwords:
        short_form(row['password'])
    for row in identifiers:
        if short_form(row['long']) != row['short']:
            raise ValueError
    allowed = set(string.ascii_lowercase + string.digits)
    for row in ids:
        if len(row['id']) != 12 or not allowed.issuperset(row['id']):
            raise ValueError


CHECKS = {
    'runtime': _runtime,
    'configuration': _configuration,
    'help': _help,
    'templates': _templates,
    'wordlists': _wordlists,
    'generators': _generators,
}
