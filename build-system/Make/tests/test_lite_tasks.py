"""Tasks' lite boundary (docs/lite.md, "Tasks"): a lite build links no SGTasks, no source it compiles imports the module
or names one of its public declarations, and none of the area's code in the modules it keeps is compiled there: the
Tasks tab (`RootTab.tasks`, `CallListSettings.showTasksTab`, the root controller's Tasks controller), the start of the
sync (AppDelegate), the cleanup of task data (SGAccountCleanup), the logout confirmation's Tasks notice (SettingsUI), the
hub's Tasks row and the Show Tasks Tab switch (SGSettingsUI, SGSettingsCatalog) and the customer-data module's Tasks
hooks (SGCustomerSync: the consent entry, the withdrawal's unsent changes with their keys, the retire / erase effects).
Tasks' entry of the privacy manifests (Other User Content, Cloud Tasks) is in the full manifests only.

Run from the repository root:
    python3 -B -m unittest discover -s build-system/Make/tests -p test_lite_tasks.py -v

The lite reader (a Swift source as a lite build's compiler sees it: SG_LITE on, SG_PAYMENTS and SG_LENTA off, every
other condition keeping all of its branches) and the Starlark helpers are the Secret Vault test's
(test_lite_secret_vault.py), which also checks for every Swift source that a `SG_LITE` branch is compiled with the
define. The Tasks wire, transport and realtime socket in SGEntitlement, the entitlement's `tasks` capability, SGConfig's
`tasks_wire`, the customer-data core's Tasks effects and analytics names and the server texts that mention tasks belong
to the areas that talk to Zenlygram's server. Those areas left a lite build too (test_lite_server.py), so their packages
are among the ones no lite build compiles, and a lite SGConfig has no `tasks_wire`.
"""

import ast
import plistlib
import re
import unittest

import test_lite_secret_vault as lite


ROOT = lite.ROOT
TASKS_PACKAGE = 'Swiftgram/SGTasks'
TASKS_LABEL = '//' + TASKS_PACKAGE + ':'
# Packages no lite build compiles: Tasks, the other excluded areas reached only through sg_unless_lite, the purchase
# modules (a lite build never sells; SGProUI's Session Backup names the logout notice) and Lenta (never in a lite
# build).
PURCHASE_PACKAGES = ('Swiftgram/SGIAP', 'Swiftgram/SGPayWall', 'Swiftgram/SGProUI')
NEVER_LITE_PACKAGES = (
    TASKS_PACKAGE,
    'Swiftgram/SGSecretVault',
    'Swiftgram/SGChatLock',
    'Swiftgram/SGChatLockFlows',
    'Swiftgram/SGChatLockUI',
    'Swiftgram/SGChatLockChatListUI',
    # The protection store of Chat Lock and the Secret Vault, with its keychain helper and settings migration
    # (docs/lite.md, "Chat Lock"): every library a lite build keeps, SGSimpleSettings included, lists it in sg_unless_lite.
    'Swiftgram/SGProtectedStore',
    'Swiftgram/SGEditedHistory',
    'Swiftgram/SGCallRecording',
    'Swiftgram/SGCallRecordingDelivery',
    # The modules that talk to Zenlygram's server (docs/lite.md, "Zenlygram's server"): they kept the Tasks wire and the
    # customer-data core's Tasks names, and left a lite build after Tasks.
    'Swiftgram/SGCustomerSync',
    'Swiftgram/SGEntitlement',
    'Swiftgram/SGEntitlementUI',
    'Swiftgram/SGLinkAccount',
    'Swiftgram/SGBindAttest',
    'Swiftgram/SGAppUpdate',
) + PURCHASE_PACKAGES
NEVER_LITE_PREFIXES = ('Swiftgram/SGFeed',)
SKIPPED_PARTS = ('/Tests/', '/PreviewHost/')
# What a lite source must not name besides the module's own public declarations: the tab's setting and its copy
# helper (TelegramUIPreferences), the root controller's Tasks controller (TelegramUI) and the customer-data module's
# Tasks hooks (SGCustomerSync).
AREA_NAMES = ('showTasksTab', 'withUpdatedShowTasksTab', 'tasksController', 'installTasksConsentEntry',
              'tasksPromptIfUndecided')
