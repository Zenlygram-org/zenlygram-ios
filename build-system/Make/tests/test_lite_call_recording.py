"""Call Recording's lite boundary (docs/lite.md, "Call Recording"): a lite build links neither SGCallRecording nor
SGCallRecordingDelivery (nor its Core), no source it compiles imports them or names one of their declarations, and
none of the area's code in the modules it keeps is compiled there: the call screen's Record button, consent prompt,
notice, badge and Picture-in-Picture marker, the minimised call bar's dot, CallKit's caller-name marker, the call's
recorder hooks and its "tell the other party" message, the shared audio device's tap (Swift and Objective-C++),
TelegramCore's upload gate for recordings, the Call Recording page and the recordings list, the settings behind them
and the cleanup of recordings. Its microphone purpose string does not name call recordings either.

Run from the repository root:
    python3 -B -m unittest discover -s build-system/Make/tests -p test_lite_call_recording.py -v

The lite reader (a Swift source as a lite build's compiler sees it: SG_LITE on, SG_PAYMENTS and SG_LENTA off, every
other condition keeping all of its branches) and the Starlark helpers are the Secret Vault test's
(test_lite_secret_vault.py), which also checks for every Swift source that a `SG_LITE` branch is compiled with the
define. The area's analytics names (`calls.recordings`, `call_recording`) belong to the usage statistics
(SGCustomerSync) and leave with them, so this test does not look there.
"""

import ast
import importlib.util
import re
import unittest

import test_lite_secret_vault as lite


