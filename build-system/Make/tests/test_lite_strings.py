"""The lite build's text and image boundary (docs/lite.md, "Strings and images"): a lite build bundles SGLocalizable
tables without the purchase-only keys and without the keys of the areas it leaves out
(Swiftgram/SGStrings/lite-excluded-keys.txt, derived from the sources by scripts/payments-strings.py `list --lite`), and
no image that only code it leaves out names.

Run from the repository root:
    python3 -B -m unittest discover -s build-system/Make/tests -p test_lite_strings.py -v

What these tests hold:
  * the script leaves out exactly the packages the area tests hold out of a lite build (their NEVER_LITE_PACKAGES);
  * the lite list is the union of the areas' keys as docs/lite.md lists them, no more and no less (each area's
    section names its keys; a namespace stands for each of its keys that is not purchase-only already);
  * Swiftgram/SGStrings/BUILD selects the tables filtered with both lists in a lite build, the app bundles only the
    shipped tables, and a filtered table holds every other key of its source;
  * the Zenlygram Pro row's icon (only purchase code shows it) sits in a catalog of its own that a lite build does not
    bundle, no source a lite build compiles names an image of a catalog it does not bundle, and no image of a catalog
    it bundles is named only by code it leaves out.

`check` and `orphans` of the script itself, on this repository and on fixtures, are build-system/appstore's
test_strings_orphans.py. The lite reader and the Starlark helpers are the Secret Vault test's (test_lite_secret_vault.py).
"""

import ast
import importlib.util
import json
import os
import shutil
import tempfile
import unittest

import test_lite_secret_vault as lite
import test_lite_server as server
import test_lite_tasks as tasks


ROOT = lite.ROOT
_spec = importlib.util.spec_from_file_location('payments_strings', str(ROOT / 'scripts' / 'payments-strings.py'))
payments_strings = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(payments_strings)

STRINGS_BUILD = 'Swiftgram/SGStrings/BUILD'
# The keys of each area that left a lite build, as docs/lite.md lists them in the area's "Strings" paragraph: (keys,
# namespaces). An area that comes back takes its entry out, together with its keys from the lite list.
AREAS = {
    'Secret Vault': ((
        'Settings.SecretVault.Title', 'Settings.SecretVault.Desc', 'Settings.SecretVault.Notice', 'Settings.SecretVault.Open',
        'Settings.SecretVault.ChangePin', 'Settings.SecretVault.RevealHint.Title', 'Settings.SecretVault.RevealHint.Text',
        'Settings.HideCallsFromRecents', 'Settings.HideCallsFromRecents.Notice',
    ), ()),
    'Chat Lock': ((
        'Settings.ChatLock', 'Settings.ChatLock.On', 'Settings.ChatLock.Off', 'Settings.ChatLock.Disable.Title',
        'Settings.ChatLock.Disable.Text', 'Settings.ChatLock.Disable.Action',
    ), ()),
    'Deleted & Edited Messages': ((
        'Settings.Hub.History', 'Settings.DeletedMessages.Header', 'Settings.ShowDeletedMessages',
        'Settings.ShowDeletedMessages.Desc.Free', 'Settings.ShowDeletedMessages.Notice',
        'Settings.ShowDeletedMessages.Disable.Title', 'Settings.ShowDeletedMessages.Disable.Text',
        'Settings.ShowDeletedMessages.Disable.Action', 'Settings.EditHistory', 'Settings.EditHistory.Desc.Free',
        'Settings.EditHistory.Disable.Title', 'Settings.EditHistory.Disable.Text', 'Settings.EditHistory.Disable.Action',
        'Settings.Retention.Removed', 'ContextMenu.EditedHistory', 'ContextMenu.KeptDeleted.RemoveAllInChat',
        'ContextMenu.KeptDeleted.RemoveAllInChat.Text', 'Chat.KeptDeleted.VoiceOver', 'Chat.KeptDeleted.VoiceOver.NoDate',
        'Chat.KeptDeleted.MediaUnavailable', 'Chat.KeptDeleted.MediaUnavailable.Text',
    ), ()),
    'Call Recording': ((
        'Settings.Hub.CallRecording', 'Settings.CallRecording.Notify', 'Settings.CallRecording.Notify.Desc',
        'Settings.CallRecording.Notice', 'Settings.CallRecording.SendToSaved', 'Settings.CallRecording.SendToSaved.Desc',
    ), ('CallRecording.',)),
    'Tasks': ((
        'Settings.Tasks', 'Settings.Tabs.ShowTasks', 'Settings.Tabs.ShowTasks.Desc', 'Settings.Hub.Features.Header',
    ), ('Tasks.',)),
    "Zenlygram's server": ((
        'Settings.LinkAccount', 'Settings.LinkAccount.Linked', 'Settings.LinkAccount.NotLinked', 'Settings.AccountData.Header',
        'Settings.Data.Header', 'Settings.Data.Consent', 'Settings.Data.State.Declined', 'Settings.Data.State.Granted',
        'Settings.Data.State.None', 'Settings.Data.State.Review', 'Settings.Data.State.Withdrawn', 'Common.Cancel',
        'Common.Close',
    ), ('Consent.', 'DataConsent.', 'MyData.', 'AccountDelete.', 'LinkAccount.', 'AppUpdate.', 'Entitlement.')),
}
# Keys a lite build keeps although they sit next to an area's keys: the Privacy Policy row's title.
KEPT_KEYS = ('Settings.Data.PrivacyPolicy',)
# The asset catalogs a lite build does not bundle: the Pro row's icon (sg_unless_lite in //Telegram:Lib's SGRESOURCES)
# and the paywall's image (only a build that sells bundles it).
PRO_ICON_CATALOG = 'Swiftgram/SGSettingsUI/ProImages.xcassets'
UNBUNDLED_CATALOGS = (PRO_ICON_CATALOG, 'Swiftgram/SGPayWall/Images.xcassets')
# Catalogs that are not the iOS app's: the vendored watch app and the old watch target.
FOREIGN_CATALOG_PARTS = ('Telegram/WatchApp/', 'Telegram/Watch/')
ASSET_SUFFIXES = ('.imageset', '.dataset', '.symbolset')