# The area's SGLocalizable keys: the hub row, the Tab Bar switch (with its `.Desc`), the `Tasks.` namespace (the
# logout notice) and the header of the hub's MAIN FEATURES block, which has no row left in a lite build. The module's
# own texts (SGTasksL10n) leave with it.
STRING_KEYS = ('Settings.Tasks', 'Settings.Tabs.ShowTasks', 'Tasks', 'Settings.Hub.Features.Header')
KEYS = re.compile(r'"(?:' + '|'.join(map(re.escape, STRING_KEYS)) + r')(?:\.[A-Za-z0-9.]*)?"')
# The files of the tab and of the settings, where `.tasks` / `case tasks` and the row keys are the area's (elsewhere
# `.tasks` is upstream's: to-do lists, translation queues, media players).
TAB_FILES = (
    'submodules/TelegramUIPreferences/Sources/RootTabLayout.swift',
    'submodules/TelegramUIPreferences/Sources/CallListSettings.swift',
    'submodules/TelegramUI/Sources/TelegramRootController.swift',
    'submodules/TelegramUI/Sources/ApplicationContext.swift',
    'submodules/TelegramUI/Sources/AppDelegate.swift',
)
SETTINGS_FILES = (
    'Swiftgram/SGSettingsUI/Sources/SGSettingsController.swift',
    'Swiftgram/SGSettingsCatalog/Sources/SGSettingsCatalog.swift',
)
TAB_CASE = re.compile(r'\.tasks\b|\bcase\s+tasks\b')
ROW_KEYS = re.compile(r'"(?:tasks|showTasksTab)"')
IMPORT = re.compile(r'^\s*(?:@[A-Za-z_]+(?:\([^)]*\))?\s+)*(?:(?:public|internal|package|private|fileprivate)\s+)?'
                    r'import\s+(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?SGTasks\b')
ANY_IMPORT = re.compile(r'^\s*(?:@[A-Za-z_]+(?:\([^)]*\))?\s+)*(?:(?:public|internal|package|private|fileprivate)\s+)?'
                        r'import\s+(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?([A-Za-z_][A-Za-z0-9_]*)')
