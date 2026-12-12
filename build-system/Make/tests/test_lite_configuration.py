"""The lite build boundary (docs/lite.md): //Telegram:zenlygramLite, its select helper, Make.py --zenlygramLite and the
refusals that keep a lite build free of purchase code and Lenta, the sg_config a lite build embeds, the define every
source that branches on SG_LITE needs, and the App Store recipe that builds lite.

Run from the repository root:
    python3 -B -m unittest discover -s build-system/Make/tests -p test_lite_configuration.py -v

No configuration file, Xcode or Bazel process is used: BazelCommandLine and resolve_configuration are substituted
where Make.build / Make.test would probe the machine, resolve_configuration itself runs in a temporary directory with
the configuration loader and the codesigning step substituted, and the BUILD files and Telegram/zenlygram_lite.bzl
are read as Starlark through Python's parser.
"""

import ast
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import textwrap
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import BuildConfiguration
import Make


ROOT = Path(__file__).resolve().parents[3]
LITE_FLAG = '--//Telegram:zenlygramLite'
LITE_SETTING = '//Telegram:zenlygramLiteSetting'
PRO = ['org.zenlygram.ios.pro.monthly', 'org.zenlygram.ios.pro.yearly']


def configuration(sg_config, is_appstore_build='false'):
    # __init__ normalizes sg_config with every App Store check; only the fields the code under test reads are set.
    build_configuration = object.__new__(BuildConfiguration.BuildConfiguration)
    build_configuration.sg_config = '' if sg_config is None else json.dumps(sg_config, separators=(',', ':'))
    build_configuration.is_appstore_build = is_appstore_build
    build_configuration.lenta_applinks_host = None
    build_configuration.lenta_telegram_login_app_id = None
    return build_configuration


SELLS = configuration({'apple_backend_enabled': True, 'iaps': PRO})
SELLS_NOTHING = configuration({'apple_backend_enabled': False, 'iaps': []})


def command_line(enable_payments=False, enable_lenta=False, zenlygram_lite=False):
    # BazelCommandLine.__init__ probes the build environment; only the fields get_define_arguments reads are set.
    line = object.__new__(Make.BazelCommandLine)
    line.build_number = '1'
    line.embed_watch_app = False
    line.enable_lenta = False
    line.lenta_applinks_host = None
    line.lenta_telegram_login_app_id = None
    line.enable_payments = False
    line.zenlygram_lite = False
    if enable_payments:
        line.set_enable_payments()
    if enable_lenta:
        line.set_enable_lenta(None, None)
    if zenlygram_lite:
        line.set_zenlygram_lite()
    return line


def build_arguments(**overrides):
    # Every attribute Make.build reads, with the argparse defaults of the `build` sub-command.
    arguments = SimpleNamespace(
        configuration='release_arm64',
        buildNumber=1,
        disableProvisioningProfiles=False,
        simulatorMinimumOS=None,
        deviceMinimumOS=None,
        simulatorLegacyDeprecationWarnings=False,
        deviceLegacyDeprecationWarnings=False,
        overrideBazelVersion=False,
        overrideXcodeVersion=True,
        bazelUserRoot=None,
        lock=False,
        cacheDir=None,
        cacheHost=None,
        enableLenta=False,
        zenlygramLite=False,
        embedWatchApp=False,
        target=None,
        continueOnError=False,
        showActions=False,
        sandbox=False,
        profileSwift=False,
        enableParallelSwiftmoduleGeneration=False,
        outputBuildArtifactsPath=None,
    )
    for field, value in overrides.items():
        setattr(arguments, field, value)
    return arguments


def arguments_for_test_command(**overrides):
    # Every attribute Make.test reads, with the argparse defaults of the `test` sub-command.
    arguments = SimpleNamespace(
        overrideBazelVersion=False,
        overrideXcodeVersion=True,
        bazelUserRoot=None,
        simulatorLegacyDeprecationWarnings=False,
        cacheDir=None,
        cacheHost=None,
        target='Tests/AllTests',
        enableLenta=False,
        enablePayments=False,
        zenlygramLite=False,
    )
    for field, value in overrides.items():
        setattr(arguments, field, value)
    return arguments


class FakeBazelCommandLine:
    """Records what Make.build / Make.test hand to Bazel; nothing is probed or executed."""

    def __init__(self, **options):
        self.options = options
        self.common_build_args = []
        self.calls = []

    def __getattr__(self, name):
        def record(*arguments, **options):
            self.calls.append((name, arguments, options))
        return record

    def called(self, name):
        return [call for call in self.calls if call[0] == name]


def run_command(command, arguments, resolved):
    """Make.build / Make.test with a recording BazelCommandLine and `resolved` as the resolved configuration."""
    created = []

    def fake_command_line(**options):
        line = FakeBazelCommandLine(**options)
        created.append(line)
        return line

    with mock.patch.object(Make, 'BazelCommandLine', side_effect=fake_command_line), \
            mock.patch.object(Make, 'resolve_configuration', return_value=resolved):
        command(bazel='synthetic-bazel', arguments=arguments)
    assert len(created) == 1, created
    return created[0]


def assert_refused_before_bazel(case, command, arguments, needle):
    with mock.patch.object(Make, 'BazelCommandLine', side_effect=AssertionError('BazelCommandLine must not be constructed')), \
            mock.patch.object(Make, 'resolve_configuration', side_effect=AssertionError('no configuration may be resolved')):
        with case.assertRaises(Exception) as raised:
            command(bazel='synthetic-bazel', arguments=arguments)
    case.assertNotIsInstance(raised.exception, AssertionError)
    case.assertIn('--zenlygramLite', str(raised.exception))
    case.assertIn(needle, str(raised.exception))


class LiteDefineArgumentsTests(unittest.TestCase):
    def test_off_adds_no_lite_argument(self):
        self.assertEqual(command_line().get_define_arguments(), ['--define=buildNumber=1'])

    def test_on_adds_the_flag(self):
        self.assertEqual(command_line(zenlygram_lite=True).get_define_arguments(), ['--define=buildNumber=1', LITE_FLAG])

    def test_a_command_line_without_the_field_adds_no_lite_argument(self):
        line = command_line()
        del line.zenlygram_lite
        self.assertEqual(line.get_define_arguments(), ['--define=buildNumber=1'])

    def test_the_flag_never_stands_next_to_purchase_code_or_lenta(self):
        for enable_payments, enable_lenta in ((True, False), (False, True), (True, True)):
            with self.subTest(enable_payments=enable_payments, enable_lenta=enable_lenta):
                line = command_line(enable_payments=enable_payments, enable_lenta=enable_lenta, zenlygram_lite=True)
                with self.assertRaises(Exception) as raised:
                    line.get_define_arguments()
                self.assertIn(LITE_FLAG, str(raised.exception))
                self.assertIn('docs/lite.md', str(raised.exception))

    def test_purchase_code_and_lenta_without_lite_are_unchanged(self):
        self.assertEqual(command_line(enable_payments=True).get_define_arguments(), ['--define=buildNumber=1', '--//Telegram:enablePayments'])
        self.assertEqual(command_line(enable_lenta=True).get_define_arguments(), ['--define=buildNumber=1', '--//Telegram:enableLenta'])


