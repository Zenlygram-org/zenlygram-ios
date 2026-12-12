"""Chat Lock's lite boundary (docs/lite.md, "Chat Lock"): a lite build links neither SGChatLock nor SGChatLockFlows and
compiles neither glue filegroup (SGChatLockUI into TelegramUI, SGChatLockChatListUI into ChatListUI), no source it
compiles imports those modules or names one of their declarations, and it has no protection store: it links no
SGProtectedStore (the store with its keychain helper and settings migration), so no library it keeps names the module
outside sg_unless_lite, no source it compiles imports the module or names one of its types, and none declares a
protection type of its own (the Notification Service's protection box is `Void` there).

One check holds what Chat Lock leaves to an area that may come back to a lite build before it: a lite build that
compiles the usage statistics' core (SGCustomerSyncCore, out of a lite build with Zenlygram's server today) compiles none
of Chat Lock's analytics names.

Run from the repository root:
    python3 -B -m unittest discover -s build-system/Make/tests -p test_lite_chat_lock.py -v

The lite reader (a Swift source as a lite build's compiler sees it: SG_LITE on, SG_PAYMENTS and SG_LENTA off, every
other condition keeping all of its branches) and the Starlark helpers are the Secret Vault test's
(test_lite_secret_vault.py), which also checks for every source that a `SG_LITE` branch is compiled with the define.
"""

import ast
import re
import unittest

import test_lite_secret_vault as lite
import test_lite_server as server


ROOT = lite.ROOT
# The modules and glue filegroups of Chat Lock: a lite build compiles none of their sources.
CHAT_LOCK_PACKAGES = (
    'Swiftgram/SGChatLock',
    'Swiftgram/SGChatLockFlows',
    'Swiftgram/SGChatLockUI',
    'Swiftgram/SGChatLockChatListUI',
)
CHAT_LOCK_LABELS = tuple('//' + package + ':' for package in CHAT_LOCK_PACKAGES)
STORE_PACKAGE = 'Swiftgram/SGProtectedStore'
STORE_LABEL = '//' + STORE_PACKAGE + ':SGProtectedStore'
# The protection store proper: whole-file `#if !SG_LITE`.
STORE_FILES = ('SGProtectedStore.swift', 'SGProtectionSnapshot.swift', 'SGProtectionRecovery.swift')
# A lite build links no SGProtectedStore: every library it may compile names the module in sg_unless_lite([...]) only.
# The libraries that name it plainly (SGEntitlement, the server's, and Lenta's SGFeedAPI) are among the packages no lite
# build compiles (test_lite_server.py's NEVER_LITE_PACKAGES and NEVER_LITE_PREFIXES), and so is the module's own.
# Packages no lite build compiles: Chat Lock's own and the Secret Vault's (reached only through sg_unless_lite).
NEVER_LITE_PACKAGES = CHAT_LOCK_PACKAGES + ('Swiftgram/SGSecretVault',)
# The settings screens of Chat Lock compiled into SGSettingsUI (whole-file `#if !SG_LITE`).
SETTINGS_SCREEN = 'Swiftgram/SGSettingsUI/Sources/SGChatLockController.swift'
IMPORT = re.compile(r'^\s*(?:@[A-Za-z_]+(?:\([^)]*\))?\s+)*(?:(?:public|internal|package|private|fileprivate)\s+)?'
                    r'import\s+(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?(SGChatLock|SGChatLockFlows|SGProtectedStore)\b')
