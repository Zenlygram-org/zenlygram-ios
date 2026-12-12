"""The Secret Vault's lite boundary (docs/lite.md, "Secret Vault"): a lite build links no SGSecretVault, no source it
compiles imports the module or names one of its declarations, and every source that branches on SG_LITE is compiled
with the define (without it, `#if !SG_LITE` is always true and the vault's call sites would compile back in).

Two checks hold what the vault leaves to areas that may come back to a lite build before it: a lite build with Chat
Lock does the Chat Lock work of the vault's coordinator outside the vault's guard, and no SGLocalizable value a lite
build ships names the vault (the link screen's copy names it under keys of Zenlygram's server).

Run from the repository root:
    python3 -B -m unittest discover -s build-system/Make/tests -p test_lite_secret_vault.py -v

BUILD files are read as Starlark through Python's parser. A Swift source is read the way a lite build's compiler
sees it: SG_LITE is on, SG_PAYMENTS and SG_LENTA are off (Make.py never combines them with --zenlygramLite),
SG_APP_UPDATE_DEBUG_OVERRIDE is off (Swiftgram/SGAppUpdate/BUILD's config_settings require the lite flag off; checked by
test_lite_server.py), and every other condition keeps all of its branches.
"""

import ast
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[3]
VAULT_PACKAGE = 'Swiftgram/SGSecretVault'
VAULT_LABEL = '//' + VAULT_PACKAGE + ':SGSecretVault'
SOURCE_ROOTS = ('submodules', 'Swiftgram', 'Telegram')
# The vault module's own sources and the vendored watch app snapshot are not compiled by the app's lite boundary.
SKIPPED_PREFIXES = (VAULT_PACKAGE + '/', 'Telegram/WatchApp/')
LITE_DEFINES = {'SG_LITE': True, 'SG_PAYMENTS': False, 'SG_LENTA': False, 'SG_APP_UPDATE_DEBUG_OVERRIDE': False}
DIRECTIVE = re.compile(r'^\s*#(if|elseif|else|endif)\b(.*)$')
IDENTIFIER = re.compile(r'^(!?)\s*([A-Za-z_][A-Za-z0-9_]*)$')
IMPORT = re.compile(r'^\s*(?:@[A-Za-z_]+(?:\([^)]*\))?\s+)*(?:(?:public|internal|package|private|fileprivate)\s+)?'
                    r'import\s+(?:(?:typealias|struct|class|enum|protocol|let|var|func)\s+)?SGSecretVault\b')

# The vault's coordinator (`SGSecretVaultCoordinator`, whole-file `#if !SG_LITE`) is the only code that does this work
# for Chat Lock (docs/lite.md, "Secret Vault", "Left inside Chat Lock's code"). A lite build without Chat Lock needs none
# of it. A lite build with Chat Lock (Chat Lock back before the vault) does all of it outside the vault's guard, or its
# locked chats keep their previews in Notification Center and in Siri / share-sheet suggestions, a locked basic group
# loses its lock once it is upgraded and the protection store never migrates: (what, patterns one source matches all of).
COORDINATOR = 'Swiftgram/SGChatLockUI/Sources/SecretVaultTelegramUIIntegration.swift'
CHAT_LOCK_CODE = re.compile(r'\bChatPincodeManager\b')
COORDINATOR_CHAT_LOCK_WORK = (
    ("a newly locked chat's donations", (re.compile(r'\bChatPincodeManager\.lockedPeersDidChangeNotification\b'),
                                         re.compile(r'\bdeleteSendMessageIntents\(peerId:'))),
    ("the lock of a basic group upgraded to a supergroup", (re.compile(r'\.copyLock\(from:'),)),
    ('the protection store migrations M1 / M3', (re.compile(r'\.runMainAppMigrations\(\)'),)),
    ('the protection flags (M2)', (re.compile(r'\.reconcileProtectionFlags\(\)'),)),
    ('the biometric baselines', (re.compile(r'\.prepareBiometricBaselinesIfNeeded\(\)'),)),
)
# Copy of another area that names the vault (docs/lite.md, "Secret Vault", "Strings"): the link screen's intro and unlink
# confirmation. A lite build ships neither while the vault is out; today both leave with the server area's
# `LinkAccount.` keys. Their ru and uz texts call the vault "Хранилище" / "Xazina" and its chats "скрытые" / "yashirin",
# which no text of the lite gate matches, so they are held here by key.
OTHER_AREAS_VAULT_COPY = ('LinkAccount.Intro.Free', 'LinkAccount.Unlink.Text.Free')
# The vault's name in the three languages its copy is written in: en "vault", uz "seyf" or "xazina", ru "секретн…
# хранилищ…" (a bare "хранилище" also means storage, so the ru name is matched with its adjective).
VAULT_WORDS = (
    ('en', re.compile(r'vault', re.IGNORECASE)),
    ('uz', re.compile(r'seyf|xazina', re.IGNORECASE)),
    ('ru', re.compile(r'секретн\w*\s+хранилищ', re.IGNORECASE)),
)
STRINGS_TABLES = 'Swiftgram/SGStrings/Strings'
# The lists the lite genrule filters SGLocalizable with (Swiftgram/SGStrings/BUILD, `SGLocalizableLite_<lang>`).
STRING_FILTER_LISTS = ('Swiftgram/SGStrings/lite-excluded-keys.txt', 'Swiftgram/SGStrings/payments-only-keys.txt')
STRINGS_KEY_LINE = re.compile(r'^\s*"((?:[^"\\]|\\.)+)"\s*=')
STRINGS_ENTRY = re.compile(r'^\s*"((?:[^"\\]|\\.)+)"\s*=\s*"((?:[^"\\]|\\.)*)"\s*;')


