"""Zenlygram's server leaves a lite build (docs/lite.md, "Zenlygram's server"): a lite build links none of the modules that
talk to it (SGCustomerSync with its core and its consent texts bundle, SGEntitlement, SGEntitlementUI, SGLinkAccount,
SGBindAttest, SGAppUpdateUI), no source it compiles imports one of them or names one of their public declarations, and
none of their call sites in the modules it keeps is compiled there: the pipeline's start, the consent wall and the
"Update required" block over each root (AppDelegate, ApplicationContext, SharedAccountContext) with Display's lift of the
in-call bar above them, the entitlement's
configuration, prewarm, accounts and logout, the usage statistics (TelegramRootController, SGGTranslate,
SGRoundVideoFromGallery, SGSettingsUI), the Telegram Account and Data & Consent rows of Settings ▸ Zenlygram, the
app-update QA override (SGDebugUI, SGSimpleSettings) and every server field of SGConfig. The Privacy Policy row stays
and reads its address from SGConfig, and the two privacy manifests that carry collected data have a lite variant.

Run from the repository root:
    python3 -B -m unittest discover -s build-system/Make/tests -p test_lite_server.py -v

The lite reader (a Swift source as a lite build's compiler sees it) and the Starlark helpers are the Secret Vault
test's (test_lite_secret_vault.py); the BUILD helpers are the Tasks test's (test_lite_tasks.py).
"""

import ast
import plistlib
import re
import unittest

import test_lite_secret_vault as lite
import test_lite_tasks as tasks