class LiteRefusalTests(unittest.TestCase):
    def test_without_the_option_nothing_is_refused(self):
        for arguments in (SimpleNamespace(), SimpleNamespace(zenlygramLite=False, enableLenta=True, enablePayments=True)):
            for build_configuration in (None, SELLS, SELLS_NOTHING):
                with self.subTest(arguments=arguments, configuration=build_configuration and build_configuration.sg_config):
                    self.assertIsNone(Make.zenlygram_lite_refusal(arguments, build_configuration))
                    Make.check_zenlygram_lite(arguments, build_configuration)

    def test_lite_alone_from_a_configuration_that_sells_nothing_passes(self):
        for arguments in (build_arguments(zenlygramLite=True), arguments_for_test_command(zenlygramLite=True), SimpleNamespace(zenlygramLite=True)):
            for build_configuration in (None, SELLS_NOTHING, configuration(None), configuration({'apple_backend_enabled': True, 'iaps': []})):
                with self.subTest(arguments=arguments, configuration=build_configuration and build_configuration.sg_config):
                    self.assertIsNone(Make.zenlygram_lite_refusal(arguments, build_configuration))
                    Make.check_zenlygram_lite(arguments, build_configuration)

    def assert_refused(self, arguments, build_configuration, *needles):
        refusal = Make.zenlygram_lite_refusal(arguments, build_configuration)
        self.assertIsNotNone(refusal)
        for needle in ('--zenlygramLite', 'docs/lite.md') + needles:
            self.assertIn(needle, refusal)
        with self.assertRaises(Exception) as raised:
            Make.check_zenlygram_lite(arguments, build_configuration)
        self.assertEqual(str(raised.exception), refusal)

    def test_lite_with_lenta_is_refused(self):
        for arguments in (build_arguments(zenlygramLite=True, enableLenta=True), arguments_for_test_command(zenlygramLite=True, enableLenta=True)):
            for build_configuration in (None, SELLS_NOTHING):
                with self.subTest(arguments=arguments, configuration=build_configuration and build_configuration.sg_config):
                    self.assert_refused(arguments, build_configuration, '--enableLenta', 'no Lenta')

    def test_lite_with_enable_payments_is_refused(self):
        for build_configuration in (None, SELLS_NOTHING):
            with self.subTest(configuration=build_configuration and build_configuration.sg_config):
                self.assert_refused(arguments_for_test_command(zenlygramLite=True, enablePayments=True), build_configuration,
                                    '--enablePayments', 'no purchase code')

    def test_lite_from_a_configuration_that_sells_is_refused(self):
        self.assertTrue(SELLS.sells_in_app_purchases)
        for arguments in (build_arguments(zenlygramLite=True), arguments_for_test_command(zenlygramLite=True)):
            with self.subTest(arguments=arguments):
                self.assert_refused(arguments, SELLS, 'refuses a configuration that sells', 'no purchase code')


class LiteBuildCommandTests(unittest.TestCase):
    def test_a_lite_build_passes_the_flag(self):
        for configuration_name in ('release_arm64', 'debug_sim_arm64'):
            with self.subTest(configuration=configuration_name):
                line = run_command(Make.build, build_arguments(configuration=configuration_name, zenlygramLite=True), SELLS_NOTHING)
                self.assertEqual(line.called('set_zenlygram_lite'), [('set_zenlygram_lite', (), {})])
                self.assertEqual(line.called('set_enable_payments'), [])
                self.assertEqual(line.called('set_enable_lenta'), [])
                self.assertEqual(line.called('invoke_build'), [('invoke_build', (), {})])

    def test_a_build_without_the_option_is_not_lite(self):
        for resolved in (SELLS_NOTHING, SELLS):
            with self.subTest(sells=resolved.sells_in_app_purchases):
                line = run_command(Make.build, build_arguments(), resolved)
                self.assertEqual(line.called('set_zenlygram_lite'), [])
                self.assertEqual(len(line.called('set_enable_payments')), 1 if resolved.sells_in_app_purchases else 0)

    def test_a_lite_build_with_lenta_is_refused_before_anything_runs(self):
        assert_refused_before_bazel(self, Make.build, build_arguments(zenlygramLite=True, enableLenta=True), '--enableLenta')


class LiteTestCommandTests(unittest.TestCase):
    def test_lite_tests_pass_the_flag(self):
        target = '//submodules/TextFormat:TextFormatTests'
        line = run_command(Make.test, arguments_for_test_command(zenlygramLite=True, target=target), SELLS_NOTHING)
        self.assertEqual(line.called('set_zenlygram_lite'), [('set_zenlygram_lite', (), {})])
        self.assertEqual(line.called('set_enable_payments'), [])
        self.assertEqual(line.called('set_enable_lenta'), [])
        self.assertEqual(line.called('invoke_test'), [('invoke_test', (), {'test_target': target})])

    def test_tests_without_the_option_are_not_lite(self):
        for overrides in ({}, {'enablePayments': True}, {'enableLenta': True}):
            with self.subTest(overrides=overrides):
                line = run_command(Make.test, arguments_for_test_command(**overrides), SELLS_NOTHING)
                self.assertEqual(line.called('set_zenlygram_lite'), [])

    def test_lite_tests_with_purchase_code_or_lenta_are_refused_before_anything_runs(self):
        for overrides, needle in (({'enablePayments': True}, '--enablePayments'), ({'enableLenta': True}, '--enableLenta')):
            with self.subTest(overrides=overrides):
                assert_refused_before_bazel(self, Make.test, arguments_for_test_command(zenlygramLite=True, **overrides), needle)