def relative(path):
    return path.relative_to(ROOT).as_posix()


def swift_sources():
    for top in SOURCE_ROOTS:
        for path in sorted((ROOT / top).rglob('*.swift')):
            name = relative(path)
            if not name.startswith(SKIPPED_PREFIXES):
                yield path


def vault_public_names():
    """The top-level public types and notification names SGSecretVault declares."""
    names = set()
    for path in sorted((ROOT / VAULT_PACKAGE / 'Sources').rglob('*.swift')):
        text = path.read_text(encoding='utf-8')
        names.update(re.findall(r'^public\s+(?:final\s+)?(?:class|struct|enum|protocol|typealias|actor)\s+([A-Za-z_][A-Za-z0-9_]*)',
                                text, re.MULTILINE))
        names.update(re.findall(r'static\s+let\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*Notification\.Name\(', text))
    return names


def strip_comments(text):
    """The source with every comment blanked (line breaks kept), string literals copied as they are."""
    out = []
    i, n, depth = 0, len(text), 0
    while i < n:
        if depth:
            if text.startswith('/*', i):
                depth += 1
                out.append('  ')
                i += 2
            elif text.startswith('*/', i):
                depth -= 1
                out.append('  ')
                i += 2
            else:
                out.append('\n' if text[i] == '\n' else ' ')
                i += 1
            continue
        if text.startswith('//', i):
            end = text.find('\n', i)
            end = n if end < 0 else end
            out.append(' ' * (end - i))
            i = end
        elif text.startswith('/*', i):
            depth = 1
            out.append('  ')
            i += 2
        elif text.startswith('"""', i):
            end = text.find('"""', i + 3)
            end = n if end < 0 else end + 3
            out.append(text[i:end])
            i = end
        elif text[i] == '"':
            j = i + 1
            while j < n and text[j] not in '"\n':
                j += 2 if text[j] == '\\' else 1
            end = min(j + 1, n)
            out.append(text[i:end])
            i = end
        else:
            out.append(text[i])
            i += 1
    return ''.join(out)


def evaluate(condition):
    """True / False for a condition a lite build decides, None for any other one."""
    match = IDENTIFIER.match(condition.strip())
    if not match or match.group(2) not in LITE_DEFINES:
        return None
    value = LITE_DEFINES[match.group(2)]
    return not value if match.group(1) else value


def lite_lines(text):
    """(line number, line) of every code line a lite build compiles, comments blanked."""
    visible = []
    stack = []  # [decided, taken, active]: decided False keeps every branch of the block
    for number, line in enumerate(strip_comments(text).split('\n'), start=1):
        match = DIRECTIVE.match(line)
        if match:
            kind, condition = match.group(1), match.group(2)
            if kind == 'if':
                value = evaluate(condition)
                stack.append([True, bool(value), bool(value)] if value is not None else [False, False, True])
            elif kind == 'elseif' and stack:
                top = stack[-1]
                if not top[0]:
                    top[2] = True
                elif top[1]:
                    top[2] = False
                else:
                    value = evaluate(condition)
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