DECLARATION = re.compile(r'\b(?:class|struct|enum|protocol|extension|func|typealias|actor)\b')
# A type's name ships in its metadata even when nothing uses the type, so a lite build declares no type named after the
# protection (nor does it link the store module's). Shared code that must still name a protection value in a lite build
# makes it `Void` there (the Notification Service's box, whose handler takes it in both builds).
PROTECTION_TYPE = re.compile(r'\b(?:class|struct|enum|protocol|actor)\s+(SG[A-Za-z0-9_]*Protect[A-Za-z0-9_]*)')
NOTIFICATION_SERVICE = 'Telegram/NotificationService/Sources/NotificationService.swift'
LITE_BOX = re.compile(r'^\s*private\s+typealias\s+SGNotificationProtectionBox\s*=\s*Void\s*$')
# Chat Lock's analytics names in the usage statistics' core (docs/lite.md, "Chat Lock"): the `chat_lock` screens,
# feature, error domain and events with their payloads and registry rows, and the lock_set method's type, whose name
# says no chat lock (the gate's `chat lock` name, test_ipa_check_lite.py, catches all the others).
ANALYTICS_EVENTS = 'Swiftgram/SGCustomerSync/Core/SGAnalyticsEvent.swift'
CHAT_LOCK_ANALYTICS = re.compile(r'[Cc]hat_?[Ll]ock|\bSGAnalyticsLockMethod\b')


def relative(path):
    return path.relative_to(ROOT).as_posix()


def in_packages(name, packages):
    return any(name == package or name.startswith(package + '/') for package in packages)


def swift_files(package):
    return sorted((ROOT / package).rglob('*.swift'))


def chat_lock_names():
    """What a lite source must not name: the public declarations of SGChatLock and SGChatLockFlows, the functions and
    properties the glue filegroups add to TelegramUI and ChatListUI, and the Chat Lock settings screens."""
    names = set()
    for package in ('Swiftgram/SGChatLock', 'Swiftgram/SGChatLockFlows'):
        for path in swift_files(package + '/Sources'):
            text = path.read_text(encoding='utf-8')
            names.update(re.findall(r'^public\s+(?:final\s+)?(?:class|struct|enum|protocol|typealias|actor)\s+([A-Za-z_][A-Za-z0-9_]*)',
                                    text, re.MULTILINE))
            names.update(re.findall(r'^public\s+(?:static\s+)?(?:func|let|var)\s+([A-Za-z_][A-Za-z0-9_]*)', text, re.MULTILINE))
    for package in ('Swiftgram/SGChatLockUI', 'Swiftgram/SGChatLockChatListUI'):
        for path in swift_files(package + '/Sources'):
            text = path.read_text(encoding='utf-8')
            names.update(re.findall(r'^\s*(?:(?:private|fileprivate|internal)\s+)?(?:func|var)\s+(sg[A-Za-z0-9_]+)', text, re.MULTILINE))
    screen = (ROOT / SETTINGS_SCREEN).read_text(encoding='utf-8')
    names.update(re.findall(r'^public\s+(?:final\s+)?(?:func|enum|struct|class)\s+([A-Za-z_][A-Za-z0-9_]*)', screen, re.MULTILINE))
    return names


def store_names():
    """The store module's public types: the protection store's, its keychain helper's and its settings migration's."""
    names = set()
    for path in swift_files(STORE_PACKAGE + '/Sources'):
        text = path.read_text(encoding='utf-8')
        names.update(re.findall(r'^public\s+(?:final\s+)?(?:class|struct|enum|protocol)\s+([A-Za-z_][A-Za-z0-9_]*)', text, re.MULTILINE))
    return names


def never_lite(name):
    """True for a path of a package no lite build compiles (test_lite_server.py), the store module's included."""
    return in_packages(name, server.NEVER_LITE_PACKAGES) or name.startswith(server.NEVER_LITE_PREFIXES)


def store_lite_sources():
    """Every Swift source a lite build may compile, tests of the libraries it keeps included (a lite test run compiles
    them with the define), with its path relative to the root."""
    for path in lite.swift_sources():
        name = relative(path)
        if not never_lite(name):
            yield path, name