ROOT = lite.ROOT
RECORDING_PACKAGES = ('Swiftgram/SGCallRecording', 'Swiftgram/SGCallRecordingDelivery')
RECORDING_LABELS = tuple('//' + package + ':' for package in RECORDING_PACKAGES)
# Packages no lite build compiles: the recording modules, the other excluded areas reached only through
# sg_unless_lite, the purchase modules (a lite build never sells) and Lenta (never in a lite build).
NEVER_LITE_PACKAGES = RECORDING_PACKAGES + (
    'Swiftgram/SGSecretVault',
    'Swiftgram/SGChatLock',
    'Swiftgram/SGChatLockFlows',
    'Swiftgram/SGChatLockUI',
    'Swiftgram/SGChatLockChatListUI',
    'Swiftgram/SGEditedHistory',
    # The usage statistics kept the area's analytics names (SGCustomerSyncCore) and left a lite build after it with the
    # rest of Zenlygram's server (docs/lite.md, "Zenlygram's server").
    'Swiftgram/SGCustomerSync',
    'Swiftgram/SGIAP',
    'Swiftgram/SGPayWall',
    'Swiftgram/SGProUI',
)
NEVER_LITE_PREFIXES = ('Swiftgram/SGFeed',)
SKIPPED_PARTS = ('/Tests/', '/PreviewHost/')
# Whole files of the area in modules a lite build keeps: none of their lines is compiled there.
WHOLE_FILES = (
    'Swiftgram/SGSettingsUI/Sources/SGCallRecordingsController.swift',
    'submodules/TelegramUI/Components/Calls/CallScreen/Sources/Components/SGRecordingBadgeView.swift',
    'submodules/TelegramCore/Sources/PendingMessages/OutgoingLocalFileUploadGate.swift',
)
# What a lite source must not name, besides the recording modules' own public declarations: the call protocol's
# recording members and outcome (AccountContext), the recorder hooks of the call, its screen, its status bar and
# CallKit (TelegramCallsUI), the call screen's button, notice, badge and PiP marker (CallScreen), the audio tap
# (TelegramVoip), the upload gate and its lookup (TelegramCore), the settings (SGSimpleSettings) and the page and list
# (SGSettingsUI, SGSettingsCatalog).
AREA_NAMES = (
    'SGCallRecordingOutcome', 'canStartRecording', 'isRecordingValue', 'callRecordingRequiresCallKit',
    'callRecordingOutcome', 'sgCallRecordingOutcomeText', 'sgPresentCallRecordingOutcomeInMainWindow',
    'sgCallRecordingNoticeObservationTimeout', 'callRecordingSession', 'callRecordingStateDisposable',
    'isRecordingPromise', 'callRecordingOutcomePipe', 'callRecordingResolvedPeer', 'callRecordingPeerDisposable',
    'callRecordingOutcomesUseMainWindow', 'canStartRecordingIgnoringCallKit', 'isCallConnectedForRecording',
    'callRecordingPeerTitle', 'reportCallRecordingOutcome', 'offerSavedCallRecording', 'updateIsRecording',
    'sendCallRecordingNotice', 'presentInCallWindow', 'isRecordingDisposable', 'callRecordingOutcomeDisposable',
    'announcedIsRecording', 'callRecordingConsentFlow', 'callRecordingPromptController', 'callRecordingStatus',
    'toggleCallRecording', 'makeCallRecordingConsentAlert', 'presentCallRecordingPrompt', 'presentCallRecordingAlert',
    'makeCallRecordingAlert', 'presentCallRecordingController', 'updateCallRecordingIndicator',
    'sgReportedCallerNames', 'sgRecordingMarkedCalls', 'sgOriginalCallerName', 'sgReportCallerName',
    'sgRestoreCallerNameBeforeEnd', 'currentIsRecording', 'didApplyRecordingAccessibility', 'SGRecordingBadgeView',
    'sgRecordButtonImage', 'sgRecordingNoticeIconImage', 'recordAction', 'canRecord', 'recordButtonTitle',
    'recordingNoticeText', 'recordingShortText', 'recordingBadgeView', 'recordingBadgeMaxY', 'recordingText',
    'addAudioTap', 'OutgoingLocalFileUploadGate', 'callRecordingConsentAccepted', 'callRecordingNotifyOtherParty',
    'callRecordingSendToSavedMessages', 'sgCallRecordingsController', 'pageCallRecording', 'callRecordingVisible',
    'callRecordings', 'callRecording',
)
# The area's SGLocalizable keys: the `CallRecording.` namespace, the page's switches and notice, and its title.
STRING_KEYS = ('CallRecording', 'Settings.CallRecording', 'Settings.Hub.CallRecording')
# The call's own files: a lite build compiles no recorder entry point there (`startRecording` / `stopRecording` are
# also the camera's names elsewhere, so they are checked here only).
CALL_FILES = (
    'submodules/AccountContext/Sources/PresentationCallManager.swift',
    'submodules/TelegramCallsUI/Sources/PresentationCall.swift',
    'submodules/TelegramCallsUI/Sources/CallControllerNodeV2.swift',
)
IMPORT = re.compile(r'^\s*(?:@[A-Za-z_]+(?:\([^)]*\))?\s+)*(?:(?:public|internal|package|private|fileprivate)\s+)?'
                    r'import\s+(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?'
                    r'(SGCallRecording|SGCallRecordingDelivery|SGCallRecordingDeliveryCore)\b')
ANY_IMPORT = re.compile(r'^\s*(?:@[A-Za-z_]+(?:\([^)]*\))?\s+)*(?:(?:public|internal|package|private|fileprivate)\s+)?'
                        r'import\s+(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?([A-Za-z_][A-Za-z0-9_]*)')
# Libraries that keep a dependency of the area only outside a lite build, and the sources they compile: none of those
# sources may import such a module in a lite build.
LIBRARIES = (
    ('submodules/TelegramCallsUI/BUILD', 'TelegramCallsUI', ('submodules/TelegramCallsUI/Sources',)),
    ('submodules/TelegramUI/BUILD', 'TelegramUI', ('submodules/TelegramUI/Sources', 'Swiftgram/SGDBReset/Sources')),
    ('Swiftgram/SGSettingsUI/BUILD', 'SGSettingsUI', ('Swiftgram/SGSettingsUI/Sources',)),
    ('Swiftgram/SGAccountCleanup/BUILD', 'SGAccountCleanup', ('Swiftgram/SGAccountCleanup/Sources',)),
)
VOIP_BUILD = 'submodules/TgVoipWebrtc/BUILD'
VOIP_SOURCES = (
    'submodules/TgVoipWebrtc/Sources/OngoingCallThreadLocalContext.mm',
    'submodules/TgVoipWebrtc/PublicHeaders/TgVoipWebrtc/OngoingCallThreadLocalContext.h',
)
VOIP_TAP = re.compile(r'RecordingSink|kRecordingSinkDirection|addAudioTap|SGCallAudioTap')
C_DIRECTIVE = re.compile(r'^\s*#\s*(ifndef|ifdef|if|elif|else|endif)\b(.*)$')
PURPOSE_TOOL = 'scripts/lite-purpose-strings.py'
INFO_PLIST_STRINGS = 'Telegram/Telegram-iOS'
LOCALIZABLE = 'Telegram/Telegram-iOS/en.lproj/Localizable.strings'
TELEGRAM_BUILD = 'Telegram/BUILD'
FULL_MICROPHONE_USAGE = ('Zenlygram uses your microphone for calls, voice messages, videos with sound, and call '
                         'recordings you choose to start.')
