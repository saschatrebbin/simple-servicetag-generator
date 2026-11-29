"""Keep the offline Bottle copy aligned with the deployed dependency."""

import ast
from importlib import metadata
from pathlib import Path
import unittest


APP_DIR = Path(__file__).resolve().parents[1] / 'app'
VENDORED_BOTTLE = APP_DIR / 'bottle.py'


def vendored_version():
    tree = ast.parse(VENDORED_BOTTLE.read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == '__version__'
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise ValueError('Vendored Bottle has no version declaration')


class BottleConsistencyTests(unittest.TestCase):
    def test_vendored_version_matches_exact_requirement(self):
        requirements = (APP_DIR / 'requirements.txt').read_text(encoding='utf-8')
        bottle_requirements = [
            line.strip() for line in requirements.splitlines()
            if line.strip().lower().startswith('bottle')
        ]
        self.assertEqual(bottle_requirements, [f'bottle=={vendored_version()}'])

    def test_installed_distribution_matches_vendored_file(self):
        try:
            distribution = metadata.distribution('bottle')
        except metadata.PackageNotFoundError:
            self.skipTest('No Bottle distribution installed; using the vendored copy')

        self.assertEqual(distribution.version, vendored_version())
        self.assertEqual(
            distribution.locate_file('bottle.py').read_bytes(),
            VENDORED_BOTTLE.read_bytes(),
        )