def unguarded_labels(path, wanted):
    """(line, label) of each string constant of a BUILD that `wanted` accepts and that is not inside sg_unless_lite."""
    tree = lite.parse_build(path)
    guarded = set()
    for call in lite.calls(tree, 'sg_unless_lite'):
        guarded.update(id(node) for node in ast.walk(call))
    return [(node.lineno, node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and wanted(node.value) and id(node) not in guarded]


def lite_sources():
    """Every Swift source a lite build may compile, with its path relative to the root."""
    for path in lite.swift_sources():
        name = relative(path)
        if not in_packages(name, NEVER_LITE_PACKAGES):
            yield path, name


def chat_lock_analytics_lines(text):
    """(line, code) of each line a lite build compiles from `text` that names Chat Lock's analytics."""
    return [(number, line.strip()) for number, line in lite.lite_lines(text) if CHAT_LOCK_ANALYTICS.search(line)]


class ChatLockLiteBoundaryTests(unittest.TestCase):
    def test_chat_lock_enters_its_dependents_only_through_sg_unless_lite(self):
        dependents = 0
        for path in lite.build_files():
            name = relative(path)
            if in_packages(name, NEVER_LITE_PACKAGES):
                continue
            text = path.read_text(encoding='utf-8')
            if not any(label in text for label in CHAT_LOCK_LABELS):
                continue
            dependents += 1
            for line, label in unguarded_labels(path, lambda value: value.startswith(CHAT_LOCK_LABELS)):
                with self.subTest(build=name, line=line):
                    self.fail('{}:{} names {} outside sg_unless_lite([...])'.format(name, line, label))
            with self.subTest(build=name):
                self.assertIn('SG_LITE_COPTS', text, name + ' depends on Chat Lock but its sources never see SG_LITE')
        # ChatListUI, GalleryUI, HashtagSearchUI, TelegramUI, AttachmentFileController, ChatMessageNotificationItem,
        # StorageUsageScreen, StoryContainerScreen, PeerInfoScreen, SGSettingsUI, SGAccountCleanup.
        self.assertGreaterEqual(dependents, 11)

    def test_the_protection_store_enters_lite_dependents_only_through_sg_unless_lite(self):
        self.assertTrue(never_lite(STORE_PACKAGE + '/BUILD'), 'the store module is among the packages no lite build compiles')
        dependents = 0
        for path in lite.build_files():
            name = relative(path)
            if never_lite(name):
                continue
            if STORE_LABEL not in path.read_text(encoding='utf-8'):
                continue
            dependents += 1
            for line, label in unguarded_labels(path, lambda value: value == STORE_LABEL):
                with self.subTest(build=name, line=line):
                    self.fail('{}:{} names {} outside sg_unless_lite([...]): a lite build links no SGProtectedStore'.format(
                        name, line, label))
        # SGSimpleSettings, SGSettingsUI, TelegramUI, TelegramCallsUI, TelegramIntents, the Notification Service and
        # Telegram/BUILD (the widget's and Siri's libraries).
        self.assertGreaterEqual(dependents, 7)

    def test_no_source_of_a_lite_build_imports_or_names_chat_lock(self):
        names = chat_lock_names()
        for expected in ('ChatLockSession', 'ChatPincodeManager', 'ChatPincodeViewController', 'SGChatLockFlows',
                         'FenixuzChatLockStrings', 'sgChatLockConfigure', 'sgChatLockListPreflight',
                         'sgProtectionRecoveryPresentIfNeeded', 'sgChatLockController', 'SGChatLockFocus'):
            self.assertIn(expected, names)
        pattern = re.compile(r'\b(?:' + '|'.join(sorted(map(re.escape, names))) + r')\b')
        failures = []
        for path, name in lite_sources():
            text = path.read_text(encoding='utf-8', errors='replace')
            if 'SGChatLock' not in text and not pattern.search(text):
                continue
            for number, line in lite.lite_lines(text):
                match = IMPORT.match(line)
                if (match and match.group(1) != 'SGProtectedStore') or pattern.search(line):
                    failures.append('{}:{}: {}'.format(name, number, line.strip()))
        self.assertEqual(failures, [], 'a lite build would compile these lines:\n' + '\n'.join(failures))

    def test_no_source_of_a_lite_build_names_the_protection_store(self):
        names = store_names()
        for expected in ('SGProtectedStore', 'SGPeerProtection', 'SGProtectionSnapshot', 'SGProtectionRecovery',
                         'SGProtectedKeychain', 'SGKeychainReadResult', 'SGProtectedMigration', 'SGSharedDefaultsMigration'):
            self.assertIn(expected, names)
        pattern = re.compile(r'\b(?:' + '|'.join(sorted(map(re.escape, names))) + r')\b')
        checked, failures = 0, []
        for path, name in store_lite_sources():
            checked += 1
            text = path.read_text(encoding='utf-8', errors='replace')
            if not pattern.search(text):
                continue
            for number, line in lite.lite_lines(text):
                match = IMPORT.match(line)
                if match and match.group(1) == 'SGProtectedStore':
                    failures.append('{}:{}: {} (a lite build links no SGProtectedStore)'.format(name, number, line.strip()))
                elif pattern.search(line):
                    failures.append('{}:{}: {}'.format(name, number, line.strip()))
        self.assertGreater(checked, 1000)
        self.assertEqual(failures, [], 'a lite build would compile these lines:\n' + '\n'.join(failures))

    def test_no_source_of_a_lite_build_declares_a_protection_type(self):
        failures = []
        for path, name in server.lite_sources():
            text = path.read_text(encoding='utf-8', errors='replace')
            if 'Protect' not in text:
                continue
            for number, line in lite.lite_lines(text):
                if PROTECTION_TYPE.search(line):
                    failures.append('{}:{}: {}'.format(name, number, line.strip()))
        self.assertEqual(failures, [], 'a lite build would ship these protection types (make a value both builds name '
                         '`Void` in a lite build):\n' + '\n'.join(failures))
        text = (ROOT / NOTIFICATION_SERVICE).read_text(encoding='utf-8')
        self.assertEqual([line.strip() for _, line in lite.lite_lines(text) if LITE_BOX.match(line)],
                         ['private typealias SGNotificationProtectionBox = Void'])
        self.assertRegex(lite.strip_comments(text), r'\bprivate final class SGNotificationProtectionBox\b',
                         'a full build keeps the box')

    def test_the_store_files_are_whole_file_guarded(self):
        # A lite build links no SGProtectedStore (above). Compiled with SG_LITE all the same (a test of a library a lite
        # build leaves out, run with --zenlygramLite), the module has no protection store and moves no Secret Vault
        # setting, and it still compiles: the bitmask helpers name the migration bits.
        for name in STORE_FILES:
            with self.subTest(file=name):
                text = (ROOT / STORE_PACKAGE / 'Sources' / name).read_text(encoding='utf-8')
                code = [line.strip() for _, line in lite.lite_lines(text) if line.strip()]
                self.assertTrue(all(line.startswith('import ') for line in code),
                                name + ' compiles code with SG_LITE: ' + '; '.join(code[:3]))
        migration = (ROOT / STORE_PACKAGE / 'Sources' / 'SGSharedDefaultsMigration.swift').read_text(encoding='utf-8')
        lite_code = '\n'.join(line for _, line in lite.lite_lines(migration))
        self.assertIn('enum SGProtectedMigration', lite_code, 'the bitmask helpers name the migration bits with SG_LITE too')
        self.assertIn('isAppExtension', lite_code)
        self.assertNotIn('secretVaultEnabled', lite_code, 'a lite compile moves no Secret Vault setting')

    def test_the_settings_screens_are_whole_file_guarded(self):
        text = (ROOT / SETTINGS_SCREEN).read_text(encoding='utf-8')
        code = [line for _, line in lite.lite_lines(text) if line.strip()]
        self.assertEqual(code, [], SETTINGS_SCREEN + ' compiles code in a lite build')

    def test_the_settings_module_links_the_chat_lock_screens_deps_only_outside_lite(self):
        # The Chat Lock screen's list items (and the vault's muted-chats review) are the only users of these two.
        path = ROOT / 'Swiftgram/SGSettingsUI/BUILD'
        for item in ('//submodules/ItemListPeerItem:ItemListPeerItem', '//submodules/ItemListPeerActionItem:ItemListPeerActionItem'):
            with self.subTest(label=item):
                self.assertEqual(unguarded_labels(path, lambda value, item=item: value == item), [])
        for path in lite.swift_sources():
            name = relative(path)
            if not name.startswith('Swiftgram/SGSettingsUI/'):
                continue
            for number, line in lite.lite_lines(path.read_text(encoding='utf-8')):
                with self.subTest(source=name, line=number):
                    self.assertIsNone(re.match(r'^\s*import\s+(ItemListPeerItem|ItemListPeerActionItem)\b', line), line)


class ChatLockLeftoversTests(unittest.TestCase):
    """What Chat Lock leaves to an area that may come back to a lite build before it (docs/lite.md, "Chat Lock")."""

    def test_a_lite_build_with_usage_statistics_compiles_no_chat_lock_analytics(self):
        text = (ROOT / ANALYTICS_EVENTS).read_text(encoding='utf-8')
        full = lite.strip_comments(text)
        for name in ('case chatLockUnlock = "chat_lock.unlock"', 'case chatLock = "chat_lock"', 'enum SGAnalyticsLockMethod',
                     'case chatLockLockSet(', '"chat_lock.lock_removed": [:]'):
            with self.subTest(full=name):
                self.assertIn(name, full, ANALYTICS_EVENTS + ' no longer has ' + name + ': update CHAT_LOCK_ANALYTICS, this '
                              'test and docs/lite.md')
        if ANALYTICS_EVENTS not in {name for _path, name in server.lite_sources()}:
            return  # a lite build without the usage statistics: none of their code is compiled
        self.assertEqual(chat_lock_analytics_lines(text), [], 'a lite build has the usage statistics but not Chat Lock: put '
                         "Chat Lock's analytics names under #if !SG_LITE (docs/lite.md, \"Chat Lock\")")


class ChatLockNamesTests(unittest.TestCase):
    def test_chat_lock_analytics_are_read_on_the_lite_side(self):
        source = '\n'.join([
            'public enum SGAnalyticsFeature: String {',
            '    case vault',
            '    #if !SG_LITE',
            '    case chatLock = "chat_lock"',
            '    #endif',
            '}',
            '#if !SG_LITE',
            '/// `chat_lock.lock_set.method`.',
            'public enum SGAnalyticsLockMethod: String {',
            '    case pin',
            '}',
            '#endif',
            '// chat_lock.unlocked',
        ])
        self.assertEqual(chat_lock_analytics_lines(source), [])
        unguarded = source.replace('#if !SG_LITE', '#if DEBUG')
        self.assertEqual([number for number, _ in chat_lock_analytics_lines(unguarded)], [4, 9])

    def test_declarations_are_matched_as_words(self):
        pattern = re.compile(r'\b(?:ChatLockSession)\b')
        self.assertIsNotNone(pattern.search('ChatLockSession.shared.isProtected(peerId: a, accountPeerId: b)'))
        self.assertIsNone(pattern.search('let sgChatLockSessionHint = 1'))

    def test_a_guarded_import_is_not_a_lite_line(self):
        source = '\n'.join(['#if !SG_LITE', 'import SGChatLock', '#endif', 'import SGSimpleSettings'])
        lines = [line for _, line in lite.lite_lines(source)]
        self.assertEqual([line for line in lines if IMPORT.match(line)], [])


if __name__ == '__main__':
    unittest.main()
