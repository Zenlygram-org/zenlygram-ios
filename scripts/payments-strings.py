#!/usr/bin/env python3
"""Zenlygram — SGLocalizable.strings against the code: the purchase-text boundary, the lite build's text boundary
and the orphan check (App Store Guideline 5.6).

A build without //Telegram:paymentsSetting ships SGLocalizable.strings without the keys only purchase
code reads, so the bundle holds no paywall, trial, restore or subscription wording. This tool derives that
key set from the sources instead of a hand list that drifts:

  * "payments code" = the purchase modules (SGIAP, SGPayWall, SGProUI) plus every branch only a build with
    SG_PAYMENTS compiles (`#if SG_PAYMENTS`, the `#else` of `#if !SG_PAYMENTS`, `#if SG_LENTA`: a Lenta build
    always sells);
  * "shipped code"  = every other Swift source a build without SG_PAYMENTS compiles, a debug build's included,
    without Lenta (SGFeed* is behind its own boundary) and without tests / preview hosts.

A key is purchase-only when payments code names it and shipped code does not; a key under one of the purchase
namespaces (PAYMENT_PREFIXES) is purchase-only unless shipped code names it. A key shipped code names is never
purchase-only, so a build that sells nothing never shows a raw key: a message only a build that sells shows is
compiled under SG_PAYMENTS (its case and its key), and the scan finds it there.

A lite build (//Telegram:zenlygramLite, docs/lite.md) never sells and leaves whole areas out, so it also ships
without the keys of those areas. "Lite code" is the shipped code a lite build compiles: without the modules it does
not link (LITE_EXCLUDED_MODULES, each reached only through `sg_unless_lite`) and without `#if !SG_LITE` branches, a
debug build's included. A key is lite-excluded when it is not purchase-only and lite code does not name it; a lite
build's tables lose the purchase-only and the lite-excluded keys (Swiftgram/SGStrings/BUILD). A key lite code names
is never lite-excluded, so a lite build never shows a raw key.

The orphan check holds every table to the code. Each key the App Store build ships (every key but the
purchase-only ones) must be read by the code of that build (no SG_PAYMENTS, no SG_LENTA, no DEBUG), each
purchase-only key by the code of a build that sells, each key a lite build ships by the code of a lite release
build, and every key the code passes to `i18n(...)` / `"...".i18n(...)` as a literal must be in the en table. A text
no code of the build reads is dormant text in the bundle: delete it from every table (a debug-only caption is an
English literal in the debug code).

How code names a key (only these count):
  * a literal anywhere in compiled code ("Settings.Tasks": an i18n argument, a raw value, a returned key);
  * a template whose text starts with a namespace ("Settings.DownloadsBoost.\\(value)"): every key it can make;
  * a composition in one file: a literal head and a literal tail ("Settings.EditHistory.Disable" and ".Title",
    i.e. `keyPrefix + ".Title"`), or a head and a bare tail when the file joins two values with a
    "\\(head).\\(tail)" template (plural forms: "PayWall.ServerTrial.Button" and "One").
Comments never name a key, and neither do the key inventories the catalog tests read (INVENTORY_DECLARATIONS).
A file's `#if` branches count for a build unless their condition is false for it; a condition the tool does not
know (`os(iOS)`, `canImport(...)`) may hold either way, so its code counts.

  payments-strings.py list                 print the purchase-only keys
  payments-strings.py list --lite          print the lite-excluded keys (a lite build filters the purchase-only
                                           keys too)
  payments-strings.py filter <keys>... <in> <out>  copy a .strings file without the keys of the listed files
  payments-strings.py check                fail if a list is stale, shipped code names a key the payments filter
                                           removes or lite code names a key the lite filter removes
  payments-strings.py orphans              fail if a table has a key no code of a build that ships it reads (the App
                                           Store build, a build that sells, a lite build), or code names a literal
                                           key the en table lacks
"""
import bisect
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLES = 'Swiftgram/SGStrings/Strings'
LISTED ='Swiftgram/SGStrings/payments-only-keys.txt'
LITE_LISTED = 'Swiftgram/SGStrings/lite-excluded-keys.txt'
PAYMENT_MODULES = ('Swiftgram/SGIAP/', 'Swiftgram/SGPayWall/', 'Swiftgram/SGProUI/')
# The packages a lite build does not link (docs/lite.md): every dependent the lite build keeps lists their libraries
# and glue filegroups in `sg_unless_lite([...])` only, which the area tests hold (build-system/Make/tests/
# test_lite_*.py, whose NEVER_LITE_PACKAGES test_lite_strings.py compares with this list). An area that leaves a lite
# build adds its packages here; an area that comes back takes them out.
LITE_EXCLUDED_MODULES = (
    # Secret Vault
    'Swiftgram/SGSecretVault/',
    # Chat Lock, with its two glue filegroups and the protection store it shares with the Secret Vault
    'Swiftgram/SGChatLock/',
    'Swiftgram/SGChatLockFlows/',
    'Swiftgram/SGChatLockUI/',
    'Swiftgram/SGChatLockChatListUI/',
    'Swiftgram/SGProtectedStore/',
    # Deleted & Edited Messages
    'Swiftgram/SGEditedHistory/',
    # Call Recording
    'Swiftgram/SGCallRecording/',
    'Swiftgram/SGCallRecordingDelivery/',
    # Tasks
    'Swiftgram/SGTasks/',
    # Zenlygram's server
    'Swiftgram/SGCustomerSync/',
    'Swiftgram/SGEntitlement/',
    'Swiftgram/SGEntitlementUI/',
    'Swiftgram/SGLinkAccount/',
    'Swiftgram/SGBindAttest/',
    'Swiftgram/SGAppUpdate/',
)
SKIP_PARTS = ('/Tests/', '/PreviewHost/', '/SGFeed', 'third-party/', '/build-input/', 'bazel-')
SOURCE_ROOTS = ('Swiftgram', 'submodules', 'Telegram')
# Key inventories the host tests read: they name keys but never show one. path -> declarations
# (`static let <name> = [...]` or `= { ... }()`) whose literals do not count.
INVENTORY_DECLARATIONS = {
    'Swiftgram/SGSettingsCatalog/Sources/SGSettingsCatalog.swift': ('newStringKeys', 'editedStringKeys'),
}
# Purchase-code namespaces: a key under one of these that shipped code does not name is purchase-only even
# when no code names it whole (the orphan check then reports it if no code of a build that sells names it).
PAYMENT_PREFIXES = ('PayWall.', 'Paywall.', 'IAP.')