def parse_build(path):
    return ast.parse(path.read_text(encoding='utf-8'), filename=str(path))


def calls(tree, function):
    return [node for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == function]


def keyword(call, name):
    for item in call.keywords:
        if item.arg == name:
            return item.value
    return None


def assignments(tree):
    """{name: value node} of the module-level assignments, and of the names a comprehension binds (a target declared
    once per source list, e.g. SGCustomerSync's `[swift_library(srcs = sources, ...) for sources in [glob(...)] if
    sources]`: `sources` stands for the iterated list, whose glob `expand` then finds)."""
    values = {}
    for statement in tree.body:
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name):
            values[statement.targets[0].id] = statement.value
    for node in ast.walk(tree):
        if isinstance(node, ast.comprehension) and isinstance(node.target, ast.Name):
            values.setdefault(node.target.id, node.iter)
    return values


def expand(node, values, seen=frozenset()):
    """Every node of an expression, a module-level name replaced by its value."""
    if node is None:
        return []
    found = []
    for child in ast.walk(node):
        found.append(child)
        if isinstance(child, ast.Name) and child.id in values and child.id not in seen:
            found.extend(expand(values[child.id], values, seen | {child.id}))
    return found


def glob_regex(pattern):
    out = ''
    i = 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out += '(?:.*/)?'
            i += 3
        elif pattern.startswith('**', i):
            out += '.*'
            i += 2
        elif pattern[i] == '*':
            out += '[^/]*'
            i += 1
        elif pattern[i] == '?':
            out += '[^/]'
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r'\Z')


def string_list(node):
    if isinstance(node, (ast.List, ast.Tuple)):
        return [item.value for item in node.elts if isinstance(item, ast.Constant) and isinstance(item.value, str)]
    return []


def covers(srcs_nodes, path_in_package):
    """Whether the srcs expression (expanded) names the file: a glob that matches it or the file itself."""
    for node in srcs_nodes:
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'glob' and node.args:
            includes = string_list(node.args[0])
            excludes = string_list(keyword(node, 'exclude'))
            if any(glob_regex(p).match(path_in_package) for p in includes) and not any(
                    glob_regex(p).match(path_in_package) for p in excludes):
                return True
        if isinstance(node, ast.Constant) and node.value == path_in_package:
            return True
    return False


def package_of(path):
    directory = path.parent
    while directory != ROOT:
        for name in ('BUILD', 'BUILD.bazel'):
            if (directory / name).is_file():
                return directory, directory / name
        directory = directory.parent
    raise AssertionError('no BUILD above ' + relative(path))


def takes_the_define(call, values):
    return any(isinstance(node, ast.Name) and node.id == 'SG_LITE_COPTS' for node in expand(keyword(call, 'copts'), values))


def build_files():
    for top in SOURCE_ROOTS:
        for name in ('BUILD', 'BUILD.bazel'):
            for path in sorted((ROOT / top).rglob(name)):
                if not relative(path).startswith('Telegram/WatchApp/'):
                    yield path


def sglocalizable_entries(language):
    """{key: value} of the language's SGLocalizable table, read as the lite genrule copies it (scripts/payments-strings.py
    `filter_file`): `/* */` comments and `//` lines dropped. Every key line must be a whole one-line entry."""
    text = (ROOT / STRINGS_TABLES / (language + '.lproj') / 'SGLocalizable.strings').read_text(encoding='utf-8')
    entries = {}
    for line in re.sub(r'/\*.*?\*/', '', text, flags=re.S).splitlines():
        if line.lstrip().startswith('//') or not STRINGS_KEY_LINE.match(line):
            continue
        entry = STRINGS_ENTRY.match(line)
        if entry is None:
            raise AssertionError('{} {}: not a one-line entry: {}'.format(language, STRINGS_TABLES, line.strip()[:80]))
        entries[entry.group(1)] = entry.group(2)
    return entries


