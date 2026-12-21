"""HTTP-level checks for help discovery, aliases, and unavailable help data."""

import json
import os
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from urllib.parse import parse_qsl, urlsplit

from test_identifier import APP_DIR, app_module, get


# The complete set of existing base routes is a compatibility requirement.
EXPECTED_ROUTES = {
    '/health': [],
    '/v1/servicetag': ['/v1/new'],
    '/v1/simple-password': ['/v1/simplepassword'],
    '/v1/long-password': ['/v1/longpassword'],
    '/v1/short-token': [],
    '/v2/password': ['/api/v2/password'],
    '/v2/identifier': ['/api/v2/identifier'],
    '/v2/nanoid': ['/api/v2/nanoid'],
    '/v2/wordlists': ['/api/v2/wordlists'],
}


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.has_viewport = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'a':
            self.links.append(attributes.get('href'))
        if tag == 'meta' and attributes.get('name') == 'viewport':
            self.has_viewport = True


class HelpTests(unittest.TestCase):
    def assert_json_response(self, path, expected_status):
        status, headers, body = get(path)
        self.assertEqual(status, expected_status, path)
        self.assertIn('application/json', headers['Content-Type'])
        return json.loads(body)

    def test_overview_lists_each_function_once_and_all_base_routes_have_same_help(self):
        overview = self.assert_json_response('/help', 200)['endpoints']
        self.assertEqual(len(overview), len(EXPECTED_ROUTES))
        by_path = {item['path']: item for item in overview}
        self.assertEqual(set(by_path), set(EXPECTED_ROUTES))
        for path, aliases in EXPECTED_ROUTES.items():
            with self.subTest(path=path):
                entry = by_path[path]
                self.assertEqual(entry['aliases'], aliases)
                self.assertEqual(entry['help'], path + '/help')
                self.assertNotIn('parameters', entry)
                canonical = self.assert_json_response(entry['help'], 200)
                self.assertEqual(canonical['id'], entry['id'])
                self.assertIsInstance(canonical['parameters'], dict)
                self.assertIsInstance(canonical['generator_formats'], list)
                self.assertIsInstance(canonical['examples'], list)
                for alias in aliases:
                    self.assertEqual(self.assert_json_response(alias + '/help', 200), canonical)

    def test_help_is_resolved_independently_of_the_working_directory(self):
        old_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                self.assert_json_response('/help', 200)
                self.assert_json_response('/v2/nanoid/help', 200)
                self.assertEqual(get('/help.html')[0], 200)
                self.assertEqual(get('/v2/nanoid/help.html')[0], 200)
            finally:
                os.chdir(old_cwd)

    def test_unknown_help_route_returns_a_json_404(self):
        self.assertEqual(self.assert_json_response('/v2/not-a-generator/help', 404),
                         {'error': 'Help information not found.'})
        self.assertEqual(self.assert_json_response('/v2/not-a-generator/help.html', 404),
                         {'error': 'Help information not found.'})

    def test_wordlist_help_matches_bundled_lists(self):
        lists = app_module.wordlists
        for base in ('/v2/', '/api/v2/'):
            for generator in ('password', 'identifier'):
                path = base + generator + '/help'
                with self.subTest(path=path):
                    entry = self.assert_json_response(path, 200)
                    parameter = entry['parameters']['wordlist']
                    self.assertEqual(parameter['default'], lists.DEFAULT_ID)
                    self.assertCountEqual(parameter['enum'], lists.available_wordlists())
                    status, _, page = get(path + '.html')
                    self.assertEqual(status, 200)
                    self.assertIn(parameter['description'], unescape(page))
                    for name in parameter['enum']:
                        self.assertIn('wordlist=' + name, page)

    def test_v2_help_examples_match_json_responses_and_defaults(self):
        for generator, fields in (
            ('password', ('password',)),
            ('identifier', ('short', 'long')),
            ('nanoid', ('id',)),
        ):
            path = '/v2/' + generator
            help_entry = self.assert_json_response(path + '/help', 200)
            defaults = {
                name: parameter['default']
                for name, parameter in help_entry['parameters'].items()
            }
            requests = [example['request'] for example in help_entry['examples']]
            self.assertIn(path + '.json', requests)
            for request in requests:
                with self.subTest(request=request):
                    target = urlsplit(request)
                    self.assertEqual(target.path, path + '.json')
                    params = dict(parse_qsl(target.query, keep_blank_values=True))
                    expected_meta = defaults.copy()
                    for name, value in params.items():
                        parameter_type = help_entry['parameters'][name]['type']
                        if parameter_type == 'integer':
                            value = int(value)
                        elif parameter_type == 'boolean':
                            values = {'true': True, '1': True, 'yes': True,
                                      'false': False, '0': False, 'no': False}
                            value = values.get(value.strip().lower(), defaults[name])
                        expected_meta[name] = value
                    if generator == 'nanoid':
                        group_sizes = {'digits': 10, 'lower': 26, 'upper': 26, 'special': 2}
                        alphabet_size = 0
                        for name, size in group_sizes.items():
                            if expected_meta.pop(name):
                                alphabet_size += size
                        expected_meta['alphabet_size'] = alphabet_size
                    else:
                        selected = app_module.wordlists.get_wordlist(expected_meta['wordlist'])
                        expected_meta['wordlist_size'] = len(selected.entries)

                    status, headers, body = get(target.path, params)
                    self.assertEqual(status, 200, body)
                    self.assertIn('application/json', headers['Content-Type'])
                    response = json.loads(body)
                    self.assertEqual(set(response), {'data', 'meta'})
                    self.assertEqual(response['meta'], expected_meta)
                    items = response['data']
                    self.assertIsInstance(items, list)
                    self.assertEqual(len(items), expected_meta['count'])
                    for item in items:
                        self.assertEqual(set(item), set(fields))
                        for value in item.values():
                            self.assertIsInstance(value, str)
                            self.assertTrue(value.startswith(expected_meta['prefix']))
                            self.assertTrue(value.endswith(expected_meta['suffix']))
                        if generator == 'nanoid':
                            affix_length = len(expected_meta['prefix']) + len(expected_meta['suffix'])
                            self.assertEqual(len(item['id']), expected_meta['length'] + affix_length)
                    self.assertEqual(len({item[fields[0]] for item in items}), len(items))

    def test_catalogue_help_examples_and_detail_paths(self):
        help_entry = self.assert_json_response('/v2/wordlists/help', 200)
        self.assertEqual(help_entry['parameters'], {})
        self.assertIn('/v2/wordlists/&lt;id&gt;', get('/v2/wordlists/help.html')[2])
        examples = [item['request'] for item in help_entry['examples']]
        self.assertIn('/v2/wordlists', examples)
        self.assertIn('/v2/wordlists.html', examples)
        ids = {path.rsplit('/', 1)[1].split('.')[0] for path in examples
               if path.startswith('/v2/wordlists/')}
        self.assertEqual(ids, set(app_module.wordlists.available_wordlists()))
        types = {'.html': 'text/html', '.csv': 'text/csv', '.json': 'application/json',
                 '': 'application/json'}
        for path in examples:
            for prefix in ('', '/api'):
                with self.subTest(path=prefix + path):
                    status, headers, body = get(prefix + path)
                    self.assertEqual(status, 200)
                    media = types[Path(path).suffix]
                    self.assertIn(media, headers['Content-Type'])
                    if media == 'application/json':
                        self.assertTrue(json.loads(body)['data'])
        self.assert_json_response('/v2/wordlists/international/help', 404)

    def test_v2_help_formats_match_content_types(self):
        content_types = {
            'text': 'text/plain', 'json': 'application/json', 'xml': 'application/xml',
            'csv': 'text/csv', 'html': 'text/html',
        }
        for path in EXPECTED_ROUTES:
            if not path.startswith('/v2/'):
                continue
            help_entry = self.assert_json_response(path + '/help', 200)
            self.assertCountEqual(help_entry['generator_formats'], content_types)
            default = 'json' if path == '/v2/wordlists' else 'text'
            for suffix in ('', 'txt', *help_entry['generator_formats']):
                with self.subTest(path=path, suffix=suffix):
                    request = path + '.' + suffix if suffix else path
                    status, headers, _ = get(request)
                    self.assertEqual(status, 200)
                    self.assertEqual(headers['Content-Type'].split(';')[0],
                                     content_types['text' if suffix == 'txt' else suffix or default])

    def test_v1_help_examples_return_legacy_text_values(self):
        for path in EXPECTED_ROUTES:
            if not path.startswith('/v1/'):
                continue
            with self.subTest(path=path):
                help_entry = self.assert_json_response(path + '/help', 200)
                self.assertEqual(help_entry['parameters'], {})
                self.assertEqual(help_entry['generator_formats'], ['text'])
                self.assertTrue(help_entry['examples'])
                for example in help_entry['examples']:
                    status, headers, body = get(example['request'])
                    self.assertEqual(status, 200)
                    self.assertEqual(headers['Content-Type'], 'text/html; charset=UTF-8')
                    self.assertRegex(body, r'^\S+\Z')

    def test_html_overview_links_to_every_function_and_aliases_render_the_same_help(self):
        status, headers, body = get('/help.html')
        self.assertEqual(status, 200)
        self.assertIn('text/html', headers['Content-Type'])
        self.assertIn('<html lang="en">', body)
        parser = LinkParser()
        parser.feed(body)
        self.assertTrue(parser.has_viewport)
        self.assertEqual(set(parser.links), {path + '/help.html' for path in EXPECTED_ROUTES})
        self.assertEqual(len(parser.links), len(EXPECTED_ROUTES))
        for path, aliases in EXPECTED_ROUTES.items():
            with self.subTest(path=path):
                canonical = get(path + '/help.html')
                self.assertEqual(canonical[0], 200)
                self.assertIn('text/html', canonical[1]['Content-Type'])
                self.assertIn('<html lang="en">', canonical[2])
                self.assertIn('href="/help.html"', canonical[2])
                notes = self.assert_json_response(path + '/help', 200)['notes']
                self.assertTrue(notes)
                self.assertIn('<h2>Notes</h2>', canonical[2])
                rendered = unescape(canonical[2])
                for note in notes:
                    self.assertIn(f'<li>{note}</li>', rendered)
                for alias in aliases:
                    self.assertEqual(get(alias + '/help.html'), canonical)
        nano = get('/v2/nanoid/help.html')[2]
        for value in ('length', 'count', '21', '1000', 'Output formats', 'Examples'):
            self.assertIn(value, nano)

    def test_html_help_escapes_data_from_the_shared_file(self):
        data = app_module._read_help_data()
        malicious = '<script>alert("x")</script>'
        data['v2.nanoid']['name'] = malicious
        data['v2.nanoid']['summary'] = malicious
        data['v2.nanoid']['parameters']['length']['description'] = malicious
        with mock.patch.object(app_module, '_read_help_data', return_value=data):
            for path in ('/help.html', '/v2/nanoid/help.html'):
                with self.subTest(path=path):
                    status, _, body = get(path)
                    self.assertEqual(status, 200)
                    self.assertNotIn('<script>', body)
                    self.assertIn('&lt;script&gt;', body)

    def test_missing_unreadable_and_invalid_data_do_not_block_generators(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / 'missing.json'
            malformed = Path(directory) / 'malformed.json'
            malformed.write_text('{not valid JSON', encoding='utf-8')
            wrong_shape = Path(directory) / 'wrong-shape.json'
            wrong_shape.write_text('[]', encoding='utf-8')
            unreadable = mock.Mock()
            unreadable.open.side_effect = PermissionError('not readable')
            for label, path in [('missing', missing), ('malformed', malformed),
                                ('wrong shape', wrong_shape), ('unreadable', unreadable)]:
                with self.subTest(case=label), mock.patch.object(app_module, 'HELP_DATA_PATH', path):
                    for help_path in ('/help', '/help.html', '/v2/nanoid/help',
                                      '/v2/nanoid/help.html', '/api/v2/nanoid/help',
                                      '/api/v2/nanoid/help.html', '/v2/wordlists/help',
                                      '/v2/wordlists/help.html', '/api/v2/wordlists/help',
                                      '/api/v2/wordlists/help.html'):
                        self.assertEqual(self.assert_json_response(help_path, 500),
                                         {'error': 'Help information unavailable.'})
                    self.assert_json_response('/health', 200)
                    self.assert_json_response('/v2/wordlists', 200)
                    self.assertEqual(get('/v1/servicetag')[0], 200)
                    status, _, body = get('/v2/nanoid.json', {'length': 3})
                    self.assertEqual(status, 200)
                    self.assertEqual(len(json.loads(body)['data'][0]['id']), 3)

    def test_application_starts_without_the_help_file(self):
        bootstrap = '''\nimport runpy\nimport sys\nfrom unittest import mock\nsys.path.insert(0, sys.argv[1])\nimport bottle\nwith mock.patch.object(bottle, "run") as start:\n    runpy.run_path(sys.argv[2], run_name="__main__")\n    assert start.called\n'''
        with tempfile.TemporaryDirectory() as directory:
            app_copy = Path(directory) / 'simple-servicetag-generator.py'
            shutil.copyfile(APP_DIR / app_copy.name, app_copy)
            environment = os.environ.copy()
            environment['APP_DEBUG'] = 'false'
            result = subprocess.run([sys.executable, '-c', bootstrap, str(APP_DIR), str(app_copy)],
                                    env=environment, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_nanoid_new_and_existing_routes_return_the_same_formats(self):
        for suffix in ('', '.text', '.json', '.xml', '.csv', '.html'):
            with self.subTest(suffix=suffix), mock.patch.object(
                app_module.generators, '_nanoid_generate_one', return_value='A1b'
            ):
                new = get('/v2/nanoid' + suffix, {'length': 3, 'prefix': 'X-'})
                existing = get('/api/v2/nanoid' + suffix, {'length': 3, 'prefix': 'X-'})
                self.assertEqual(new, existing)
                self.assertEqual(new[0], 200)


if __name__ == '__main__':
    unittest.main()