ROOT = lite.ROOT
# The packages of the server modules, and the module names a source would import.
SERVER_PACKAGES = (
    'Swiftgram/SGCustomerSync',
    'Swiftgram/SGEntitlement',
    'Swiftgram/SGEntitlementUI',
    'Swiftgram/SGLinkAccount',
    'Swiftgram/SGBindAttest',
    'Swiftgram/SGAppUpdate',
)
SERVER_MODULES = {
    'SGCustomerSync': 'Swiftgram/SGCustomerSync/Sources',
    'SGCustomerSyncCore': 'Swiftgram/SGCustomerSync/Core',
    'SGEntitlement': 'Swiftgram/SGEntitlement/Sources',
    'SGEntitlementUI': 'Swiftgram/SGEntitlementUI/Sources',
    'SGLinkAccount': 'Swiftgram/SGLinkAccount/Sources',
    'SGBindAttest': 'Swiftgram/SGBindAttest/Sources',
    'SGAppUpdateUI': 'Swiftgram/SGAppUpdate/Sources',
}
# Packages no lite build compiles, which may therefore name a server module plainly: the server modules themselves, the
# areas that left before (they never reach a lite build), the purchase modules (a lite build never sells) and Lenta
# (never in a lite build).
NEVER_LITE_PACKAGES = SERVER_PACKAGES + tasks.NEVER_LITE_PACKAGES
NEVER_LITE_PREFIXES = tasks.NEVER_LITE_PREFIXES
SKIPPED_PARTS = ('/Tests/', '/PreviewHost/')
# The lite-kept libraries that link a server module outside a lite build, and the sources they compile: none of those
# sources may import, in a lite build, a module its library lists only in sg_unless_lite.
LIBRARIES = (
    ('submodules/TelegramUI/BUILD', 'TelegramUI', tasks.LIBRARIES[0][2]),
    ('Swiftgram/SGSettingsUI/BUILD', 'SGSettingsUI', ('Swiftgram/SGSettingsUI/Sources',)),
    ('Swiftgram/SGAccountCleanup/BUILD', 'SGAccountCleanup', ('Swiftgram/SGAccountCleanup/Sources',)),
    ('Swiftgram/SGDebugUI/BUILD', 'SGDebugUI', ('Swiftgram/SGDebugUI/Sources',)),
    ('Swiftgram/SGGTranslate/BUILD', 'SGGTranslate', ('Swiftgram/SGGTranslate/Sources',)),
    ('Swiftgram/SGRoundVideoFromGallery/BUILD', 'SGRoundVideoFromGallery', ('Swiftgram/SGRoundVideoFromGallery/Sources',)),
    ('Telegram/NotificationService/BUILD', 'NotificationServiceExtensionLib', ('Telegram/NotificationService/Sources',)),
    ('submodules/ChatListUI/BUILD', 'ChatListUI', ('submodules/ChatListUI/Sources',)),
)
# Libraries (and their test libraries) that branch on SG_LITE for the area.
DEFINE_TARGETS = (
    ('submodules/TelegramUI/BUILD', ('TelegramUI',)),
    ('Swiftgram/SGSettingsUI/BUILD', ('SGSettingsUI',)),
    ('Swiftgram/SGAccountCleanup/BUILD', ('SGAccountCleanup',)),
    ('Swiftgram/SGDebugUI/BUILD', ('SGDebugUI',)),
    ('Swiftgram/SGGTranslate/BUILD', ('SGGTranslate',)),
    ('Swiftgram/SGRoundVideoFromGallery/BUILD', ('SGRoundVideoFromGallery',)),
    ('Telegram/NotificationService/BUILD', ('NotificationServiceExtensionLib',)),
    ('Swiftgram/SGConfig/BUILD', ('SGConfig', 'SGConfigTestsLib')),
    ('Swiftgram/SGSettingsCatalog/BUILD', ('SGSettingsCatalog', 'SGSettingsCatalogTestsLib')),
    ('submodules/Display/BUILD', ('Display', 'DisplayTestsLib')),
)
ANY_IMPORT = tasks.ANY_IMPORT
SERVER_IMPORT = re.compile(ANY_IMPORT.pattern.replace('([A-Za-z_][A-Za-z0-9_]*)', '(' + '|'.join(SERVER_MODULES) + r')\b'))
APP_FILES = (
    'submodules/TelegramUI/Sources/AppDelegate.swift',
    'submodules/TelegramUI/Sources/ApplicationContext.swift',
    'submodules/TelegramUI/Sources/SharedAccountContext.swift',
)
NAVIGATION_CONTROLLER = 'submodules/Display/Source/Navigation/NavigationController.swift'
IN_CALL_BAR_TESTS = 'submodules/Display/Tests/NavigationControllerInCallBarTests.swift'
# Display's lift of Telegram's in-call bar above the consent wall and the "Update required" block, whose presenters are
# its only raisers: a lite build has neither, so it compiles none of the lift.
IN_CALL_BAR_LIFT = re.compile(r'\b(?:sgInCallStatusBarAboveGlobalOverlays|sgSetInCallStatusBarAboveGlobalOverlays|'
                              r'sgInCallStatusBarRaisers|sgLiftInCallStatusBarIfNeeded|sgInsertInCallStatusBarAtTelegramPlace)\b')
SETTINGS = 'Swiftgram/SGSettingsUI/Sources/SGSettingsController.swift'
CATALOG = 'Swiftgram/SGSettingsCatalog/Sources/SGSettingsCatalog.swift'
SGCONFIG = 'Swiftgram/SGConfig/Sources/File.swift'
# What the lite SGConfig must not declare or decode: every key of a server (sg_config `api_url` and what goes with it).
SGCONFIG_SERVER_NAMES = re.compile(r'\b(?:apiUrl|api_url|defaultApiUrl|botUsername|publicKey|entitlementKeys|publicPolicyUrl|'
                                   r'publicPolicyKeys|publicPolicyRequested|consentMode|consentOperator|'
                                   r'SGConsentOperatorConfig|tasksWire|defaultTasksWire|defaultConsentMode)\b')
# The area's names in the Settings screen a lite build keeps: the rows, section and inputs of the server and the
# analytics helpers of the screen.
SETTINGS_AREA_NAMES = re.compile(r'\b(?:linkAccount|dataConsent|zenlygramAccount|analyticsScreen|analyticsAccountPeerId|'
                                 r'recordFeatureToggle|isEntitlementLinked|consentRowValue|customerSync)\b')