# The builds the checks reason about, as the values they give the compilation conditions. A condition not given
# here (DEBUG in NO_PAYMENTS_BUILDS, os(iOS), canImport(...), an unknown flag) may hold either way.
APP_STORE_BUILD = {'SG_PAYMENTS': False, 'SG_LENTA': False, 'DEBUG': False, 'SG_APP_UPDATE_DEBUG_OVERRIDE': False}
NO_PAYMENTS_BUILDS = {'SG_PAYMENTS': False, 'SG_LENTA': False}
SELLING_BUILDS = {'SG_PAYMENTS': True}
# A lite build never sells and never has Lenta (Make.py refuses both pairs), and its app-update QA override is never
# compiled (Swiftgram/SGAppUpdate/BUILD's config_settings require the flag off).
LITE_BUILDS = {'SG_LITE': True, 'SG_PAYMENTS': False, 'SG_LENTA': False, 'SG_APP_UPDATE_DEBUG_OVERRIDE': False}
LITE_RELEASE_BUILD = dict(LITE_BUILDS, DEBUG=False)

KEY_LINE = re.compile(r'^\s*"((?:[^"\\]|\\.)+)"\s*=')
HOLE = None  # an interpolation inside a literal's parts
NAMESPACE = re.compile(r'^[A-Za-z]+\.')
DIRECTIVE = re.compile(r'\s*#(elseif|else|endif|if)\b(.*)')
CONDITION_TOKEN = re.compile(r'&&|\|\||!|\(|\)|[A-Za-z_][A-Za-z0-9_]*(?:\s*\([^()]*\))?')
KEY_FUNCTION_CALL = re.compile(r'(?<![\w.])i18n\(\s*$')
KEY_METHOD_CALL = re.compile(r'\s*\.i18n\(')


def strings_keys(path):
    keys = []
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            match = KEY_LINE.match(line)
            if match:
                keys.append(match.group(1))
    return keys