class ResolveConfigurationLiteTests(unittest.TestCase):
    """resolve_configuration reads the configuration: a lite build from one that sells stops there, before a file of
    the configuration repository is written (for Make.build and Make.test alike, which both resolve through it)."""

    class CodesigningReached(Exception):
        pass

    def resolve(self, arguments, build_configuration):
        """(what resolve_configuration raised, the files it left in the configuration repository)."""
        with tempfile.TemporaryDirectory(prefix='lite-configuration-test-') as directory:
            repository = Path(directory) / 'build-input' / 'configuration-repository'
            with mock.patch.object(Make, 'build_configuration_from_json', return_value=build_configuration) as loader, \
                    mock.patch.object(Make, 'resolve_codesigning', side_effect=self.CodesigningReached()):
                try:
                    Make.resolve_configuration(
                        base_path=directory,
                        bazel_command_line=SimpleNamespace(bazel='synthetic-bazel'),
                        arguments=arguments,
                        additional_codesigning_output_path=None,
                    )
                    raised = None
                except Exception as error:
                    raised = error
            loader.assert_called_once_with(path='synthetic.json')
            written = sorted(os.listdir(repository)) if repository.is_dir() else None
        return raised, written

    def arguments(self, **overrides):
        arguments = SimpleNamespace(configurationPath='synthetic.json', xcodeManagedCodesigning=False)
        for field, value in overrides.items():
            setattr(arguments, field, value)
        return arguments

    def test_a_lite_build_from_a_configuration_that_sells_is_refused_before_anything_is_written(self):
        for overrides in ({'zenlygramLite': True}, {'zenlygramLite': True, 'enableLenta': False, 'enablePayments': False}):
            with self.subTest(overrides=overrides):
                raised, written = self.resolve(self.arguments(**overrides), SELLS)
                self.assertIsNotNone(raised)
                self.assertNotIsInstance(raised, self.CodesigningReached)
                self.assertIn('--zenlygramLite refuses a configuration that sells', str(raised))
                self.assertEqual(written, [], 'no WORKSPACE, MODULE.bazel, BUILD, provisioning or variables.bzl')

    def test_a_lite_build_from_a_configuration_that_sells_nothing_goes_on(self):
        raised, written = self.resolve(self.arguments(zenlygramLite=True), SELLS_NOTHING)
        self.assertIsInstance(raised, self.CodesigningReached)
        self.assertEqual(written, ['BUILD', 'MODULE.bazel', 'WORKSPACE', 'provisioning'])

    def test_without_the_option_every_configuration_goes_on(self):
        for arguments in (self.arguments(), self.arguments(zenlygramLite=False), self.arguments(enableLenta=True, enablePayments=True)):
            for build_configuration in (SELLS, SELLS_NOTHING):
                with self.subTest(arguments=arguments, sells=build_configuration.sells_in_app_purchases):
                    raised, _ = self.resolve(arguments, build_configuration)
                    self.assertIsInstance(raised, self.CodesigningReached)


def parser_definitions():
    """{flag: [(parser variable, keywords)]} for every add_argument call of Make.py (its __main__ block is not run)."""
    tree = ast.parse(Path(Make.__file__).read_text(encoding='utf-8'))
    definitions = {}
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'add_argument'):
            continue
        if not (node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            continue
        parser = node.func.value.id if isinstance(node.func.value, ast.Name) else None
        keywords = {keyword.arg: keyword.value for keyword in node.keywords}
        definitions.setdefault(node.args[0].value, []).append((parser, keywords))
    return definitions


def literal_text(node):
    # Help strings are adjacent literals (one ast.Constant) or an explicit concatenation.
    parts = []
    stack = [node]
    while stack:
        current = stack.pop()
        if isinstance(current, ast.Constant):
            parts.append(str(current.value))
        elif isinstance(current, ast.BinOp):
            stack.extend([current.right, current.left])
    return ''.join(parts)


class LiteParserDefinitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.definitions = parser_definitions()

    def test_the_option_belongs_to_the_build_and_test_commands_only(self):
        self.assertEqual(sorted(parser for parser, _ in self.definitions['--zenlygramLite']), ['buildParser', 'testParser'])

    def test_the_option_is_an_off_by_default_switch(self):
        for parser, keywords in self.definitions['--zenlygramLite']:
            with self.subTest(parser=parser):
                self.assertEqual(keywords['action'].value, 'store_true')
                self.assertIs(keywords['default'].value, False)

    def test_the_help_names_the_flag_the_docs_and_the_refusals(self):
        for parser, keywords in self.definitions['--zenlygramLite']:
            text = literal_text(keywords['help'])
            with self.subTest(parser=parser):
                for expected in ('--//Telegram:zenlygramLite', 'docs/lite.md', 'Refused together with', '--enableLenta', 'configuration that sells'):
                    self.assertIn(expected, text)
                if parser == 'testParser':
                    self.assertIn('--enablePayments', text)
                else:
                    self.assertIn('ipa_check.py --lite', text)


def starlark_calls(path, function):
    """{name: literal keywords} of every top-level `function(name = ..., ...)` call of a Starlark file."""
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    calls = {}
    for statement in tree.body:
        if not (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)):
            continue
        call = statement.value
        if not (isinstance(call.func, ast.Name) and call.func.id == function):
            continue
        keywords = {}
        for keyword in call.keywords:
            try:
                keywords[keyword.arg] = ast.literal_eval(keyword.value)
            except ValueError:
                keywords[keyword.arg] = ast.dump(keyword.value)
        calls[keywords.get('name')] = keywords
    return calls


def fake_select(mapping):
    return ('select', mapping)


class LiteBazelFlagTests(unittest.TestCase):
    build = ROOT / 'Telegram' / 'BUILD'
    helper = ROOT / 'Telegram' / 'zenlygram_lite.bzl'

    def helper_scope(self):
        scope = {'select': fake_select}
        exec(compile(self.helper.read_text(encoding='utf-8'), str(self.helper), 'exec'), scope)
        return scope

    def test_the_flag_is_a_public_bool_flag_off_by_default(self):
        flag = starlark_calls(self.build, 'bool_flag')['zenlygramLite']
        self.assertEqual(flag, {'name': 'zenlygramLite', 'build_setting_default': False, 'visibility': ['//visibility:public']})
        self.assertEqual(LITE_FLAG, '--//Telegram:' + flag['name'], 'Make.py passes the flag Telegram/BUILD declares')

    def test_the_setting_is_public_and_matches_the_flag_alone(self):
        setting = starlark_calls(self.build, 'config_setting')['zenlygramLiteSetting']
        self.assertEqual(setting, {'name': 'zenlygramLiteSetting', 'flag_values': {':zenlygramLite': 'True'}, 'visibility': ['//visibility:public']})

    def test_the_helper_names_that_setting(self):
        scope = self.helper_scope()
        self.assertEqual(scope['ZENLYGRAM_LITE_SETTING'], LITE_SETTING)
        package, name = LITE_SETTING[2:].split(':')
        self.assertIn(name, starlark_calls(ROOT / package / 'BUILD', 'config_setting'))

    def test_sg_lite_copts_defines_sg_lite_in_a_lite_build_only(self):
        self.assertEqual(self.helper_scope()['SG_LITE_COPTS'], ('select', {LITE_SETTING: ['-DSG_LITE'], '//conditions:default': []}))

    def test_sg_unless_lite_leaves_its_values_out_of_a_lite_build(self):
        deps = ['//Swiftgram/SGExample:SGExample', '//Swiftgram/SGOther:SGOther']
        self.assertEqual(self.helper_scope()['sg_unless_lite'](deps), ('select', {LITE_SETTING: [], '//conditions:default': deps}))

    def test_sg_lite_only_puts_its_values_into_a_lite_build_alone(self):
        values = [':LiteOnly']
        self.assertEqual(self.helper_scope()['sg_lite_only'](values), ('select', {LITE_SETTING: values, '//conditions:default': []}))

    def test_the_helper_loads_nothing(self):
        # Any BUILD can load it: it depends on no other file and no generated repository (variables.bzl).
        tree = ast.parse(self.helper.read_text(encoding='utf-8'))
        loads = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'load']
        self.assertEqual(loads, [])


