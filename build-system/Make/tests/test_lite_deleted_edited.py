"""The lite boundary of the kept deleted messages and the edit history (docs/lite.md, "Deleted & Edited Messages"): a
lite build links no SGEditedHistory (the edit history page), compiles none of the retention engine (TelegramCore's
State/SGMessageRetention.swift, the two attributes, their replay / validation / merge / sweeper call sites, Postbox's
index reads), none of the chat UI that shows a kept copy or an edit history, none of the settings that drive them and
no Deleted & Edited Messages page, and names none of their string keys. Code both builds compile asks the neutral
`sgServerCopyGone` (TelegramCore, Message/SGServerCopy.swift), which a lite build answers false; both getters are
`@_alwaysEmitIntoClient`, so every caller compiles that `false` in and an optimized build drops the caller's kept-copy
branch. The one kept-copy stop the check cannot reach (PhotoResources' HLS thumbnail path, which only reads a parameter)
is compiled out, and so is the settings migration's M6 case.

Two checks hold what the area leaves to modules that may come back to a lite build before it: a lite build that compiles
the usage statistics' core (SGCustomerSyncCore, out of a lite build with Zenlygram's server today) compiles none of the
area's analytics names, and the entitlement (SGEntitlement, out too) names the area only in a build that sells.

Run from the repository root:
    python3 -B -m unittest discover -s build-system/Make/tests -p test_lite_deleted_edited.py -v

The lite reader (a Swift source as a lite build's compiler sees it: SG_LITE on, SG_PAYMENTS and SG_LENTA off, every
other condition keeping all of its branches) and the Starlark helpers are the Secret Vault test's
(test_lite_secret_vault.py), which also checks for every source that a `SG_LITE` branch is compiled with the define.
Which sources a lite build compiles once Zenlygram's server is out is the server test's list (test_lite_server.py).
"""

import ast
import re
import unittest
from unittest import mock

import test_lite_secret_vault as lite
import test_lite_server as server