class SecretVaultLiteBoundaryTests(unittest.TestCase):
    def test_the_module_enters_its_dependents_only_through_sg_unless_lite(self):
        dependents = 0
        for path in build_files():
            if relative(path).startswith(VAULT_PACKAGE + '/'):
                continue
            text = path.read_text(encoding='utf-8')
            if VAULT_PACKAGE not in text:
                continue
            dependents += 1
            tree = parse_build(path)
            guarded = set()
            for call in calls(tree, 'sg_unless_lite'):
                guarded.update(id(node) for node in ast.walk(call))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith('//' + VAULT_PACKAGE):
                    with self.subTest(build=relative(path), line=node.lineno):
                        self.assertTrue(id(node) in guarded, relative(path) + ':' + str(node.lineno) + ' names '
                                        + node.value + ' outside sg_unless_lite([...])')
            with self.subTest(build=relative(path)):
                self.assertTrue(any(isinstance(node, ast.Name) and node.id == 'SG_LITE_COPTS' for node in ast.walk(tree)),
                                relative(path) + ' depends on the vault but its sources never see SG_LITE')
        self.assertGreater(dependents, 0)

    def test_no_source_of_a_lite_build_imports_or_names_the_module(self):
        names = vault_public_names()
        self.assertIn('SecretVaultManager', names)
        pattern = re.compile(r'\b(?:' + '|'.join(sorted(map(re.escape, names))) + r')\b')
        failures = []
        for path in swift_sources():
            text = path.read_text(encoding='utf-8', errors='replace')
            if 'SGSecretVault' not in text and not pattern.search(text):
                continue
            for number, line in lite_lines(text):
                if IMPORT.match(line) or pattern.search(line):
                    failures.append('{}:{}: {}'.format(relative(path), number, line.strip()))
        self.assertEqual(failures, [], 'a lite build would compile these lines:\n' + '\n'.join(failures))

    def test_every_source_that_branches_on_lite_is_compiled_with_the_define(self):
        branching = []
        for path in swift_sources():
            text = path.read_text(encoding='utf-8', errors='replace')
            if 'SG_LITE' in text and any(DIRECTIVE.match(line) and re.search(r'\bSG_LITE\b', line)
                                         for line in strip_comments(text).split('\n')):
                branching.append(path)
        self.assertGreater(len(branching), 0)
        parsed = {}

        def tree_of(build):
            if build not in parsed:
                parsed[build] = parse_build(build)
            return parsed[build]

        for path in branching:
            with self.subTest(source=relative(path)):
                directory, build = package_of(path)
                in_package = path.relative_to(directory).as_posix()
                tree = tree_of(build)
                values = assignments(tree)
                compiling = [(build, call) for call in calls(tree, 'swift_library')
                             if covers(expand(keyword(call, 'srcs'), values), in_package)]
                if not compiling:
                    # A filegroup of sources compiled into another package's library (SGChatLockUI -> TelegramUI).
                    package_label = '//' + relative(directory)
                    for group in calls(tree, 'filegroup'):
                        if not covers(expand(keyword(group, 'srcs'), values), in_package):
                            continue
                        label = package_label + ':' + keyword(group, 'name').value
                        for other in build_files():
                            if label not in other.read_text(encoding='utf-8'):
                                continue
                            other_tree = tree_of(other)
                            other_values = assignments(other_tree)
                            for call in calls(other_tree, 'swift_library'):
                                if any(isinstance(node, ast.Constant) and node.value == label
                                       for node in expand(keyword(call, 'srcs'), other_values)):
                                    compiling.append((other, call))
                self.assertTrue(compiling, 'no swift_library compiles ' + relative(path))
                for owner, call in compiling:
                    name = keyword(call, 'name')
                    self.assertTrue(takes_the_define(call, assignments(tree_of(owner))),
                                    '{} branches on SG_LITE but {}:{} has no SG_LITE_COPTS'.format(
                                        relative(path), relative(owner), name.value if name is not None else '?'))