# Per InfoPlist.strings language: the phrase of the lite microphone text that names calls as calls you make (a verb),
# and a pattern for the language's word for the calls the full text's last clause records. A lite text names calls
# once, through that phrase, and nowhere else: in a list such as Korean "통화, 음성 메시지와 … 비디오의 녹음" ("recording of
# calls, voice messages and videos") the word for recording takes the calls as its object again.
LITE_CALL_PHRASES = {
    'ar': ('إجراء المكالمات', 'مكالم'),
    'be': ('тэлефанаваць', 'зван'),
    'ca': ('fer trucades', 'trucad'),
    'de': ('Anrufe tätigen', 'anruf'),
    'en': ('make calls', r'\bcall'),
    'es': ('hacer llamadas', 'llamad'),
    'fa': ('تماس بگیرید', 'تماس'),
    'fr': ('passer des appels', 'appel'),
    'id': ('melakukan panggilan', 'panggilan'),
    'it': ('fare chiamate', 'chiamat'),
    'ko': ('통화를 하고', '통화'),
    'ms': ('membuat panggilan', 'panggilan'),
    'nl': ('bellen', 'gesprek'),
    'pl': ('prowadzić rozmowy', 'rozmow'),
    'pt': ('fazer chamadas', 'chamad'),
    'ru': ('совершать звонки', 'звон'),
    'tr': ('Arama yapabilmeniz', 'arama'),
    'uk': ('телефонувати', 'дзвін'),
    'uz': ('qoʻngʻiroq qilishingiz', "qo[ʻ'’]ng[ʻ'’]iroq"),
}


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


def lite_only_modules(path):
    """The module names of the labels a BUILD lists inside sg_unless_lite and nowhere else."""
    tree = lite.parse_build(path)
    guarded, plain = set(), set()
    inside = set()
    for call in lite.calls(tree, 'sg_unless_lite'):
        inside.update(id(node) for node in ast.walk(call))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith('//'):
            (guarded if id(node) in inside else plain).add(node.value)
    return {label.rsplit(':', 1)[-1] if ':' in label else label.rsplit('/', 1)[-1] for label in guarded - plain}


def recording_public_names():
    """The top-level public declarations of the two recording modules and the delivery's Core."""
    names = set()
    for package in RECORDING_PACKAGES:
        for directory in ('Sources', 'Core'):
            for path in sorted((ROOT / package / directory).rglob('*.swift')):
                text = path.read_text(encoding='utf-8')
                names.update(re.findall(r'^public\s+(?:final\s+)?(?:class|struct|enum|protocol|typealias|actor|let|var|func)\s+'
                                        r'([A-Za-z_][A-Za-z0-9_]*)', text, re.MULTILINE))
    return names


