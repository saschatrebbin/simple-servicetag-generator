"""Run local, on-demand checks without starting the web application."""
import argparse
from contextlib import redirect_stderr, redirect_stdout
import io
import json


# Keep the interface available even if importing the checks fails.
_FAILURES = {
    'runtime': 'Runtime dependency check failed.',
    'configuration': 'Application configuration is invalid.',
    'help': 'Help data validation failed.',
    'templates': 'Template rendering failed.',
    'wordlists': 'Word list validation failed.',
    'generators': 'Generator check failed.',
}


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's default error can include the raw argument value.
        super().error('Invalid arguments. Use --help for usage.')


def _run(names):
    # A failing import or library may print sensitive details before raising.
    # Only the fixed result fields below may leave this process.
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        try:
            from diagnostic_checks import CHECKS, Unavailable
        except (Exception, SystemExit):
            return [dict(name=name, status='failed', message='Cannot load diagnostic checks.')
                    for name in names]

        results = []
        for name in names:
            try:
                CHECKS[name]()
            except Unavailable:
                results.append(dict(name=name, status='skipped',
                                    message='A required dependency is unavailable.'))
            except (Exception, SystemExit):
                results.append(dict(name=name, status='failed', message=_FAILURES[name]))
            else:
                results.append(dict(name=name, status='ok'))
        return results


def main(argv=None):
    parser = _Parser(prog='diagnostics.py', description=__doc__, allow_abbrev=False)
    parser.add_argument('--check', choices=tuple(_FAILURES), action='append',
                        help='Run one group only (default: all groups).')
    parser.add_argument('--json', action='store_true', help='Print a JSON report.')
    args = parser.parse_args(argv)
    if args.check and len(args.check) > 1:
        parser.error('Only one group may be selected.')

    checks = _run(args.check or _FAILURES)
    healthy = all(check['status'] == 'ok' for check in checks)
    status = 'healthy' if healthy else 'unhealthy'
    if args.json:
        print(json.dumps(dict(status=status, checks=checks)))
    else:
        for check in checks:
            line = f"{check['name']}: {check['status']}"
            if 'message' in check:
                line += f" - {check['message']}"
            print(line)
        print(f'Status: {status}')
    return 0 if healthy else 1


if __name__ == '__main__':
    raise SystemExit(main())