SETTINGS_AREA_KEYS = re.compile(r'"(?:Settings\.AccountData\.Header|Settings\.LinkAccount(?:\.[A-Za-z]+)?|Settings\.Data\.Consent|'
                                r'Settings\.Data\.State\.[A-Za-z]+|Settings\.Data\.Header)"')
# A sample of the area's SGLocalizable keys, one per namespace (the strings filter drops them from a lite build; the
# full list is in docs/lite.md).
STRING_KEYS = (
    'Consent.Wall.Title', 'DataConsent.Title', 'MyData.Title', 'AccountDelete.Title', 'LinkAccount.Title',
    'Entitlement.Message.NoConnection', 'AppUpdate.Required.Title', 'AppUpdate.Available.Title',
    'Settings.AccountData.Header', 'Settings.LinkAccount', 'Settings.Data.Consent', 'Settings.Data.Header',
)
STRINGS_EN = tasks.STRINGS_EN


def relative(path):
    return path.relative_to(ROOT).as_posix()


def in_packages(name, packages):
    return tasks.in_packages(name, packages)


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
    return tasks.lite_code(name)


def server_public_names():
    """{name: module} of the top-level public declarations of the server modules."""
    names = {}
    for module, directory in SERVER_MODULES.items():
        for path in sorted((ROOT / directory).rglob('*.swift')):
            text = path.read_text(encoding='utf-8')
            for name in re.findall(r'^(?:@[A-Za-z]+(?:\([^)]*\))?\s+)*public\s+(?:final\s+)?(?:class|struct|enum|protocol|typealias|'
                                   r'actor|let|var|func)\s+([A-Za-z_][A-Za-z0-9_]*)', text, re.MULTILINE):
                names.setdefault(name, module)
    return names


def is_server_label(value):
    for package in SERVER_PACKAGES:
        if value.startswith('//' + package + ':') or value == '//' + package:
            # Swiftgram/SGAppUpdate/debug_override.bzl is loaded by SGSimpleSettings and SGDebugUI: a macro, not a module.
            return not value.endswith('.bzl')
    return False


def flag_values(call):
    node = lite.keyword(call, 'flag_values')
    if not isinstance(node, ast.Dict):
        return {}
    return {key.value: value.value for key, value in zip(node.keys, node.values)
            if isinstance(key, ast.Constant) and isinstance(value, ast.Constant)}


def selected_strings(node):
    """The string constants under each sg_unless_lite(...) / sg_lite_only(...) call of an expression."""
    found = {'sg_unless_lite': [], 'sg_lite_only': []}
    for call in ast.walk(node):
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in found:
            found[call.func.id] += [item.value for item in ast.walk(call) if isinstance(item, ast.Constant) and isinstance(item.value, str)]
    return found


