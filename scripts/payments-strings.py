#!/usr/bin/env python3
"""Zenlygram — the purchase-text boundary of SGLocalizable.strings (App Store Guideline 5.6).

A build without //Telegram:paymentsSetting ships SGLocalizable.strings without the keys only purchase
code reads, so the bundle holds no paywall, trial, restore or subscription wording. This tool derives that
key set from the sources instead of a hand list that drifts:

  * "payments code" = the purchase modules (SGIAP, SGPayWall, SGProUI) plus every `#if SG_PAYMENTS` branch
    anywhere else (its `#else` branch is no-payments code);
  * "shipped code"  = every other Swift source the app compiles without Lenta (SGFeed* is behind its own
    boundary) and without tests / preview hosts.

A key is purchase-only when payments code names it and shipped code does not. A key some shipped code builds
dynamically (`"Prefix.\\(x)"`) is never purchase-only. PAYMENTS_ONLY_EXTRA lists keys shipped code does name
but only ever shows in a build that sells (SGEntitlementMessage cases for paid-mode states, which the FREE
decisions of a build that sells nothing never produce).

  payments-strings.py list                 print the purchase-only keys
  payments-strings.py filter <keys> <in> <out>  copy a .strings file without the listed keys
  payments-strings.py check                fail if shipped code names a key the filter would remove
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EN = os.path.join(ROOT, 'Swiftgram/SGStrings/Strings/en.lproj/SGLocalizable.strings')
PAYMENT_MODULES = ('Swiftgram/SGIAP/', 'Swiftgram/SGPayWall/', 'Swiftgram/SGProUI/')
SKIP_PARTS = ('/Tests/', '/PreviewHost/', '/SGFeed', 'third-party/', '/build-input/', 'bazel-')
SOURCE_ROOTS = ('Swiftgram', 'submodules', 'Telegram')
# Key inventories the host tests read; they name keys but never show one.
INVENTORY_FILES = ('Swiftgram/SGSettingsCatalog/Sources/SGSettingsCatalog.swift',)
# Purchase-code namespaces: a key under one of these that shipped code does not name is purchase-only even
# when the purchase code builds it dynamically (`"PayWall.\\(feature).Title"`).
PAYMENT_PREFIXES = ('PayWall.', 'Paywall.', 'IAP.')

# Keys shipped code names but a build that sells nothing never shows. The degraded, trial and purchase messages
# of SGEntitlementMessage used to be listed here; they are `#if SG_PAYMENTS` cases now, so shipped code no longer
# names them and the scan finds them on its own.
PAYMENTS_ONLY_EXTRA = {
    # The Link screen shows `.Free` in a build without SG_PAYMENTS (sgLinkingMergeConflictKey).
    'Entitlement.Message.LinkingMergeConflict',
}

KEY_LINE = re.compile(r'^\s*"((?:[^"\\]|\\.)+)"\s*=')
LITERAL = re.compile(r'"((?:[^"\\\n]|\\.)*)"')


def strings_keys(path):
    keys = []
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            match = KEY_LINE.match(line)
            if match:
                keys.append(match.group(1))
    return keys


def split_payments(text):
    """(shipped, payments) text of one Swift file: `#if SG_PAYMENTS` bodies go to payments, their `#else`
    bodies stay shipped. Nested conditionals inside are kept with their branch."""
    shipped, payments = [], []
    stack = []  # one entry per open #if: None (unrelated) or 'pay' / 'else' for an SG_PAYMENTS block
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith('#if'):
            stack.append('pay' if re.match(r'#if\s+SG_PAYMENTS\b', stripped) else None)
            continue
        if stripped.startswith('#else') or stripped.startswith('#elseif'):
            if stack and stack[-1] == 'pay':
                stack[-1] = 'else'
            continue
        if stripped.startswith('#endif'):
            if stack:
                stack.pop()
            continue
        (payments if 'pay' in stack else shipped).append(line)
    return ''.join(shipped), ''.join(payments)


def strip_comments(text):
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    return re.sub(r'//[^\n]*', '', text)


def scan():
    shipped, payments = [], []
    for base in SOURCE_ROOTS:
        for directory, _, files in os.walk(os.path.join(ROOT, base)):
            rel_dir = os.path.relpath(directory, ROOT) + '/'
            if any(part in '/' + rel_dir for part in SKIP_PARTS):
                continue
            for name in files:
                if not name.endswith('.swift'):
                    continue
                with open(os.path.join(directory, name), encoding='utf-8', errors='replace') as handle:
                    text = strip_comments(handle.read())
                if os.path.join(rel_dir, name) in INVENTORY_FILES:
                    continue
                if rel_dir.startswith(PAYMENT_MODULES):
                    payments.append(text)
                    continue
                a, b = split_payments(text)
                shipped.append(a)
                payments.append(b)
    return '\n'.join(shipped), '\n'.join(payments)


def literals(text):
    exact, prefixes = set(), set()
    for match in LITERAL.finditer(text):
        value = match.group(1)
        if '\\(' in value:
            prefix = value.split('\\(', 1)[0]
            # Only a key namespace counts ("Settings.Hub.\\(page)"); "A\\(x)" is ordinary text.
            if re.match(r'^[A-Za-z]+\.', prefix):
                prefixes.add(prefix)
        else:
            exact.add(value)
    return exact, prefixes


def all_keys():
    """Every key of every language: some translations still carry keys en no longer has."""
    base = os.path.dirname(os.path.dirname(EN))
    keys = []
    for language in sorted(os.listdir(base)):
        path = os.path.join(base, language, 'SGLocalizable.strings')
        if os.path.exists(path):
            keys += [key for key in strings_keys(path) if key not in keys]
    return keys


def payments_only_keys():
    keys = all_keys()
    shipped_text, payments_text = scan()
    shipped, shipped_prefixes = literals(shipped_text)
    payments, _ = literals(payments_text)
    result = set()
    for key in keys:
        if key in PAYMENTS_ONLY_EXTRA:
            result.add(key)
            continue
        if key in shipped:
            continue
        if key not in payments and not key.startswith(PAYMENT_PREFIXES):
            continue
        if any(prefix and key.startswith(prefix) for prefix in shipped_prefixes):
            continue
        result.add(key)
    return sorted(result), shipped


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


def main(argv):
    if len(argv) >= 2 and argv[1] == 'list':
        print('\n'.join(payments_only_keys()[0]))
        return 0
    if len(argv) == 5 and argv[1] == 'filter':
        filter_file(argv[3], argv[4], set(open(argv[2]).read().split()))
        return 0
    if len(argv) == 2 and argv[1] == 'check':
        keys, shipped = payments_only_keys()
        listed = os.path.join(ROOT, 'Swiftgram/SGStrings/payments-only-keys.txt')
        current = open(listed).read().split() if os.path.exists(listed) else []
        problems = []
        if sorted(current) != keys:
            problems.append('Swiftgram/SGStrings/payments-only-keys.txt is stale: run scripts/payments-strings.py list > Swiftgram/SGStrings/payments-only-keys.txt')
        leaked = sorted(k for k in current if k in shipped and k not in PAYMENTS_ONLY_EXTRA)
        if leaked:
            problems.append('shipped code names filtered keys: ' + ', '.join(leaked))
        for problem in problems:
            print('payments-strings: FAIL: ' + problem)
        if not problems:
            print('payments-strings: OK ({} purchase-only keys)'.format(len(keys)))
        return 1 if problems else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