def table_paths(root=ROOT):
    base = os.path.join(root, TABLES)
    return [os.path.join(base, language, 'SGLocalizable.strings') for language in sorted(os.listdir(base))
            if os.path.exists(os.path.join(base, language, 'SGLocalizable.strings'))]


def all_keys(root=ROOT):
    """Every key of every language: some translations still carry keys en no longer has."""
    keys, seen = [], set()
    for path in table_paths(root):
        for key in strings_keys(path):
            if key not in seen:
                seen.add(key)
                keys.append(key)
    return keys


def swift_literals(text):
    """(masked, literals) of one Swift file. `masked` is `text` with its comments and string literals blanked
    (newlines kept, so a line keeps its number); `literals` lists every string literal as (start, end, parts):
    its text pieces with HOLE for each interpolation. Literals inside an interpolation are listed too."""
    size = len(text)
    masked = list(text)
    literals = []

    def blank(start, end):
        for index in range(start, end):
            if masked[index] != '\n':
                masked[index] = ' '

    def comment_end(index):
        if text.startswith('//', index):
            end = text.find('\n', index)
            return size if end < 0 else end
        depth = 0
        while index < size:
            if text.startswith('/*', index):
                depth += 1
                index += 2
            elif text.startswith('*/', index):
                depth -= 1
                index += 2
                if depth == 0:
                    return index
            else:
                index += 1
        return size

    def opening(index):
        """(hashes, multi-line, content start) of a literal that starts at `index`, else None."""
        quote = index
        while quote < size and text[quote] == '#':
            quote += 1
        if quote < size and text[quote] == '"':
            if text.startswith('"""', quote):
                return quote - index, True, quote + 3
            return quote - index, False, quote + 1
        return None

    def string_end(start, hashes, multiline, index):
        close = ('"""' if multiline else '"') + '#' * hashes
        escape = '\\' + '#' * hashes
        parts, piece = [], []
        while index < size:
            if text.startswith(close, index):
                index += len(close)
                break
            if not multiline and text[index] == '\n':
                break
            if text.startswith(escape, index):
                after = index + len(escape)
                if after < size and text[after] == '(':
                    parts += [''.join(piece), HOLE]
                    piece = []
                    index = code_end(after + 1)
                    continue
                piece.append(text[index:after + 1])
                index = after + 1
                continue
            piece.append(text[index])
            index += 1
        parts.append(''.join(piece))
        literals.append((start, index, parts))
        return index

    def code_end(index):
        """The index after the `)` that closes an interpolation whose code starts at `index`."""
        depth = 0
        while index < size:
            character = text[index]
            if character == '/' and text.startswith(('//', '/*'), index):
                index = comment_end(index)
                continue
            if character in '#"':
                found = opening(index)
                if found:
                    index = string_end(index, *found)
                    continue
            if character == '(':
                depth += 1
            elif character == ')':
                if depth == 0:
                    return index + 1
                depth -= 1
            index += 1
        return size

    index = 0
    while index < size:
        character = text[index]
        if character == '/' and text.startswith(('//', '/*'), index):
            end = comment_end(index)
            blank(index, end)
            index = end
            continue
        if character in '#"':
            found = opening(index)
            if found:
                end = string_end(index, *found)
                blank(index, end)
                index = end
                continue
        index += 1
    return ''.join(masked), literals


def line_branches(masked):
    """For every line of `masked`, the `#if` branches it sits in: a tuple of (earlier conditions of the chain,
    own condition or None for `#else`)."""
    result, stack = [], []
    for line in masked.split('\n'):
        match = DIRECTIVE.match(line)
        if match:
            kind, condition = match.group(1), match.group(2).strip()
            if kind == 'if':
                stack.append(((), condition))
            elif stack and kind == 'elseif':
                earlier, current = stack[-1]
                stack[-1] = (earlier + (current,), condition)
            elif stack and kind == 'else':
                earlier, current = stack[-1]
                stack[-1] = (earlier + (current,), None)
            elif stack and kind == 'endif':
                stack.pop()
        result.append(tuple(stack))
    return result


def kleene_and(left, right):
    if left is False or right is False:
        return False
    return None if left is None or right is None else True