# Every source that branches on SG_LITE is compiled with the define. Without -DSG_LITE `#if !SG_LITE` is true: code that
# imports no excluded module compiles back into a lite binary and the build still succeeds (the kept deleted messages
# live in TelegramCore, Postbox and TelegramUI, the recording tap in TgVoipWebrtc). The rule is the mechanism's, so it is
# held here for every area and every language, whichever area tests come and go.
DEFINE_SOURCE_ROOTS = ('Swiftgram', 'submodules', 'Telegram')
# The vendored watch app snapshot is built by xcodebuild, not by these BUILD files (CLAUDE.md, "Embedded watch app").
DEFINE_SKIPPED_PREFIXES = ('Telegram/WatchApp/',)
SWIFT_SOURCE_SUFFIXES = ('.swift',)
C_FAMILY_SOURCE_SUFFIXES = ('.h', '.hh', '.hpp', '.c', '.cc', '.cpp', '.m', '.mm')
# The rules that compile a source, with the attributes that can list one.
COMPILING_RULES = {
    'swift_library': ('srcs',),
    'objc_library': ('srcs', 'non_arc_srcs', 'hdrs', 'textual_hdrs'),
    'cc_library': ('srcs', 'hdrs', 'textual_hdrs'),
}
LITE_DIRECTIVE = re.compile(r'^[ \t]*#[ \t]*(?:if|ifdef|ifndef|elif|elseif)\b[^\n]*\bSG_LITE\b', re.MULTILINE)


def blank_comments_and_literals(text, swift):
    """`text` with its comments and its string and character literals blanked, line breaks kept, so that a directive
    in a comment or in a string does not count. Swift block comments nest and Swift has multi-line strings; C has
    character literals instead."""
    out = []
    i, n, depth = 0, len(text), 0
    while i < n:
        if depth:
            if swift and text.startswith('/*', i):
                depth, i = depth + 1, i + 2
                out.append('  ')
            elif text.startswith('*/', i):
                depth, i = depth - 1, i + 2
                out.append('  ')
            else:
                out.append('\n' if text[i] == '\n' else ' ')
                i += 1
        elif text.startswith('//', i):
            end = text.find('\n', i)
            end = n if end < 0 else end
            out.append(' ' * (end - i))
            i = end
        elif text.startswith('/*', i):
            depth, i = 1, i + 2
            out.append('  ')
        elif swift and text.startswith('"""', i):
            end = text.find('"""', i + 3)
            end = n if end < 0 else end + 3
            out.append(re.sub(r'[^\n]', ' ', text[i:end]))
            i = end
        elif text[i] == '"' or (not swift and text[i] == "'"):
            j = i + 1
            while j < n and text[j] != text[i] and text[j] != '\n':
                j += 2 if text[j] == '\\' else 1
            end = j + 1 if j < n and text[j] == text[i] else min(j, n)
            out.append(re.sub(r'[^\n]', ' ', text[i:end]))
            i = end
        else:
            out.append(text[i])
            i += 1
    return ''.join(out)


def branches_on_lite(path):
    """Whether a source has a conditional directive on SG_LITE: `#if` / `#elseif` in Swift; `#if`, `#ifdef`, `#ifndef`
    and `#elif` in C, a continued directive line included."""
    data = path.read_bytes()
    if b'SG_LITE' not in data:
        return False
    swift = path.suffix in SWIFT_SOURCE_SUFFIXES
    code = blank_comments_and_literals(data.decode('utf-8', errors='replace'), swift)
    if not swift:
        code = code.replace('\\\n', '  ')
    return LITE_DIRECTIVE.search(code) is not None


def walk_tree(root, names=None, suffixes=None):
    """The files under DEFINE_SOURCE_ROOTS (no .git, no DEFINE_SKIPPED_PREFIXES) with one of `names` or `suffixes`."""
    for top in DEFINE_SOURCE_ROOTS:
        for directory, subdirectories, files in os.walk(root / top):
            prefix = Path(directory).relative_to(root).as_posix() + '/'
            subdirectories[:] = sorted(name for name in subdirectories
                                       if name != '.git' and not (prefix + name + '/').startswith(DEFINE_SKIPPED_PREFIXES))
            for name in sorted(files):
                if (names is not None and name in names) or (suffixes is not None and name.endswith(suffixes)):
                    yield Path(directory) / name


def call_name(node):
    return node.func.id if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) else None


def keyword_node(call, name):
    for item in call.keywords:
        if item.arg == name:
            return item.value
    return None


def module_values(tree):
    """{name: value node} of a BUILD file's module-level assignments (the last one wins, as in Bazel), and of the names
    a comprehension binds (SGCustomerSync declares its libraries in one)."""
    values = {}
    for statement in tree.body:
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name):
            values[statement.targets[0].id] = statement.value
    for node in ast.walk(tree):
        if isinstance(node, ast.comprehension) and isinstance(node.target, ast.Name):
            values.setdefault(node.target.id, node.iter)
    return values


def expanded(node, values, seen=frozenset()):
    """Every node of an expression, a module-level name followed into its value."""
    if node is None:
        return []
    found = []
    for child in ast.walk(node):
        found.append(child)
        if isinstance(child, ast.Name) and child.id in values and child.id not in seen:
            found.extend(expanded(values[child.id], values, seen | {child.id}))
    return found


def bazel_glob(pattern):
    """A regex that matches a package-relative path the way glob([pattern]) does."""
    out, i = '', 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out, i = out + '(?:.*/)?', i + 3
        elif pattern.startswith('**', i):
            out, i = out + '.*', i + 2
        elif pattern[i] == '*':
            out, i = out + '[^/]*', i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + r'\Z')