def read_words(relative_path):
    return payments_strings.read_words(str(ROOT / relative_path))


def area_keys(table_keys, purchase_only):
    """{area: set of its keys}: the listed keys and every table key under its namespaces that is not purchase-only."""
    found = {}
    for area, (keys, namespaces) in AREAS.items():
        found[area] = set(keys) | {key for key in table_keys if namespaces and key.startswith(namespaces)
                                   and key not in purchase_only}
    return found


def catalogs():
    """Every asset catalog of the sources, relative to the root."""
    found = []
    for top in lite.SOURCE_ROOTS:
        for directory, subdirectories, _ in os.walk(ROOT / top):
            name = os.path.relpath(directory, ROOT).replace(os.sep, '/')
            if name.endswith('.xcassets'):
                subdirectories[:] = []
                if not any(part in name + '/' for part in FOREIGN_CATALOG_PARTS):
                    found.append(name)
    return sorted(found)


def asset_names(catalog):
    """The names code loads the catalog's images by: the set's name under its namespace folders."""
    base = ROOT / catalog
    names = set()
    for directory, subdirectories, _ in os.walk(base):
        for subdirectory in list(subdirectories):
            if not subdirectory.endswith(ASSET_SUFFIXES):
                continue
            subdirectories.remove(subdirectory)
            parts = os.path.relpath(os.path.join(directory, subdirectory), base).split(os.sep)
            prefix, current = [], base
            for folder in parts[:-1]:
                current = current / folder
                contents = current / 'Contents.json'
                if contents.is_file():
                    properties = json.loads(contents.read_text(encoding='utf-8')).get('properties', {})
                    if properties.get('provides-namespace'):
                        prefix.append(folder)
            names.add('/'.join(prefix + [os.path.splitext(parts[-1])[0]]))
    return names


class SourceLiterals:
    """The whole-literal strings of the Swift sources (payments-strings.py's reader): those a lite build compiles, and
    all of them."""

    _shared = None

    @classmethod
    def shared(cls):
        if cls._shared is None:
            cls._shared = cls()
        return cls._shared

    def __init__(self):
        sources = payments_strings.Sources(payments_strings.ROOT)
        self.lite, self.every = {}, {}
        for path, entries in sources.linked(purchase_modules=True, lite=False):
            for branches, parts, _ in entries:
                if len(parts) == 1:
                    self.every.setdefault(parts[0], set()).add(path)
        for path, entries in sources.linked(purchase_modules=False, lite=True):
            for branches, parts, _ in entries:
                if len(parts) == 1 and payments_strings.compiled(branches, payments_strings.LITE_BUILDS):
                    self.lite.setdefault(parts[0], set()).add(path)