def kleene_or(left, right):
    if left is True or right is True:
        return True
    return None if left is None or right is None else False


def kleene_not(value):
    return None if value is None else not value


def evaluate(condition, flags):
    """True, False or None (may hold either way) for a `#if` condition in a build that sets `flags`."""
    tokens = CONDITION_TOKEN.findall(condition)
    position = [0]

    def peek():
        return tokens[position[0]] if position[0] < len(tokens) else None

    def take():
        token = peek()
        position[0] += 1
        return token

    def disjunction():
        value = conjunction()
        while peek() == '||':
            take()
            value = kleene_or(value, conjunction())
        return value

    def conjunction():
        value = negation()
        while peek() == '&&':
            take()
            value = kleene_and(value, negation())
        return value

    def negation():
        if peek() == '!':
            take()
            return kleene_not(negation())
        token = take()
        if token == '(':
            value = disjunction()
            if peek() == ')':
                take()
            return value
        if token == 'true':
            return True
        if token == 'false':
            return False
        if token is None or '(' in token:
            return None
        if token.endswith('_HOST_TESTS'):
            return False  # host-test defines: never set in an app build
        return flags.get(token)

    return disjunction()


def compiled(branches, flags):
    """Whether a build that sets `flags` may compile a line sitting in `branches`."""
    for earlier, condition in branches:
        value = True
        for other in earlier:
            value = kleene_and(value, kleene_not(evaluate(other, flags)))
        if condition is not None:
            value = kleene_and(value, evaluate(condition, flags))
        if value is False:
            return False
    return True


def declaration_spans(masked, names):
    """(start, end) of each `static let|var <name> ... = [...]` / `= { ... }` in `masked`."""
    spans = []
    for name in names:
        match = re.search(r'\bstatic\s+(?:let|var)\s+' + re.escape(name) + r'\b[^=\n]*=\s*', masked)
        if not match:
            continue
        opener = masked[match.end():match.end() + 1]
        closer = {'[': ']', '{': '}'}.get(opener)
        if not closer:
            continue
        depth, index = 0, match.end()
        while index < len(masked):
            if masked[index] == opener:
                depth += 1
            elif masked[index] == closer:
                depth -= 1
                if depth == 0:
                    break
            index += 1
        spans.append((match.start(), index + 1))
    return spans


def template_pattern(parts):
    return re.compile('^' + ''.join('.+' if part is HOLE else re.escape(part) for part in parts) + '$', re.S)


class Names:
    """The keys some code names: its literals, its namespace templates and its same-file compositions."""

    def __init__(self):
        self.literals = set()
        self.templates = []
        self.fragment_files = {}  # literal or literal piece -> the files (numbers) that have it
        self.joining_files = set()  # the files with a "\\(head).\\(tail)" template
        self.file_count = 0

    def add_file(self, literals):
        number = self.file_count
        self.file_count += 1
        for parts in literals:
            if len(parts) == 1:
                self.literals.add(parts[0])
            elif parts[0] and NAMESPACE.match(parts[0]):
                self.templates.append(template_pattern(parts))
            if any(parts[index] == '.' and parts[index - 1] is HOLE and parts[index + 1] is HOLE
                   for index in range(1, len(parts) - 1)):
                self.joining_files.add(number)
            for part in parts:
                if part:
                    self.fragment_files.setdefault(part, set()).add(number)

    def __contains__(self, key):
        if key in self.literals or any(pattern.match(key) for pattern in self.templates):
            return True
        components = key.split('.')
        for cut in range(2, len(components)):
            head, tail = '.'.join(components[:cut]), '.'.join(components[cut:])
            heads = self.fragment_files.get(head)
            if not heads:
                continue
            if heads & self.fragment_files.get('.' + tail, set()):
                return True
            if heads & self.joining_files & self.fragment_files.get(tail, set()):
                return True
        return False


