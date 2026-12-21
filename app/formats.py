"""Resolve V2 format suffixes and render successful responses."""
import csv
import io
import json
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

from bottle import HTTPResponse, template

from errors import ApiError


_CONTENT_TYPES = {
    'text': 'text/plain',
    'json': 'application/json',
    'xml': 'application/xml',
    'html': 'text/html',
    'csv': 'text/csv',
}
_FIELDS = {
    'password': ('password',),
    'identifier': ('long', 'short'),
    'nanoid': ('id',),
    'wordlists': ('id', 'name', 'description', 'language', 'size', 'version', 'ascii_only', 'derived_from'),
    'wordlist_detail': ('symbol', 'word'),
}
_TEMPLATE_LOOKUP = [str(Path(__file__).resolve().parent / 'templates')]


def resolve_format(suffix=None, *, default='text'):
    """Only paths without a suffix use the resource's default format."""
    if suffix in (None, ''):
        suffix = default
    if suffix == 'txt':
        return 'text'
    if suffix not in _CONTENT_TYPES:
        raise ApiError('unsupported_format', 'The requested format is unsupported.')
    return suffix


def _field_text(value):
    """Use empty fields for absent values and lowercase booleans in XML and CSV."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'true' if value else 'false'
    return str(value)


def _xml(data, meta, fields):
    root = Element('response')
    entries = SubElement(root, 'data')
    for item in data:
        entry = SubElement(entries, 'item')
        for name in fields:
            SubElement(entry, name).text = _field_text(item[name])
    metadata = SubElement(root, 'meta')
    for name, value in meta.items():
        SubElement(metadata, name).text = _field_text(value)
    return tostring(root, encoding='unicode') + '\n'


def _csv(data, fields):
    output = io.StringIO(newline='')
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(fields)
    for item in data:
        row = [_field_text(item[name]) for name in fields]
        # LF-only writers do not quote a bare CR. Keep the formatter lossless
        # even for values from internal sources outside the query allowlist.
        if any('\r' in value for value in row):
            csv.writer(output, lineterminator='\n', quoting=csv.QUOTE_ALL).writerow(row)
        else:
            writer.writerow(row)
    return output.getvalue()


def render(generator, data, meta, fmt):
    """Render validated results using the normalized output format."""
    fields = _FIELDS[generator]
    content_type = _CONTENT_TYPES[fmt]
    if fmt == 'json':
        body = json.dumps({'data': data, 'meta': meta}, ensure_ascii=False) + '\n'
    elif fmt == 'xml':
        body = _xml(data, meta, fields)
    elif fmt == 'csv':
        if generator == 'wordlists':
            fields = ('id', 'name', 'language', 'size', 'version', 'ascii_only', 'derived_from')
        body = _csv(data, fields)
    elif fmt == 'html':
        body = template(generator, data=data, meta=meta, template_lookup=_TEMPLATE_LOOKUP)
    elif generator == 'wordlist_detail':
        body = ''.join(f"{item['symbol']}\t{item['word']}\n" for item in data)
    elif generator == 'identifier':
        body = ''.join(f"{item['long']} ({item['short']})\n" for item in data)
    else:
        body = ''.join(item[fields[0]] + '\n' for item in data)

    return HTTPResponse(body, content_type=f'{content_type}; charset=utf-8')