def c_lite_lines(text, lite_on=True):
    """(line number, line) of every line a C-family compiler sees with SG_LITE defined (or not): `#ifndef SG_LITE`,
    `#ifdef SG_LITE` and `#if [!]defined(SG_LITE)` are decided, every other condition keeps all of its branches."""
    def decide(kind, condition):
        condition = condition.strip()
        if kind == 'ifdef':
            return lite_on if condition == 'SG_LITE' else None
        if kind == 'ifndef':
            return (not lite_on) if condition == 'SG_LITE' else None
        match = re.match(r'^(!?)\s*defined\s*\(?\s*SG_LITE\s*\)?$', condition)
        if match:
            return (not lite_on) if match.group(1) else lite_on
        return None

    visible = []
    stack = []  # [decided, taken, active]
    for number, line in enumerate(text.split('\n'), start=1):
        match = C_DIRECTIVE.match(line)
        if match:
            kind, condition = match.group(1), match.group(2)
            if kind in ('if', 'ifdef', 'ifndef'):
                value = decide(kind, condition)
                stack.append([True, bool(value), bool(value)] if value is not None else [False, False, True])
            elif kind == 'elif' and stack:
                top = stack[-1]
                if not top[0]:
                    top[2] = True
                elif top[1]:
                    top[2] = False
                else:
                    value = decide('if', condition)
                    if value is None:
                        top[0], top[2] = False, True
                    else:
                        top[1], top[2] = value, value
            elif kind == 'else' and stack:
                top = stack[-1]
                top[2] = True if not top[0] else not top[1]
            elif kind == 'endif' and stack:
                stack.pop()
            continue
        if all(entry[2] for entry in stack):
            visible.append((number, line))
    return visible


def purpose_tool():
    spec = importlib.util.spec_from_file_location('lite_purpose_strings', str(ROOT / PURPOSE_TOOL))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_named(tree, function, name):
    for call in lite.calls(tree, function):
        value = lite.keyword(call, 'name')
        if isinstance(value, ast.Constant) and value.value == name:
            return call
    return None


def select_branches(node):
    """{key source: value node} of a `select({...})` call node."""
    assert isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'select', ast.dump(node)
    branches = {}
    for key, value in zip(node.args[0].keys, node.args[0].values):
        branches[key.value if isinstance(key, ast.Constant) else key.id] = value
    return branches