def lists_source(node, values, labels, in_package=None):
    """Whether an attribute value lists a source: one of `labels`, or (for its own package, `in_package` given) a glob
    that matches it. A string inside a glob is a pattern, never a label, so an `exclude` entry lists nothing."""
    nodes = expanded(node, values)
    in_globs = set()
    for item in nodes:
        if call_name(item) != 'glob' or not item.args:
            continue
        in_globs.update(id(child) for child in ast.walk(item))
        patterns = [child.value for child in expanded(item.args[0], values)
                    if isinstance(child, ast.Constant) and isinstance(child.value, str)]
        excluded = [child.value for child in expanded(keyword_node(item, 'exclude'), values)
                    if isinstance(child, ast.Constant) and isinstance(child.value, str)]
        if in_package is not None and any(bazel_glob(p).match(in_package) for p in patterns) \
                and not any(bazel_glob(p).match(in_package) for p in excluded):
            return True
    return any(isinstance(item, ast.Constant) and item.value in labels and id(item) not in in_globs for item in nodes)


def package_of(root, path):
    """(package directory, its BUILD file) of a source: the nearest directory above it with a BUILD file."""
    directory = path.parent
    while True:
        for name in ('BUILD', 'BUILD.bazel'):
            if (directory / name).is_file():
                return directory, directory / name
        if directory == root or directory == directory.parent:
            return None, None
        directory = directory.parent


def takes_lite_define(call, values):
    """Whether a rule's copts hold SG_LITE_COPTS, or a select on the lite setting that yields -DSG_LITE."""
    for node in expanded(keyword_node(call, 'copts'), values):
        if isinstance(node, ast.Name) and node.id == 'SG_LITE_COPTS':
            return True
        if call_name(node) == 'select' and node.args and isinstance(node.args[0], ast.Dict):
            for key, value in zip(node.args[0].keys, node.args[0].values):
                lite_key = (isinstance(key, ast.Name) and key.id == 'ZENLYGRAM_LITE_SETTING') or (
                    isinstance(key, ast.Constant) and key.value in (LITE_SETTING, ':zenlygramLiteSetting'))
                if lite_key and any(isinstance(item, ast.Constant) and item.value == '-DSG_LITE' for item in expanded(value, values)):
                    return True
    return False


def lite_define_report(root):
    """(sources walked, sources that branch on SG_LITE, failures): every library that compiles a source that branches on
    SG_LITE must take the define. A library compiles a source when its package lists it (directly or through one of
    the package's filegroups) or when another package lists the file's or such a filegroup's label (SGChatLockUI's
    sources are compiled into TelegramUI)."""
    builds = {path: path.read_text(encoding='utf-8') for path in walk_tree(root, names=('BUILD', 'BUILD.bazel'))}
    parsed = {}

    def tree_of(build):
        if build not in parsed:
            tree = ast.parse(builds[build] if build in builds else build.read_text(encoding='utf-8'), filename=str(build))
            parsed[build] = (tree, module_values(tree))
        return parsed[build]

    walked, branching, failures = 0, [], []
    for source in walk_tree(root, suffixes=SWIFT_SOURCE_SUFFIXES + C_FAMILY_SOURCE_SUFFIXES):
        walked += 1
        if not branches_on_lite(source):
            continue
        branching.append(source)
        name = source.relative_to(root).as_posix()
        directory, build = package_of(root, source)
        compiling = []
        if build is not None:
            in_package = source.relative_to(directory).as_posix()
            package = '//' + directory.relative_to(root).as_posix()
            tree, values = tree_of(build)
            groups = [keyword_node(group, 'name').value for group in ast.walk(tree) if call_name(group) == 'filegroup'
                      and isinstance(keyword_node(group, 'name'), ast.Constant)
                      and lists_source(keyword_node(group, 'srcs'), values, {in_package, ':' + in_package}, in_package)]
            absolute = {package + ':' + in_package} | {package + ':' + group for group in groups} | (
                {package} if directory.name in groups else set())
            local = {in_package, ':' + in_package} | {':' + group for group in groups} | absolute
            owners = [(build, local, in_package)] + [(other, absolute, None) for other, text in builds.items()
                                                     if other != build and any(label in text for label in absolute)]
            for owner, labels, own_path in owners:
                owner_tree, owner_values = tree_of(owner)
                for call in ast.walk(owner_tree):
                    attributes = COMPILING_RULES.get(call_name(call), ())
                    if any(lists_source(keyword_node(call, attribute), owner_values, labels, own_path) for attribute in attributes):
                        compiling.append((owner, call, owner_values))
        if not compiling:
            failures.append('{} branches on SG_LITE, but no swift_library, objc_library or cc_library compiles it'.format(name))
        for owner, call, owner_values in compiling:
            if not takes_lite_define(call, owner_values):
                rule = keyword_node(call, 'name')
                failures.append('{} branches on SG_LITE, but {}:{} compiles it without SG_LITE_COPTS'.format(
                    name, owner.relative_to(root).as_posix(), rule.value if isinstance(rule, ast.Constant) else '?'))
    return walked, branching, failures