ROOT = lite.ROOT
EDITED_HISTORY_PACKAGE = 'Swiftgram/SGEditedHistory'
EDITED_HISTORY_LABEL = '//' + EDITED_HISTORY_PACKAGE + ':SGEditedHistory'
# Packages no lite build compiles: the edit history page, the other excluded areas reached only through
# sg_unless_lite, the purchase modules (a lite build never sells) and Lenta (never in a lite build). Tests, preview
# hosts and the vendored watch app are not part of the app.
NEVER_LITE_PACKAGES = (
    EDITED_HISTORY_PACKAGE,
    'Swiftgram/SGSecretVault',
    'Swiftgram/SGChatLock',
    'Swiftgram/SGChatLockFlows',
    'Swiftgram/SGChatLockUI',
    'Swiftgram/SGChatLockChatListUI',
    'Swiftgram/SGIAP',
    'Swiftgram/SGPayWall',
    'Swiftgram/SGProUI',
)
NEVER_LITE_PREFIXES = ('Swiftgram/SGFeed',)
SKIPPED_PARTS = ('/Tests/', '/PreviewHost/')
# Whole files of the area: a lite build compiles nothing of them but their imports.
WHOLE_FILES = (
    'submodules/TelegramCore/Sources/State/SGMessageRetention.swift',
    'submodules/TelegramCore/Sources/Message/DeletedMessageAttribute.swift',
    'submodules/TelegramCore/Sources/SyncCore/SyncCore_EditedMessageHistoryAttribute.swift',
    'submodules/TelegramUI/Sources/SGKeptDeletedUI.swift',
    'submodules/Postbox/Sources/SGTimestampBasedMessageAttributesTable.swift',
)
SHARED_GUARD = 'submodules/TelegramCore/Sources/Message/SGServerCopy.swift'
MIGRATION = 'Swiftgram/SGProtectedStore/Sources/SGSharedDefaultsMigration.swift'
# The kept-copy stop of the HLS thumbnail path: the chat media node passes `!message.sgServerCopyGone` into it.
PHOTO_RESOURCES = 'submodules/PhotoResources/Sources/PhotoResources.swift'
KEPT_COPY_STOP = re.compile(r'^\s*if\s+!autoFetchFullSizeThumbnail\s*\{\s*return\s+\.complete\(\)\s*\}')
# The area's analytics names in the usage statistics' core (docs/lite.md, "Deleted & Edited Messages"): the
# `edit_history.message` / `.settings` screens, the `edit_history` and `deleted_messages` features, the
# `edit_history.viewed` event with its payload and registry row, and `SGAnalyticsEditHistoryKind`.
ANALYTICS_EVENTS = 'Swiftgram/SGCustomerSync/Core/SGAnalyticsEvent.swift'
AREA_ANALYTICS = re.compile(r'[Ee]dit_?[Hh]istory|deleted_?[Mm]essages')
# The area's names in the entitlement: the `edithistory` capability, `createRetainedHistoryRecord`, the capture flag's
# reduction and mirror. All of them are purchase-only (`#if SG_PAYMENTS`), which a lite build never has.
ENTITLEMENT_SOURCES = 'Swiftgram/SGEntitlement/Sources'
ENTITLEMENT_NAMES = re.compile(r'[Rr]etainedHistory|[Ee]dit_?[Hh]istory')
# What a lite source must not name: the retention engine and its attributes (TelegramCore, Postbox), the chat UI of a
# kept copy and of the edit history (TelegramUI, ChatMessageDateAndStatusNode), the edit history page, the settings
# that drive the capture (SGSimpleSettings) and the Deleted & Edited Messages page (SGSettingsUI, SGSettingsCatalog).
ENGINE_NAMES = (
    'DeletedMessageAttribute', 'EditedMessageHistoryAttribute', 'EditedMessageHistoryEntry', 'SGDeletionReplayContext',
    'sgIsKeptDeletedMessage', 'sgKeptDeletionTimestamp', 'sgRetentionNow', 'sgRetentionMaxAgeSeconds',
    'sgKeptDeletedMaxCountPerAccount', 'sgEditedMessageHistoryMaxRevisions', 'sgKeptDeletedTimestampTag',
    'sgEditHistoryTimestampTag', 'sgRetainDeletedMessages', 'sgRetainDeletedMessagesWithGlobalIds',
    'sgRetainMessageRemovedByValidation', 'sgCaptureEditHistory', 'sgMergeForkMessageAttributes',
    'sgManagedDeletedMessagesRetentionSweep', 'sgEnforceKeptCap', 'sgStoreMessage', 'sgKeptDeletedMessageCount',
    'sgRemoveKeptDeletedMessages', 'sgEditHistoryMessageCount', 'sgDeleteAllEditHistory', 'sgVisibleHistory',
    'sgDeletionContext', 'sgRemovalConfirmed', 'sgTimestampBasedAttributeEntries', 'sgTimestampBasedAttributeCount',
    'sgScanMessageAttributes', 'sgEntries', 'sgCount',
)
UI_NAMES = (
    'sgMessageHasVisibleEditHistory', 'sgRemoveKeptDeletedInChatContextItem', 'sgKeptDeletedMediaIsLocal',
    'sgFilterHiddenKeptDeletedSearchResults', 'sgHandleKeptDeletedMediaOpen', 'EditedMessageHistoryController',
    'EditedHistoryStrings', 'SGRetentionFeature', 'sgConfirmRetentionDisable', 'pendingRetentionDisable',
    'sgShowDeletedMessagesDescKey', 'sgEditHistoryDescKey', 'pageHistory',
)
SETTINGS_NAMES = (
    'showDeletedMessages', 'cachedShowDeletedMessages', 'editHistoryEnabled', 'editHistoryPurgeBefore',
    'keptDeletedPurgeBefore', 'deletedMessagesRegistry', 'deletedMessagesLastSweep', 'requestKeptDeletedPurge',
    'requestEditHistoryPurge', 'hasLegacyRetentionState', 'legacyRetentionKeptDisabled', 'legacyRetentionPeerIds',
    'removeLegacyRetentionState', 'deletedMessagesRetentionLock', 'sharedGroupDefaults', 'retentionValueKeys',
    'purgeBeforeKeys', 'migrated_captureDefaultsOnV1', 'm6RetentionSettings',
)
# The area's SGLocalizable keys (a key prefix names the whole family: `.Desc`, `.Desc.Free`, `.Notice`, `.Disable.*`).
STRING_KEYS = (
    'Settings.Hub.History', 'Settings.DeletedMessages.Header', 'Settings.ShowDeletedMessages', 'Settings.EditHistory',
    'ContextMenu.EditedHistory', 'ContextMenu.KeptDeleted', 'Chat.KeptDeleted', 'Settings.Retention.Removed',
)
IMPORT = re.compile(r'^\s*(?:@[A-Za-z_]+(?:\([^)]*\))?\s+)*(?:(?:public|internal|package|private|fileprivate)\s+)?'
                    r'import\s+(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?SGEditedHistory\b')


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