class SecretVaultLeftoversTests(unittest.TestCase):
    """What the vault leaves to areas that may come back to a lite build before it (docs/lite.md, "Secret Vault")."""

    def test_a_lite_build_with_chat_lock_does_the_coordinators_chat_lock_work(self):
        # Imported here: test_lite_server imports this module. Its lite_sources() skips every package no lite build
        # compiles (the Chat Lock modules and glue among them while Chat Lock is out).
        import test_lite_server as server
        full = strip_comments((ROOT / COORDINATOR).read_text(encoding='utf-8'))
        for label, patterns in COORDINATOR_CHAT_LOCK_WORK:
            with self.subTest(coordinator=label):
                self.assertTrue(all(pattern.search(full) for pattern in patterns), COORDINATOR + ' no longer does ' + label
                                + ': update COORDINATOR_CHAT_LOCK_WORK and docs/lite.md')
        tokens = ('ChatPincodeManager', 'deleteSendMessageIntents', 'copyLock', 'runMainAppMigrations',
                  'reconcileProtectionFlags', 'prepareBiometricBaselinesIfNeeded')
        sources = []
        for path, name in server.lite_sources():
            text = path.read_text(encoding='utf-8', errors='replace')
            if any(token in text for token in tokens):
                sources.append((name, '\n'.join(line for _number, line in lite_lines(text))))
        with_chat_lock = sorted(name for name, code in sources if CHAT_LOCK_CODE.search(code))
        if not with_chat_lock:
            return  # a lite build without Chat Lock: none of the work exists there
        for label, patterns in COORDINATOR_CHAT_LOCK_WORK:
            with self.subTest(lite=label):
                doers = [name for name, code in sources if all(pattern.search(code) for pattern in patterns)]
                self.assertTrue(doers, 'a lite build has Chat Lock ({} ...) but no code it compiles does {}: move it out of the '
                                "vault's coordinator into Chat Lock's glue (docs/lite.md, \"Chat Lock\", \"Bringing it back\")"
                                .format(', '.join(with_chat_lock[:3]), label))

    def test_no_string_a_lite_build_ships_names_the_vault(self):
        filtered = set()
        for name in STRING_FILTER_LISTS:
            filtered.update((ROOT / name).read_text(encoding='utf-8').split())
        en = sglocalizable_entries('en')
        for key in OTHER_AREAS_VAULT_COPY:
            with self.subTest(key=key):
                self.assertTrue(key in en, key + ' is not in the en table: update OTHER_AREAS_VAULT_COPY and docs/lite.md')
                self.assertTrue(key in filtered, key + ' names the vault: while the vault is out of a lite build, the screen '
                                'that shows it takes a lite-neutral key under #if SG_LITE instead (docs/lite.md, "Secret Vault")')
        for language, pattern in VAULT_WORDS:
            with self.subTest(language=language):
                named = sorted(key for key, value in sglocalizable_entries(language).items() if pattern.search(value))
                self.assertIn('Settings.SecretVault.Title', named, 'the pattern no longer finds the vault in ' + language)
                self.assertEqual([key for key in named if key not in filtered], [],
                                 'a lite build would ship these {} values, which name the vault'.format(language))


class LiteReaderTests(unittest.TestCase):
    def test_lite_lines_follow_the_lite_branches(self):
        source = '\n'.join([
            '#if SG_LITE',
            'lite',
            '#else',
            'full',
            '#endif',
            '#if !SG_LITE',
            'notLite',
            '#endif',
            '#if SG_PAYMENTS',
            'payments',
            '#elseif SG_LITE',
            'liteNoPayments',
            '#else',
            'neither',
            '#endif',
            '#if DEBUG',
            'debug',
            '#else',
            'release',
            '#endif',
            '/* #endif',
            'commented */ code // SecretVaultManager',
        ])
        lines = [line.strip() for _, line in lite_lines(source)]
        self.assertEqual([line for line in lines if line], ['lite', 'liteNoPayments', 'debug', 'release', 'code'])

    def test_globs_match_like_bazel(self):
        self.assertTrue(glob_regex('Sources/**/*.swift').match('Sources/Node/ChatListNode.swift'))
        self.assertTrue(glob_regex('Sources/**/*.swift').match('Sources/ChatListController.swift'))
        self.assertFalse(glob_regex('Sources/*.swift').match('Sources/Node/ChatListNode.swift'))
        self.assertTrue(glob_regex('WidgetKitWidget/**/*.swift').match('WidgetKitWidget/TodayViewController.swift'))


if __name__ == '__main__':
    unittest.main()
