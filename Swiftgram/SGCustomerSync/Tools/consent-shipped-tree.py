#!/usr/bin/env python3
"""Zenlygram — the consent tree a build WITHOUT purchase code bundles (App Store Guideline 5.6).

  consent-shipped-tree.py <version> <vendored manifest.json> <output manifest.json>

The vendored tree (Swiftgram/SGCustomerSync/Resources/consent, copied byte for byte from the backend by
tools/consent/vendor.sh) keeps every published text: versions 1 and 2 still describe the subscription, purchase and
Pro processing of a build that sells. A build that sells nothing bundles only the current text instead
(`:SGConsentShippedTree` in Swiftgram/SGCustomerSync/BUILD, selected through //Telegram:paymentsSetting). This tool
writes it next to <output manifest.json>:

  manifest.json             the vendored manifest with `versions` holding only <version> — its entry unchanged
                            (published_at, scopes, file names, template_sha256) — and with current_version and
                            min_valid_version both <version>; the same schema and placeholders;
  v<version>/{uz,ru,en}.md  the vendored templates, byte for byte.

min_valid_version must move with the versions: the app refuses a manifest whose min_valid_version is not listed
(SGConsentManifest.decode) and a tree that lacks a listed template (SGConsentTextRepository.load), and either refusal
switches the whole consent pipeline off. A grant of an older version then reads as below the bundled minimum: the
wall policy asks for <version> again (row 5) and nothing is recorded, uploaded or linked with that grant meanwhile.

<version> must be the vendored current_version. When the backend publishes a newer text, vendoring it fails this
tool until the BUILD's SG_CONSENT_SHIPPED_VERSION is moved on purpose: a build never silently ships a text other
than the current one. The tool never writes the vendored tree and refuses anything unexpected (exit 1, the reason on
stderr), so nothing half-made is bundled.
"""
import json
import os
import re
import sys

SCHEMA = 'zenlygram-consent-manifest/1'
MANIFEST_KEYS = ('schema', 'current_version', 'min_valid_version', 'placeholders', 'versions')
VERSION_KEYS = {'published_at', 'scopes', 'locales'}
TEMPLATE_KEYS = {'file', 'template_sha256'}
LOCALES = ('uz', 'ru', 'en')
HEX64 = re.compile(r'[0-9a-f]{64}')
# SGConsentManifest.maxFileBytes: the largest manifest or template the app reads.
MAX_FILE_BYTES = 1048576


class Refused(Exception):
    pass


def _integer(value):
    # A JSON integer, never a boolean (`True` is an `int` in Python).
    return type(value) is int


def _no_duplicate_keys(pairs):
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise Refused('the vendored manifest repeats a key')
    return dict(pairs)


def _read(path):
    with open(path, 'rb') as handle:
        data = handle.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise Refused('{} is larger than the app reads'.format(os.path.basename(path)))
    return data


def shipped_manifest(vendored, version):
    """The manifest a build without purchase code bundles, from the parsed vendored one."""
    if not isinstance(vendored, dict) or tuple(vendored) != MANIFEST_KEYS:
        raise Refused('the vendored manifest does not have exactly the keys {} in that order'.format(', '.join(MANIFEST_KEYS)))
    if vendored['schema'] != SCHEMA:
        raise Refused('the vendored manifest is not {}'.format(SCHEMA))
    current = vendored['current_version']
    minimum = vendored['min_valid_version']
    if not _integer(current) or not _integer(minimum) or not 1 <= minimum <= current:
        raise Refused('the vendored current_version / min_valid_version are not integers with 1 <= min <= current')
    if current != version:
        raise Refused(
            'the vendored current_version is {} but the shipped version is {}: move SG_CONSENT_SHIPPED_VERSION in '
            'Swiftgram/SGCustomerSync/BUILD on purpose (a build without purchase code ships the current text only)'.format(current, version)
        )
    versions = vendored['versions']
    if not isinstance(versions, dict) or str(version) not in versions:
        raise Refused('the vendored manifest does not list version {}'.format(version))
    entry = versions[str(version)]
    if not isinstance(entry, dict) or set(entry) != VERSION_KEYS:
        raise Refused('version {} does not have exactly the keys published_at, scopes and locales'.format(version))
    locales = entry['locales']
    if not isinstance(locales, dict) or set(locales) != set(LOCALES):
        raise Refused('version {} does not have exactly the locales {}'.format(version, ', '.join(LOCALES)))
    for locale in LOCALES:
        template = locales[locale]
        if not isinstance(template, dict) or set(template) != TEMPLATE_KEYS:
            raise Refused('version {} {} does not have exactly the keys file and template_sha256'.format(version, locale))
        # The copy keeps the vendored layout, so the entry's file names stay true in the shipped tree.
        if template['file'] != template_path(version, locale):
            raise Refused('version {} {} names {!r}, not {!r}'.format(version, locale, template['file'], template_path(version, locale)))
        if not isinstance(template['template_sha256'], str) or not HEX64.fullmatch(template['template_sha256']):
            raise Refused('version {} {} has no lowercase hex64 template_sha256'.format(version, locale))
    return {
        'schema': vendored['schema'],
        'current_version': version,
        'min_valid_version': version,
        'placeholders': vendored['placeholders'],
        'versions': {str(version): entry},
    }


def template_path(version, locale):
    return 'v{}/{}.md'.format(version, locale)


def write_tree(version, vendored_manifest_path, output_manifest_path):
    if os.path.realpath(os.path.dirname(output_manifest_path)) == os.path.realpath(os.path.dirname(vendored_manifest_path)):
        raise Refused('the output is the vendored tree itself')
    vendored = json.loads(_read(vendored_manifest_path).decode('utf-8'), object_pairs_hook=_no_duplicate_keys)
    manifest = shipped_manifest(vendored, version)
    source_root = os.path.dirname(vendored_manifest_path)
    output_root = os.path.dirname(output_manifest_path)
    for locale in LOCALES:
        relative = template_path(version, locale)
        data = _read(os.path.join(source_root, relative))
        target = os.path.join(output_root, relative)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as handle:
            handle.write(data)
        if _read(target) != data:
            raise Refused('{} did not read back byte for byte'.format(relative))
    with open(output_manifest_path, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')


def main(argv):
    if len(argv) != 4 or not re.fullmatch(r'[1-9][0-9]{0,4}', argv[1]):
        sys.stderr.write('usage: consent-shipped-tree.py <version> <vendored manifest.json> <output manifest.json>\n')
        return 2
    try:
        write_tree(int(argv[1]), argv[2], argv[3])
    except (Refused, OSError, ValueError) as error:
        sys.stderr.write('consent-shipped-tree.py: refused: {}\n'.format(error))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