class LiteStringFilterTests(unittest.TestCase):
    def test_the_script_leaves_out_the_packages_the_area_tests_hold_out(self):
        script = {package.rstrip('/') for package in payments_strings.LITE_EXCLUDED_MODULES}
        purchase = {package.rstrip('/') for package in payments_strings.PAYMENT_MODULES}
        self.assertEqual(purchase, set(tasks.PURCHASE_PACKAGES))
        self.assertEqual(script, set(server.NEVER_LITE_PACKAGES) - set(tasks.PURCHASE_PACKAGES))
        for package in payments_strings.LITE_EXCLUDED_MODULES:
            with self.subTest(package=package):
                self.assertTrue(package.endswith('/'), 'a package is matched with its slash (SGChatLock is not SGChatLockFlows)')
                self.assertTrue((ROOT / package / 'BUILD').is_file(), package + ' has no BUILD')

    def test_the_lite_list_is_the_keys_of_the_areas(self):
        listed = read_words(payments_strings.LITE_LISTED)
        purchase_only = set(read_words(payments_strings.LISTED))
        table_keys = payments_strings.all_keys(payments_strings.ROOT)
        en = set(payments_strings.strings_keys(str(ROOT / payments_strings.TABLES / 'en.lproj' / 'SGLocalizable.strings')))
        self.assertEqual(listed, sorted(set(listed)), 'the list is sorted and has no duplicate')
        by_area = area_keys(table_keys, purchase_only)
        expected = set().union(*by_area.values())
        for area, keys in by_area.items():
            with self.subTest(area=area):
                self.assertTrue(keys, area + ' has no key')
                self.assertEqual(sorted(keys - en), [], 'docs/lite.md names keys the en table lacks')
                self.assertEqual(sorted(keys & purchase_only), [], 'a purchase-only key is filtered already')
        self.assertEqual(sorted(set(listed) - expected), [], 'the lite list has keys no area of docs/lite.md names')
        self.assertEqual(sorted(expected - set(listed)), [], 'a lite build would ship these keys of an area it leaves out')
        for key in KEPT_KEYS:
            self.assertIn(key, en)
            self.assertNotIn(key, listed)
            self.assertNotIn(key, purchase_only)

    def test_a_lite_build_bundles_the_tables_without_both_lists(self):
        tree = lite.parse_build(ROOT / STRINGS_BUILD)
        genrules = {}
        for call in lite.calls(tree, 'genrule'):
            name = lite.keyword(call, 'name')
            # `"SGLocalizableLite_{}".format(...)`: the template is the call's receiver.
            template = name.func.value.value if isinstance(name, ast.Call) else name.value
            genrules[template] = call
        self.assertEqual(sorted(genrules), ['SGLocalizableLite_{}', 'SGLocalizableShipped_{}'])
        lite_rule = genrules['SGLocalizableLite_{}']
        sources = [node.value for node in ast.walk(lite.keyword(lite_rule, 'srcs')) if isinstance(node, ast.Constant)]
        self.assertIn('payments-only-keys.txt', sources)
        self.assertIn('lite-excluded-keys.txt', sources)
        command = lite.keyword(lite_rule, 'cmd').func.value.value
        self.assertIn('filter $(location payments-only-keys.txt) $(location lite-excluded-keys.txt) $(location {}) $@',
                      command)
        shipped = [call for call in lite.calls(tree, 'filegroup')
                   if isinstance(lite.keyword(call, 'name'), ast.Constant)
                   and lite.keyword(call, 'name').value == 'SGLocalizableStringsShipped']
        self.assertEqual(len(shipped), 1)
        selects = lite.calls(lite.keyword(shipped[0], 'srcs'), 'select')
        self.assertEqual(len(selects), 1)
        branches = {}
        for key, value in zip(selects[0].args[0].keys, selects[0].args[0].values):
            label = key.id if isinstance(key, ast.Name) else key.value
            branches[label] = {node.value for node in ast.walk(value) if isinstance(node, ast.Constant)
                               and isinstance(node.value, str)}
        self.assertEqual(sorted(branches), ['//Telegram:paymentsSetting', '//conditions:default', 'ZENLYGRAM_LITE_SETTING'])
        self.assertIn(':SGLocalizableLite_{}', branches['ZENLYGRAM_LITE_SETTING'])
        self.assertIn(':SGLocalizableShipped_{}', branches['//conditions:default'])
        # The app bundles the shipped tables only; the full ones are for test libraries.
        app = (ROOT / 'Telegram/BUILD').read_text(encoding='utf-8')
        self.assertIn('"//Swiftgram/SGStrings:SGLocalizableStringsShipped"', app)
        self.assertNotIn('"//Swiftgram/SGStrings:SGLocalizableStrings"', app)

    def test_a_lite_table_is_its_source_without_both_lists(self):
        removed = set(read_words(payments_strings.LISTED)) | set(read_words(payments_strings.LITE_LISTED))
        directory = tempfile.mkdtemp(prefix='lite-strings-')
        self.addCleanup(shutil.rmtree, directory)
        tables = payments_strings.table_paths(payments_strings.ROOT)
        self.assertGreater(len(tables), 30)
        for source in tables:
            language = os.path.basename(os.path.dirname(source))
            with self.subTest(table=language):
                destination = os.path.join(directory, language, 'SGLocalizable.strings')
                payments_strings.filter_file(source, destination, removed)
                kept = payments_strings.strings_keys(destination)
                self.assertEqual(kept, [key for key in payments_strings.strings_keys(source) if key not in removed])
                with open(destination, encoding='utf-8') as handle:
                    text = handle.read()
                self.assertNotIn('/*', text)
                # One line per key: a value never spans lines, so no line of a removed key is left behind.
                self.assertEqual(len([line for line in text.splitlines() if line.strip()]), len(kept))