class CallRecordingLiteBoundaryTests(unittest.TestCase):
    def test_the_recording_modules_enter_their_dependents_only_through_sg_unless_lite(self):
        dependents = 0
        for path in lite.build_files():
            name = relative(path)
            if in_packages(name, RECORDING_PACKAGES):
                continue
            text = path.read_text(encoding='utf-8')
            if not any(label in text for label in RECORDING_LABELS):
                continue
            dependents += 1
            for line, label in unguarded_labels(path, lambda value: value.startswith(RECORDING_LABELS)):
                with self.subTest(build=name, line=line):
                    self.fail('{}:{} names {} outside sg_unless_lite([...])'.format(name, line, label))
            with self.subTest(build=name):
                self.assertIn('SG_LITE_COPTS', text, name + ' depends on call recording but its sources never see SG_LITE')
        # TelegramCallsUI, TelegramUI, SGSettingsUI, SGAccountCleanup.
        self.assertGreaterEqual(dependents, 4)

    def test_no_source_of_a_lite_build_imports_or_names_the_area(self):
        names = recording_public_names()
        for expected in ('SGCallRecordingSession', 'SGCallRecordingStore', 'SGCallRecordingGate', 'SGCallRecordingDelivery',
                         'sgCallRecordingAvailable', 'sgCallRecordingNoticeToneData', 'SGCallRecordingConsentFlow'):
            self.assertIn(expected, names)
        names.update(AREA_NAMES)
        pattern = re.compile(r'\b(?:' + '|'.join(sorted(map(re.escape, names), key=len, reverse=True)) + r')\b')
        keys = re.compile(r'"(?:' + '|'.join(map(re.escape, STRING_KEYS)) + r')(?:\.[A-Za-z0-9.]*)?"')
        failures = []
        searched = 0
        for path, name in lite_sources():
            searched += 1
            text = path.read_text(encoding='utf-8', errors='replace')
            if not pattern.search(text) and not keys.search(text) and 'SGCallRecording' not in text:
                continue
            for number, line in lite.lite_lines(text):
                if IMPORT.match(line) or pattern.search(line) or keys.search(line):
                    failures.append('{}:{}: {}'.format(name, number, line.strip()))
        self.assertGreater(searched, 1000)
        self.assertEqual(failures, [], 'a lite build would compile these lines:\n' + '\n'.join(failures))

    def test_the_call_has_no_recorder_entry_point_in_a_lite_build(self):
        for name in CALL_FILES:
            with self.subTest(file=name):
                text = (ROOT / name).read_text(encoding='utf-8')
                lines = [line.strip() for _, line in lite.lite_lines(text)
                         if re.search(r'\b(?:startRecording|stopRecording)\b', line)]
                self.assertEqual(lines, [])
                self.assertRegex(text, r'\bstopRecording\b', name + ' lost its full-build recorder hooks')

    def test_the_area_files_compile_nothing_in_a_lite_build(self):
        for name in WHOLE_FILES:
            with self.subTest(file=name):
                text = (ROOT / name).read_text(encoding='utf-8')
                code = [line.strip() for _, line in lite.lite_lines(text) if line.strip()]
                self.assertEqual(code, [], name + ' compiles code in a lite build')
                full = [line for line in text.split('\n') if line.strip() and not line.strip().startswith(('import ', '//', '#'))]
                self.assertGreater(len(full), 20, name + ' lost its full-build code')

    def test_lite_sources_import_only_what_their_library_links_in_a_lite_build(self):
        checked = 0
        for build, library, directories in LIBRARIES:
            modules = lite_only_modules(ROOT / build)
            self.assertTrue(modules, build + ' lists no dependency inside sg_unless_lite')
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
        # The call module keeps no Zenlygram module in a lite build but the app group's identifier.
        calls_ui = lite_only_modules(ROOT / 'submodules/TelegramCallsUI/BUILD')
        for module in ('SGCallRecording', 'SGCallRecordingDelivery', 'SGSimpleSettings', 'SGStrings', 'SGProtectedStore'):
            self.assertIn(module, calls_ui)
        self.assertIn('TelegramCallsUI', lite_only_modules(ROOT / 'Swiftgram/SGSettingsUI/BUILD'))

    def test_the_call_screen_and_the_audio_tap_take_the_define(self):
        for build, library in (('submodules/TelegramUI/Components/Calls/CallScreen/BUILD', 'CallScreen'),
                               ('submodules/TelegramVoip/BUILD', 'TelegramVoip')):
            tree = lite.parse_build(ROOT / build)
            call = call_named(tree, 'swift_library', library)
            self.assertIsNotNone(call, build)
            self.assertTrue(lite.takes_the_define(call, lite.assignments(tree)), library + ' has no SG_LITE_COPTS')
        tree = lite.parse_build(ROOT / VOIP_BUILD)
        call = call_named(tree, 'objc_library', 'TgVoipWebrtc')
        self.assertIsNotNone(call)
        self.assertTrue(lite.takes_the_define(call, lite.assignments(tree)),
                        'TgVoipWebrtc compiles the audio tap without SG_LITE_COPTS: a lite build would keep it')

    def test_the_voip_tap_is_not_compiled_in_a_lite_build(self):
        for name in VOIP_SOURCES:
            with self.subTest(file=name):
                text = (ROOT / name).read_text(encoding='utf-8')
                lite_tap = [line.strip() for _, line in c_lite_lines(text) if VOIP_TAP.search(line)
                            and not line.strip().startswith('//')]
                self.assertEqual(lite_tap, [])
                full_tap = [line for _, line in c_lite_lines(text, lite_on=False) if VOIP_TAP.search(line)]
                self.assertTrue(full_tap, name + ' lost the full build\'s tap')