class Sources:
    """Every string literal of the Swift sources the app may compile, with the `#if` branches it sits in."""

    def __init__(self, root=ROOT):
        self.files = []  # (path, purchase module?, lite-excluded module?, [(branches, parts, i18n key argument?)])
        for base in SOURCE_ROOTS:
            for directory, _, names in os.walk(os.path.join(root, base)):
                rel_dir = os.path.relpath(directory, root) + '/'
                if any(part in '/' + rel_dir for part in SKIP_PARTS):
                    continue
                for name in sorted(names):
                    if name.endswith('.swift'):
                        with open(os.path.join(directory, name), encoding='utf-8', errors='replace') as handle:
                            self.add(rel_dir + name, handle.read())

    def add(self, path, text):
        masked, literals = swift_literals(text)
        branches = line_branches(masked)
        line_starts = [0] + [match.end() for match in re.finditer('\n', text)]
        skipped = declaration_spans(masked, INVENTORY_DECLARATIONS.get(path, ()))
        entries = []
        for start, end, parts in literals:
            if any(low <= start < high for low, high in skipped):
                continue
            line = bisect.bisect_right(line_starts, start) - 1
            is_key = len(parts) == 1 and bool(KEY_FUNCTION_CALL.search(masked[max(0, start - 64):start])
                                             or KEY_METHOD_CALL.match(text, end))
            entries.append((branches[line], parts, is_key))
        self.files.append((path, path.startswith(PAYMENT_MODULES), path.startswith(LITE_EXCLUDED_MODULES), entries))

    def linked(self, purchase_modules, lite):
        """The entries of the files a build links: the purchase modules only when it sells, the lite-excluded modules
        only when it is not a lite build."""
        for path, is_purchase_module, is_lite_excluded, entries in self.files:
            if (is_purchase_module and not purchase_modules) or (is_lite_excluded and lite):
                continue
            yield path, entries

    def names(self, flags, purchase_modules, lite=False):
        """What the code of a build that sets `flags` names (the purchase modules only when it links them, the
        lite-excluded modules only outside a lite build)."""
        names = Names()
        for _, entries in self.linked(purchase_modules, lite):
            names.add_file([parts for branches, parts, _ in entries if compiled(branches, flags)])
        return names

    def key_arguments(self, flags, purchase_modules, lite=False):
        """{key: path} of the literal keys the code of that build passes to i18n."""
        found = {}
        for path, entries in self.linked(purchase_modules, lite):
            for branches, parts, is_key in entries:
                if is_key and compiled(branches, flags):
                    found.setdefault(parts[0], path)
        return found


def payments_only_keys(root=ROOT, sources=None):
    """(sorted purchase-only keys, the names shipped code gives)."""
    sources = sources or Sources(root)
    shipped = sources.names(NO_PAYMENTS_BUILDS, purchase_modules=False)
    payments = sources.names(SELLING_BUILDS, purchase_modules=True)
    result = set()
    for key in all_keys(root):
        if key not in shipped and (key in payments or key.startswith(PAYMENT_PREFIXES)):
            result.add(key)
    return sorted(result), shipped


def lite_excluded_keys(root=ROOT, sources=None):
    """(sorted lite-excluded keys, the names lite code gives): the keys a lite build leaves out besides the
    purchase-only ones, because no code it compiles names them."""
    sources = sources or Sources(root)
    purchase_only = set(payments_only_keys(root, sources)[0])
    lite = sources.names(LITE_BUILDS, purchase_modules=False, lite=True)
    return sorted(key for key in all_keys(root) if key not in purchase_only and key not in lite), lite


def orphans(root=ROOT, sources=None):
    """[(key, reason)]: every table key no code of a build that ships it reads (the App Store build, a build that
    sells, a lite build), and every literal key the code passes to i18n that the en table lacks."""
    sources = sources or Sources(root)
    purchase_only, shipped = payments_only_keys(root, sources)
    purchase_only = set(purchase_only)
    lite_excluded = set(lite_excluded_keys(root, sources)[0])
    app_store = sources.names(APP_STORE_BUILD, purchase_modules=False)
    selling = sources.names(SELLING_BUILDS, purchase_modules=True)
    lite_release = sources.names(LITE_RELEASE_BUILD, purchase_modules=False, lite=True)
    tables = {path: set(strings_keys(path)) for path in table_paths(root)}
    problems = []
    for key in all_keys(root):
        if key in purchase_only:
            if key in selling:
                continue
            reason = 'purchase-only, and no code of a build that sells reads it'
        elif key not in app_store:
            if key in shipped:
                reason = 'the App Store build ships it, and only a debug build reads it'
            else:
                reason = 'the App Store build ships it, and no code reads it'
        elif key in lite_excluded or key in lite_release:
            continue
        else:
            # Lite code names the key (else it would be lite-excluded), but only in a debug build.
            reason = 'a lite build ships it, and only a debug build reads it'
        holders = [os.path.basename(os.path.dirname(path)) for path, keys in tables.items() if key in keys]
        problems.append((key, '{} ({} table{}: {})'.format(reason, len(holders), '' if len(holders) == 1 else 's',
                                                          ', '.join(holders))))
    en = tables.get(os.path.join(root, TABLES, 'en.lproj', 'SGLocalizable.strings'), set())
    missing = {}
    for flags, purchase_modules, lite in ((APP_STORE_BUILD, False, False), (SELLING_BUILDS, True, False),
                                          (LITE_BUILDS, False, True)):
        for key, path in sources.key_arguments(flags, purchase_modules, lite).items():
            if key not in en:
                missing.setdefault(key, path)
    for key, path in sorted(missing.items()):
        problems.append((key, 'code names it ({}) and the en table lacks it'.format(path)))
    return problems


