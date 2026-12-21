"""Configuration and help validation independent of HTTP and generation."""
import json


def parse_debug(value: str) -> bool:
    """Interpret APP_DEBUG explicitly so non-empty false values do not enable debugging."""
    normalized = value.strip().lower()
    if normalized in {'true', '1', 'yes', 'on'}:
        return True
    if normalized in {'false', '0', 'no', 'off', ''}:
        return False
    raise ValueError(
        'Invalid APP_DEBUG value: use true/1/yes/on, false/0/no/off, or an empty value.'
    )


def read_help_data(path):
    """Read the maintained help data when needed, without blocking generators."""
    with path.open(encoding='utf-8') as source:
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