class ServerLiteBoundaryTests(unittest.TestCase):
    def test_the_modules_enter_their_lite_dependents_only_through_sg_unless_lite(self):
        dependents = []
        for path in lite.build_files():
            name = relative(path)
            if in_packages(name, NEVER_LITE_PACKAGES) or name.startswith(NEVER_LITE_PREFIXES):
                continue
            text = path.read_text(encoding='utf-8')
            if not any('//' + package in text for package in SERVER_PACKAGES):
                continue
            unguarded = tasks.unguarded_labels(path, is_server_label)
            guarded = [node.value for node in ast.walk(lite.parse_build(path))
                       if isinstance(node, ast.Constant) and isinstance(node.value, str) and is_server_label(node.value)]
            if not guarded:
                continue
            dependents.append(name)
            for line, label in unguarded:
                with self.subTest(build=name, line=line):
                    self.fail('{}:{} names {} outside sg_unless_lite([...])'.format(name, line, label))
            with self.subTest(build=name):
                self.assertIn('SG_LITE_COPTS', text, name + ' depends on a server module but its sources never see SG_LITE')
        self.assertEqual(sorted(dependents), sorted([
            'Swiftgram/SGAccountCleanup/BUILD',
            'Swiftgram/SGDebugUI/BUILD',
            'Swiftgram/SGGTranslate/BUILD',
            'Swiftgram/SGRoundVideoFromGallery/BUILD',
            'Swiftgram/SGSettingsUI/BUILD',
            'Telegram/NotificationService/BUILD',
            'submodules/ChatListUI/BUILD',
            'submodules/TelegramUI/BUILD',
        ]))

    def test_no_source_of_a_lite_build_imports_or_names_the_modules(self):
        names = server_public_names()
        for expected in ('SGCustomerSync', 'SGAnalytics', 'SGConsentStore', 'SGEntitlement', 'SGAppUpdate', 'SGAppUpdateDebugOverride',
                         'SGEntitlementAccounts', 'SGEntitlementMirrorStore', 'sgLinkTelegramAccountController',
                         'sgLinkAccountTelegram', 'sgEntitlementGate', 'SGCallScreenPlacement', 'SGTasksWire'):
            self.assertIn(expected, names)
        pattern = re.compile(r'\b(?:' + '|'.join(sorted(map(re.escape, names), key=len, reverse=True)) + r')\b')
        failures = []
        searched = 0
        for path, name in lite_sources():
            searched += 1
            text = path.read_text(encoding='utf-8', errors='replace')
            if not pattern.search(text) and not any(module in text for module in SERVER_MODULES):
                continue
            for number, line in lite.lite_lines(text):
                if SERVER_IMPORT.match(line) or pattern.search(line):
                    failures.append('{}:{}: {}'.format(name, number, line.strip()))
        self.assertGreater(searched, 1000)
        self.assertEqual(failures, [], 'a lite build would compile these lines:\n' + '\n'.join(failures))

    def test_lite_sources_import_only_what_their_library_links_in_a_lite_build(self):
        checked = 0
        for build, library, directories in LIBRARIES:
            modules = tasks.lite_only_modules(ROOT / build)
            self.assertTrue(modules & set(SERVER_MODULES), build + ' links a server module in a lite build')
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
                    call = tasks.call_named(tree, 'swift_library', library)
                    self.assertIsNotNone(call, build + ' has no ' + library)
                    self.assertTrue(lite.takes_the_define(call, values), library + ' has no SG_LITE_COPTS')

    def test_the_consent_texts_bundle_enters_the_app_only_with_sgcustomersync(self):
        # A lite build does not link SGCustomerSync, so SGCustomerSyncResources.bundle (its `data`) leaves with it.
        for path in lite.build_files():
            name = relative(path)
            if in_packages(name, ('Swiftgram/SGCustomerSync',)):
                continue
            text = path.read_text(encoding='utf-8')
            with self.subTest(build=name):
                self.assertNotIn('SGCustomerSyncResources', text)
                self.assertNotIn('SG_CUSTOMER_SYNC_SHIPPED_RESOURCES', text)


