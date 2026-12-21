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

import app_resources
import generators
import formats
import validation
import wordlist_catalog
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
    return app_resources.read_help_data(HELP_DATA_PATH)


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

# Keep help above this namespace and generic generators below it. Bottle
# registers decorators bottom-up, so match format suffixes before bare IDs.
@route('/v2/wordlists')
@route('/api/v2/wordlists')
@route('/v2/wordlists.<format_type>')
@route('/api/v2/wordlists.<format_type>')
@route('/v2/wordlists/<list_id>')
@route('/api/v2/wordlists/<list_id>')
@route('/v2/wordlists/<list_id:re:[^/.]+>.<format_type>')
@route('/api/v2/wordlists/<list_id:re:[^/.]+>.<format_type>')
def wordlist_resource(list_id=None, format_type=None):
    fmt = 'json'
    try:
        fmt = formats.resolve_format(format_type, default='json')
        if list_id is None:
            data, meta = wordlist_catalog.catalog_overview()
            kind = 'wordlists'
        else:
            data, meta = wordlist_catalog.catalog_detail(list_id)
            kind = 'wordlist_detail'
        result = formats.render(kind, data, meta, fmt)
        # Keep the plain text and CSV payloads usable as line-oriented data.
        if fmt in ('text', 'csv'):
            links = ['<https://github.com/saschatrebbin/simple-servicetag-generator/blob/main/docs/wordlists.md>; rel="describedby"']
            if meta.get('license'):
                links.append(f'<{meta["license"]}>; rel="license"')
            result.set_header('Link', ', '.join(links))
        return result
    except ApiError as error:
        return render_error(error, fmt)
    except Exception:
        return render_error(ApiError('internal_error', 'Internal server error.'), fmt)


# V2 generators
# Register the V2 generator namespace after the independent help routes.
# This keeps generator errors local to V2, including unknown generator names.
# Bottle registers decorators bottom-up. Match a suffix before the bare name.
@route('/v2/<generator>')
@route('/api/v2/<generator>')
@route('/v2/<generator>.<format_type>')
@route('/api/v2/<generator>.<format_type>')
def v2_generator(generator, format_type='text'):
    handlers = {
        'password': generators.password_result,
        'identifier': generators.identifier_result,
        'nanoid': generators.nanoid_result,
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


if __name__ == '__main__':
    run(
        host=os.getenv('APP_IP', '0.0.0.0'),
        port=os.getenv('APP_PORT', '3000'),
        debug=app_resources.parse_debug(os.getenv('APP_DEBUG', 'false')),
    )