def filter_file(source, destination, removed):
    """Copy `source` without the removed keys and without comments (the comments describe the paywall)."""
    with open(source, encoding='utf-8') as handle:
        text = handle.read()
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    os.makedirs(os.path.dirname(destination) or '.', exist_ok=True)
    with open(destination, 'w', encoding='utf-8') as handle:
        for line in text.splitlines(keepends=True):
            if line.lstrip().startswith('//') or not line.strip():
                continue
            match = KEY_LINE.match(line)
            if match and match.group(1) in removed:
                continue
            handle.write(line)


def read_words(path):
    with open(path, encoding='utf-8') as handle:
        return handle.read().split()


def check_list(root, listed, keys, names, command, code):
    """The problems of one filter list: stale against `keys`, or naming a key the code of its build reads."""
    path = os.path.join(root, listed)
    current = read_words(path) if os.path.exists(path) else []
    problems = []
    if sorted(current) != keys:
        problems.append('{} is stale: run scripts/payments-strings.py {} > {}'.format(listed, command, listed))
    leaked = sorted(key for key in current if key in names)
    if leaked:
        problems.append('{} names filtered keys: {}'.format(code, ', '.join(leaked)))
    return problems


def check(root=ROOT, sources=None):
    """The problems of the purchase-only list: stale, or naming a key shipped code reads."""
    keys, shipped = payments_only_keys(root, sources)
    return keys, check_list(root, LISTED, keys, shipped, 'list', 'shipped code')


def check_lite(root=ROOT, sources=None):
    """The problems of the lite-excluded list: stale, or naming a key lite code reads."""
    keys, lite = lite_excluded_keys(root, sources)
    return keys, check_list(root, LITE_LISTED, keys, lite, 'list --lite', 'lite code')


def main(argv):
    if argv[1:] == ['list']:
        print('\n'.join(payments_only_keys(ROOT)[0]))
        return 0
    if argv[1:] == ['list', '--lite']:
        print('\n'.join(lite_excluded_keys(ROOT)[0]))
        return 0
    if len(argv) >= 5 and argv[1] == 'filter':
        removed = set()
        for listed in argv[2:-2]:
            removed.update(read_words(listed))
        filter_file(argv[-2], argv[-1], removed)
        return 0
    if argv[1:] == ['check']:
        sources = Sources(ROOT)
        keys, problems = check(ROOT, sources)
        lite_keys, lite_problems = check_lite(ROOT, sources)
        for problem in problems + lite_problems:
            print('payments-strings: FAIL: ' + problem)
        if not problems:
            print('payments-strings: OK ({} purchase-only keys)'.format(len(keys)))
        if not lite_problems:
            print('payments-strings: OK ({} lite-excluded keys)'.format(len(lite_keys)))
        return 1 if problems or lite_problems else 0
    if argv[1:] == ['orphans']:
        problems = orphans(ROOT)
        for key, reason in problems:
            print('payments-strings: FAIL: orphan {}: {}'.format(key, reason))
        if not problems:
            print('payments-strings: OK (every key of {} tables is read by the code of each build that ships it, '
                  'lite included)'.format(len(table_paths(ROOT))))
        return 1 if problems else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