class ServerLiteSitesTests(unittest.TestCase):
    def test_the_app_attaches_no_wall_or_block_and_starts_no_pipeline_in_a_lite_build(self):
        for name in APP_FILES:
            with self.subTest(file=name):
                code = [line for _, line in lite_code(name)]
                self.assertFalse([line for line in code if re.search(r'\bSG(?:AppUpdate|CustomerSync|Entitlement)\w*\b', line)])
                full = (ROOT / name).read_text(encoding='utf-8')
                self.assertRegex(full, r'SG(?:AppUpdate|CustomerSync|Entitlement)\.shared', name + ' lost its full-build calls')
        context = (ROOT / APP_FILES[1]).read_text(encoding='utf-8')
        self.assertIn('let wallsReady: Signal<Bool, NoError> = .single(true)', [line for _, line in lite_code(APP_FILES[1])])
        self.assertIn('return self.isConsentWallPresented || self.isUpdateBlockPresented', context)
        drops = [line for _, line in lite_code(APP_FILES[1])]
        start = drops.index('private var dropsRootActions: Bool {')
        self.assertEqual(drops[start + 1], 'return false', 'a lite build drops no root action')

    def test_the_call_screen_helper_has_a_neutral_name_and_no_barrier_in_a_lite_build(self):
        for path in lite.swift_sources():
            with self.subTest(source=relative(path)):
                self.assertNotIn('sgShowCallScreenAboveConsentWall', path.read_text(encoding='utf-8', errors='replace'))
        code = [line for _, line in lite_code(APP_FILES[2])]
        start = code.index('fileprivate func sgShowCallScreenAboveBarriers(_ controller: ViewController) -> Bool {')
        self.assertEqual(code[start + 1], 'return false')

    def test_the_in_call_bar_keeps_telegrams_place_in_a_lite_build(self):
        # Display compiles none of the lift: the modal insertion is Telegram's own line again.
        code = [line for _, line in lite_code(NAVIGATION_CONTROLLER)]
        self.assertEqual([line for line in code if IN_CALL_BAR_LIFT.search(line)], [])
        self.assertIn('} else if let inCallStatusBar = self.inCallStatusBar {', code)
        full = (ROOT / NAVIGATION_CONTROLLER).read_text(encoding='utf-8')
        for kept in ('public var sgInCallStatusBarAboveGlobalOverlays: Bool = false {',
                     'public func sgSetInCallStatusBarAboveGlobalOverlays(_ raised: Bool, for raiser: String) {',
                     'private func sgLiftInCallStatusBarIfNeeded() {',
                     '} else if let inCallStatusBar = self.inCallStatusBar, !self.sgInCallStatusBarAboveGlobalOverlays {'):
            self.assertIn(kept, full, NAVIGATION_CONTROLLER + ' lost its full build\'s ' + kept)
        # SharedAccountContext pushes a live stream as Telegram does, and has no call screen above a wall to dismiss.
        context = [line for _, line in lite_code(APP_FILES[2])]
        self.assertEqual([line for line in context if IN_CALL_BAR_LIFT.search(line) or 'globalOverlayControllers' in line], [])
        start = context.index('if streamController.view.superview == nil {')
        self.assertEqual(context[start + 1], '(mainWindow.viewController as? NavigationController)?.pushViewController(streamController)')
        full = (ROOT / APP_FILES[2]).read_text(encoding='utf-8')
        self.assertIn('?.sgInCallStatusBarAboveGlobalOverlays == true {', full)
        self.assertIn('navigationController.globalOverlayControllers.contains(where: { $0 === transitioningToConferenceCallController })', full)
        # No other source a lite build compiles names the lift: its raisers are the server modules' presenters.
        failures = []
        for path, name in lite_sources():
            text = path.read_text(encoding='utf-8', errors='replace')
            if IN_CALL_BAR_LIFT.search(text):
                failures += ['{}:{}: {}'.format(name, number, line.strip()) for number, line in lite.lite_lines(text)
                             if IN_CALL_BAR_LIFT.search(line)]
        self.assertEqual(failures, [], 'a lite build would compile these lines:\n' + '\n'.join(failures))
        # The Display suite runs the tests of Telegram's order alone in a lite build.
        tests = lite_code(IN_CALL_BAR_TESTS)
        self.assertEqual([line for _, line in tests if IN_CALL_BAR_LIFT.search(line)], [])
        self.assertEqual([line for _, line in tests if line.startswith('func test_')],
                         ['func test_flagUnset_inCallBarStaysUnderTheGlobalOverlays() throws {',
                          'func test_flagUnset_modalPushedGoesUnderTheBar() throws {'])

    def test_the_settings_have_no_server_row_or_statistics_in_a_lite_build(self):
        lines = ['{}: {}'.format(number, line) for number, line in lite_code(SETTINGS)
                 if SETTINGS_AREA_NAMES.search(line) or SETTINGS_AREA_KEYS.search(line)]
        self.assertEqual(lines, [], SETTINGS + ' compiles a server row or the usage statistics in a lite build')
        code = [line for _, line in lite_code(SETTINGS)]
        self.assertIn('import SGConfig', code)
        self.assertTrue(any('SG_CONFIG.privacyPolicyUrl' in line for line in code))
        self.assertTrue(any('section: .zenlygramData, link: .privacyPolicy' in line for line in code),
                        'a lite build keeps the Privacy Policy row')
        full = (ROOT / SETTINGS).read_text(encoding='utf-8')
        for kept in ('link: .linkAccount', 'link: .dataConsent', 'link: .privacyPolicy', 'SGAnalytics.screen(',
                     'return SGCustomerSync.shared.privacyPolicyURL'):
            self.assertIn(kept, full, SETTINGS + ' lost its full build\'s ' + kept)

    def test_the_catalog_has_no_server_row_in_a_lite_build(self):
        lines = ['{}: {}'.format(number, line) for number, line in lite_code(CATALOG)
                 if re.search(r'"(?:linkAccount|dataConsent|Settings\.AccountData\.Header)"', line)]
        self.assertEqual(lines, [], CATALOG + ' lists a server row in a lite build')
        self.assertIn('keys.append("privacyPolicy")', [line for _, line in lite_code(CATALOG)])

    def test_sgconfig_declares_only_the_privacy_policy_in_a_lite_build(self):
        code = lite_code(SGCONFIG)
        lines = ['{}: {}'.format(number, line) for number, line in code if SGCONFIG_SERVER_NAMES.search(line)]
        self.assertEqual(lines, [], 'a lite SGConfig declares or decodes a server key')
        self.assertTrue(any('public var privacyPolicyUrl: String?' in line for _, line in code))
        full = (ROOT / SGCONFIG).read_text(encoding='utf-8')
        self.assertIn('public var apiUrl: String = SGConfig.defaultApiUrl', full, 'the full build keeps its server keys')
        self.assertIn('public let SG_CONFIG: SGConfig = parseSGConfig(buildConfig.sgConfig)', full)

    def test_the_settings_link_sgconfig_in_a_lite_build_only(self):
        found = selected_strings(lite.parse_build(ROOT / 'Swiftgram/SGSettingsUI/BUILD'))
        self.assertIn('//Swiftgram/SGConfig:SGConfig', found['sg_lite_only'])
        for module in ('SGEntitlement', 'SGEntitlementUI', 'SGLinkAccount', 'SGBindAttest', 'SGCustomerSync', 'SGCustomerSyncCore'):
            self.assertTrue(any(label.endswith(':' + module) for label in found['sg_unless_lite']), module)

    def test_the_app_update_override_is_never_compiled_in_a_lite_build(self):
        # The lite reader takes SG_APP_UPDATE_DEBUG_OVERRIDE as off: both settings that define it require the lite flag off.
        tree = lite.parse_build(ROOT / 'Swiftgram/SGAppUpdate/BUILD')
        for name in ('debug_compilation_mode', 'fastbuild_compilation_mode'):
            with self.subTest(setting=name):
                call = tasks.call_named(tree, 'config_setting', name)
                self.assertIsNotNone(call)
                self.assertEqual(flag_values(call), {'//Telegram:zenlygramLite': 'False'})
        bzl = (ROOT / 'Swiftgram/SGAppUpdate/debug_override.bzl').read_text(encoding='utf-8')
        self.assertEqual(sorted(set(re.findall(r'"(//[^"]+)":\s*\["-DSG_APP_UPDATE_DEBUG_OVERRIDE"\]', bzl))),
                         ['//Swiftgram/SGAppUpdate:debug_compilation_mode', '//Swiftgram/SGAppUpdate:fastbuild_compilation_mode'])
        self.assertIs(lite.LITE_DEFINES.get('SG_APP_UPDATE_DEBUG_OVERRIDE'), False)