class LiteDefineCoverageTests(unittest.TestCase):
    """Every library that compiles a source that branches on SG_LITE takes the define: SG_LITE_COPTS, or a select on
    ZENLYGRAM_LITE_SETTING that yields -DSG_LITE. Swift and C-family sources alike, a test library like any other."""

    def test_every_library_that_compiles_a_lite_branch_takes_the_define(self):
        walked, _, failures = lite_define_report(ROOT)
        self.assertGreater(walked, 1000, 'the walk did not reach the sources')
        self.assertEqual(failures, [], '\n' + '\n'.join(failures))

    def report(self, files):
        directory = tempfile.TemporaryDirectory(prefix='lite-define-test-')
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        for name, text in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text).lstrip('\n'), encoding='utf-8')
        _, branching, failures = lite_define_report(root)
        return [path.relative_to(root).as_posix() for path in branching], failures

    def swift_package(self, copts, source='let opener = "/* not a comment"\n#if !SG_LITE\nlet excluded = true\n#endif\n'):
        # A "/*" in a string opens no comment, so the directive after it counts. Sources/Skipped.swift branches too,
        # but the glob leaves it out: no library compiles it.
        return {
            'Swiftgram/SGArea/BUILD': textwrap.dedent('''
                load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "ZENLYGRAM_LITE_SETTING")
                swift_library(
                    name = "SGArea",
                    srcs = glob(["Sources/**/*.swift"], exclude = ["Sources/Skipped.swift"]),
                    copts = {},
                )
            ''').format(copts),
            'Swiftgram/SGArea/Sources/Area.swift': source,
            'Swiftgram/SGArea/Sources/Skipped.swift': '#if !SG_LITE\n#endif\n',
        }

    def test_a_library_without_the_define_fails(self):
        for copts in ('["-warnings-as-errors"]', '["-warnings-as-errors"] + SG_PAYMENTS_COPTS',
                      'select({"//Telegram:paymentsSetting": ["-DSG_LITE"], "//conditions:default": []})',
                      'select({ZENLYGRAM_LITE_SETTING: ["-DSG_PAYMENTS"], "//conditions:default": []})'):
            with self.subTest(copts=copts):
                branching, failures = self.report(self.swift_package(copts))
                self.assertEqual(branching, ['Swiftgram/SGArea/Sources/Area.swift', 'Swiftgram/SGArea/Sources/Skipped.swift'])
                self.assertEqual(failures, ['Swiftgram/SGArea/Sources/Area.swift branches on SG_LITE, but '
                                            'Swiftgram/SGArea/BUILD:SGArea compiles it without SG_LITE_COPTS',
                                            'Swiftgram/SGArea/Sources/Skipped.swift branches on SG_LITE, but no '
                                            'swift_library, objc_library or cc_library compiles it'])

    def test_the_helper_or_a_select_on_the_lite_setting_passes(self):
        for copts in ('["-warnings-as-errors"] + SG_LITE_COPTS', 'FLAGS',
                      'select({ZENLYGRAM_LITE_SETTING: ["-DSG_LITE"], "//conditions:default": []})',
                      'select({"//Telegram:zenlygramLiteSetting": ["-DSG_LITE"], "//conditions:default": []})'):
            with self.subTest(copts=copts):
                files = self.swift_package(copts)
                files['Swiftgram/SGArea/BUILD'] += 'FLAGS = ["-warnings-as-errors"] + SG_LITE_COPTS\n'
                files['Swiftgram/SGArea/Sources/Skipped.swift'] = '// #if !SG_LITE\n'
                self.assertEqual(self.report(files), (['Swiftgram/SGArea/Sources/Area.swift'], []))

    def test_objective_c_sources_and_headers_count(self):
        build = '''
            objc_library(
                name = "Tap",
                srcs = glob(["Sources/**/*.mm"]),
                hdrs = glob(["PublicHeaders/**/*.h"]),
                copts = ["-w"]{},
            )
        '''
        files = {
            # A character literal that holds a quote does not open a string, so the "/*" after it opens no comment.
            'submodules/Tap/Sources/Tap.mm': 'static char quote = \'"\'; static const char *open = "/*";\n'
                                             '#ifndef SG_LITE\nstatic int tap;\n#endif\n',
            'submodules/Tap/PublicHeaders/Tap/Tap.h': '#if defined(FOO) \\\n    || !defined(SG_LITE)\n@class Tap;\n#endif\n',
            'submodules/Tap/Sources/Plain.mm': '/* #ifndef SG_LITE */\n// #ifdef SG_LITE\nstatic int plain;\n',
        }
        branching, failures = self.report(dict(files, **{'submodules/Tap/BUILD': build.format('')}))
        self.assertEqual(branching, ['submodules/Tap/PublicHeaders/Tap/Tap.h', 'submodules/Tap/Sources/Tap.mm'])
        self.assertEqual(len(failures), 2)
        self.assertTrue(all('submodules/Tap/BUILD:Tap compiles it without SG_LITE_COPTS' in failure for failure in failures))
        self.assertEqual(self.report(dict(files, **{'submodules/Tap/BUILD': build.format(' + SG_LITE_COPTS')}))[1], [])

    def test_a_test_library_takes_the_define_like_its_module(self):
        files = self.swift_package('SG_LITE_COPTS')
        files['Swiftgram/SGArea/Tests/BUILD'] = '''
            swift_library(
                name = "SGAreaTests",
                srcs = glob(["*.swift"]),
                copts = [],
            )
        '''
        files['Swiftgram/SGArea/Tests/AreaTests.swift'] = '#if SG_LITE\nlet lite = true\n#endif\n'
        failures = self.report(files)[1]
        self.assertIn('Swiftgram/SGArea/Tests/AreaTests.swift branches on SG_LITE, but '
                      'Swiftgram/SGArea/Tests/BUILD:SGAreaTests compiles it without SG_LITE_COPTS', failures)
        self.assertFalse(any('Sources/Area.swift' in failure for failure in failures))

    def test_a_filegroup_compiled_into_another_package_needs_the_define_there(self):
        files = {
            'Swiftgram/SGGlue/BUILD': 'filegroup(\n    name = "SGGlue",\n    srcs = glob(["Sources/*.swift"]),\n)\n',
            'Swiftgram/SGGlue/Sources/Glue.swift': '#if !SG_LITE\nlet glue = 1\n#endif\n',
            'submodules/App/BUILD': '''
                sgsrcs = ["//Swiftgram/SGGlue:SGGlue"]
                swift_library(
                    name = "App",
                    srcs = glob(["Sources/**/*.swift"]) + sgsrcs,
                    copts = []{},
                )
            ''',
        }
        build = files['submodules/App/BUILD']
        failures = self.report(dict(files, **{'submodules/App/BUILD': build.format('')}))[1]
        self.assertEqual(failures, ['Swiftgram/SGGlue/Sources/Glue.swift branches on SG_LITE, but '
                                    'submodules/App/BUILD:App compiles it without SG_LITE_COPTS'])
        self.assertEqual(self.report(dict(files, **{'submodules/App/BUILD': build.format(' + SG_LITE_COPTS')}))[1], [])

    def test_comments_strings_and_the_watch_app_do_not_count(self):
        source = '''
            // #if SG_LITE
            /* outer /* nested */
            #if !SG_LITE
            */
            let block = """
            #if SG_LITE
            """
            let lite = SG_LITE_COPTS
        '''
        files = self.swift_package('[]', source=source)
        files['Swiftgram/SGArea/Sources/Skipped.swift'] = '/* #if SG_LITE */\n'
        files['Telegram/WatchApp/Sources/Watch.swift'] = '#if SG_LITE\n#endif\n'
        self.assertEqual(self.report(files), ([], []))