def unguarded_labels(path, wanted):
    """(line, label) of each string constant of a BUILD that `wanted` accepts and that is not inside sg_unless_lite."""
    tree = lite.parse_build(path)
    guarded = set()
    for call in lite.calls(tree, 'sg_unless_lite'):
        guarded.update(id(node) for node in ast.walk(call))
    return [(node.lineno, node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and wanted(node.value) and id(node) not in guarded]


def lite_code(name):
    """The code lines of a source a lite build compiles, stripped, empty ones dropped."""
    text = (ROOT / name).read_text(encoding='utf-8')
    return [line.strip() for _, line in lite.lite_lines(text) if line.strip()]


def full_code(name):
    """The code lines of a source a full build compiles (comments blanked, every branch kept), stripped."""
    text = lite.strip_comments((ROOT / name).read_text(encoding='utf-8'))
    return [line.strip() for line in text.split('\n') if line.strip()]


def area_analytics_lines(text):
    """(line, code) of each line a lite build compiles from `text` that names the area's analytics."""
    return [(number, line.strip()) for number, line in lite.lite_lines(text) if AREA_ANALYTICS.search(line)]


class DeletedEditedLiteBoundaryTests(unittest.TestCase):
    def test_the_edit_history_page_enters_its_dependents_only_through_sg_unless_lite(self):
        dependents = 0
        for path in lite.build_files():
            name = relative(path)
            if in_packages(name, (EDITED_HISTORY_PACKAGE,)):
                continue
            text = path.read_text(encoding='utf-8')
            if EDITED_HISTORY_LABEL not in text:
                continue
            dependents += 1
            for line, label in unguarded_labels(path, lambda value: value == EDITED_HISTORY_LABEL):
                with self.subTest(build=name, line=line):
                    self.fail('{}:{} names {} outside sg_unless_lite([...])'.format(name, line, label))
            with self.subTest(build=name):
                self.assertIn('SG_LITE_COPTS', text, name + ' depends on the edit history page but its sources never see SG_LITE')
        # TelegramUI (the message menu's "Edit History" item).
        self.assertGreaterEqual(dependents, 1)

    def test_no_source_of_a_lite_build_names_the_area(self):
        names = ENGINE_NAMES + UI_NAMES + SETTINGS_NAMES
        pattern = re.compile(r'\b(?:' + '|'.join(sorted(map(re.escape, names), key=len, reverse=True)) + r')\b')
        keys = re.compile(r'"(?:' + '|'.join(map(re.escape, STRING_KEYS)) + r')(?:\.[A-Za-z0-9.]*)?"')
        failures = []
        searched = 0
        for path, name in lite_sources():
            searched += 1
            text = path.read_text(encoding='utf-8', errors='replace')
            if not pattern.search(text) and not keys.search(text) and 'SGEditedHistory' not in text:
                continue
            for number, line in lite.lite_lines(text):
                if IMPORT.match(line) or pattern.search(line) or keys.search(line):
                    failures.append('{}:{}: {}'.format(name, number, line.strip()))
        self.assertGreater(searched, 1000)
        self.assertEqual(failures, [], 'a lite build would compile these lines:\n' + '\n'.join(failures))

    def test_the_area_files_compile_nothing_in_a_lite_build(self):
        for name in WHOLE_FILES:
            with self.subTest(file=name):
                code = lite_code(name)
                self.assertTrue(all(line.startswith('import ') for line in code),
                                name + ' compiles code in a lite build: ' + '; '.join(code[:3]))
                full = [line.strip() for line in (ROOT / name).read_text(encoding='utf-8').split('\n')
                        if line.strip() and not line.strip().startswith(('import ', '//', '#'))]
                self.assertGreater(len(full), 5, name + ' lost its full-build code')

    def test_the_shared_guard_answers_false_in_a_lite_build(self):
        code = lite_code(SHARED_GUARD)
        self.assertEqual(sum(1 for line in code if line.startswith('var sgServerCopyGone: Bool')), 2,
                         'Message and EngineMessage both answer in a lite build')
        self.assertEqual([line for line in code if line.startswith('return')], ['return false', 'return false'])
        self.assertFalse(any('attribute' in line for line in code), 'a lite build reads no attribute: ' + '; '.join(code))
        # The full build keeps the kept-copy check.
        full = (ROOT / SHARED_GUARD).read_text(encoding='utf-8')
        self.assertEqual(full.count('if attribute is DeletedMessageAttribute'), 2)

    def test_every_caller_compiles_the_shared_guard_in(self):
        # Without the attribute a caller in another module calls TelegramCore's getter, and only cross-module
        # optimization could drop its kept-copy branch; with it the body is the caller's own, so a lite build's
        # optimizer folds `false` (docs/lite.md, "The shared check").
        for code in (lite_code(SHARED_GUARD), full_code(SHARED_GUARD)):
            getters = [index for index, line in enumerate(code) if line.startswith('var sgServerCopyGone: Bool')]
            self.assertEqual(len(getters), 2)
            for index in getters:
                with self.subTest(line=index):
                    self.assertEqual(code[index - 1], '@_alwaysEmitIntoClient', 'each getter is emitted into its callers')

    def test_the_hls_thumbnail_path_has_no_kept_copy_stop_in_a_lite_build(self):
        text = (ROOT / PHOTO_RESOURCES).read_text(encoding='utf-8')
        self.assertEqual([line.strip() for _, line in lite.lite_lines(text) if KEPT_COPY_STOP.match(line)], [],
                         'a lite build fetches an HLS thumbnail as Telegram does')
        self.assertEqual(sum(1 for line in full_code(PHOTO_RESOURCES) if KEPT_COPY_STOP.match(line)), 1,
                         'the full build keeps the stop for a kept copy')
        tree = lite.parse_build(ROOT / 'submodules/PhotoResources/BUILD')
        values = lite.assignments(tree)
        libraries = {lite.keyword(call, 'name').value: call for call in lite.calls(tree, 'swift_library')}
        self.assertTrue(lite.takes_the_define(libraries['PhotoResources'], values), 'PhotoResources has no SG_LITE_COPTS')

    def test_the_kept_copy_check_has_one_name(self):
        # `sgServerCopyGone` replaced `sgIsKeptDeleted` in both builds: a lite binary carries no kept-deleted name in the
        # code both builds compile.
        failures = []
        for path in lite.swift_sources():
            text = path.read_text(encoding='utf-8', errors='replace')
            for number, line in enumerate(text.split('\n'), 1):
                if re.search(r'\bsgIsKeptDeleted\b', line):
                    failures.append('{}:{}: {}'.format(relative(path), number, line.strip()))
        self.assertEqual(failures, [])

    def test_the_settings_migration_moves_nothing_in_a_lite_build(self):
        text = (ROOT / MIGRATION).read_text(encoding='utf-8')
        lines = [line for _, line in lite.lite_lines(text)]
        start = next(index for index, line in enumerate(lines) if 'public static func runIfNeeded()' in line)
        body = []
        for line in lines[start + 1:]:
            if line.rstrip() == '    }':
                break
            body.append(line)
        self.assertEqual([line.strip() for line in body if line.strip()], [], 'a lite build moves no setting')
        full = '\n'.join(text.split('\n'))
        for key in ('"showDeletedMessages"', '"editHistoryEnabled"', '"deletedMessagesRegistry"', '"keptDeletedPurgeBefore"'):
            self.assertIn(key, full, 'the full build still moves ' + key)
        # M6's case names the area, and a case's name ships in the enum's metadata: a lite build has none.
        self.assertNotIn('m6RetentionSettings', '\n'.join(line for _, line in lite.lite_lines(text)))
        self.assertIn('case m6RetentionSettings = 6', full_code(MIGRATION), 'the full build keeps M6')

    def test_telegram_core_and_postbox_take_the_define(self):
        for build, libraries in (('submodules/TelegramCore/BUILD', ('TelegramCore', 'SGRetainedHistoryCaptureTestsLib')),
                                 ('submodules/Postbox/BUILD', ('Postbox',))):
            tree = lite.parse_build(ROOT / build)
            values = lite.assignments(tree)
            for call in lite.calls(tree, 'swift_library'):
                name = lite.keyword(call, 'name').value
                if name in libraries:
                    with self.subTest(build=build, library=name):
                        self.assertTrue(lite.takes_the_define(call, values), name + ' has no SG_LITE_COPTS')
            # A define only: no module enters TelegramCore or Postbox for the area (TelegramCore stays UIKit-free).
            self.assertNotIn('sg_unless_lite', (ROOT / build).read_text(encoding='utf-8'))


class DeletedEditedLeftoversTests(unittest.TestCase):
    """What the area leaves to modules that may come back to a lite build before it (docs/lite.md, "Deleted & Edited
    Messages")."""

    def test_a_lite_build_with_usage_statistics_compiles_no_deleted_or_edited_analytics(self):
        text = (ROOT / ANALYTICS_EVENTS).read_text(encoding='utf-8')
        full = lite.strip_comments(text)
        for name in ('case editHistoryMessage = "edit_history.message"', 'case editHistory = "edit_history"',
                     'case deletedMessages = "deleted_messages"', 'enum SGAnalyticsEditHistoryKind',
                     'case editHistoryViewed(', '"edit_history.viewed": ['):
            with self.subTest(full=name):
                self.assertIn(name, full, ANALYTICS_EVENTS + ' no longer has ' + name + ': update AREA_ANALYTICS, this '
                              'test and docs/lite.md')
        if ANALYTICS_EVENTS not in {name for _path, name in server.lite_sources()}:
            return  # a lite build without the usage statistics: none of their code is compiled
        self.assertEqual(area_analytics_lines(text), [], 'a lite build has the usage statistics but not the kept deleted / '
                         "edited messages: put the area's analytics names under #if !SG_LITE (docs/lite.md, \"Deleted & "
                         'Edited Messages")')

    def test_the_entitlement_names_the_area_only_in_a_build_that_sells(self):
        # A lite build never sells, so whichever part of the entitlement comes back to it carries none of these; nor does
        # a full build that sells nothing.
        named, failures = 0, []
        for path in sorted((ROOT / ENTITLEMENT_SOURCES).rglob('*.swift')):
            text = path.read_text(encoding='utf-8')
            if ENTITLEMENT_NAMES.search(lite.strip_comments(text)):
                named += 1
            for is_lite in (True, False):
                with mock.patch.dict(lite.LITE_DEFINES, {'SG_LITE': is_lite, 'SG_PAYMENTS': False}):
                    failures += ['{}:{} ({}): {}'.format(relative(path), number, 'lite' if is_lite else 'full', line.strip())
                                 for number, line in lite.lite_lines(text) if ENTITLEMENT_NAMES.search(line)]
        # SGEntitlementCapability (`edithistory`, `createRetainedHistoryRecord`), the capture flag's reduction, the
        # gate's flag and its mirror.
        self.assertGreaterEqual(named, 4)
        self.assertEqual(failures, [], 'a build that sells nothing would compile these lines:\n' + '\n'.join(failures))


class DeletedEditedNamesTests(unittest.TestCase):
    def test_the_area_analytics_are_read_on_the_lite_side(self):
        source = '\n'.join([
            'public enum SGAnalyticsFeature: String {',
            '    case vault',
            '    #if !SG_LITE',
            '    case editHistory = "edit_history"',
            '    case deletedMessages = "deleted_messages"',
            '    #endif',
            '}',
            '#if !SG_LITE',
            '/// `edit_history.viewed.kind`.',
            'public enum SGAnalyticsEditHistoryKind: String {',
            '    case edited',
            '}',
            '#endif',
            '// edit_history.viewed',
        ])
        self.assertEqual(area_analytics_lines(source), [])
        unguarded = source.replace('#if !SG_LITE', '#if DEBUG')
        self.assertEqual([number for number, _ in area_analytics_lines(unguarded)], [4, 5, 10])

    def test_names_are_matched_as_words(self):
        pattern = re.compile(r'\b(?:showDeletedMessages)\b')
        self.assertIsNotNone(pattern.search('if SGSimpleSettings.shared.showDeletedMessages {'))
        self.assertIsNone(pattern.search('let sgShowDeletedMessagesHint = 1'))

    def test_a_string_key_family_is_matched(self):
        keys = re.compile(r'"(?:' + '|'.join(map(re.escape, STRING_KEYS)) + r')(?:\.[A-Za-z0-9.]*)?"')
        self.assertIsNotNone(keys.search('i18n("Settings.ShowDeletedMessages.Desc.Free", lang)'))
        self.assertIsNotNone(keys.search('keyPrefix = "Settings.EditHistory.Disable"'))
        self.assertIsNone(keys.search('i18n("Settings.EditHistoryless", lang)'))

    def test_a_guarded_import_is_not_a_lite_line(self):
        source = '\n'.join(['#if !SG_LITE', 'import SGEditedHistory', '#endif', 'import SGSimpleSettings'])
        lines = [line for _, line in lite.lite_lines(source)]
        self.assertEqual([line for line in lines if IMPORT.match(line)], [])


if __name__ == '__main__':
    unittest.main()