class ServerLitePrivacyManifestTests(unittest.TestCase):
    def test_the_two_label_manifests_have_a_lite_variant(self):
        tree = lite.parse_build(ROOT / 'Telegram/BUILD')
        values = lite.assignments(tree)
        group = tasks.call_named(tree, 'filegroup', 'PrivacyManifest')
        self.assertIsNotNone(group)
        found = selected_strings(lite.keyword(group, 'srcs'))
        self.assertEqual(found, {'sg_unless_lite': ['Telegram-iOS/PrivacyInfo.xcprivacy'],
                                 'sg_lite_only': ['LitePrivacy/App/PrivacyInfo.xcprivacy']})
        framework = tasks.call_named(tree, 'ios_framework', 'TelegramUIFramework')
        self.assertIsNotNone(framework)
        resources = lite.keyword(framework, 'resources')
        self.assertIsInstance(resources, ast.Name)
        found = selected_strings(values[resources.id])
        self.assertEqual(found, {'sg_unless_lite': ['ExtensionPrivacy/TelegramUI/PrivacyInfo.xcprivacy'],
                                 'sg_lite_only': ['LitePrivacy/TelegramUI/PrivacyInfo.xcprivacy']})

    def test_the_lite_manifests_collect_only_what_recaptcha_collects(self):
        app = (ROOT / 'Telegram/LitePrivacy/App/PrivacyInfo.xcprivacy').read_bytes()
        self.assertEqual(app, (ROOT / 'Telegram/LitePrivacy/TelegramUI/PrivacyInfo.xcprivacy').read_bytes())
        collected = plistlib.loads(app)['NSPrivacyCollectedDataTypes']
        self.assertEqual([entry['NSPrivacyCollectedDataType'] for entry in collected],
                         ['NSPrivacyCollectedDataTypeDeviceID', 'NSPrivacyCollectedDataTypeProductInteraction'])
        for entry in collected:
            self.assertEqual(entry['NSPrivacyCollectedDataTypePurposes'], ['NSPrivacyCollectedDataTypePurposeAppFunctionality'])
            self.assertIs(entry['NSPrivacyCollectedDataTypeLinked'], True)
            self.assertIs(entry['NSPrivacyCollectedDataTypeTracking'], False)
        self.assertNotIn(b'<!--', app)