class CallRecordingPurposeStringTests(unittest.TestCase):
    def test_every_info_plist_language_has_a_lite_microphone_text(self):
        tool = purpose_tool()
        languages = {path.parent.name[:-len('.lproj')] for path in (ROOT / INFO_PLIST_STRINGS).glob('*.lproj/InfoPlist.strings')}
        self.assertGreaterEqual(len(languages), 19)
        self.assertEqual(set(tool.LITE_MICROPHONE_USAGE), languages)
        for language in sorted(languages):
            with self.subTest(language=language):
                path = ROOT / INFO_PLIST_STRINGS / (language + '.lproj') / 'InfoPlist.strings'
                source = path.read_text(encoding='utf-8')
                result = tool.lite_info_plist_strings(source, language)
                before, after = source.split('\n'), result.split('\n')
                self.assertEqual(len(before), len(after))
                changed = [(old, new) for old, new in zip(before, after) if old != new]
                self.assertEqual(len(changed), 1, 'exactly the microphone line changes')
                self.assertTrue(changed[0][1].startswith('"NSMicrophoneUsageDescription" = "'), changed[0][1])
                text = tool.LITE_MICROPHONE_USAGE[language]
                self.assertTrue(text and '"' not in text and '\n' not in text)
                self.assertIn(text, changed[0][1])
                self.assertLess(len(text), len(changed[0][0]), 'the lite text is the full one without a clause')

    def test_the_english_lite_texts_name_no_recording_of_calls(self):
        tool = purpose_tool()
        for text in (tool.LITE_MICROPHONE_USAGE['en'], self.microphone_plist_values()[0]):
            with self.subTest(text=text):
                self.assertNotRegex(text.lower(), r'record(ing)?s? (of )?calls|call recording|recording\b')
                self.assertIn('calls', text)

    def test_every_lite_text_names_calls_only_as_calls_you_make(self):
        tool = purpose_tool()
        self.assertEqual(set(LITE_CALL_PHRASES), set(tool.LITE_MICROPHONE_USAGE))
        for language, (phrase, word) in sorted(LITE_CALL_PHRASES.items()):
            with self.subTest(language=language):
                text = tool.LITE_MICROPHONE_USAGE[language]
                self.assertEqual(text.count(phrase), 1, 'the lite text names calls once, as calls you make')
                self.assertIsNone(re.search(word, text.replace(phrase, ''), re.IGNORECASE),
                                  'calls are named outside "{}", where the word for recording can govern them'.format(phrase))
                path = ROOT / INFO_PLIST_STRINGS / (language + '.lproj') / 'InfoPlist.strings'
                full = re.search(r'^"NSMicrophoneUsageDescription" = "(.*)";$', path.read_text(encoding='utf-8'), re.MULTILINE)
                self.assertIsNotNone(full)
                self.assertIsNotNone(re.search(word, full.group(1).replace(phrase, ''), re.IGNORECASE),
                                     'the full text records calls under another word: this check would see nothing')

    def test_the_mirror_in_the_english_table_changes_alone(self):
        tool = purpose_tool()
        source = (ROOT / LOCALIZABLE).read_text(encoding='utf-8')
        result = tool.lite_localizable_strings(source)
        changed = [(old, new) for old, new in zip(source.split('\n'), result.split('\n')) if old != new]
        self.assertEqual(len(changed), 1)
        self.assertEqual(changed[0][1], '"InfoPlist.NSMicrophoneUsageDescription" = "{}";'.format(tool.LITE_MICROPHONE_USAGE['en']))

    def test_the_tool_refuses_a_language_or_a_table_it_cannot_handle(self):
        tool = purpose_tool()
        source = (ROOT / INFO_PLIST_STRINGS / 'en.lproj' / 'InfoPlist.strings').read_text(encoding='utf-8')
        with self.assertRaises(ValueError):
            tool.lite_info_plist_strings(source, 'xx')
        with self.assertRaises(ValueError):
            tool.lite_info_plist_strings('"NSCameraUsageDescription" = "Camera.";\n', 'en')
        twice = source + '"NSMicrophoneUsageDescription" = "Again.";\n'
        with self.assertRaises(ValueError):
            tool.lite_info_plist_strings(twice, 'en')
        self.assertEqual(tool.escape('a "b" \\ c'), 'a \\"b\\" \\\\ c')

    def microphone_plist_values(self):
        """(lite, full) value of the MicrophoneUsageInfoPlist fragment's select."""
        tree = lite.parse_build(ROOT / TELEGRAM_BUILD)
        call = call_named(tree, 'plist_fragment', 'MicrophoneUsageInfoPlist')
        self.assertIsNotNone(call, 'Telegram/BUILD has no MicrophoneUsageInfoPlist fragment')
        branches = select_branches(lite.keyword(call, 'template'))
        values = []
        for key in ('ZENLYGRAM_LITE_SETTING', '//conditions:default'):
            template = branches[key].value
            match = re.search(r'<key>NSMicrophoneUsageDescription</key>\s*<string>([^<]*)</string>', template)
            self.assertIsNotNone(match, key)
            values.append(match.group(1))
        return values

    def test_the_info_plist_takes_the_microphone_text_from_its_own_fragment(self):
        lite_value, full_value = self.microphone_plist_values()
        self.assertEqual(full_value, FULL_MICROPHONE_USAGE, 'the full build keeps its text')
        self.assertNotEqual(lite_value, full_value)
        tree = lite.parse_build(ROOT / TELEGRAM_BUILD)
        main = call_named(tree, 'plist_fragment', 'TelegramInfoPlist')
        self.assertNotIn('NSMicrophoneUsageDescription', ast.unparse(lite.keyword(main, 'template')),
                         'one fragment owns the key: two would conflict when the plists merge')
        applications = 0
        for call in lite.calls(tree, 'ios_application'):
            listed = {node.value for node in ast.walk(lite.keyword(call, 'infoplists') or ast.List(elts=[]))
                      if isinstance(node, ast.Constant)}
            if ':TelegramInfoPlist' in listed:
                applications += 1
                with self.subTest(application=lite.keyword(call, 'name').value):
                    self.assertIn(':MicrophoneUsageInfoPlist', listed)
        self.assertGreaterEqual(applications, 1)

    def test_a_lite_build_bundles_the_lite_tables(self):
        text = (ROOT / TELEGRAM_BUILD).read_text(encoding='utf-8')
        tree = lite.parse_build(ROOT / TELEGRAM_BUILD)
        resources = call_named(tree, 'filegroup', 'InfoPlistStringResources')
        srcs = ast.unparse(lite.keyword(resources, 'srcs'))
        self.assertIn('sg_unless_lite(INFO_PLIST_STRINGS)', srcs)
        self.assertIn('sg_lite_only(', srcs)
        self.assertIn('LiteInfoPlistStrings_', srcs)
        strings = call_named(tree, 'filegroup', 'AppStringResources')
        selects = [select_branches(node) for node in ast.walk(lite.keyword(strings, 'srcs'))
                   if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'select']
        self.assertTrue(any(':LiteLocalizable_en.strings' in ast.unparse(branches.get('ZENLYGRAM_LITE_SETTING', ast.List(elts=[])))
                            and 'Telegram-iOS/en.lproj/Localizable.strings' in ast.unparse(branches.get('//conditions:default', ast.List(elts=[])))
                            for branches in selects), 'AppStringResources bundles the full en table in a lite build')
        generated = call_named(tree, 'genrule', 'GeneratedPresentationStrings')
        commands = select_branches(lite.keyword(generated, 'cmd'))
        self.assertIn(':LiteLocalizable_en.strings', ast.unparse(commands['ZENLYGRAM_LITE_SETTING']))
        self.assertIn('Telegram-iOS/en.lproj/Localizable.strings', ast.unparse(commands['//conditions:default']))
        self.assertIn('"lite-purpose-strings.py"', (ROOT / 'scripts/BUILD').read_text(encoding='utf-8'))
        self.assertIn('//scripts:lite-purpose-strings.py', text)


