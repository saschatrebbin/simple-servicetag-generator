"""Response contracts for V2 generator errors."""

import json
import unittest
import xml.etree.ElementTree as ET

from unittest import mock

from test_identifier import app_module

from errors import ApiError, render_error


class ErrorTests(unittest.TestCase):
    def test_error_codes_and_statuses(self):
        for code, status in (
            ('invalid_parameter', 400),
            ('unsupported_format', 400),
            ('invalid_combination', 400),
            ('not_found', 404),
            ('internal_error', 500),
            ('generation_exhausted', 503),
        ):
            with self.subTest(code=code):
                result = render_error(ApiError(code, 'Error message.'), 'json')
                self.assertIsInstance(result, app_module.bottle.HTTPResponse)
                self.assertEqual(result.status_code, status)
                self.assertEqual(result.content_type, 'application/json; charset=utf-8')
                message = 'An internal error occurred.' if code == 'internal_error' else 'Error message.'
                self.assertEqual(json.loads(result.body), {'error': {'code': code, 'message': message}})

    def test_parameter_and_unicode_in_json(self):
        error = ApiError('invalid_parameter', 'The value “é” is invalid.', 'prefix')
        result = render_error(error, 'json')
        self.assertEqual(json.loads(result.body), {
            'error': {'code': error.code, 'message': error.message, 'parameter': 'prefix'},
        })

    def test_xml_fields_round_trip(self):
        error = ApiError('invalid_parameter', 'The value “é<&” is invalid.', 'prefix<&')
        result = render_error(error, 'xml')
        self.assertEqual(result.content_type, 'application/xml; charset=utf-8')
        root = ET.fromstring(result.body)
        self.assertEqual(root.tag, 'response')
        self.assertEqual({field.tag: field.text for field in root.find('error')}, {
            'code': error.code, 'message': error.message, 'parameter': error.parameter,
        })

    def test_html_escapes_error_fields(self):
        error = ApiError('invalid_parameter', 'Invalid value <script>alert(1)</script>.', '<prefix>')
        result = render_error(error, 'html')
        self.assertEqual(result.content_type, 'text/html; charset=utf-8')
        self.assertIn('<html lang="en">', result.body)
        self.assertIn('invalid_parameter', result.body)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', result.body)
        self.assertIn('&lt;prefix&gt;', result.body)
        self.assertNotIn('<script>', result.body)

    def test_broken_error_template_does_not_expose_details(self):
        with mock.patch('errors.template', side_effect=RuntimeError('private path')):
            result = render_error(ApiError('internal_error', 'private message'), 'html')
        self.assertEqual(result.status_code, 500)
        self.assertIn('internal_error', result.body)
        self.assertNotIn('private', result.body)

    def test_text_and_csv_use_plain_text(self):
        error = ApiError('invalid_parameter', 'The value is invalid.', 'prefix')
        for fmt in ('text', 'csv'):
            with self.subTest(fmt=fmt):
                result = render_error(error, fmt)
                self.assertEqual(result.content_type, 'text/plain; charset=utf-8')
                self.assertEqual(result.body, 'invalid_parameter (prefix): The value is invalid.\n')

    def test_unsupported_format_always_uses_json(self):
        error = ApiError('unsupported_format', 'The requested format is unsupported.')
        for fmt in ('text', 'json', 'xml', 'html', 'csv', 'unknown'):
            with self.subTest(fmt=fmt):
                result = render_error(error, fmt)
                self.assertEqual(result.content_type, 'application/json; charset=utf-8')
                self.assertEqual(json.loads(result.body)['error']['code'], error.code)

    def test_internal_error_hides_private_details_in_every_format(self):
        error = ApiError('internal_error', 'Private path /app/config.py', 'private_parameter')
        for fmt in ('text', 'json', 'xml', 'html', 'csv'):
            with self.subTest(fmt=fmt):
                result = render_error(error, fmt)
                self.assertEqual(result.status_code, 500)
                self.assertIn('An internal error occurred.', result.body)
                self.assertNotIn('/app/config.py', result.body)
                self.assertNotIn('private_parameter', result.body)