class ServerLiteStringsTests(unittest.TestCase):
    def test_the_area_keys_are_in_the_table(self):
        # The keys the lite string filter is to drop: the full build reads each of them.
        table = (ROOT / STRINGS_EN).read_text(encoding='utf-8')
        for key in STRING_KEYS:
            with self.subTest(key=key):
                self.assertIn('"{}" ='.format(key), table)
        self.assertIn('"Settings.Data.PrivacyPolicy" =', table, 'the Privacy Policy row stays in a lite build')


class ServerReaderTests(unittest.TestCase):
    def test_server_labels_are_told_from_the_override_macro(self):
        self.assertTrue(is_server_label('//Swiftgram/SGCustomerSync:SGCustomerSyncCore'))
        self.assertTrue(is_server_label('//Swiftgram/SGAppUpdate:SGAppUpdateUI'))
        self.assertTrue(is_server_label('//Swiftgram/SGEntitlementUI:SGEntitlementUI'))
        self.assertFalse(is_server_label('//Swiftgram/SGAppUpdate:debug_override.bzl'))
        self.assertFalse(is_server_label('//Swiftgram/SGConfig:SGConfig'))
        self.assertFalse(is_server_label('//Swiftgram/SGEntitlementX:SGEntitlementX'))

    def test_the_server_import_pattern_matches_whole_module_names(self):
        self.assertIsNotNone(SERVER_IMPORT.match('import SGCustomerSyncCore'))
        self.assertIsNotNone(SERVER_IMPORT.match('@testable import SGEntitlement'))
        self.assertIsNone(SERVER_IMPORT.match('import SGConfig'))
        self.assertIsNone(SERVER_IMPORT.match('import SGEntitlementX'))

    def test_the_override_branch_is_not_a_lite_line(self):
        source = '\n'.join(['#if SG_APP_UPDATE_DEBUG_OVERRIDE', 'SGAppUpdate.shared.debugOverrideDidChange()', '#endif', 'kept()'])
        self.assertEqual([line for _, line in lite.lite_lines(source)], ['kept()'])


if __name__ == '__main__':
    unittest.main()