# Libraries that link SGTasks only outside a lite build, and the sources they compile: none of those sources may import a
# module its library lists only in sg_unless_lite.
LIBRARIES = (
    ('submodules/TelegramUI/BUILD', 'TelegramUI', ('submodules/TelegramUI/Sources', 'Swiftgram/SGDBReset/Sources',
                                                   'Swiftgram/SGShowMessageJson/Sources',
                                                   'Swiftgram/ChatControllerImplExtension/Sources',
                                                   'Swiftgram/SGSharedAccountContextMigration/Sources',
                                                   'Swiftgram/SGOutgoingTranslationLanguageSelection/Sources',
                                                   'Swiftgram/SGSafariControllerUrlOpening/Sources')),
    ('submodules/SettingsUI/BUILD', 'SettingsUI', ('submodules/SettingsUI/Sources', 'Swiftgram/SGRecentSessionApiId/Sources')),
    ('Swiftgram/SGSettingsUI/BUILD', 'SGSettingsUI', ('Swiftgram/SGSettingsUI/Sources',)),
    ('Swiftgram/SGAccountCleanup/BUILD', 'SGAccountCleanup', ('Swiftgram/SGAccountCleanup/Sources',)),
    ('Swiftgram/SGCustomerSync/BUILD', 'SGCustomerSync', ('Swiftgram/SGCustomerSync/Sources',)),
)
# Libraries (and their test libraries) that branch on SG_LITE for the area. The customer-data views are compiled into
# the app module and into the test-only preview, whose UI tests read the same confirmation.
DEFINE_TARGETS = (
    ('submodules/TelegramUIPreferences/BUILD', ('TelegramUIPreferences', 'TelegramUIPreferencesTestsLib')),
    ('Swiftgram/SGCustomerSync/BUILD', ('SGCustomerSync', 'SGCustomerSyncAppTestsLib', 'SGCustomerSyncViewsPreviewLib',
                                        'SGCustomerSyncPreviewUITestsLib')),
    ('Swiftgram/SGSettingsCatalog/BUILD', ('SGSettingsCatalog', 'SGSettingsCatalogTestsLib')),
)
# The withdraw confirmation's unsent Tasks changes (SGCustomerSync): the views, the app's flow, the preview's scenarios
# and its UI tests. A lite build compiles neither the parameter, the count nor the lines' keys.
WITHDRAWAL_FILES = (
    'Swiftgram/SGCustomerSync/Sources/UI/Views/SGCustomerSyncComponents.swift',
    'Swiftgram/SGCustomerSync/Sources/UI/SGCustomerFlows.swift',
    'Swiftgram/SGCustomerSync/PreviewHost/Scenarios/SGCustomerSyncPreviewScenarios.swift',
    'Swiftgram/SGCustomerSync/Tests/UI/SGCustomerSyncPreviewUITests.swift',
)
UNSENT = re.compile(r'\bunsentChanges\b|\bunsentChangeCount\b|withdrawal\.unsent\b|Withdraw\.Confirm\.Unsent')
# Tasks' entry in the privacy manifests that carry the label: Cloud Tasks' lists and tasks (appstore/CHECKLIST.md,
# "App Privacy"), in the full manifests only.
TASKS_COLLECTED_TYPE = 'NSPrivacyCollectedDataTypeOtherUserContent'
FULL_MANIFESTS = ('Telegram/Telegram-iOS/PrivacyInfo.xcprivacy', 'Telegram/ExtensionPrivacy/TelegramUI/PrivacyInfo.xcprivacy')
LITE_MANIFESTS = ('Telegram/LitePrivacy/App/PrivacyInfo.xcprivacy', 'Telegram/LitePrivacy/TelegramUI/PrivacyInfo.xcprivacy')
STRINGS_EN = 'Swiftgram/SGStrings/Strings/en.lproj/SGLocalizable.strings'


def relative(path):
    return path.relative_to(ROOT).as_posix()


def in_packages(name, packages):
    return any(name == package or name.startswith(package + '/') for package in packages)


def lite_sources():
    """Every Swift source of the app a lite build may compile, with its path relative to the root."""
    for path in lite.swift_sources():
        name = relative(path)
        if in_packages(name, NEVER_LITE_PACKAGES) or name.startswith(NEVER_LITE_PREFIXES):
            continue
        if any(part in '/' + name for part in SKIPPED_PARTS):
            continue
        yield path, name


def lite_code(name):
    """(line number, stripped line) of the code a lite build compiles of a source, empty lines dropped."""
    text = (ROOT / name).read_text(encoding='utf-8')
    return [(number, line.strip()) for number, line in lite.lite_lines(text) if line.strip()]


