"""Error responses for V2 generator routes."""

import json
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

from bottle import HTTPResponse, template


_STATUS_CODES = {
    'invalid_parameter': 400,
    'unsupported_format': 400,
    'invalid_combination': 400,
    'not_found': 404,
    'internal_error': 500,
    'generation_exhausted': 503,
}
_TEMPLATE_LOOKUP = [str(Path(__file__).resolve().parent / 'templates')]


class ApiError(Exception):
    def __init__(self, code, message, parameter=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.parameter = parameter


def render_error(error, fmt):
    """Render an API error for a normalized output format."""
    fields = {'code': error.code}
    if error.code == 'internal_error':
        # An unexpected error can carry private details in both fields.
        fields['message'] = 'An internal error occurred.'
    else:
        fields['message'] = error.message
        if error.parameter is not None:
            fields['parameter'] = error.parameter

    if error.code == 'unsupported_format' or fmt == 'json':
        body = json.dumps({'error': fields}, ensure_ascii=False) + '\n'
        content_type = 'application/json'
    elif fmt == 'xml':
        root = Element('response')
        entry = SubElement(root, 'error')
        for name, value in fields.items():
            SubElement(entry, name).text = value
        body = tostring(root, encoding='unicode') + '\n'
        content_type = 'application/xml'
    elif fmt == 'html':
        try:
            body = template('error', error=fields, template_lookup=_TEMPLATE_LOOKUP)
        except Exception:
            # A missing shared partial can break both the result and the error page.
            # Do not let Bottle expose the rendering exception in debug mode.
            return HTTPResponse(
                '<!doctype html><title>API Error</title><p>internal_error: An internal error occurred.</p>',
                status=500, content_type='text/html; charset=utf-8',
            )
        content_type = 'text/html'
    else:
        label = fields['code']
        if 'parameter' in fields:
            label += f" ({fields['parameter']})"
        body = f"{label}: {fields['message']}\n"
        content_type = 'text/plain'

    return HTTPResponse(body, status=_STATUS_CODES[error.code],
                        content_type=f'{content_type}; charset=utf-8')