class CallRecordingReaderTests(unittest.TestCase):
    def test_the_c_reader_follows_the_lite_branches(self):
        source = '\n'.join([
            '#ifndef SG_LITE',
            'full',
            '#else',
            'lite',
            '#endif',
            '#ifdef WEBRTC_IOS',
            'ios',
            '#ifndef SG_LITE',
            'iosFull',
            '#endif',
            '#endif',
            '#if !defined(SG_LITE)',
            'fullToo',
            '#elif TARGET_OS_SIMULATOR',
            'liteSimulator',
            '#endif',
        ])
        self.assertEqual([line for _, line in c_lite_lines(source)], ['lite', 'ios', 'liteSimulator'])
        self.assertEqual([line for _, line in c_lite_lines(source, lite_on=False)], ['full', 'ios', 'iosFull', 'fullToo'])

    def test_names_are_matched_as_words(self):
        pattern = re.compile(r'\b(?:canRecord)\b')
        self.assertIsNotNone(pattern.search('if params.state.canRecord || params.state.isRecording {'))
        self.assertIsNone(pattern.search('var canRecordVideo = true'))

    def test_a_guarded_import_is_not_a_lite_line(self):
        source = '\n'.join(['#if !SG_LITE', 'import SGCallRecording', '#endif', 'import SGSimpleSettings'])
        lines = [line for _, line in lite.lite_lines(source)]
        self.assertEqual([line for line in lines if IMPORT.match(line)], [])


if __name__ == '__main__':
    unittest.main()