class LiteEmbeddedConfigurationTests(unittest.TestCase):
    """What Make.py embeds into a lite build (docs/lite.md, "Zenlygram's server"): `privacy_policy_url` alone, the one
    key a lite SGConfig decodes; ipa_check.py --lite fails on a binary that carries another (LITE_SERVER_CONFIG_KEYS)."""

    # The App Store template's shape (build-system/zenlygram-appstore.json), with every other key SGConfig knows.
    full = {
        'api_url': 'https://zenlygram.org',
        'privacy_policy_url': 'https://zenlygram.org/privacy-policy.html',
        'bot_username': 'ZenlygramLinkBot',
        'public_key': 'AAAA',
        'entitlement_keys': {'k2026a': 'AAAA'},
        'public_policy_url': 'https://zenlygram.org/v1/monetization',
        'public_policy_keys': {'k2026a': 'AAAA'},
        'iaps': [],
        'apple_backend_enabled': False,
        'consent_mode': 'optional',
        'consent_operator': {'name': 'n', 'stir': 's', 'responsible_person': 'r', 'contact_email': 'e'},
        'tasks_wire': 4,
        'lenta_iaps': ['org.zenlygram.ios.lenta.plus.monthly'],
    }

    def compact(self, value):
        return json.dumps(value, separators=(',', ':'), ensure_ascii=False)

    def test_a_lite_build_embeds_the_privacy_policy_alone(self):
        for without_purchase_code in (False, True):
            with self.subTest(without_purchase_code=without_purchase_code):
                embedded = BuildConfiguration.sg_config_for_build(self.compact(self.full), False,
                                                                  without_purchase_code=without_purchase_code, lite=True)
                self.assertEqual(json.loads(embedded), {'privacy_policy_url': self.full['privacy_policy_url']})
                for key in self.full:
                    if key != 'privacy_policy_url':
                        self.assertNotIn('"{}"'.format(key), embedded)

    def test_without_a_privacy_policy_a_lite_build_embeds_an_empty_object(self):
        held = dict(self.full)
        del held['privacy_policy_url']
        self.assertEqual(BuildConfiguration.sg_config_for_build(self.compact(held), False, without_purchase_code=True, lite=True), '{}')
        self.assertEqual(BuildConfiguration.sg_config_for_build('', False, without_purchase_code=True, lite=True), '')

    def test_a_full_build_is_unchanged(self):
        compact = self.compact(dict(self.full, lenta_iaps=None))
        self.assertEqual(BuildConfiguration.sg_config_for_build(compact, True), compact)
        self.assertEqual(BuildConfiguration.sg_config_for_build(compact, True, lite=False), compact)

    def test_the_lite_keys_are_the_ones_a_lite_sgconfig_decodes(self):
        source = (ROOT / 'Swiftgram' / 'SGConfig' / 'Sources' / 'File.swift').read_text(encoding='utf-8')
        lite = source[source.index('#if SG_LITE'):source.index('#else')]
        cases = re.findall(r'^\s*case\s+([A-Za-z_][A-Za-z0-9_]*)', lite, re.MULTILINE)
        snake = sorted(re.sub(r'([A-Z])', lambda match: '_' + match.group(1).lower(), case) for case in cases)
        self.assertEqual(snake, sorted(BuildConfiguration.LITE_SG_CONFIG_KEYS))

    def test_the_variables_file_of_a_lite_build_holds_the_privacy_policy_alone(self):
        build_configuration = configuration(self.full)
        for name in ('bundle_id', 'api_id', 'api_hash', 'team_id', 'app_center_id', 'appstore_id', 'app_specific_url_scheme', 'premium_iap_product_id'):
            setattr(build_configuration, name, 'x')
        build_configuration.is_internal_build = False
        build_configuration.is_appstore_build = True
        build_configuration.enable_siri = False
        build_configuration.enable_icloud = False
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'variables.bzl')
            for lite, expected in ((True, {'privacy_policy_url': self.full['privacy_policy_url']}), (False, None)):
                with self.subTest(lite=lite):
                    build_configuration.write_to_variables_file(bazel_path='bazel', use_xcode_managed_codesigning=True,
                                                                aps_environment='development', path=path, without_purchase_code=True,
                                                                lite=lite)
                    scope = {}
                    with open(path) as generated:
                        exec(generated.read(), scope)
                    if expected is None:
                        self.assertIn('api_url', json.loads(scope['sg_config']))
                    else:
                        self.assertEqual(json.loads(scope['sg_config']), expected)

    def test_make_passes_the_option_to_the_variables_file(self):
        source = (Path(__file__).resolve().parents[1] / 'Make.py').read_text(encoding='utf-8')
        self.assertEqual(source.count('write_to_variables_file('), 1)
        self.assertIn("lite=bool(getattr(arguments, 'zenlygramLite', False)))", source)

    # What resolve_configuration writes for the App Store shape above: a build that sells nothing without Lenta loses
    # the purchase pair and `lenta_iaps`, and its `public_policy_url` keeps the origin alone. Pinned byte for byte.
    FULL_BUILD_SG_CONFIG = (
        '{"api_url":"https://zenlygram.org","privacy_policy_url":"https://zenlygram.org/privacy-policy.html",'
        '"bot_username":"ZenlygramLinkBot","public_key":"AAAA","entitlement_keys":{"k2026a":"AAAA"},'
        '"public_policy_url":"https://zenlygram.org","public_policy_keys":{"k2026a":"AAAA"},"consent_mode":"optional",'
        '"consent_operator":{"name":"n","stir":"s","responsible_person":"r","contact_email":"e"},"tasks_wire":4}'
    )
    LITE_BUILD_SG_CONFIG = '{"privacy_policy_url":"https://zenlygram.org/privacy-policy.html"}'
    CODESIGNING = Make.ResolvedCodesigningData(aps_environment='development', use_xcode_managed_codesigning=True)

    def variables_configuration(self, sg_config):
        # Every field write_to_variables_file reads; not an App Store build, so resolve_configuration asks for no
        # distribution profiles.
        build_configuration = configuration(sg_config)
        for name in ('bundle_id', 'api_id', 'api_hash', 'team_id', 'app_center_id', 'appstore_id', 'app_specific_url_scheme', 'premium_iap_product_id'):
            setattr(build_configuration, name, 'x')
        build_configuration.is_internal_build = False
        build_configuration.enable_siri = False
        build_configuration.enable_icloud = False
        return build_configuration

    def written_variables(self, run, build_configuration):
        """(variables.bzl as written, its sg_config) after `run(directory)`, with resolve_configuration's configuration
        loader and codesigning step substituted."""
        with tempfile.TemporaryDirectory(prefix='lite-configuration-test-') as directory:
            with mock.patch.object(Make, 'build_configuration_from_json', return_value=build_configuration), \
                    mock.patch.object(Make, 'resolve_codesigning', return_value=self.CODESIGNING):
                run(directory)
            text = (Path(directory) / 'build-input' / 'configuration-repository' / 'variables.bzl').read_text(encoding='utf-8')
        scope = {}
        exec(text, scope)
        return text, scope['sg_config']

    def resolved(self, build_configuration, **options):
        arguments = SimpleNamespace(configurationPath='synthetic.json', xcodeManagedCodesigning=False, **options)
        return self.written_variables(lambda directory: Make.resolve_configuration(
            base_path=directory, bazel_command_line=SimpleNamespace(bazel='synthetic-bazel'), arguments=arguments,
            additional_codesigning_output_path=None), build_configuration)

    def commanded(self, command, arguments, build_configuration):
        """What Make.build / Make.test write: BazelCommandLine is recorded, resolve_configuration runs for real in the
        temporary directory instead of the working directory."""
        resolve = Make.resolve_configuration

        def run(directory):
            def command_line(**options):
                line = FakeBazelCommandLine(**options)
                line.bazel = options['bazel']
                return line

            def resolve_in_directory(**options):
                return resolve(**dict(options, base_path=directory))

            with mock.patch.object(Make, 'BazelCommandLine', side_effect=command_line), \
                    mock.patch.object(Make, 'resolve_configuration', side_effect=resolve_in_directory):
                command(bazel='synthetic-bazel', arguments=arguments)

        return self.written_variables(run, build_configuration)

    def test_a_lite_resolve_writes_the_privacy_policy_alone(self):
        for options in ({'zenlygramLite': True}, {'zenlygramLite': True, 'enableLenta': False, 'enablePayments': False}):
            with self.subTest(options=options):
                _, sg_config = self.resolved(self.variables_configuration(self.full), **options)
                self.assertEqual(sg_config, self.LITE_BUILD_SG_CONFIG)

    def test_a_full_resolve_writes_what_it_wrote_before(self):
        build_configuration = self.variables_configuration(self.full)
        before, sg_config = self.resolved(build_configuration)
        self.assertEqual(sg_config, self.FULL_BUILD_SG_CONFIG)
        self.assertEqual(self.resolved(build_configuration, zenlygramLite=False)[0], before)
        # The variables file the call without the lite argument (the one before the lite build existed) writes.
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'variables.bzl')
            build_configuration.write_to_variables_file(bazel_path='synthetic-bazel', use_xcode_managed_codesigning=True,
                                                        aps_environment='development', path=path, minimum_os_version='13.0',
                                                        enable_lenta=False, without_purchase_code=True)
            with open(path, encoding='utf-8') as written:
                self.assertEqual(written.read(), before)
        # A configuration that needs no change is embedded as it is.
        unchanged = self.variables_configuration({'api_url': 'https://zenlygram.org', 'privacy_policy_url': 'https://zenlygram.org/p'})
        self.assertEqual(self.resolved(unchanged, zenlygramLite=False)[1], unchanged.sg_config)

    def test_the_build_and_test_commands_embed_alike(self):
        for command, arguments in ((Make.build, build_arguments), (Make.test, arguments_for_test_command)):
            for lite, expected in ((True, self.LITE_BUILD_SG_CONFIG), (False, self.FULL_BUILD_SG_CONFIG)):
                with self.subTest(command=command.__name__, lite=lite):
                    _, sg_config = self.commanded(command, arguments(zenlygramLite=lite, configurationPath='synthetic.json',
                                                                     xcodeManagedCodesigning=False),
                                                  self.variables_configuration(self.full))
                    self.assertEqual(sg_config, expected)