def unguarded_labels(path, wanted):
    """(line, label) of each string constant of a BUILD that `wanted` accepts and that is not inside sg_unless_lite."""
    tree = lite.parse_build(path)
    guarded = set()
    for call in lite.calls(tree, 'sg_unless_lite'):
        guarded.update(id(node) for node in ast.walk(call))
    return [(node.lineno, node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and wanted(node.value) and id(node) not in guarded]


def lite_only_modules(path):
    """The module names of the labels a BUILD lists inside sg_unless_lite and nowhere else."""
    tree = lite.parse_build(path)
    inside, guarded, plain = set(), set(), set()
    for call in lite.calls(tree, 'sg_unless_lite'):
        inside.update(id(node) for node in ast.walk(call))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith('//'):
            (guarded if id(node) in inside else plain).add(node.value)
    return {label.rsplit(':', 1)[-1] if ':' in label else label.rsplit('/', 1)[-1] for label in guarded - plain}


def tasks_public_names():
    """The top-level public declarations of SGTasks."""
    names = set()
    for path in sorted((ROOT / TASKS_PACKAGE / 'Sources').rglob('*.swift')):
        text = path.read_text(encoding='utf-8')
        names.update(re.findall(r'^public\s+(?:final\s+)?(?:class|struct|enum|protocol|typealias|actor|let|var|func)\s+'
                                r'([A-Za-z_][A-Za-z0-9_]*)', text, re.MULTILINE))
    return names


def call_named(tree, function, name):
    for call in lite.calls(tree, function):
        value = lite.keyword(call, 'name')
        if isinstance(value, ast.Constant) and value.value == name:
            return call
    return None


class TasksLiteBoundaryTests(unittest.TestCase):
    def test_the_module_enters_its_dependents_only_through_sg_unless_lite(self):
        dependents, purchase = [], []
        for path in lite.build_files():
            name = relative(path)
            if in_packages(name, (TASKS_PACKAGE,)):
                continue
            text = path.read_text(encoding='utf-8')
            if TASKS_LABEL not in text:
                continue
            if in_packages(name, PURCHASE_PACKAGES):
                # A build that sells is never lite (Make.py refuses the pair): its modules may name Tasks plainly.
                purchase.append(name)
                continue
            dependents.append(name)
            for line, label in unguarded_labels(path, lambda value: value.startswith(TASKS_LABEL)):
                with self.subTest(build=name, line=line):
                    self.fail('{}:{} names {} outside sg_unless_lite([...])'.format(name, line, label))
            with self.subTest(build=name):
                self.assertIn('SG_LITE_COPTS', text, name + ' depends on Tasks but its sources never see SG_LITE')
        self.assertEqual(sorted(dependents), sorted([
            'Swiftgram/SGAccountCleanup/BUILD',
            'Swiftgram/SGCustomerSync/BUILD',
            'Swiftgram/SGSettingsUI/BUILD',
            'submodules/SettingsUI/BUILD',
            'submodules/TelegramUI/BUILD',
        ]))
        self.assertEqual(purchase, ['Swiftgram/SGProUI/BUILD'])

    def test_no_source_of_a_lite_build_imports_or_names_the_area(self):
        names = tasks_public_names()
        for expected in ('tasksTabController', 'SGTasksSyncCoordinator', 'SGTasksCloudRepository', 'SGTasksConsentEntry',
                         'SGTasksLocalMarkers', 'TodoStorage', 'sgTasksLogoutNotice', 'SGTasksL10n'):
            self.assertIn(expected, names)
        names.update(AREA_NAMES)
        pattern = re.compile(r'\b(?:' + '|'.join(sorted(map(re.escape, names), key=len, reverse=True)) + r')\b')
        failures = []
        searched = 0
        for path, name in lite_sources():
            searched += 1
            text = path.read_text(encoding='utf-8', errors='replace')
            if not pattern.search(text) and not KEYS.search(text) and 'SGTasks' not in text:
                continue
            for number, line in lite.lite_lines(text):
                if IMPORT.match(line) or pattern.search(line) or KEYS.search(line):
                    failures.append('{}:{}: {}'.format(name, number, line.strip()))
        self.assertGreater(searched, 1000)
        self.assertEqual(failures, [], 'a lite build would compile these lines:\n' + '\n'.join(failures))

    def test_the_tab_bar_has_no_tasks_tab_in_a_lite_build(self):
        for name in TAB_FILES:
            with self.subTest(file=name):
                lines = ['{}: {}'.format(number, line) for number, line in lite_code(name) if TAB_CASE.search(line)]
                self.assertEqual(lines, [], name + ' compiles the Tasks tab in a lite build')
        # The full build keeps the tab: the case, the setting and the controller.
        layout = (ROOT / TAB_FILES[0]).read_text(encoding='utf-8')
        self.assertRegex(layout, r'\bcase tasks\b')
        self.assertIn('tabs.append(.tasks)', layout)
        settings = (ROOT / TAB_FILES[1]).read_text(encoding='utf-8')
        self.assertIn('forKey: "showTasksTab"', settings)
        root = (ROOT / TAB_FILES[2]).read_text(encoding='utf-8')
        self.assertIn('tasksTabController(context: self.context)', root)
        self.assertIn('SGTasksSyncCoordinator.shared.start', (ROOT / TAB_FILES[4]).read_text(encoding='utf-8'))

    def test_the_root_controller_takes_the_tab_settings(self):
        # Code both builds compile passes the stored tab settings, never a Tasks flag of its own.
        for name in TAB_FILES[2:]:
            with self.subTest(file=name):
                text = (ROOT / name).read_text(encoding='utf-8')
                self.assertNotRegex(text, r'showTasksTab:\s*(?:callListSettings|self)\.', name)
        root = (ROOT / TAB_FILES[2]).read_text(encoding='utf-8')
        self.assertIn('public func addRootControllers(hidePhoneInSettings: Bool, tabSettings: CallListSettings)', root)
        self.assertIn('public func updateRootControllers(tabSettings: CallListSettings)', root)
        context = (ROOT / TAB_FILES[3]).read_text(encoding='utf-8')
        self.assertIn('tabSettings: CallListSettings, reinitializedNotificationSettings:', context)
        self.assertIn('strongSelf.tabSettings.visibleRootTabs != tabSettings.visibleRootTabs', context)
        self.assertIn('tabSettings: callListSettings, reinitializedNotificationSettings:',
                      (ROOT / TAB_FILES[4]).read_text(encoding='utf-8'))

    def test_the_settings_have_no_tasks_row_in_a_lite_build(self):
        for name in SETTINGS_FILES:
            with self.subTest(file=name):
                lines = ['{}: {}'.format(number, line) for number, line in lite_code(name)
                         if TAB_CASE.search(line) or ROW_KEYS.search(line) or 'ShowTasks' in line
                         or re.search(r'\bhubFeatures\b|Settings\.Hub\.Features', line)]
                self.assertEqual(lines, [], name + ' compiles a Tasks row (or the empty MAIN FEATURES block) in a lite build')
                full = (ROOT / name).read_text(encoding='utf-8')
                self.assertRegex(full, ROW_KEYS, name + ' lost its full-build Tasks rows')
                self.assertIn('Settings.Hub.Features.Header', full, name + ' lost the full build\'s MAIN FEATURES block')

    def test_the_customer_data_module_keeps_its_switch_exhaustive(self):
        name = 'Swiftgram/SGCustomerSync/Sources/SGCustomerSyncCoordinator.swift'
        code = [line for _, line in lite_code(name)]
        self.assertIn('case .tasksRetire, .tasksErased:', code, 'a lite build still handles both effects of the core')
        self.assertFalse(any('SGTasksCloudRepository' in line for line in code))

    def test_the_withdrawal_names_no_unsent_task_change_in_a_lite_build(self):
        # Compiled out, not set to 0: the confirmation's parameter, its count and lines and their four keys
        # (`DataConsent.Withdraw.Confirm.Unsent.One/Few/Many`, `.UnsentUnknown`).
        for name in WITHDRAWAL_FILES:
            with self.subTest(file=name):
                lines = ['{}: {}'.format(number, line) for number, line in lite_code(name) if UNSENT.search(line)]
                self.assertEqual(lines, [], name + ' compiles the unsent Tasks changes in a lite build')
                self.assertRegex((ROOT / name).read_text(encoding='utf-8'), UNSENT,
                                 name + ' lost the full build\'s unsent Tasks changes')
        views = [line for _, line in lite_code(WITHDRAWAL_FILES[0])]
        self.assertTrue(any(line.startswith('static func withdrawConfirmation(lang: String, isLinked: Bool,') for line in views),
                        'a lite build has its own withdraw confirmation')

    def test_the_tasks_privacy_entry_is_in_no_lite_manifest(self):
        # Cloud Tasks is what the full label's Other User Content covers; a lite build's manifests do not declare it.
        for name in FULL_MANIFESTS:
            with self.subTest(manifest=name):
                collected = plistlib.loads((ROOT / name).read_bytes())['NSPrivacyCollectedDataTypes']
                self.assertIn(TASKS_COLLECTED_TYPE, [entry['NSPrivacyCollectedDataType'] for entry in collected])
        for name in LITE_MANIFESTS:
            with self.subTest(manifest=name):
                collected = plistlib.loads((ROOT / name).read_bytes())['NSPrivacyCollectedDataTypes']
                self.assertNotIn(TASKS_COLLECTED_TYPE, [entry['NSPrivacyCollectedDataType'] for entry in collected])

    def test_lite_sources_import_only_what_their_library_links_in_a_lite_build(self):
        checked = 0
        for build, library, directories in LIBRARIES:
            modules = lite_only_modules(ROOT / build)
            self.assertIn('SGTasks', modules, build + ' links SGTasks in a lite build')
            for directory in directories:
                for path in sorted((ROOT / directory).rglob('*.swift')):
                    checked += 1
                    for number, line in lite.lite_lines(path.read_text(encoding='utf-8')):
                        match = ANY_IMPORT.match(line)
                        with self.subTest(library=library, source=relative(path), line=number):
                            self.assertFalse(match is not None and match.group(1) in modules,
                                             '{} imports {}, which {} links only outside a lite build'.format(
                                                 relative(path), match.group(1) if match else '', library))
        self.assertGreater(checked, 100)

    def test_the_libraries_that_branch_for_the_area_take_the_define(self):
        for build, libraries in DEFINE_TARGETS:
            tree = lite.parse_build(ROOT / build)
            values = lite.assignments(tree)
            for library in libraries:
                with self.subTest(build=build, library=library):
                    call = call_named(tree, 'swift_library', library)
                    self.assertIsNotNone(call, build + ' has no ' + library)
                    self.assertTrue(lite.takes_the_define(call, values), library + ' has no SG_LITE_COPTS')

    def test_the_area_keys_are_in_the_table(self):
        # The keys the lite string filter is to drop: the full build reads each of them.
        table = (ROOT / STRINGS_EN).read_text(encoding='utf-8')
        for key in ('Settings.Tasks', 'Settings.Tabs.ShowTasks', 'Settings.Tabs.ShowTasks.Desc', 'Tasks.Cloud.LogoutNotice',
                    'Settings.Hub.Features.Header'):
            with self.subTest(key=key):
                self.assertIn('"{}" ='.format(key), table)


class TasksReaderTests(unittest.TestCase):
    def test_a_comprehension_bound_srcs_resolves_to_its_glob(self):
        # SGCustomerSync declares its library inside a comprehension (`srcs = sources`).
        tree = lite.parse_build(ROOT / 'Swiftgram/SGCustomerSync/BUILD')
        values = lite.assignments(tree)
        call = call_named(tree, 'swift_library', 'SGCustomerSync')
        self.assertIsNotNone(call)
        self.assertTrue(lite.covers(lite.expand(lite.keyword(call, 'srcs'), values), 'Sources/SGCustomerSync.swift'))
        self.assertTrue(lite.covers(lite.expand(lite.keyword(call, 'srcs'), values), 'Sources/UI/SGCustomerFlows.swift'))
        self.assertFalse(lite.covers(lite.expand(lite.keyword(call, 'srcs'), values), 'Core/SGCustomerDeletion.swift'))

    def test_keys_and_cases_are_matched_as_the_area_names_them(self):
        self.assertIsNotNone(KEYS.search('i18n("Settings.Tabs.ShowTasks.Desc", lang)'))
        self.assertIsNotNone(KEYS.search('i18n("Tasks.Cloud.LogoutNotice", lang)'))
        self.assertIsNone(KEYS.search('i18n("Settings.TasksHelp", lang)'))
        self.assertIsNone(KEYS.search('"PayWall.Tasks.Title"'))
        self.assertIsNotNone(TAB_CASE.search('case .tasks:'))
        self.assertIsNotNone(TAB_CASE.search('    case tasks'))
        self.assertIsNone(TAB_CASE.search('case .tasksRetire, .tasksErased:'))
        # Upstream's own `.tasks` (a queue, a to-do list) matches too: the pattern is applied to the tab and settings
        # files only.
        self.assertIsNotNone(TAB_CASE.search('taskContainer.tasks.first'))

    def test_a_guarded_import_is_not_a_lite_line(self):
        source = '\n'.join(['#if !SG_LITE', 'import SGTasks', '#endif', 'import SGSimpleSettings'])
        lines = [line for _, line in lite.lite_lines(source)]
        self.assertEqual([line for line in lines if IMPORT.match(line)], [])


if __name__ == '__main__':
    unittest.main()