class LiteImageTests(unittest.TestCase):
    def test_the_pro_icon_sits_in_a_catalog_a_lite_build_does_not_bundle(self):
        self.assertEqual(asset_names(PRO_ICON_CATALOG), {'SwiftgramPro'})
        self.assertNotIn('SwiftgramPro', asset_names('Swiftgram/SGSettingsUI/Images.xcassets'))
        settings = lite.parse_build(ROOT / 'Swiftgram/SGSettingsUI/BUILD')
        groups = {lite.keyword(call, 'name').value: call for call in lite.calls(settings, 'filegroup')}
        self.assertIn('ProImages.xcassets/**', {node.value for node in ast.walk(lite.keyword(groups['SGUIProAssets'], 'srcs'))
                                                 if isinstance(node, ast.Constant)})
        app = lite.parse_build(ROOT / 'Telegram/BUILD')
        guarded = set()
        for call in lite.calls(app, 'sg_unless_lite'):
            guarded.update(id(node) for node in ast.walk(call))
        labels = [node for node in ast.walk(app) if isinstance(node, ast.Constant)
                  and node.value == '//Swiftgram/SGSettingsUI:SGUIProAssets']
        self.assertEqual(len(labels), 1)
        self.assertIn(id(labels[0]), guarded, 'Telegram/BUILD bundles the Pro icon outside sg_unless_lite([...])')
        resources = lite.assignments(app)['SGRESOURCES']
        self.assertIn(id(labels[0]), {id(node) for node in ast.walk(resources)})

    def test_no_lite_source_names_an_image_a_lite_build_does_not_bundle(self):
        literals = SourceLiterals.shared()
        for catalog in UNBUNDLED_CATALOGS:
            for name in sorted(asset_names(catalog)):
                with self.subTest(catalog=catalog, image=name):
                    self.assertFalse(name in literals.lite, 'a lite build would load a missing image: '
                                     + ', '.join(sorted(literals.lite.get(name, ()))))

    def test_no_image_a_lite_build_bundles_is_named_only_by_code_it_leaves_out(self):
        literals = SourceLiterals.shared()
        found = catalogs()
        self.assertIn('submodules/TelegramUI/Images.xcassets', found)
        failures = []
        for catalog in found:
            if catalog in UNBUNDLED_CATALOGS:
                continue
            for name in sorted(asset_names(catalog)):
                if name in literals.every and name not in literals.lite:
                    failures.append('{} ({}): {}'.format(name, catalog, ', '.join(sorted(literals.every[name]))))
        self.assertEqual(failures, [], 'only code a lite build leaves out names these images; move each to a catalog a '
                                       'lite build does not bundle:\n' + '\n'.join(failures))


class LiteStringsReaderTests(unittest.TestCase):
    def test_asset_names_follow_namespace_folders(self):
        names = asset_names('submodules/TelegramUI/Images.xcassets')
        self.assertIn('Chat/Context Menu/Lock', names)
        self.assertNotIn('Lock', names)
        self.assertEqual(asset_names('Swiftgram/SGPayWall/Images.xcassets'), {'pro'})

    def test_lite_literals_leave_out_excluded_modules_and_branches(self):
        literals = SourceLiterals.shared()
        # The vault page's title: its settings row is `#if !SG_LITE` and the vault module is not linked.
        self.assertTrue('Settings.SecretVault.Title' in literals.every)
        self.assertFalse('Settings.SecretVault.Title' in literals.lite)
        self.assertTrue('Settings.Data.PrivacyPolicy' in literals.lite)


if __name__ == '__main__':
    unittest.main()
