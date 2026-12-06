"""Zenlygram — Tools/consent-shipped-tree.py, the consent tree a build without purchase code bundles.

  python3 -I -B -m unittest discover -s Swiftgram/SGCustomerSync/Tests/Tools -p 'test_*.py'

(run-core-tests.sh runs it before the Swift passes). The Swift suite (SGConsentShippedTreeTests) checks the tree the
tool writes from the vendored one; this checks what it refuses, so a vendored change never ships a half-made or
other-version tree.
"""
import importlib.util
import json
import os
import shutil
import tempfile
import unittest

MODULE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
VENDORED = os.path.join(MODULE_ROOT, 'Resources', 'consent')
_spec = importlib.util.spec_from_file_location('consent_shipped_tree', os.path.join(MODULE_ROOT, 'Tools', 'consent-shipped-tree.py'))
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


class ConsentShippedTreeTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp(prefix='zg-consent-shipped-')
        with open(os.path.join(VENDORED, 'manifest.json'), 'rb') as handle:
            self.vendored = json.loads(handle.read().decode('utf-8'))
        self.version = self.vendored['current_version']

    def tearDown(self):
        shutil.rmtree(self.work, ignore_errors=True)

    def source(self, manifest):
        """A copy of the vendored tree with `manifest` in place of its manifest."""
        root = os.path.join(self.work, 'source')
        shutil.copytree(VENDORED, root)
        with open(os.path.join(root, 'manifest.json'), 'w', encoding='utf-8') as handle:
            json.dump(manifest, handle)
        return os.path.join(root, 'manifest.json')

    def run_tool(self, version, manifest_path):
        return tool.main(['consent-shipped-tree.py', str(version), manifest_path, os.path.join(self.work, 'out', 'manifest.json')])

    def test_theVendoredTreeGivesItsCurrentVersionAlone(self):
        out = os.path.join(self.work, 'out')
        os.makedirs(out)
        self.assertEqual(self.run_tool(self.version, os.path.join(VENDORED, 'manifest.json')), 0)
        with open(os.path.join(out, 'manifest.json'), encoding='utf-8') as handle:
            shipped = json.load(handle)
        self.assertEqual(list(shipped), list(tool.MANIFEST_KEYS))
        self.assertEqual(shipped['versions'], {str(self.version): self.vendored['versions'][str(self.version)]})
        self.assertEqual((shipped['current_version'], shipped['min_valid_version']), (self.version, self.version))
        self.assertEqual((shipped['schema'], shipped['placeholders']), (self.vendored['schema'], self.vendored['placeholders']))
        written = sorted(os.path.relpath(os.path.join(directory, name), out) for directory, _, names in os.walk(out) for name in names)
        self.assertEqual(written, sorted(['manifest.json'] + ['v{}/{}.md'.format(self.version, locale) for locale in tool.LOCALES]))
        for locale in tool.LOCALES:
            relative = 'v{}/{}.md'.format(self.version, locale)
            with open(os.path.join(out, relative), 'rb') as shipped_file, open(os.path.join(VENDORED, relative), 'rb') as vendored_file:
                self.assertEqual(shipped_file.read(), vendored_file.read(), relative)

    def test_anotherVersionThanTheVendoredCurrentIsRefused(self):
        for version in (self.version - 1, self.version + 1):
            with self.subTest(version=version):
                self.assertEqual(self.run_tool(version, os.path.join(VENDORED, 'manifest.json')), 1)
                self.assertFalse(os.path.exists(os.path.join(self.work, 'out', 'manifest.json')))

    def test_aManifestThatBreaksTheContractShapeIsRefused(self):
        def changed(edit):
            manifest = json.loads(json.dumps(self.vendored))
            edit(manifest)
            return manifest

        entry = str(self.version)
        cases = {
            'extra key': changed(lambda m: m.update(extra=1)),
            'other schema': changed(lambda m: m.update(schema='zenlygram-consent-manifest/2')),
            'boolean version': changed(lambda m: m.update(current_version=True)),
            'minimum above current': changed(lambda m: m.update(min_valid_version=self.version + 1)),
            'current not listed': changed(lambda m: m['versions'].pop(entry)),
            'locale missing': changed(lambda m: m['versions'][entry]['locales'].pop('en')),
            'file elsewhere': changed(lambda m: m['versions'][entry]['locales']['uz'].update(file='v1/uz.md')),
            'hash not hex64': changed(lambda m: m['versions'][entry]['locales']['ru'].update(template_sha256='ABC')),
        }
        for name, manifest in cases.items():
            with self.subTest(name):
                shutil.rmtree(os.path.join(self.work, 'source'), ignore_errors=True)
                self.assertEqual(self.run_tool(self.version, self.source(manifest)), 1)
                self.assertFalse(os.path.exists(os.path.join(self.work, 'out', 'manifest.json')))

    def test_theVendoredTreeIsNeverTheOutput(self):
        source = self.source(self.vendored)
        before = sorted(os.listdir(os.path.dirname(source)))
        self.assertEqual(tool.main(['consent-shipped-tree.py', str(self.version), source, source]), 1)
        self.assertEqual(sorted(os.listdir(os.path.dirname(source))), before)

    def test_aBadInvocationIsAUsageError(self):
        for argv in (['consent-shipped-tree.py'], ['consent-shipped-tree.py', '0', 'a', 'b'], ['consent-shipped-tree.py', 'v3', 'a', 'b']):
            with self.subTest(argv=argv):
                self.assertEqual(tool.main(argv), 2)


if __name__ == '__main__':
    unittest.main()