# The published source tree (the public-source recipe) carries the Swiftgram base's CLAUDE.md and docs/ui-testing.md
# and leaves docs/lenta.md out; its root has UPSTREAM-CHANGES.txt, which the private tree never has. The tests that
# read those private documents hold the private tree only.
PUBLISHED_TREE = (ROOT / 'UPSTREAM-CHANGES.txt').exists()
PUBLISHED_TREE_REASON = 'the published tree carries the Swiftgram base documents (UPSTREAM-CHANGES.txt)'


class LiteDocumentationTests(unittest.TestCase):
    def test_the_docs_name_the_flag_the_option_the_helper_and_the_gate(self):
        text = (ROOT / 'docs' / 'lite.md').read_text(encoding='utf-8')
        for expected in ('//Telegram:zenlygramLite', '--zenlygramLite', '//Telegram:zenlygram_lite.bzl', 'SG_LITE_COPTS',
                         'sg_unless_lite', 'sg_lite_only', '#if !SG_LITE', 'ipa_check.py', '--lite'):
            with self.subTest(expected=expected):
                self.assertTrue(expected in text, 'docs/lite.md does not name ' + expected)

    @unittest.skipIf(PUBLISHED_TREE, PUBLISHED_TREE_REASON)
    def test_claude_md_points_at_the_docs(self):
        text = (ROOT / 'CLAUDE.md').read_text(encoding='utf-8')
        for expected in ('(docs/lite.md)', '--zenlygramLite', '//Telegram:zenlygram_lite.bzl'):
            with self.subTest(expected=expected):
                self.assertTrue(expected in text, 'CLAUDE.md does not name ' + expected)

    def test_the_docs_name_what_leaves_besides_code(self):
        # docs/lite.md, "Taking an area out": the carriers that put an area into the IPA whatever its Swift guards do.
        text = (ROOT / 'docs' / 'lite.md').read_text(encoding='utf-8')
        for expected in ('LITE_SG_CONFIG_KEYS', 'LITE_SERVER_CONFIG_KEYS', 'Telegram/LitePrivacy/', 'APP_PRIVACY_LABEL_LITE',
                         'plist_fragment', 'WidgetExtensionLib', 'IntentsExtensionLib'):
            with self.subTest(expected=expected):
                self.assertTrue(expected in text, 'docs/lite.md does not name ' + expected)


# The documents outside appstore/ that carry the App Store release recipe.
RELEASE_RECIPE_DOCUMENTS = ('CLAUDE.md', 'docs/ui-testing.md', 'docs/lenta.md')


def shell_commands(text):
    """Every command of a Markdown text's ```sh / ```bash blocks, continued lines joined."""
    commands = []
    for block in re.findall(r'^```(?:sh|bash)\n(.*?)^```', text, re.DOTALL | re.MULTILINE):
        commands.extend(line.strip() for line in block.replace('\\\n', ' ').split('\n') if line.strip())
    return commands


@unittest.skipIf(PUBLISHED_TREE, PUBLISHED_TREE_REASON)
class LiteReleaseRecipeTests(unittest.TestCase):
    """The first App Store release is a lite build (docs/lite.md): every documented App Store build passes
    --zenlygramLite (never --enableLenta) and its IPA is checked with ipa_check.py --lite. A recipe without them builds
    and passes the full app, which Apple rejected under Guideline 5.6."""

    def test_the_app_store_recipe_builds_lite_and_checks_with_lite(self):
        for name in RELEASE_RECIPE_DOCUMENTS:
            commands = shell_commands((ROOT / name).read_text(encoding='utf-8'))
            builds = [command for command in commands
                      if 'Make.py' in command and ' build ' in command and 'release_arm64' in command]
            checks = [command.split('#')[0] for command in commands if 'ipa_check.py' in command]
            with self.subTest(document=name):
                self.assertEqual(len(builds), 1, '{} should hold one App Store build recipe, not {}'.format(name, len(builds)))
                self.assertIn('build-system/zenlygram-appstore', builds[0])
                self.assertIn(' --zenlygramLite ', builds[0] + ' ')
                self.assertNotIn('--enableLenta', builds[0])
                self.assertEqual(len(checks), 1, '{} should hold one ipa_check.py step, not {}'.format(name, len(checks)))
                self.assertIn(' --lite ', checks[0] + ' ')


if __name__ == '__main__':
    unittest.main()
