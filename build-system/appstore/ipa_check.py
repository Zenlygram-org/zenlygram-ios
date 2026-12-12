#!/usr/bin/env python3
"""Zenlygram — pre-upload checks for the App Store IPA (appstore/CHECKLIST.md "release_arm64 production build").

    python3 build-system/appstore/ipa_check.py bazel-bin/Telegram/Swiftgram.ipa \
        [--config build-system/zenlygram-appstore.local.json] [--build-number N] [--minimum-os 15.0] [--skip-boundary] \
        [--lite]

Also accepts an unpacked .app (simulator or device) for a partial check. Exit 0 = every check passed.

The report opens with the build it checks: `info build    lite …` with --lite (an IPA built with Make.py build
--zenlygramLite, docs/lite.md), `info build    full …` without.

Checks (each printed as ok / FAIL):
  bundle   Payload/<name>.app is Zenlygram.app, CFBundleExecutable / CFBundleName / CFBundleIconName are not "Swiftgram",
           CFBundleIdentifier equals the configuration's bundle_id, UIDeviceFamily is iPhone + iPad
  version  CFBundleShortVersionString equals versions.json "app"; CFBundleVersion equals --build-number when given
  floor    MinimumOSVersion equals --minimum-os (default 15.0: the Xcode 27 floor, see docs/ui-testing.md); and in the
           app, every embedded framework and every extension the Mach-O deployment target (LC_BUILD_VERSION minos) is
           not above that bundle's own MinimumOSVersion — App Store validation refuses the IPA otherwise (ERROR 90208
           "does not support the minimum OS Version specified in the Info.plist"; Telegram/PatchMinOSVersion.source.sh
           once wrote 14.0 into a widget extension built for 15.0)
  export   ITSAppUsesNonExemptEncryption is false (owner decision 2026-11-09)
  privacy  exactly 11 PrivacyInfo.xcprivacy files (app + 6 extensions + 4 frameworks); none carries an XML comment (a
           comment ships as plain text in the bundle); the app's and TelegramUIFramework's declare exactly the App
           Privacy label of the store record (APP_PRIVACY_LABEL: each type linked, none tracking, the purposes equal;
           with --lite APP_PRIVACY_LABEL_LITE, a lite build sending nothing to Zenlygram's server), every other
           manifest no collected data, and none declares tracking or a tracking domain
  watch    no embedded Watch app unless --expect-watch
  signing  (IPA / device .app only) each of the 7 bundles has an embedded.mobileprovision; the main app's signed
           entitlements carry aps-environment=production, application-groups group.<bundle>, no get-task-allow
  iaps     the configuration's payment pair read back from the bundle's Mach-O binaries (main executable, Frameworks/*,
           PlugIns/*; sg_config is a BuildConfig C string that rules_apple links into TelegramCoreFramework, not into the
           main executable): payments ON (sg_config.apple_backend_enabled true) => every sg_config.iaps product id is
           a string in a binary and no other <bundle_id>.pro.* id is; payments OFF => no <bundle_id>.pro. string at all
           and sg_config.iaps empty. The family prefix follows the configuration's bundle_id, the same anchor the
           Make preflight enforces (org.zenlygram.ios.pro. for the store configuration)
  lenta    scripts/lenta-boundary-check.sh passes (no Lenta string, symbol, plist key or entitlement)
  payments (only for a configuration that sells nothing: sg_config.apple_backend_enabled not true and sg_config.iaps
           empty — the pair Make.py turns into --//Telegram:enablePayments; App Store Guideline 5.6) the purchase
           code is not in the binary at all:
             modules  no SGIAP / SGPayWall / SGProUI module or symbol name in any Mach-O, and no bundle path naming
                      one (a name followed by anything counts: SGIAPManager, 5SGIAP, SGPayWallAssets)
             storekit StoreKit is linked only by binaries that carry upstream Telegram's own StoreKit user
                      (InAppPurchaseManager, StoreKit 1), nothing links _StoreKit_SwiftUI, and no binary references a
                      StoreKit Swift API other than the one upstream calls, AppStore.showManageSubscriptions(in:):
                      Product, Transaction, VerificationResult, AppStore.sync, StoreKitError … are SGIAP's
             strings  no .strings / .stringsdict key starting with PayWall., IAP. or Settings.Pro (Settings.Pro.* or
                      exactly Settings.Pro; Settings.Profiles.* is not a Pro key)
             assets   no image named `pro` (SGPayWallAssets) in any Assets.car (`xcrun assetutil --info`)
             literals no sandboxReceipt, "due to App Store Guidelines", novagram (any case), api.anthropic.com,
                      --delete-test-account, --ui-test or autoproxy (any case) in any Mach-O — as bytes, and as a Swift short string
                      (<= 15 UTF-8 bytes), which an optimized arm64 build materializes with MOVZ/MOVK immediates
                      instead of a C string, so a plain byte search would miss "--ui-test" or "sandboxReceipt"
             engine   no name of Zenlygram's own purchase engine in any Mach-O (PURCHASE_ENGINE_NAMES): the wire,
                      storage, caption and analytics names of the monetization policy, the trial, the App Store
                      purchase requests, the StoreKit snapshot, the Apple ledger, the attach outbox, the local
                      grace, the Tasks sponsor proof, the entitlement's gate, decision and mirror, the claims that
                      say what an account may use, and the server's push channel (the APNs token sent to it and
                      its silent refresh hint), and the type and member names that carry them — all compiled
                      only under SG_PAYMENTS; searched as bytes and, for the short ones, as Swift short-string
                      immediates
  consent  texts    (only for a configuration that sells nothing) every SGCustomerSyncResources.bundle holds the
                    current consent text alone: consent/ is exactly manifest.json + v<current>/{uz,ru,en}.md, the
                    manifest lists that one version (current_version = min_valid_version) with the vendored
                    entry, each text is byte for byte the vendored one and names no subscription wording
                    (CONSENT_PURCHASE_WORDING) — versions 1 and 2 describe Zenlygram Pro and the purchase flows
                    (//Swiftgram/SGCustomerSync:SGCustomerSyncResourcesCurrentText, owner decision 2026-12-06);
                    with --lite no SGCustomerSyncResources.bundle at all (a lite build has no data consent)
           mode     (every configuration) the app has one consent mode, optional: the configuration's consent_mode is
                    "optional" or absent, and the sg_config embedded in the binaries carries that one and no other
                    (none when the configuration has none: the app then reads optional); with --lite none at all (a lite
                    build has no data consent)
           one mode (every configuration) the removed "consent required" mode ships nothing: no string table holds a
                    Consent.Declined.* key or another key of that mode (REMOVED_CONSENT_KEYS), and no Mach-O names
                    one of them, the decline page's type or its zg.consent.declined identifiers
  removed  (every configuration) the seasonal New Year effects removed on 2026-12-10 ship nothing: no string table holds a
           Settings.NY.* key, no Assets.car the SGSnowflake image, and no Mach-O one of HOLIDAY_EFFECTS_NAMES (the
           wallpaper overlay node, the settings keys and accessor, the style enum, the web-settings field, the image
           name), as bytes or as a Swift short-string immediate
           (every configuration) the client-side story stealth mode removed on 2026-12-10 ships nothing: no string
           table holds a Settings.Stories.StealthMode* key and no Mach-O one of STORY_STEALTH_NAMES (the settings
           keys and their accessor, the web-settings field, the key prefix)
           (every configuration) Swiftgram's remote settings removed on 2026-12-10 ship nothing: no Mach-O names one
           of SWIFTGRAM_REMOTE_SETTINGS_NAMES (the stubbed back end and its log lines, the web-settings and
           GitHub-settings records, the remote announcements, the web-app address and its close hooks, the DeviceCheck
           token generator, upstream Swiftgram's host, the strings download, the registration-date estimate, the
           gallery's Telescope), as bytes or as a Swift short-string immediate
           (a release build) the app-update policy's QA override ships nothing: no Mach-O names one of
           APP_UPDATE_OVERRIDE_NAMES (its defaults key, its Debug Settings case, the presenter's hook) — it is compiled
           into debug builds of a non-store configuration only
           (every configuration) upstream Swiftgram's Pro tier removed on 2026-12-10/11 ships nothing: no string table
           holds one of its keys (SWIFTGRAM_PRO_TIER_KEYS / _KEY_PREFIXES: the keyword filter's, the toolbar's, the
           badge's, the notification filter's, the "Telegram Premium is not available for purchase" and "You don't need
           Premium" stand-ins), no Assets.car one of the seven badge images, and no Mach-O one of
           SWIFTGRAM_PRO_TIER_NAMES (the tier, its primary account, SGIQTP, the toolbar, the keyword filter, the badge,
           the pinned-message and mention/reply notification filter, the stand-ins), as bytes or as a Swift short-string
           immediate
           (a release build) the fork's debug UI, compiled into a debug build only since 2026-12-10, ships nothing: no
           string table holds DataConsent.ResetDebug and no Mach-O one of DEBUG_UI_NAMES (the "Zenlygram Debug" menu,
           SGDebugUI, and its row in Telegram's debug controller, the "Send Zenlygram Logs" row, the Data & consent reset
           row, the menu's two switches and the empty-notification placeholder one of them switched, FLEX), as bytes or
           as a Swift short-string immediate
           (every configuration) the hosting-view patch of the fork's SwiftUI screens, replaced by public API on
           2026-12-10, ships nothing: no Mach-O names one of HOSTING_SAFE_AREA_PATCH_NAMES (the Caesar-shifted class-name
           suffix, its decoded form, the patch's method and argument names), as bytes or as a Swift short-string
           immediate
           (every configuration) the Secret Vault's "Reveal with a secret code" mode removed on 2026-12-10 and its
           Chats-title hold removed on 2026-12-11 ship nothing: no string table holds a key under
           SECRET_VAULT_CODE_KEY_PREFIXES or one of SECRET_VAULT_CODE_TEXTS (the switch, its notice, the decoy "Search
           on Telegram is unavailable" toast, the title hold's instruction; en, ru, uz; any case, any of eleven
           apostrophes, any of seven quotation marks or none) as any key's value, and no Mach-O carries one of those
           texts or one of SECRET_VAULT_CODE_NAMES (the code gate, the mode, the chat-list search's hooks and hold,
           SearchUI's return-key hook, the setting, the paused row, the credential-length hint, the title hold's
           recognizer, handler and hint key), as bytes or as a Swift short-string immediate
           (every configuration) no text of a feature removed on 2026-12-10 ships under any key or as a literal: no string
           table value and no Mach-O carries one of REMOVED_FEATURE_TEXTS (the New Year effects' header and notice, the
           story stealth mode's description, the debug UI's consent reset caption, the "consent required" mode's
           summary and sentences, the Premium stand-in; any case, any of eleven apostrophes)
  fonts    (every configuration) no font Apple provides with its systems is bundled (ITMS-91198; the SF Camera fonts,
           bundled as AremacFS-*.otf up to 6764, were removed on 2026-12-10): every font file of the bundle (by suffix,
           and any other file that reads as an sfnt font or a collection) has a readable name table, no record of it
           names Apple ("Apple Inc." / "Apple Computer") or a San Francisco family (SF Pro, SF Compact, SF Mono, SF
           Camera, .SFUI … in the names of the font) and its OS/2 vendor id is not APPL; every UIAppFonts entry is a
           file of its bundle; no Mach-O names the removed SF Camera lookup (SF_CAMERA_NAMES: the shifted and the plain
           family name, the backwards file name), as bytes or as a Swift short-string immediate. latinmodern-math.otf
           passes
  lite     (only with --lite: an IPA built with Make.py build --zenlygramLite, docs/lite.md) nothing of the areas a lite
           build leaves out ships. One line per area of LITE_EXCLUDED_AREAS (Secret Vault, Chat Lock, Deleted & Edited
           Messages, Call Recording, Tasks, Zenlygram's server): none of its names in a Mach-O (as bytes or as a Swift
           short-string immediate), a bundle path or an asset name, no key under its roots in a string table, none of its
           texts (en, ru, uz; any case, any apostrophe) in a table's values, an Info.plist or a Mach-O. Then: the
           SGLocalizable tables hold no key of Swiftgram/SGStrings/lite-excluded-keys.txt or payments-only-keys.txt; no
           Assets.car holds SwiftgramPro or pro; the embedded sg_config names no key of Zenlygram's server (a lite build
           embeds privacy_policy_url alone); no microphone purpose string is the full build's text (that one names the
           call recordings); the configuration sells nothing. With --lite the privacy line also holds the two label
           manifests to APP_PRIVACY_LABEL_LITE (no data for Zenlygram), the consent texts line wants no
           SGCustomerSyncResources.bundle and the consent mode line no embedded consent_mode
"""

import argparse
import functools
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXTENSION_SUFFIXES = ['.Share', '.NotificationContent', '.NotificationService', '.SiriIntents', '.Widget', '.BroadcastUpload']
# The Pro subscription family in App Store Connect: <bundle_id>.pro.monthly / .pro.yearly (appstore/CHECKLIST.md),
# anchored on the configuration's bundle_id exactly as the preflight anchors the ids
# (BuildConfiguration.check_appstore_sg_config requires every sg_config.iaps id to start with bundle_id + '.'), so
# the two gates agree for every configuration — the git-ignored device / development ones included — and not only
# for the shipped 'org.zenlygram.ios.pro.'. A payments-off binary must not carry the family at all; a payments-on
# binary exactly the ids sg_config lists.
PRO_PRODUCT_ID_SUFFIX = '.pro.'


def pro_product_id_prefix(bundle_id):
    return bundle_id + PRO_PRODUCT_ID_SUFFIX


def pro_product_id_pattern(bundle_id):
    """Any id of the bundle's Pro family as a byte regex: the ASC product-id alphabet (letters, digits, hyphens,
    periods, underscores) after the prefix."""
    return re.compile(re.escape(pro_product_id_prefix(bundle_id)).encode('ascii') + rb'[A-Za-z0-9_.-]+')


class Report:
    def __init__(self):
        self.failures = 0

    def check(self, group, ok, text):
        print('{} {:8} {}'.format('ok  ' if ok else 'FAIL', group, text))
        if not ok:
            self.failures += 1


def read_plist(path):
    with open(path, 'rb') as f:
        return plistlib.load(f)


def signed_entitlements(app_path):
    proc = subprocess.run(['codesign', '-d', '--entitlements', ':-', app_path], capture_output=True)
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    data = proc.stdout
    # codesign may emit the entitlements as a binary blob with a 8-byte header, or as XML.
    idx = data.find(b'<?xml')
    if idx > 0:
        data = data[idx:]
    try:
        return plistlib.loads(data)
    except Exception:
        return None


def find_app(payload_dir):
    apps = [d for d in os.listdir(payload_dir) if d.endswith('.app')]
    if len(apps) != 1:
        return None
    return os.path.join(payload_dir, apps[0])


def bundle_executable(bundle, default_name):
    """The bundle's executable file (CFBundleExecutable, else the bundle's own name), or None."""
    plist = os.path.join(bundle, 'Info.plist')
    name = read_plist(plist).get('CFBundleExecutable') if os.path.isfile(plist) else None
    path = os.path.join(bundle, name or default_name)
    return path if os.path.isfile(path) else None


def bundle_binaries(app):
    """The Mach-O binaries of the app bundle: the main executable, then each embedded framework's and each
    extension's. sg_config reaches the app as a C string in BuildConfig, a static library rules_apple links
    into whichever bundle owns it (TelegramCoreFramework today; the main executable is a 137 KB stub), so a
    string check must cover all of them, as scripts/lenta-boundary-check.sh does."""
    binaries = []
    main = bundle_executable(app, os.path.basename(app)[:-len('.app')])
    if main:
        binaries.append(main)
    for folder, suffix in (('Frameworks', '.framework'), ('PlugIns', '.appex')):
        root = os.path.join(app, folder)
        for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            if name.endswith(suffix):
                path = bundle_executable(os.path.join(root, name), name[:-len(suffix)])
                if path:
                    binaries.append(path)
    return binaries


def version_tuple(text):
    """'15.0' → (15, 0, 0); anything unreadable → None."""
    parts = str(text).split('.') if text is not None else []
    if not parts or len(parts) > 3 or not all(p.isdigit() for p in parts):
        return None
    return tuple([int(p) for p in parts] + [0] * (3 - len(parts)))


def macho_minimum_os(path):
    """The highest deployment target among the binary's slices, as a string ('15.0'), or None when no
    LC_BUILD_VERSION `minos` line can be read (`xcrun vtool -show-build`)."""
    proc = subprocess.run(['xcrun', 'vtool', '-show-build', path], capture_output=True, text=True)
    if proc.returncode != 0:
        return None
    found = [v for v in re.findall(r'^\s*minos\s+(\d+(?:\.\d+){0,2})\s*$', proc.stdout, re.M) if version_tuple(v)]
    return max(found, key=version_tuple) if found else None


def nested_bundles(app):
    """(display name, bundle path, default executable name) of the app, its frameworks and its extensions."""
    bundles = [(os.path.basename(app), app, os.path.basename(app)[:-len('.app')])]
    for folder, suffix in (('Frameworks', '.framework'), ('PlugIns', '.appex')):
        root = os.path.join(app, folder)
        for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
            if name.endswith(suffix):
                bundles.append((folder + '/' + name, os.path.join(root, name), name[:-len(suffix)]))
    return bundles


def check_bundle_floors(report, app):
    """Every bundle's binary must run on the MinimumOSVersion its own Info.plist declares (ERROR 90208)."""
    problems, floors = [], set()
    bundles = nested_bundles(app)
    for label, bundle, default_name in bundles:
        plist = os.path.join(bundle, 'Info.plist')
        declared = read_plist(plist).get('MinimumOSVersion') if os.path.isfile(plist) else None
        binary = bundle_executable(bundle, default_name)
        built = macho_minimum_os(binary) if binary else None
        if version_tuple(declared) is None or built is None:
            problems.append('{}: MinimumOSVersion {} / binary minos {} unreadable'.format(label, declared, built))
            continue
        floors.add(declared)
        if version_tuple(built) > version_tuple(declared):
            problems.append('{}: Info.plist MinimumOSVersion {} is below the binary\'s minos {}'.format(label, declared, built))
    report.check('floor', not problems, 'each of the {} bundles\' binaries supports its own MinimumOSVersion ({})'.format(
        len(bundles), ', '.join(sorted(floors, key=version_tuple))) if not problems else '; '.join(problems) + ' — App Store ERROR 90208')


def check_iaps(report, app, sg_config, bundle_id):
    """The payment pair of the configuration the artifact was built with, read back from its binaries.

    Payments ON (apple_backend_enabled true): every sg_config.iaps product id is a string in one of the
    bundle's binaries (the compiled sg_config), and no other <bundle_id>.pro.* id is (a stale hard-coded
    id would load no product on a device and fail silently). Payments OFF: no <bundle_id>.pro. string
    anywhere and sg_config.iaps empty, so a flag-off binary carries no product id at all. The family is
    the configuration's own (`bundle_id`), as in the preflight. Product ids are public (the tracked
    template lists them), so they are printed."""
    prefix = pro_product_id_prefix(bundle_id)
    pattern = pro_product_id_pattern(bundle_id)
    enabled = sg_config.get('apple_backend_enabled') is True
    configured = [item for item in (sg_config.get('iaps') or []) if isinstance(item, str) and item]
    binaries = bundle_binaries(app)
    found = {}  # product id string present in a binary -> the first binary carrying it
    for path in binaries:
        with open(path, 'rb') as f:
            data = f.read()
        for match in pattern.finditer(data):
            found.setdefault(match.group(0).decode('ascii'), os.path.basename(path))
        for item in configured:
            if item.encode('utf-8') in data:
                found.setdefault(item, os.path.basename(path))
    report.check('iaps', bool(binaries), '{} Mach-O binaries scanned (main executable, Frameworks, PlugIns)'.format(len(binaries)))
    if enabled:
        missing = [item for item in configured if item not in found]
        stray = sorted(item for item in found if item not in configured)
        where = sorted({found[item] for item in configured if item in found})
        notes = []
        if not configured:
            notes.append('sg_config.iaps is empty')
        if missing:
            notes.append('missing ' + ', '.join(missing))
        if stray:
            notes.append('stray ' + ', '.join(stray))
        report.check('iaps', not notes, 'payments on: {}/{} sg_config.iaps product ids compiled in{}{}'.format(
            len(configured) - len(missing), len(configured),
            ' (' + ', '.join(where) + ')' if where else '',
            '; ' + '; '.join(notes) if notes else ''))
    else:
        notes = []
        if configured:
            notes.append('{} sg_config.iaps product id(s) configured'.format(len(configured)))
        if found:
            notes.append(', '.join('{} in {}'.format(item, found[item]) for item in sorted(found)))
        report.check('iaps', not notes, "payments off: no '{}' string in the binaries{}".format(
            prefix, '' if not notes else ' expected; ' + '; '.join(notes)))


def configuration_sg_config(cfg):
    """sg_config as the configuration file carries it: a JSON object written as a string (BuildConfiguration.py)."""
    raw = cfg.get('sg_config')
    if isinstance(raw, str):
        raw = json.loads(raw) if raw.strip() else {}
    return raw if isinstance(raw, dict) else {}


# ---- A build that sells nothing (Guideline 5.6) --------------------------------------------------------------------

# The fork's purchase modules, and the Keychain store of SGProUI's Accounts Backup (SGKeychainBackupManager: build 6764
# linked it into every build and swept its items at launch with no screen to show them; 5.6 round 4). A token counts
# when no letter precedes it, whatever follows: the module context descriptor's C string "SGIAP", the mangled
# "5SGIAP12SGIAPManagerC", a #fileID "SGPayWall/…", a type name "SGPayWallStatusScreen" and a resource name
# "SGPayWallAssets" all match; "MSGIAPx" does not.
PAYMENT_MODULE_PATTERN = re.compile(rb'(?<![A-Za-z])(SGIAP|SGPayWall|SGProUI|SGKeychainBackupManager)')
# The .strings keys the purchase code owns. `Settings.Pro` ends at a dot or the key's end, so the Profiles keys
# (Settings.Profiles.Header) are not caught.
PAYMENT_STRING_KEY = re.compile(r'^(PayWall\.|IAP\.|Settings\.Pro(\.|$))')
# The paywall's image (Swiftgram/SGPayWall/Images.xcassets/pro.imageset), the only asset named exactly `pro`.
PAYWALL_IMAGE_NAME = 'pro'
STOREKIT_DYLIB = '/StoreKit.framework/'
STOREKIT_SWIFTUI_DYLIB = '/_StoreKit_SwiftUI.framework/'
# Upstream Telegram's StoreKit user. InAppPurchaseManager (StoreKit 1: SKPaymentQueue, SKProductsRequest,
# SKMutablePayment, SKErrorDomain) and AuthorizationSequencePaymentScreen / AppDelegate link into the same
# framework as TelegramUI; rules_apple autolinks StoreKit there. A binary that links StoreKit without carrying
# this module links it for fork code.
UPSTREAM_STOREKIT_MODULE = b'InAppPurchaseManager'
# The only StoreKit Swift API upstream calls (AppDelegate openSubscriptions: AppStore.showManageSubscriptions(in:),
# iOS 15+) and its async function pointer. StoreKit 1 is Objective-C (_OBJC_CLASS_$_SK…, _SKErrorDomain) and
# never mangles as 8StoreKit. Every other Swift StoreKit reference — Product, Transaction, VerificationResult,
# AppStore.sync, AppStore.canMakePayments, StoreKitError (0aB5ErrorO), String(BackingValue) — is SGIAP's
# StoreKit 2 code (read from the symbols of a flag-off device build of release/appstore, 2026-11-13).
UPSTREAM_STOREKIT_SWIFT = (
    b'$s8StoreKit03AppA0O23showManageSubscriptions2inySo13UIWindowSceneC_tYaKFZ',
    b'$s8StoreKit03AppA0O23showManageSubscriptions2inySo13UIWindowSceneC_tYaKFZTu',
)
UPSTREAM_STOREKIT_TYPEREF_PREFIX = b'8StoreKit03AppA0O23showManageSubscriptions'
MANGLED_TOKEN_BYTES = frozenset(b'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$')
# Text the release binary must not contain: the receipt-based environment check, the restriction-bypass
# caption, the inherited brand and bot list, the AI assistant's endpoint, the test launch arguments and the
# removed Auto Proxy. (needle, case-insensitive)
FORBIDDEN_LITERALS = (
    ('sandboxReceipt', False),
    ('due to App Store Guidelines', False),
    ('novagram', True),
    ('api.anthropic.com', False),
    ('--delete-test-account', False),
    ('--ui-test', False),
    ('autoproxy', True),
)

# Zenlygram's own purchase engine, by name (App Store Guideline 5.6). The monetization policy (the server's free /
# paid switch), the trial, the App Store purchase requests, the StoreKit snapshot, the Apple provenance ledger, the
# attach outbox, the local grace, the Tasks sponsor proof, the purchase analytics, the subscription rows, and the
# entitlement's gate with its server channel (the capability vocabulary, the evaluated decision and its mirror, the
# claims that say what an account may use, the GET of the entitlement, the APNs token sent to our server and the
# silent refresh hint, and the Postbox replay's retained-history capture flag — 2026-12-10/11, 5.6 round 4) are
# compiled only under SG_PAYMENTS (Swiftgram/SGEntitlement, SGEntitlementUI, SGCustomerSync, SGTasks, SGSettingsCatalog,
# SGSettingsUI, SGChatLockFlows, SGSimpleSettings, ChatListUI, TelegramCore, TelegramUI, the Notification Service,
# SGConfig), so a payments-off binary holds none of these names — not in a string section, not in Swift reflection
# metadata, not in a symbol name, and not as a Swift short-string immediate. Such a binary
# keeps the linked session alone (bind, rotation without a push token, logout) and reads a token only as that
# session's record (iss, sub, tgid, dev, iat, exp, jti, ver). Upstream Telegram's own Premium / Stars code uses none
# of them (checked against a payments-off release build when the list was written). Plain byte needles; the two that
# need a boundary are regular expressions (PURCHASE_ENGINE_PATTERNS).
PURCHASE_ENGINE_NAMES = (
    # the monetization policy: its endpoint, media types, audience and slot
    '/v1/monetization', 'zenlygram.monetization', 'zenlygram-monetization', 'zg.ent.policy.v1',
    'trial_days', 'local_grace_days',
    # the trial and the App Store purchase requests, their proofs, fields and refusals
    'trial/start', 'apple/prepare', 'apple/attach', 'apple-orphan', 'apple-restore',
    'signed_transaction', 'original_transaction_id', 'revoked_transactions', 'apple_source', 'trial_ends_at',
    'trial_already_used', 'trial_device_cap', 'trial_device_blocked', 'trial_paused', 'trial_disabled',
    'invalid_product', 'unknown_product', 'invalid_transaction', 'fallback_until',
    'apple_jws_invalid', 'apple_subscription_conflict', 'apple_family_shared', 'apple_environment_mismatch',
    'apple_transaction_invalid', 'apple_temporarily_unavailable',
    # what the purchase code stores
    'zg.ent.storekit.v1', 'zg.ent.apple.provenance', 'apple.outbox.v1', 'grace.firstlaunch.v1', 'grace.firstpaid.v1',
    # its captions, and the paywall's "iOS update required" (StoreKit 2 needs iOS 15; build 6764 still carried it as an
    # unreachable stand-in for the paywall of upstream Swiftgram's Pro app icons, removed 2026-12-10)
    'Entitlement.Message.SubscriptionEnded', 'Entitlement.Message.PaidModeNotice',
    'Entitlement.Message.ReconnectToRestore', 'Entitlement.Message.Trial', 'Entitlement.Message.PurchaseNeedsHelp',
    'Entitlement.Message.NotLinked', 'Entitlement.Message.UpdateTheApp', 'Common.UpdateOS',
    # the purchase analytics
    'pro.screen_view', 'pro.plan_select', 'pro.purchase_', 'pro.trial_start', 'zg.paywall',
    # the build configuration's purchase pair (Make.py leaves both out of a payments-off sg_config)
    'apple_backend_enabled',
    # the Tasks sponsor proof: another signed-in account's genuine grant sent beside a list / task create — its body
    # field, its type (build 6760 still carried both) and the member that picks it (internal: a debug build names it).
    # Not `creationProof`: SGTasks' batch reserve (`creationProofReserve`) is in every build
    'creation_proof', 'SGTasksCreationProof', 'tasksCreationProof',
    # the entitlement's gate (build 6764 still carried it, always allowing): the capability vocabulary, the gated and
    # ungated actions, the gate's answer, the evaluated decision and where it came from, the mirror for the extensions
    # (its type and its defaults key) and the capture flag mirrored from it — the reduction, and the App Group key and
    # setting the Postbox replay read (SGSimpleSettings and TelegramCore compile them only under SG_PAYMENTS)
    'SGEntitlementGatedAction', 'SGEntitlementUnrestrictedAction', 'SGEntitlementCapability', 'GateResult',
    'refusedByThisBuild', 'SGEntitlementDegradedReason', 'SGEntitlementEvaluator', 'freeAccess', 'SGEntitlementMirrorStore',
    'zg.ent.mirror', 'retainedHistoryCaptureBlockedFlag', 'SGEntitlementRetainedHistoryCapture', 'editHistoryCaptureBlocked',
    # what a token says an account may use (a payments-off build decodes only the session's identity from it)
    'grace_days', 'account_ent', 'account_until', 'SGEntitlementAccountGrant',
    # the server's channel to the app: the APNs token sent to our server and its receipt in the session item, the
    # silent refresh hint, and the assertion exchange only Lenta (a build that sells) calls
    'push_token', 'pushTokenDigest', 'isRefreshPush', 'handleSilentPush', 'SGEntitlementPushRefresh',
    'SGEntitlementPushTelemetry', 'featureAssertion',
    # the types
    'SGEntitlementStoreKit', 'SGEntitlementLocalGrace', 'SGEntitlementPaidModeMark', 'SGEntitlementApple',
    'SGEntitlementOutbox', 'SGEntitlementPolicyMode', 'SGEntitlementPolicyVerifier', 'SGEntitlementPolicyState',
    'SGEntitlementPurchaseAuthorization', 'SGEntitlementTrialResult', 'SGEntitlementMirrorDecision',
    'SGEntitlementPolicyOutcome', 'SGEntitlementPolicyAcceptance', 'SGEntitlementPolicyRejection',
    'SGAnalyticsProSource', 'SGAnalyticsProMode', 'SGAnalyticsProductId', 'SGAnalyticsBasePlanId',
    'SGAnalyticsPurchaseFailReason', 'SGAnalyticsRail', 'SGAnalyticsRestoreOutcome', 'SGAnalyticsTrialOutcome',
    # the members
    'paywallEntry', 'PaywallEntry', 'storeKitWithheld', 'storeKitFallback', 'StoreKitFallback', 'offersNewSubscriptions',
    'storeKitTransactionsDidChange', 'refreshMonetizationPolicy', 'takePaidModeNotice', 'purchaseRowKeys',
    'serverTrialDays', 'monetizationMode', 'isAppleBackendEnabled', 'appleBackendEnabled', 'localGraceEndsAt',
    'paidModeMark', 'proSubscription', 'proRestorePurchases', 'postSGReceipt', 'namesSubscription',
    'showsSubscriptionWithoutGrant', 'billingEmphasised', 'zenlygramPro', 'sgProEntry', 'showsProSurfaces',
    'knowsProducts',
)
# (label, pattern): `pro.restore`, the `zg.pro` screen and the `Settings.Pro` caption keys, which a longer name
# may legitimately start with (`Settings.Profiles.Header` is not a Pro key).
PURCHASE_ENGINE_PATTERNS = (
    ('pro.restore', re.compile(rb'(?<![A-Za-z0-9_])pro\.restore(?![A-Za-z0-9_])')),
    ('zg.pro', re.compile(rb'(?<![A-Za-z0-9_.])zg\.pro(?![A-Za-z0-9_.])')),
    ('Settings.Pro', re.compile(rb'Settings\.Pro(?![A-Za-z0-9_])')),
)

MH_MAGIC_64 = 0xFEEDFACF
FAT_MAGIC = 0xCAFEBABE
FAT_MAGIC_64 = 0xCAFEBABF
CPU_TYPE_ARM64 = 0x0100000C
LC_SEGMENT_64 = 0x19
DYLIB_COMMANDS = (0x0C, 0x80000018, 0x8000001F, 0x20, 0x80000023)  # LOAD, LOAD_WEAK, REEXPORT, LAZY_LOAD, LOAD_UPWARD
S_ATTR_PURE_INSTRUCTIONS = 0x80000000
S_ATTR_SOME_INSTRUCTIONS = 0x00000400


def builds_without_payments(sg_config):
    """The configuration sells nothing: the pair from which Make.py derives --//Telegram:enablePayments is off."""
    configured = [item for item in (sg_config.get('iaps') or []) if isinstance(item, str) and item]
    return sg_config.get('apple_backend_enabled') is not True and not configured


def macho_slices(data):
    """(cputype, offset) of each 64-bit Mach-O image in `data` (thin or fat); [] for anything else."""
    if len(data) < 32:
        return []
    magic_le = int.from_bytes(data[:4], 'little')
    if magic_le == MH_MAGIC_64:
        return [(int.from_bytes(data[4:8], 'little'), 0)]
    magic_be = int.from_bytes(data[:4], 'big')
    if magic_be not in (FAT_MAGIC, FAT_MAGIC_64):
        return []
    count = int.from_bytes(data[4:8], 'big')
    entry = 20 if magic_be == FAT_MAGIC else 32
    slices = []
    for index in range(min(count, 64)):
        base = 8 + index * entry
        if base + entry > len(data):
            break
        cputype = int.from_bytes(data[base:base + 4], 'big')
        if magic_be == FAT_MAGIC:
            offset = int.from_bytes(data[base + 8:base + 12], 'big')
        else:
            offset = int.from_bytes(data[base + 8:base + 16], 'big')
        if offset + 32 <= len(data) and int.from_bytes(data[offset:offset + 4], 'little') == MH_MAGIC_64:
            slices.append((cputype, offset))
    return slices


def macho_load_commands(data, base):
    """(cmd, offset, size) of the load commands of the 64-bit image at `base`."""
    ncmds = int.from_bytes(data[base + 16:base + 20], 'little')
    offset = base + 32
    commands = []
    for _ in range(ncmds):
        if offset + 8 > len(data):
            break
        cmd = int.from_bytes(data[offset:offset + 4], 'little')
        size = int.from_bytes(data[offset + 4:offset + 8], 'little')
        if size < 8:
            break
        commands.append((cmd, offset, size))
        offset += size
    return commands


def macho_linked_dylibs(data):
    """Install names of every dylib any slice of the binary links (LC_LOAD_DYLIB and its weak/lazy/re-export kin)."""
    names = []
    for _cputype, base in macho_slices(data):
        for cmd, offset, size in macho_load_commands(data, base):
            if cmd in DYLIB_COMMANDS and size >= 24:
                name_offset = int.from_bytes(data[offset + 8:offset + 12], 'little')
                raw = data[offset + name_offset:offset + size].split(b'\0', 1)[0]
                names.append(raw.decode('utf-8', 'replace'))
    return names


def macho_arm64_code(data):
    """The bytes of every instruction section of each arm64 slice."""
    chunks = []
    for cputype, base in macho_slices(data):
        if cputype != CPU_TYPE_ARM64:
            continue
        for cmd, offset, size in macho_load_commands(data, base):
            if cmd != LC_SEGMENT_64:
                continue
            nsects = int.from_bytes(data[offset + 64:offset + 68], 'little')
            for index in range(nsects):
                section = offset + 72 + index * 80
                if section + 80 > offset + size:
                    break
                sect_size = int.from_bytes(data[section + 40:section + 48], 'little')
                sect_offset = int.from_bytes(data[section + 48:section + 52], 'little')
                flags = int.from_bytes(data[section + 64:section + 68], 'little')
                if flags & (S_ATTR_PURE_INSTRUCTIONS | S_ATTR_SOME_INSTRUCTIONS) and sect_size:
                    chunks.append(data[base + sect_offset:base + sect_offset + sect_size])
    return chunks


MOV_WIDE = re.compile(rb'[\x80-\xff][\x52\x72\xd2\xf2]')  # bytes 2–3 of MOVZ/MOVK (W and X), little endian


def swift_short_string_immediates(code, window=24):
    """The Swift small strings an arm64 instruction stream builds in registers.

    An optimized Swift build keeps a literal of at most 15 UTF-8 bytes out of __cstring: it materializes the two
    64-bit words of the String with MOVZ + MOVK chains — the first word holds bytes 0–7, the second bytes 8–14 and,
    in its top byte, the discriminator 0xE0 | count (0xA0 | count when not ASCII). Every register value a chain
    completes is collected; each discriminator word is paired with every completed word within `window`
    instructions, and the pair is decoded. Returns the set of decoded strings (bytes)."""
    values = []      # (instruction index, value) of each completed chain
    chains = {}      # register -> (instruction index, value) of the chain being built
    for match in MOV_WIDE.finditer(code):
        position = match.start() - 2
        if position % 4:
            continue
        word = int.from_bytes(code[position:position + 4], 'little')
        top = word >> 23
        register = word & 31
        shift = 16 * ((word >> 21) & 3)
        immediate = (word >> 5) & 0xFFFF
        index = position // 4
        if top in (0x1A5, 0xA5):            # MOVZ X / W: a new chain
            if register in chains:
                values.append(chains[register])
            if top == 0xA5 and shift > 16:
                continue
            chains[register] = (index, immediate << shift)
        elif top in (0x1E5, 0xE5):          # MOVK X / W: insert 16 bits
            if register not in chains or (top == 0xE5 and shift > 16):
                continue
            _start, value = chains[register]
            chains[register] = (index, (value & ~(0xFFFF << shift)) | (immediate << shift))
    values.extend(chains.values())
    values.sort()
    found = set()
    for position, (index, value) in enumerate(values):
        discriminator = value >> 56
        count = discriminator & 0x0F
        if discriminator >> 4 not in (0xE, 0xA) or count == 0:
            continue
        second = value.to_bytes(8, 'little')
        tail = second[:max(0, count - 8)]
        if any(second[max(0, count - 8):7]):
            continue
        low = position
        while low > 0 and index - values[low - 1][0] <= window:
            low -= 1
        high = position
        while high + 1 < len(values) and values[high + 1][0] - index <= window:
            high += 1
        for other in range(low, high + 1):
            if other == position:
                continue
            text = values[other][1].to_bytes(8, 'little')[:min(count, 8)] + tail
            if len(text) == count and b'\0' not in text:
                found.add(text)
    return found


def macho_mangled_tokens(data, needle):
    """Each maximal run of mangled-name characters ([0-9A-Za-z_$]) containing `needle`, deduplicated, as
    (token, offset of the needle in it, the byte before the run: -1 at the start of the data)."""
    tokens = set()
    for match in re.finditer(re.escape(needle), data):
        start = match.start()
        while start > 0 and data[start - 1] in MANGLED_TOKEN_BYTES and match.start() - start < 2048:
            start -= 1
        end = match.end()
        while end < len(data) and data[end] in MANGLED_TOKEN_BYTES and end - match.end() < 2048:
            end += 1
        tokens.add((data[start:end], match.start() - start, data[start - 1] if start > 0 else -1))
    return tokens


def storekit_swift_references(data):
    """The StoreKit Swift references (symbol names and type references) upstream Telegram does not make."""
    stray = set()
    for token, at, before in macho_mangled_tokens(data, b'8StoreKit'):
        if at > 0 and token[at - 1:at].isdigit():
            continue  # "18StoreKit…" is another identifier's length prefix, not the StoreKit module
        if at == 0 and before >= 0x80:
            # A fragment of the export trie (its edges are cut anywhere and follow ULEB128 bytes), e.g. the
            # tail "8StoreKit…" of SGEntitlement's own `cachedStoreKit` property: never the StoreKit module.
            # Type references in __swift5_* metadata follow a NUL or a symbolic-reference byte (0x01–0x1F).
            continue
        dollar = token.rfind(b'$s', 0, at)
        if dollar >= 0:
            # A symbol name (an import in the chained fixups / symbol table, or a local symbol of a debug build).
            symbol = token[dollar:]
            if symbol not in UPSTREAM_STOREKIT_SWIFT:
                stray.add(symbol.decode('ascii', 'replace'))
        elif not (at == 0 and token.startswith(UPSTREAM_STOREKIT_TYPEREF_PREFIX)):
            # A mangled type reference (__swift5_typeref, reflection): upstream names no StoreKit Swift type.
            stray.add(token.decode('ascii', 'replace'))
    for token, _at, _before in macho_mangled_tokens(data, b'17_StoreKit_SwiftUI'):
        stray.add(token.decode('ascii', 'replace'))
    return stray


def find_literals(data, code_strings):
    """Which FORBIDDEN_LITERALS a binary carries: needle -> 'bytes' / 'immediate'."""
    hits = {}
    for needle, folded in FORBIDDEN_LITERALS:
        raw = needle.encode('ascii')
        pattern = re.compile(re.escape(raw), re.I if folded else 0)
        if pattern.search(data):
            hits[needle] = 'bytes'
        elif any(pattern.search(text) for text in code_strings):
            hits[needle] = 'Swift short-string immediate'
    return hits


def find_purchase_engine_names(data, code_strings):
    """Which PURCHASE_ENGINE_NAMES / PURCHASE_ENGINE_PATTERNS a binary carries: name -> 'bytes' / 'immediate'."""
    hits = {}
    for name in PURCHASE_ENGINE_NAMES:
        raw = name.encode('ascii')
        if data.find(raw) != -1:
            hits[name] = 'bytes'
        elif any(raw in text for text in code_strings):
            hits[name] = 'Swift short-string immediate'
    for label, pattern in PURCHASE_ENGINE_PATTERNS:
        if pattern.search(data):
            hits[label] = 'bytes'
        elif any(pattern.search(text) for text in code_strings):
            hits[label] = 'Swift short-string immediate'
    return hits


def read_strings_entries(path):
    """A .strings / .stringsdict file (binary, XML or old-style text plist) as its dictionary, or None when unreadable.
    An empty file is an empty table: a debug build bundles the languages Telegram ships no table for (ar, be, …) as
    zero-byte Localizable.strings, which the system reads as a table without entries."""
    with open(path, 'rb') as f:
        raw = f.read()
    if not raw.strip():
        return {}
    try:
        table = plistlib.loads(raw)
    except Exception:
        proc = subprocess.run(['plutil', '-convert', 'xml1', '-o', '-', path], capture_output=True)
        if proc.returncode != 0:
            return None
        try:
            table = plistlib.loads(proc.stdout)
        except Exception:
            return None
    return table if isinstance(table, dict) else None


def read_strings_table(path):
    """The keys of a .strings / .stringsdict file (binary, XML or old-style text plist), or None when unreadable."""
    table = read_strings_entries(path)
    return list(table.keys()) if table is not None else None


def strings_texts(value):
    """Every text of a string table's value: the string itself, or each string inside a .stringsdict entry."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings_texts(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings_texts(item)


def asset_catalog_names(car):
    """The asset names of an Assets.car (`xcrun assetutil --info`), or None when it cannot be read."""
    proc = subprocess.run(['xcrun', 'assetutil', '--info', car], capture_output=True)
    if proc.returncode != 0:
        return None
    try:
        entries = json.loads(proc.stdout.decode('utf-8', 'replace'))
    except ValueError:
        return None
    if not isinstance(entries, list):
        return None
    return {entry['Name'] for entry in entries if isinstance(entry, dict) and isinstance(entry.get('Name'), str)}


def bundle_files(app, suffixes):
    found = []
    for dirpath, _dirs, files in os.walk(app):
        for name in sorted(files):
            if name.endswith(suffixes):
                found.append(os.path.join(dirpath, name))
    return sorted(found)


def check_no_payments(report, app):
    """Guideline 5.6: a build that sells nothing carries no purchase code, no purchase text and no paywall image."""
    rel = lambda path: os.path.relpath(path, app)
    binaries = bundle_binaries(app)
    module_hits, storekit_links, swiftui_links, stray_storekit, literal_hits, engine_hits = {}, [], [], {}, {}, {}
    for path in binaries:
        with open(path, 'rb') as f:
            data = f.read()
        name = os.path.basename(path)
        modules = sorted({m.group(1).decode('ascii') for m in PAYMENT_MODULE_PATTERN.finditer(data)})
        if modules:
            module_hits[name] = modules
        dylibs = macho_linked_dylibs(data)
        if any(STOREKIT_DYLIB in d for d in dylibs):
            storekit_links.append((name, UPSTREAM_STOREKIT_MODULE in data))
        if any(STOREKIT_SWIFTUI_DYLIB in d for d in dylibs):
            swiftui_links.append(name)
        stray = storekit_swift_references(data)
        if stray:
            stray_storekit[name] = sorted(stray)
        code_strings = set()
        for chunk in macho_arm64_code(data):
            code_strings |= swift_short_string_immediates(chunk)
        hits = find_literals(data, code_strings)
        if hits:
            literal_hits[name] = hits
        hits = find_purchase_engine_names(data, code_strings)
        if hits:
            engine_hits[name] = hits

    paths = [rel(os.path.join(d, n)) for d, dirs, files in os.walk(app) for n in dirs + files]
    named_paths = sorted(p for p in paths if PAYMENT_MODULE_PATTERN.search(p.encode('utf-8')))
    notes = ['{} ({})'.format(name, ', '.join(mods)) for name, mods in sorted(module_hits.items())]
    if named_paths:
        notes.append('bundle paths ' + ', '.join(named_paths[:5]) + (' …' if len(named_paths) > 5 else ''))
    report.check('payments', bool(binaries) and not notes, 'no SGIAP / SGPayWall / SGProUI / SGKeychainBackupManager module or symbol in {} Mach-O binaries'.format(len(binaries))
                 if not notes else 'purchase modules in the binary: ' + '; '.join(notes) + ' — a build without payments must not link them')

    foreign = [name for name, upstream in storekit_links if not upstream]
    upstream = [name for name, carries in storekit_links if carries]
    notes = []
    if foreign:
        notes.append('StoreKit linked by {} without upstream InAppPurchaseManager'.format(', '.join(foreign)))
    if swiftui_links:
        notes.append('_StoreKit_SwiftUI linked by ' + ', '.join(swiftui_links))
    report.check('payments', not notes, 'StoreKit linked only where upstream InAppPurchaseManager is ({})'.format(', '.join(upstream) or 'nowhere')
                 if not notes else '; '.join(notes))
    notes = []
    for name, refs in sorted(stray_storekit.items()):
        notes.append('{}: {} reference(s), e.g. {}'.format(name, len(refs), ', '.join(refs[:3])))
    report.check('payments', not notes, 'no StoreKit Swift API beyond upstream AppStore.showManageSubscriptions(in:)'
                 if not notes else 'StoreKit 2 code in the binary (not upstream Telegram\'s): ' + '; '.join(notes))

    tables = bundle_files(app, ('.strings', '.stringsdict'))
    unreadable, keyed = [], {}
    for path in tables:
        keys = read_strings_table(path)
        if keys is None:
            unreadable.append(rel(path))
            continue
        bad = sorted(k for k in keys if isinstance(k, str) and PAYMENT_STRING_KEY.match(k))
        if bad:
            keyed[rel(path)] = bad
    notes = ['{}: {} key(s), e.g. {}'.format(path, len(keys), ', '.join(keys[:3])) for path, keys in sorted(keyed.items())]
    if unreadable:
        notes.append('unreadable: ' + ', '.join(unreadable))
    if not tables:
        notes.append('no string table found')
    report.check('payments', not notes, 'no PayWall. / IAP. / Settings.Pro key in {} string tables'.format(len(tables))
                 if not notes else 'purchase strings shipped: ' + '; '.join(notes))

    cars = bundle_files(app, ('Assets.car',))
    unreadable, holders = [], []
    for car in cars:
        names = asset_catalog_names(car)
        if names is None:
            unreadable.append(rel(car))
        elif PAYWALL_IMAGE_NAME in names:
            holders.append(rel(car))
    notes = []
    if holders:
        notes.append("the paywall image '{}' (SGPayWallAssets) is in {}".format(PAYWALL_IMAGE_NAME, ', '.join(holders)))
    if unreadable:
        notes.append('assetutil could not read ' + ', '.join(unreadable))
    if not cars:
        notes.append('no Assets.car found')
    report.check('payments', not notes, "no '{}' image in {} Assets.car".format(PAYWALL_IMAGE_NAME, len(cars))
                 if not notes else '; '.join(notes))

    notes = ['{}: {}'.format(name, ', '.join('{} ({})'.format(needle, how) for needle, how in hits.items()))
             for name, hits in sorted(literal_hits.items())]
    report.check('payments', not notes, 'none of {} in the binaries (bytes and Swift short-string immediates)'.format(
        ', '.join(needle for needle, _ in FORBIDDEN_LITERALS)) if not notes else 'forbidden literals: ' + '; '.join(notes))

    notes = ['{}: {}'.format(name, ', '.join('{} ({})'.format(needle, how) for needle, how in sorted(hits.items())))
             for name, hits in sorted(engine_hits.items())]
    report.check('payments', not notes, "no name of Zenlygram's purchase engine in the binaries ({} names: the monetization policy, the trial, "
                 'the App Store purchase requests, StoreKit snapshot, Apple ledger, attach outbox, local grace, Tasks sponsor proof, '
                 'purchase analytics, the entitlement gate and its push)'.format(
                     len(PURCHASE_ENGINE_NAMES) + len(PURCHASE_ENGINE_PATTERNS))
                 if not notes else 'purchase-engine names in the binary: ' + '; '.join(notes) + ' — they compile only under SG_PAYMENTS')


# The App Privacy label of the App Store record (appstore/CHECKLIST.md "App Privacy"; owner decision 2026-12-06: 8
# types, each linked to the user, none used for tracking), as the two manifests that carry Zenlygram's own collection
# declare it: the app's (Telegram/Telegram-iOS/PrivacyInfo.xcprivacy) and TelegramUIFramework's
# (Telegram/ExtensionPrivacy/TelegramUI/PrivacyInfo.xcprivacy, byte-identical). Every other manifest declares no
# collected data. App Store Connect never takes its answers from a manifest, so a label change is made on the record,
# here, in both manifests and in the CHECKLIST table at once (tests/test_ipa_check_privacy.py pins the last three to
# this table).
APP_FUNCTIONALITY = 'NSPrivacyCollectedDataTypePurposeAppFunctionality'
ANALYTICS = 'NSPrivacyCollectedDataTypePurposeAnalytics'
APP_PRIVACY_LABEL = {
    'NSPrivacyCollectedDataTypeName': frozenset({APP_FUNCTIONALITY}),
    'NSPrivacyCollectedDataTypePhoneNumber': frozenset({APP_FUNCTIONALITY, ANALYTICS}),
    'NSPrivacyCollectedDataTypeUserID': frozenset({APP_FUNCTIONALITY, ANALYTICS}),
    'NSPrivacyCollectedDataTypeDeviceID': frozenset({APP_FUNCTIONALITY, ANALYTICS}),
    'NSPrivacyCollectedDataTypeProductInteraction': frozenset({APP_FUNCTIONALITY, ANALYTICS}),
    'NSPrivacyCollectedDataTypeOtherUserContent': frozenset({APP_FUNCTIONALITY}),
    'NSPrivacyCollectedDataTypeOtherDiagnosticData': frozenset({APP_FUNCTIONALITY, ANALYTICS}),
    'NSPrivacyCollectedDataTypeOtherDataTypes': frozenset({APP_FUNCTIONALITY, ANALYTICS}),
}
# A lite build (docs/lite.md, --lite) sends nothing to Zenlygram's server: its two label manifests
# (Telegram/LitePrivacy/App and Telegram/LitePrivacy/TelegramUI, byte-identical, selected by //Telegram:zenlygramLite)
# declare only what the code it keeps collects, Google reCAPTCHA's device id and interaction signals for Telegram's own
# sign-up check (App Functionality; PerformanceData stays off as on the full label, owner decision 2026-12-06). The App
# Store record of a lite release carries this label.
APP_PRIVACY_LABEL_LITE = {
    'NSPrivacyCollectedDataTypeDeviceID': frozenset({APP_FUNCTIONALITY}),
    'NSPrivacyCollectedDataTypeProductInteraction': frozenset({APP_FUNCTIONALITY}),
}
PRIVACY_MANIFEST = 'PrivacyInfo.xcprivacy'
# Relative to the .app: the two manifests that carry the label.
LABEL_MANIFESTS = (PRIVACY_MANIFEST, 'Frameworks/TelegramUIFramework.framework/' + PRIVACY_MANIFEST)


def privacy_short_name(value, prefix):
    return value[len(prefix):] if isinstance(value, str) and value.startswith(prefix) else repr(value)


def privacy_purposes_text(purposes):
    if not isinstance(purposes, (list, tuple, set, frozenset)):
        return repr(purposes)
    return ', '.join(sorted(privacy_short_name(p, 'NSPrivacyCollectedDataTypePurpose') for p in purposes)) or 'none'


def collected_data_problems(manifest, label):
    """How a parsed manifest's NSPrivacyCollectedDataTypes differs from `label` ({type: purposes}, every type linked
    and not tracking), as short phrases; [] when they agree. An empty label means: nothing collected."""
    entries = manifest.get('NSPrivacyCollectedDataTypes', [])
    if not isinstance(entries, list):
        return ['NSPrivacyCollectedDataTypes is not an array']
    problems, seen = [], set()
    for entry in entries:
        kind = entry.get('NSPrivacyCollectedDataType') if isinstance(entry, dict) else None
        if not isinstance(kind, str):
            problems.append('an entry without NSPrivacyCollectedDataType')
            continue
        name = privacy_short_name(kind, 'NSPrivacyCollectedDataType')
        if kind in seen:
            problems.append(name + ' declared twice')
            continue
        seen.add(kind)
        if kind not in label:
            problems.append(name + ' is not on the label' if label else 'collects ' + name)
            continue
        if entry.get('NSPrivacyCollectedDataTypeLinked') is not True:
            problems.append(name + ' is not linked')
        if entry.get('NSPrivacyCollectedDataTypeTracking') is not False:
            problems.append(name + ' is not declared tracking = false')
        purposes = entry.get('NSPrivacyCollectedDataTypePurposes')
        exact = (isinstance(purposes, list) and all(isinstance(p, str) for p in purposes)
                 and len(set(purposes)) == len(purposes) and set(purposes) == set(label[kind]))
        if not exact:
            problems.append('{} purposes {} (label: {})'.format(name, privacy_purposes_text(purposes), privacy_purposes_text(label[kind])))
    for kind in sorted(set(label) - seen):
        problems.append(privacy_short_name(kind, 'NSPrivacyCollectedDataType') + ' missing')
    return problems


def check_privacy_manifests(report, app, lite=False):
    """A manifest ships as written: an XML comment is plain text in the bundle (6760 carried descriptions of the removed
    purchase code that way), so none may have one. The app's and TelegramUIFramework's declare exactly
    APP_PRIVACY_LABEL (APP_PRIVACY_LABEL_LITE for a lite build); every other one collects nothing; none tracks."""
    label = APP_PRIVACY_LABEL_LITE if lite else APP_PRIVACY_LABEL
    label_name = 'APP_PRIVACY_LABEL_LITE' if lite else 'APP_PRIVACY_LABEL'
    rel = lambda path: os.path.relpath(path, app)
    paths = [path for path in bundle_files(app, (PRIVACY_MANIFEST,)) if os.path.basename(path) == PRIVACY_MANIFEST]
    commented, notes = [], []
    for path in paths:
        with open(path, 'rb') as f:
            data = f.read()
        if b'<!--' in data:
            commented.append(rel(path))
        try:
            manifest = plistlib.loads(data)
        except Exception:
            notes.append('{}: not a property list'.format(rel(path)))
            continue
        if not isinstance(manifest, dict):
            notes.append('{}: not a dictionary'.format(rel(path)))
            continue
        problems = []
        if manifest.get('NSPrivacyTracking', False) is not False:
            problems.append('NSPrivacyTracking is not false')
        if manifest.get('NSPrivacyTrackingDomains'):
            problems.append('tracking domains {}'.format(manifest.get('NSPrivacyTrackingDomains')))
        problems += collected_data_problems(manifest, label if rel(path) in LABEL_MANIFESTS else {})
        if problems:
            notes.append('{}: {}'.format(rel(path), ', '.join(problems)))
    for missing in (m for m in LABEL_MANIFESTS if not os.path.isfile(os.path.join(app, m))):
        notes.append('{}: missing'.format(missing))

    if not paths:
        report.check('privacy', False, 'no PrivacyInfo.xcprivacy found')
    else:
        report.check('privacy', not commented, 'no XML comment in {} PrivacyInfo.xcprivacy files'.format(len(paths)) if not commented
                     else 'XML comments ship as plain text in ' + ', '.join(commented) + ' — remove them (the explanations belong in appstore/CHECKLIST.md)')
    report.check('privacy', not notes, 'collected data = the {}App Privacy label ({} types, linked, not tracking) in the app and TelegramUIFramework '
                 'manifests, none in the other {}; no tracking'.format('lite build\'s ' if lite else '', len(label), max(0, len(paths) - len(LABEL_MANIFESTS)))
                 if not notes else 'the privacy manifests differ from the App Privacy label ({}, {}): '.format(
                     label_name, 'docs/lite.md' if lite else 'appstore/CHECKLIST.md') + '; '.join(notes))


# The consent texts a build that sells nothing bundles (App Store Guideline 5.6; owner decision 2026-12-06): the current
# text alone. Versions 1 and 2 describe Zenlygram Pro, the subscription and the purchase flows, so such a build bundles
# //Swiftgram/SGCustomerSync:SGCustomerSyncResourcesCurrentText (written by Tools/consent-shipped-tree.py) under the
# bundle name of the whole vendored tree. The wording below is in v1 / v2 and in no current text.
CONSENT_BUNDLE_NAME = 'SGCustomerSyncResources.bundle'
CONSENT_LOCALES = ('uz', 'ru', 'en')
CONSENT_SOURCE = os.path.join(ROOT, 'Swiftgram', 'SGCustomerSync', 'Resources', 'consent')
CONSENT_PURCHASE_WORDING = ('Zenlygram Pro', 'ZenlyPayBot', 'free or paid', 'subscri', 'подписк', 'obuna')
# sg_config as BuildConfig embeds it (a JSON C string): its consent_mode, whatever the value.
CONSENT_MODE_PATTERN = re.compile(rb'"consent_mode"\s*:\s*"([^"\x00]{0,32})"')
# The app's one consent mode (2026-12-10): the "consent required" mode, its blocking wall, its decline page and their
# copy were removed, so a configuration names this mode or none (BuildConfiguration.CONSENT_MODES).
CONSENT_MODE = 'optional'
# The keys of the removed mode, matched whole (Consent.Wall.Summary is not Consent.Wall.Summary.Optional, which stays):
# its mode note, its summaries (with and without the subscription), its withdraw sentence and the paywall's Link
# notice for it. Every Consent.Declined.* key went with the decline page (its Back caption is Consent.Wall.Back now).
REMOVED_CONSENT_KEYS = (
    'Consent.Wall.ModeNote.Required',
    'Consent.Wall.Summary',
    'Consent.Wall.Summary.Free',
    'DataConsent.Withdraw.Required',
    'PayWall.LinkAccount.Notice.Required',
)
REMOVED_CONSENT_KEY_PREFIX = 'Consent.Declined.'
# In a Mach-O, besides the keys: the decline page's type and its accessibility identifiers (zg.consent.declined,
# .back, .logout, .switch). Every needle is longer than 15 bytes, so it is never a Swift short-string immediate.
REMOVED_CONSENT_NAMES = (REMOVED_CONSENT_KEY_PREFIX, 'SGConsentDeclinedPage', 'zg.consent.declined')
# What may follow a key inside a longer key: a key ends where none of these follows.
STRING_KEY_CHARACTERS = frozenset(b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._')


def read_json_file(path):
    with open(path, 'rb') as f:
        return json.loads(f.read().decode('utf-8'))


def consent_tree_problems(root, source=CONSENT_SOURCE):
    """How a bundled `consent` directory differs from the current text alone (as short phrases; [] when it is that)."""
    try:
        manifest = read_json_file(os.path.join(root, 'manifest.json'))
    except (OSError, ValueError) as error:
        return ['consent/manifest.json unreadable ({})'.format(error.__class__.__name__)]
    if not isinstance(manifest, dict) or type(manifest.get('current_version')) is not int:
        return ['consent/manifest.json has no integer current_version']
    current = manifest['current_version']
    versions = manifest.get('versions')
    problems = []
    if manifest.get('min_valid_version') != current:
        problems.append('min_valid_version {!r} is not current_version {}'.format(manifest.get('min_valid_version'), current))
    if not isinstance(versions, dict) or set(versions) != {str(current)}:
        listed = ', '.join(sorted(versions)) if isinstance(versions, dict) else repr(versions)
        problems.append('the manifest lists versions {} (only {} may ship)'.format(listed, current))
    try:
        vendored = read_json_file(os.path.join(source, 'manifest.json'))
    except (OSError, ValueError):
        vendored = None
    if not isinstance(vendored, dict):
        problems.append('no vendored consent manifest to compare with')
    else:
        if vendored.get('current_version') != current:
            problems.append('version {} is not the vendored current text ({})'.format(current, vendored.get('current_version')))
        vendored_versions = vendored.get('versions') if isinstance(vendored.get('versions'), dict) else {}
        if isinstance(versions, dict) and versions.get(str(current)) != vendored_versions.get(str(current)):
            problems.append('the entry of version {} differs from the vendored one'.format(current))
    files = sorted(os.path.relpath(os.path.join(d, n), root) for d, _dirs, names in os.walk(root) for n in names)
    expected = ['manifest.json'] + ['v{}/{}.md'.format(current, locale) for locale in CONSENT_LOCALES]
    extra = [name for name in files if name not in expected]
    missing = [name for name in expected if name not in files]
    if extra:
        problems.append('also holds ' + ', '.join(extra[:6]) + (' …' if len(extra) > 6 else ''))
    if missing:
        problems.append('lacks ' + ', '.join(missing))
    for locale in CONSENT_LOCALES:
        name = 'v{}/{}.md'.format(current, locale)
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        with open(path, 'rb') as f:
            data = f.read()
        try:
            with open(os.path.join(source, name), 'rb') as f:
                same = f.read() == data
        except OSError:
            same = False
        if not same:
            problems.append(name + ' is not the vendored text byte for byte')
        text = data.decode('utf-8', 'replace').lower()
        wording = [word for word in CONSENT_PURCHASE_WORDING if word.lower() in text]
        if wording:
            problems.append('{} says {}'.format(name, ', '.join(wording)))
    return problems


def check_consent_texts(report, app, lite=False):
    """Guideline 5.6: the consent texts of a build that sells nothing are the current text alone (v1 / v2 describe the
    subscription, Zenlygram Pro and the purchase flows). A lite build (docs/lite.md) has no data consent at all: it
    bundles no consent text."""
    rel = lambda path: os.path.relpath(path, app)
    bundles = sorted(os.path.join(d, n) for d, dirs, _files in os.walk(app) for n in dirs if n == CONSENT_BUNDLE_NAME)
    if lite:
        report.check('consent', not bundles, 'no consent texts: no {} (a lite build has no data consent, docs/lite.md)'.format(CONSENT_BUNDLE_NAME)
                     if not bundles else 'a lite build bundles consent texts: ' + ', '.join(rel(b) for b in bundles)
                     + ' — it must not link SGCustomerSync (docs/lite.md)')
        return
    notes, versions = [], set()
    for bundle in bundles:
        problems = consent_tree_problems(os.path.join(bundle, 'consent'))
        if problems:
            notes.append('{}: {}'.format(rel(bundle), '; '.join(problems)))
        else:
            versions.add(read_json_file(os.path.join(bundle, 'consent', 'manifest.json'))['current_version'])
    if not bundles:
        notes.append('no ' + CONSENT_BUNDLE_NAME + ' found')
    report.check('consent', not notes, 'the consent texts are the current text alone (v{}, uz/ru/en, byte for byte the vendored ones) in {} {}'.format(
        ', v'.join(str(v) for v in sorted(versions)), len(bundles), CONSENT_BUNDLE_NAME)
                 if not notes else 'consent texts other than the current one ship: ' + ' | '.join(notes)
                 + ' — a build that sells nothing bundles :SGCustomerSyncResourcesCurrentText (Swiftgram/SGCustomerSync/BUILD)')


def check_consent_mode(report, app, sg_config, lite=False):
    """The app has one consent mode, optional (2026-12-10): the configuration names it or none, and the binary embeds
    the configuration's consent_mode and no other. A lite build (docs/lite.md) has no data consent: Make.py embeds no
    consent_mode into it, whatever the configuration says."""
    configured = sg_config.get('consent_mode')
    if configured is not None and configured != CONSENT_MODE:
        report.check('consent', False, 'the configuration says consent_mode {!r}: the app has one consent mode, {} (or none)'.format(
            configured, CONSENT_MODE))
        return
    found = {}
    for path in bundle_binaries(app):
        with open(path, 'rb') as f:
            data = f.read()
        for match in CONSENT_MODE_PATTERN.finditer(data):
            found.setdefault(match.group(1).decode('utf-8', 'replace'), set()).add(os.path.basename(path))
    where = '; '.join('{} in {}'.format(mode, ', '.join(sorted(names))) for mode, names in sorted(found.items()))
    if lite:
        report.check('consent', not found, 'embedded sg_config consent_mode = none (a lite build has no data consent, docs/lite.md)'
                     if not found else 'embedded consent_mode {}: a lite build embeds none (Make.py embeds privacy_policy_url '
                     'alone, docs/lite.md)'.format(where))
        return
    expected = {configured} if isinstance(configured, str) else set()
    report.check('consent', set(found) == expected,
                 'embedded sg_config consent_mode = {} (configuration: {})'.format(where or 'none', configured if configured is not None else 'none — the app reads optional')
                 if set(found) == expected else 'embedded consent_mode {} but the configuration says {}'.format(
                     where or 'none', configured if configured is not None else 'none'))


def removed_consent_names(data):
    """Which removed consent keys and names a binary carries: a REMOVED_CONSENT_KEYS key only where it ends (not as
    the start of a kept key), a REMOVED_CONSENT_NAMES name anywhere."""
    hits = set()
    for key in REMOVED_CONSENT_KEYS:
        needle = key.encode('ascii')
        at = data.find(needle)
        while at >= 0:
            end = at + len(needle)
            if end >= len(data) or data[end] not in STRING_KEY_CHARACTERS:
                hits.add(key)
                break
            at = data.find(needle, at + 1)
    for name in REMOVED_CONSENT_NAMES:
        if data.find(name.encode('ascii')) >= 0:
            hits.add(name)
    return hits


def check_consent_one_mode(report, app):
    """The removed "consent required" mode ships nothing (every configuration): no string table holds one of its keys
    and no Mach-O names one of them, the decline page or its identifiers."""
    rel = lambda path: os.path.relpath(path, app)
    tables = bundle_files(app, ('.strings', '.stringsdict'))
    unreadable, keyed = [], {}
    for path in tables:
        keys = read_strings_table(path)
        if keys is None:
            unreadable.append(rel(path))
            continue
        bad = sorted(k for k in keys if isinstance(k, str) and (k in REMOVED_CONSENT_KEYS or k.startswith(REMOVED_CONSENT_KEY_PREFIX)))
        if bad:
            keyed[rel(path)] = bad
    binaries = bundle_binaries(app)
    named = {}
    for path in binaries:
        with open(path, 'rb') as f:
            hits = removed_consent_names(f.read())
        if hits:
            named[os.path.basename(path)] = sorted(hits)
    notes = ['{}: {}'.format(path, ', '.join(keys)) for path, keys in sorted(keyed.items())]
    notes += ['{} names {}'.format(name, ', '.join(hits)) for name, hits in sorted(named.items())]
    if unreadable:
        notes.append('unreadable: ' + ', '.join(unreadable))
    if not tables:
        notes.append('no string table found')
    if not binaries:
        notes.append('no Mach-O binary found')
    report.check('consent', not notes, 'one consent mode: no key of the removed "consent required" mode in {} string tables, none named in {} Mach-O binaries'.format(
        len(tables), len(binaries))
                 if not notes else 'the removed "consent required" mode ships: ' + '; '.join(notes))


# The seasonal New Year effects inherited from Swiftgram (snow or lightning over the chat wallpaper, a "HOLIDAY EFFECTS"
# block under "Available for a limited time only!"), removed on 2026-12-10 (5.6 round 4): build 6764 carried them dormant
# behind `canUseNY`, a switch only upstream Swiftgram's server ever set. Nothing of them ships now: no string table keeps
# a Settings.NY.* key, no Assets.car the snowflake image, and no Mach-O one of their names — the wallpaper overlay node,
# the settings keys and their accessor, the style enum, the web-settings field and the image name (a Swift short string
# in an optimized build). NYStyle, nyStyle and nyAvailable count only with no letter in front: `TooManyStyles` (an
# upstream caption key) and `anyAvailable` are not theirs. (label, pattern)
HOLIDAY_EFFECTS_KEY_PREFIX = 'Settings.NY.'
HOLIDAY_EFFECTS_IMAGE = 'SGSnowflake'
HOLIDAY_EFFECTS_NAMES = (
    ('WallpaperNYNode', re.compile(rb'WallpaperNYNode')),
    ('Settings.NY.', re.compile(rb'Settings\.NY\.')),
    ('canUseNY', re.compile(rb'canUseNY')),
    ('isNYEnabled', re.compile(rb'isNYEnabled')),
    ('NYStyle', re.compile(rb'(?<![A-Za-z])NYStyle')),
    ('nyStyle', re.compile(rb'(?<![A-Za-z])nyStyle')),
    ('nyAvailable', re.compile(rb'(?<![A-Za-z])nyAvailable')),
    ('SGSnowflake', re.compile(rb'SGSnowflake')),
)


def find_holiday_effects_names(data, code_strings):
    """Which HOLIDAY_EFFECTS_NAMES a binary carries: label -> 'bytes' / 'Swift short-string immediate'."""
    hits = {}
    for label, pattern in HOLIDAY_EFFECTS_NAMES:
        if pattern.search(data):
            hits[label] = 'bytes'
        elif any(pattern.search(text) for text in code_strings):
            hits[label] = 'Swift short-string immediate'
    return hits


def check_no_holiday_effects(report, app):
    """The removed New Year effects ship nothing (every configuration): no Settings.NY.* key in a string table, no
    snowflake image in an asset catalog, none of their names in a Mach-O."""
    rel = lambda path: os.path.relpath(path, app)
    notes, unreadable = [], []
    tables = bundle_files(app, ('.strings', '.stringsdict'))
    for path in tables:
        keys = read_strings_table(path)
        if keys is None:
            unreadable.append(rel(path))
            continue
        bad = sorted(k for k in keys if isinstance(k, str) and k.startswith(HOLIDAY_EFFECTS_KEY_PREFIX))
        if bad:
            notes.append('{}: {}'.format(rel(path), ', '.join(bad)))
    cars = bundle_files(app, ('Assets.car',))
    for car in cars:
        names = asset_catalog_names(car)
        if names is None:
            unreadable.append(rel(car))
        elif HOLIDAY_EFFECTS_IMAGE in names:
            notes.append("the image '{}' in {}".format(HOLIDAY_EFFECTS_IMAGE, rel(car)))
    binaries = bundle_binaries(app)
    for path in binaries:
        with open(path, 'rb') as f:
            data = f.read()
        code_strings = set()
        for chunk in macho_arm64_code(data):
            code_strings |= swift_short_string_immediates(chunk)
        hits = find_holiday_effects_names(data, code_strings)
        if hits:
            notes.append('{} names {}'.format(os.path.basename(path), ', '.join('{} ({})'.format(label, how) for label, how in sorted(hits.items()))))
    if unreadable:
        notes.append('unreadable: ' + ', '.join(unreadable))
    if not tables:
        notes.append('no string table found')
    if not cars:
        notes.append('no Assets.car found')
    if not binaries:
        notes.append('no Mach-O binary found')
    report.check('removed', not notes, "no New Year effects: no {}* key in {} string tables, no '{}' image in {} Assets.car, none of their {} names "
                 'in {} Mach-O binaries'.format(HOLIDAY_EFFECTS_KEY_PREFIX, len(tables), HOLIDAY_EFFECTS_IMAGE, len(cars), len(HOLIDAY_EFFECTS_NAMES),
                                                 len(binaries))
                 if not notes else 'the removed New Year effects ship: ' + '; '.join(notes))


# Swiftgram's client-side story stealth mode (viewing a story without the view reaching its author), removed on
# 2026-12-10 (5.6 round 4). Its switch was gone before, but build 6764 still carried the switch's settings keys and
# their accessor, the `storiesAvailable` web-settings field (upstream Swiftgram's server switch for it) and the switch's
# description, "View stories without leaving a trace in the viewer list.", in the en, ru and uz tables: a feature
# description no screen shows. Nothing of it ships now: no string table keeps a Settings.Stories.StealthMode* key and no
# Mach-O one of its names. Every name is longer than 15 UTF-8 bytes, so no Swift short-string immediate can hold one
# and the byte search is complete. Telegram's own stealth mode (a Premium feature the server honours) stays: its names
# start with a capital S (`enableStoryStealthMode`, `StoryStealthModeSheetScreen`), and upstream's notice key
# `storyStealthModeReplyCount` is not this feature's. (label, pattern)
STORY_STEALTH_KEY_PREFIX = 'Settings.Stories.StealthMode'
STORY_STEALTH_NAMES = (
    ('Settings.Stories.StealthMode', re.compile(rb'Settings\.Stories\.StealthMode')),
    ('storyStealthMode', re.compile(rb'(?<![A-Za-z])storyStealthMode(?!ReplyCount)')),
    ('canUseStealthMode', re.compile(rb'canUseStealthMode')),
    ('isStealthModeEnabled', re.compile(rb'isStealthModeEnabled')),
    ('storiesAvailable', re.compile(rb'(?<![A-Za-z])storiesAvailable')),
)


def check_no_story_stealth(report, app):
    """The removed story stealth mode ships nothing (every configuration): no Settings.Stories.StealthMode* key in a
    string table, none of its names in a Mach-O."""
    rel = lambda path: os.path.relpath(path, app)
    notes, unreadable = [], []
    tables = bundle_files(app, ('.strings', '.stringsdict'))
    for path in tables:
        keys = read_strings_table(path)
        if keys is None:
            unreadable.append(rel(path))
            continue
        bad = sorted(k for k in keys if isinstance(k, str) and k.startswith(STORY_STEALTH_KEY_PREFIX))
        if bad:
            notes.append('{}: {}'.format(rel(path), ', '.join(bad)))
    binaries = bundle_binaries(app)
    for path in binaries:
        with open(path, 'rb') as f:
            data = f.read()
        hits = [label for label, pattern in STORY_STEALTH_NAMES if pattern.search(data)]
        if hits:
            notes.append('{} names {}'.format(os.path.basename(path), ', '.join(sorted(hits))))
    if unreadable:
        notes.append('unreadable: ' + ', '.join(unreadable))
    if not tables:
        notes.append('no string table found')
    if not binaries:
        notes.append('no Mach-O binary found')
    report.check('removed', not notes, 'no story stealth mode: no {}* key in {} string tables, none of its {} names in {} Mach-O binaries'.format(
                     STORY_STEALTH_KEY_PREFIX, len(tables), len(STORY_STEALTH_NAMES), len(binaries))
                 if not notes else 'the removed story stealth mode ships: ' + '; '.join(notes))


# Swiftgram's remote settings and what hung off them, removed on 2026-12-10 (5.6 round 4). Build 6764 carried upstream
# Swiftgram's settings back end as stubs that answered locally ("Remote backend disabled: ..." log lines), the
# web-settings and GitHub-settings records the app configuration kept (`SGWebSettings`, `SGGHSettings`), the remote
# announcements path (an `SG_URL` chat-list notice that opened a URL and was dismissed with a `skip_announcement_id`
# post), the `webapp_url` web-app address with its close hooks, and SGDeviceToken, a DeviceCheck token generator with no
# caller (`DCDevice`). No server could switch any of it, but the names read as a remote feature switch. On the review
# pass of 2026-12-11 the code that only consumed it went too: upstream Swiftgram's host (`SGConfig.defaultApiUrl` is
# empty), the run-time strings download (an empty `downloadLocale` and the `webLocalizations` table it never filled),
# the registration-date estimate its API answered (`SGRegDate`, the `regDateCache` key), the media gallery's Telescope
# ("Send as Round Video") button, flags, toggles and send path, which only its records switched on, and the gallery
# adjustments' `sendAsTelescope` flag. Nothing of it ships now: no Mach-O names one of these, as bytes or as a Swift
# short-string immediate (`SGAPI`, `SG_URL` and `Closed webapp` were immediates in 6764). Kept, and not searched: the
# link bot's default username (SGConfig.botUsername), the visible "start round videos with the rear camera" setting
# (`startTelescopeWithRearCam`), the visible "Show Registration Date" row (Telegram's own registration month) and
# Telegram's own localization download. (label, pattern)
SWIFTGRAM_REMOTE_SETTINGS_NAMES = (
    ('Remote backend disabled', re.compile(rb'Remote backend disabled')),
    ('SGAPI', re.compile(rb'SGAPI')),
    ('SGWebSettings', re.compile(rb'[Ss][Gg]WebSettings')),
    ('SGGHSettings', re.compile(rb'[Ss][Gg]GHSettings')),
    ('SGGlobalSettings', re.compile(rb'SGGlobalSettings')),
    ('SGUserSettings', re.compile(rb'SGUserSettings')),
    ('announcementsData', re.compile(rb'announcementsData')),
    ('SGProvidedSuggestion', re.compile(rb'SGProvidedSuggestion')),
    ('dismissedSGSuggestions', re.compile(rb'dismissedSGSuggestions')),
    ('openSGAnnouncement', re.compile(rb'openSGAnnouncement')),
    ('skip_announcement_id', re.compile(rb'skip_announcement_id')),
    ('SG_URL', re.compile(rb'(?<![A-Za-z0-9_])SG_URL(?![A-Za-z0-9_])')),
    ('webappUrl', re.compile(rb'webappUrl')),
    ('webapp_url', re.compile(rb'webapp_url')),
    ('SG_API_WEBAPP_URL', re.compile(rb'SG_API_WEBAPP_URL')),
    # upstream Swiftgram's domain: the web-app address (my.), the default API host (api.), any other
    ('swiftgram.app', re.compile(rb'swiftgram\.app')),
    ('Closed webapp', re.compile(rb'Closed webapp')),
    ('SGDeviceToken', re.compile(rb'SGDeviceToken')),
    ('DCDevice', re.compile(rb'_OBJC_CLASS_\$_DCDevice(?![A-Za-z0-9_])')),
    # the settings back end's client wherever it would be compiled, not only in a module named SGAPI*: its two request
    # headers, the token fetch and the settings GET / POST (6764 named them in TelegramUIFramework)
    ('SG API client', re.compile(rb'SG_API_(?:AUTHORIZATION|DEVICE_TOKEN)_HEADER|getSGApiToken|(?:get|post)SGSettings(?:URL)?(?![A-Za-z])')),
    # the run-time strings download and its override table
    ('downloadLocale', re.compile(rb'downloadLocale')),
    ('webLocalizations', re.compile(rb'webLocalizations')),
    # the registration-date estimate: its module and record, the cache key, the fetch
    ('SGRegDate', re.compile(rb'SGRegDate|regDateCache|getRegDate')),
    # the gallery's Telescope: the adjustments flag (and its toggles, the 60-second limit), the button with its two flags
    # and icons, the tooltip
    ('sendAsTelescope', re.compile(rb'[Ss]endAsTelescope|MaximumTelescopeDuration')),
    ('canShowTelescope', re.compile(rb'can(?:Show|Send)Telescope|telescope(?:Active)?Icon|telescopeButton')),
    ('Send as Round Video', re.compile(rb'Send as Round Video')),
)

# The QA override of the app-update decision (update_policy_spec §4h) is compiled into debug builds of a non-store
# configuration only (Swiftgram/SGAppUpdate/debug_override.bzl). Build 6764 still declared its defaults key
# (`appUpdateDebugOverride`), the Debug Settings case (`appUpdateOverride`) and the presenter's `debugOverride` hook. A
# release build names none of them. The app-update policy itself ("Update required") stays and is disclosed.
APP_UPDATE_OVERRIDE_NAMES = (
    ('appUpdateDebugOverride', re.compile(rb'[Aa]ppUpdateDebugOverride')),
    ('appUpdateOverride', re.compile(rb'appUpdateOverride')),
    ('debugOverride', re.compile(rb'debugOverride')),
)


def find_names(names, data, code_strings):
    """Which of `names` ((label, pattern) pairs) a binary carries: label -> 'bytes' / 'Swift short-string immediate'."""
    hits = {}
    for label, pattern in names:
        if pattern.search(data):
            hits[label] = 'bytes'
        elif any(pattern.search(text) for text in code_strings):
            hits[label] = 'Swift short-string immediate'
    return hits


def binaries_naming(app, names):
    """(Mach-O binaries of the bundle, notes for the binaries that carry one of `names`)."""
    binaries = bundle_binaries(app)
    notes = []
    for path in binaries:
        with open(path, 'rb') as f:
            data = f.read()
        code_strings = set()
        for chunk in macho_arm64_code(data):
            code_strings |= swift_short_string_immediates(chunk)
        hits = find_names(names, data, code_strings)
        if hits:
            notes.append('{} names {}'.format(os.path.basename(path), ', '.join('{} ({})'.format(label, how) for label, how in sorted(hits.items()))))
    if not binaries:
        notes.append('no Mach-O binary found')
    return binaries, notes


def check_no_swiftgram_remote_settings(report, app):
    """The removed Swiftgram remote settings ship nothing (every configuration): none of their names in a Mach-O."""
    binaries, notes = binaries_naming(app, SWIFTGRAM_REMOTE_SETTINGS_NAMES)
    report.check('removed', not notes, 'no Swiftgram remote settings: none of their {} names in {} Mach-O binaries'.format(
                     len(SWIFTGRAM_REMOTE_SETTINGS_NAMES), len(binaries))
                 if not notes else 'the removed Swiftgram remote settings ship: ' + '; '.join(notes))


def check_no_app_update_override(report, app):
    """The app-update QA override is not in a release build: none of its names in a Mach-O."""
    binaries, notes = binaries_naming(app, APP_UPDATE_OVERRIDE_NAMES)
    report.check('removed', not notes, 'no app-update QA override: none of its {} names in {} Mach-O binaries'.format(
                     len(APP_UPDATE_OVERRIDE_NAMES), len(binaries))
                 if not notes else 'the app-update QA override ships (debug non-store builds only): ' + '; '.join(notes))


# Upstream Swiftgram's own Pro tier and what hung off it, removed on 2026-12-10 and 2026-12-11 (5.6 round 4). Build 6764
# carried `SGStatus` (the tier, clamped to "Pro" so every check passed), the account whose status it fetched
# (`primaryUserId`, `getContextForUserId`), and the extras it gated, none of which a screen of that build could switch
# on: the formatting toolbar over the input panels (`SGInputToolbar`), the message keyword filter, the custom screenshot
# badge with its seven images, the `isSGPro` app-icon lock, the notification service's pinned-message and mention/reply
# filter (its "disabled" / "silenced" actions and per-chat exceptions, read from four App Group keys no screen wrote);
# SGIQTP, a signed inline-query protocol to a bot that nothing called; and two stand-ins App Store builds never showed —
# an "Open Telegram" alert ("Telegram Premium is not available for purchase in Zenlygram.") and an "iOS update required"
# alert in place of a Pro-icon paywall — plus the tier's unread "You don't need %@!" text
# (`Common.NoTelegramPremiumNeeded`, removed from the tables by the orphan sweep). Nothing of them ships now: no string
# table keeps one of their keys, no Assets.car a badge image, and no Mach-O one of their names, as bytes or as a Swift
# short-string immediate (`inputToolbar`, `customAppBadge`, `sgToolbarAction` and `SGIQTP` were immediates in 6764). The
# two notification patterns also cover the exception keys (`…NotificationsExceptions`) and the settings' type names;
# they are not searched as `NotificationsExceptions` alone, which Telegram's own `MessageNotificationsExceptions`
# strings contain. Kept, and not searched: Telegram's own Premium app icons (`isPremium`), the stock
# `Components/AppBadge` image, and the analytics vocabulary's `message_filter` (shared with Android). The paywall's "iOS
# update required" caption (`Common.UpdateOS`) stays in a build that sells and is one of PURCHASE_ENGINE_NAMES. (label,
# pattern)
SWIFTGRAM_PRO_TIER_KEYS = ('Common.UseTelegramForPremium', 'Common.NoTelegramPremiumNeeded')
SWIFTGRAM_PRO_TIER_KEY_PREFIXES = ('MessageFilter.', 'InputToolbar.', 'AppBadge.', 'PayWall.MessageFilter.', 'PayWall.InputToolbar.',
                                   'Notifications.PinnedMessages.', 'Notifications.MentionsAndReplies.', 'PayWall.Notifications.')
SWIFTGRAM_PRO_TIER_IMAGES = ('DayAppBadge', 'DuckyAppBadge', 'NightAppBadge', 'ProAppBadge', 'SkyAppBadge', 'SparklingAppBadge',
                             'TitaniumAppBadge')
SWIFTGRAM_PRO_TIER_NAMES = (
    # the tier: its type, shared-data key, accessor and mirrors (`immediateSGStatus`, `sgStatus`, `updateSGStatus…`);
    # `sgStatus` only with no letter in front (a `MsgStatus` is not one)
    ('SGStatus', re.compile(rb'SGStatus|(?<![A-Za-z])sgStatus')),
    ('isSGPro', re.compile(rb'isSGPro')),
    ('ephemeralStatus', re.compile(rb'ephemeralStatus')),
    # the account whose tier status was fetched: its settings key and the lookup that found its context
    ('primaryUserId', re.compile(rb'primaryUserId')),
    ('getContextForUserId', re.compile(rb'getContextForUserId')),
    # SGIQTP: its module, logger tag and answer type, the query builders, its log lines, the parameter it added to
    # TelegramCore's inline-query request and its token prefix
    ('SGIQTP', re.compile(rb'SGIQTP')),
    ('IqtpQuery', re.compile(rb'[Ii]qtpQuery')),
    ('IQTP log line', re.compile(rb'IQTP (?:answer|query|nonce|signature|version|token)')),
    ('IQTP parameter', re.compile(rb'ContextResults4IQTP')),
    ('sgsig.v1.', re.compile(rb'sgsig\.v1\.')),
    # the extras: the toolbar (its setting, view, notification and text helpers), the keyword filter, the badge
    ('inputToolbar', re.compile(rb'[Ii]nputToolbar')),
    ('ChatToolbarView', re.compile(rb'ChatToolbarView')),
    ('sgToolbarAction', re.compile(rb'sgToolbarAction')),
    ('sgSelectLastWordIfIdle', re.compile(rb'sgSelectLastWordIfIdle')),
    ('sgSetNewLine', re.compile(rb'sgSetNewLine')),
    ('messageFilterKeywords', re.compile(rb'messageFilterKeywords')),
    ('customAppBadge', re.compile(rb'customAppBadge')),
    ('duckyAppIconAvailable', re.compile(rb'duckyAppIconAvailable')),
    ('badge image', re.compile(rb'(?:Day|Ducky|Night|Pro|Sky|Sparkling|Titanium)AppBadge')),
    # the notification filter: its settings keys (and their `…Exceptions` keys) and the settings' types
    ('pinnedMessageNotifications', re.compile(rb'[Pp]innedMessageNotifications')),
    ('mentionsAndRepliesNotifications', re.compile(rb'[Mm]entionsAndRepliesNotifications')),
    # the stand-ins
    ('UseTelegramForPremium', re.compile(rb'UseTelegramForPremium')),
    ('SGUpdateIOS', re.compile(rb'SGUpdateIOS')),
)


def check_no_swiftgram_pro_tier(report, app):
    """The removed Swiftgram Pro tier, its extras, SGIQTP and the purchase stand-ins ship nothing (every configuration):
    none of their keys in a string table, no badge image in an asset catalog, none of their names in a Mach-O."""
    rel = lambda path: os.path.relpath(path, app)
    notes, unreadable = [], []
    tables = bundle_files(app, ('.strings', '.stringsdict'))
    for path in tables:
        keys = read_strings_table(path)
        if keys is None:
            unreadable.append(rel(path))
            continue
        bad = sorted(k for k in keys if isinstance(k, str) and (k in SWIFTGRAM_PRO_TIER_KEYS or k.startswith(SWIFTGRAM_PRO_TIER_KEY_PREFIXES)))
        if bad:
            notes.append('{}: {}'.format(rel(path), ', '.join(bad)))
    cars = bundle_files(app, ('Assets.car',))
    for car in cars:
        names = asset_catalog_names(car)
        if names is None:
            unreadable.append(rel(car))
            continue
        images = sorted(n for n in SWIFTGRAM_PRO_TIER_IMAGES if n in names)
        if images:
            notes.append('{} in {}'.format(', '.join("the image '{}'".format(n) for n in images), rel(car)))
    binaries, binary_notes = binaries_naming(app, SWIFTGRAM_PRO_TIER_NAMES)
    if binaries:
        notes.extend(binary_notes)
    if unreadable:
        notes.append('unreadable: ' + ', '.join(unreadable))
    if not tables:
        notes.append('no string table found')
    if not cars:
        notes.append('no Assets.car found')
    if not binaries:
        notes.extend(binary_notes)
    report.check('removed', not notes, 'no Swiftgram Pro tier: none of its keys in {} string tables, no badge image in {} Assets.car, none of its '
                 '{} names in {} Mach-O binaries'.format(len(tables), len(cars), len(SWIFTGRAM_PRO_TIER_NAMES), len(binaries))
                 if not notes else 'the removed Swiftgram Pro tier ships: ' + '; '.join(notes))


# The fork's debug UI is compiled into a debug build only (5.6 round 4, 2026-12-10). Build 6764 linked it into the
# release binary behind closed entry points: the "Zenlygram Debug" menu (SGDebugUI: cache resets, the "Force System
# Share Sheet" and "[OLD] Fix empty notifications" switches, the app-update QA override, the purchase-state rows of a
# build that sells), the fork's two rows in Telegram's own debug controller ("Zenlygram Debug", "Send Zenlygram Logs"),
# the Data & consent row "Reset consent on this device (debug build)" with its caption key and identifier, and the two
# switches' keys and readers (ShareController, CallKitIntegration, the notification extension's empty-notification
# placeholder). A release build names none of it and no string table holds the caption. Telegram's own debug controller
# (DebugSettingsUI, Telegram's rows) stays linked and is not searched. It is not as upstream ships it: an App Store
# build closes every entrance to it (the Settings-tab 10-tap and the enable_log link check isAppStoreBuild at run time,
# the sign-in 10-tap and tg://sg/debug are debug-build only) and does not list its Restore Purchases row.
# (label, pattern)
DEBUG_UI_KEYS = ('DataConsent.ResetDebug',)
DEBUG_UI_NAMES = (
    # the menu: its module, types and controller (`SGDebugUI`, `SGDebugActions`, `sgDebugController`), the debug
    # controller's row case (`SGDebug`) and the menu's title; `sgDebug` only with no letter in front (a `msgDebug` is
    # not one)
    ('SGDebug', re.compile(rb'SGDebug|(?<![A-Za-z])sgDebug')),
    ('Zenlygram Debug', re.compile(rb'Zenlygram Debug')),
    # the SG log export of Telegram's debug controller: its row case, title and file name
    ('sendSGLogs', re.compile(rb'sendSGLogs')),
    ('Send Zenlygram Logs', re.compile(rb'Send Zenlygram Logs')),
    ('Log-iOS-Zenlygram', re.compile(rb'Log-iOS-Zenlygram')),
    # the Data & consent reset row: its caption key (and the old action's name, both with no letter in front), caption
    # and identifier, the model's flag and action, the store's call
    ('ResetDebug', re.compile(rb'(?<![A-Za-z])[Rr]esetDebug')),
    ('Reset consent on this device', re.compile(rb'Reset consent on this device')),
    ('zg.data.resetdebug', re.compile(rb'zg\.data\.resetdebug')),
    ('showsDebugReset', re.compile(rb'showsDebugReset')),
    ('resetConsentOnDevice', re.compile(rb'resetConsentOnDevice')),
    ('resetForDebug', re.compile(rb'resetForDebug')),
    # the menu's two switches and what the second one switched in the notification extension
    ('forceSystemSharing', re.compile(rb'forceSystemSharing')),
    ('legacyNotificationsFix', re.compile(rb'legacyNotificationsFix')),
    ('empty-notification', re.compile(rb'empty-notification')),
    # FLEX, the in-app inspector the menu opens
    ('FLEXManager', re.compile(rb'FLEXManager')),
)


def check_no_debug_ui(report, app):
    """The fork's debug UI is not in a release build: no string table holds its caption key, no Mach-O names it."""
    rel = lambda path: os.path.relpath(path, app)
    notes, unreadable = [], []
    tables = bundle_files(app, ('.strings', '.stringsdict'))
    for path in tables:
        keys = read_strings_table(path)
        if keys is None:
            unreadable.append(rel(path))
            continue
        bad = sorted(k for k in keys if isinstance(k, str) and k in DEBUG_UI_KEYS)
        if bad:
            notes.append('{}: {}'.format(rel(path), ', '.join(bad)))
    binaries, binary_notes = binaries_naming(app, DEBUG_UI_NAMES)
    if binaries:
        notes.extend(binary_notes)
    if unreadable:
        notes.append('unreadable: ' + ', '.join(unreadable))
    if not tables:
        notes.append('no string table found')
    if not binaries:
        notes.extend(binary_notes)
    report.check('removed', not notes, 'no debug UI: no {} key in {} string tables, none of its {} names in {} Mach-O binaries'.format(
                     ' / '.join(DEBUG_UI_KEYS), len(tables), len(DEBUG_UI_NAMES), len(binaries))
                 if not notes else 'the debug UI ships (debug builds only): ' + '; '.join(notes))


# The hosting-view patch of the fork's SwiftUI screens (SGSwiftUI's `UIHostingController(rootView:ignoreSafeArea:)`),
# replaced on 2026-12-10 (5.6 round 4). Build 6764 decoded a Caesar-shifted literal ("`JhopsfTbgfBsfb", each character
# one code point above "_IgnoreSafeArea") at run time, created a subclass of SwiftUI's private hosting view under that
# name, overrode its safe area and swapped the view's class: an encoded private name and runtime subclassing on the
# consent, link and update screens. `SGSafeAreaIgnoringHostingController` gets the same layout from public API
# (`safeAreaRegions`, `additionalSafeAreaInsets`). Nothing of the patch ships now: no Mach-O carries the shifted literal
# (15 bytes, a Swift short-string immediate in 6764), its decoded form or the patch's names, as bytes or as a Swift
# short-string immediate. Upstream Telegram's own encoded names are upstream code and are not searched; neither is
# SwiftUI's `ignoresSafeArea`, which only contains a checked name's letters. (label, pattern)
HOSTING_SAFE_AREA_PATCH_NAMES = (
    ('`JhopsfTbgfBsfb', re.compile(rb'`JhopsfTbgfBsfb')),
    ('_IgnoreSafeArea', re.compile(rb'_IgnoreSafeArea')),
    ('disableSafeArea', re.compile(rb'disableSafeArea')),
    ('ignoreSafeArea', re.compile(rb'(?<![A-Za-z])ignoreSafeArea')),
)


def check_no_hosting_safe_area_patch(report, app):
    """The removed hosting-view patch ships nothing (every configuration): none of its names in a Mach-O."""
    binaries, notes = binaries_naming(app, HOSTING_SAFE_AREA_PATCH_NAMES)
    report.check('removed', not notes, 'no hosting-view patch: none of its {} names in {} Mach-O binaries'.format(
                     len(HOSTING_SAFE_AREA_PATCH_NAMES), len(binaries))
                 if not notes else 'the removed hosting-view patch ships: ' + '; '.join(notes))


# A removed feature's text is matched without regard to case (in a Mach-O only ASCII letters fold) and with any
# apostrophe: each apostrophe of a text matches any of these eleven characters an apostrophe is written as — ASCII '
# (U+0027), the modifier letters ʻ ʼ ʹ ʽ (U+02BB, U+02BC, U+02B9, U+02BD), the quotation marks ‘ ’ ‛ (U+2018, U+2019,
# U+201B), the accents ` ´ (U+0060, U+00B4) and the prime ′ (U+2032). The uz table alone writes oʻ / gʻ and the tutuq
# belgisi with ', ʻ, ʼ, ‘ and ’, so a re-added Uzbek text may come back in any of them.
TEXT_APOSTROPHES = "'ʻʼ‘’‛`´ʹʽ′"
# A double quotation mark of a text matches any of these seven characters, or none: ASCII " (U+0022), “ ” „ ‟ (U+201C,
# U+201D, U+201E, U+201F) and the guillemets « » (U+00AB, U+00BB). The en and uz tables quote a name with ", the ru table
# with « », and a listing or a hint may name it unquoted ("hold the Chats title"), so a re-added text that quotes a name
# may come back in any of them. Only the vault title hold's texts quote a name.
TEXT_QUOTES = '"“”„‟«»'


def text_pattern(text, binary=False):
    """`text` as a regular expression: case-insensitive, every apostrophe matching any of TEXT_APOSTROPHES, every
    quotation mark any of TEXT_QUOTES or none; over UTF-8 bytes when `binary` (a Mach-O, where a literal is stored as
    UTF-8), over str otherwise (a string table's value)."""
    apostrophe = '(?:' + '|'.join(re.escape(character) for character in TEXT_APOSTROPHES) + ')'
    quote = '(?:' + '|'.join(re.escape(character) for character in TEXT_QUOTES) + ')?'
    source = ''.join(apostrophe if character in TEXT_APOSTROPHES else quote if character in TEXT_QUOTES else re.escape(character)
                     for character in text)
    return re.compile(source.encode('utf-8') if binary else source, re.I)


def tables_with(app, key_matches, texts):
    """(string tables of the bundle, notes, unreadable tables): a note for each table that holds a key `key_matches`
    accepts or a value that contains one of `texts` ((label, text) pairs, matched as text_pattern does)."""
    rel = lambda path: os.path.relpath(path, app)
    patterns = [(label, text, text_pattern(text)) for label, text in texts]
    tables = bundle_files(app, ('.strings', '.stringsdict'))
    notes, unreadable = [], []
    for path in tables:
        table = read_strings_entries(path)
        if table is None:
            unreadable.append(rel(path))
            continue
        keys = sorted(key for key in table if isinstance(key, str) and key_matches(key))
        said = []
        for key in sorted(table, key=str):
            for label, text, pattern in patterns:
                if any(pattern.search(value) for value in strings_texts(table[key])):
                    said.append('{} says "{}"{}'.format(key, text, ' ({})'.format(label) if label else ''))
        if keys or said:
            notes.append('{}: {}'.format(rel(path), ', '.join(keys + said)))
    return tables, notes, unreadable


# The Secret Vault's two hidden ways in, both removed in 5.6 round 4. The "Reveal with a secret code" mode (2026-12-10):
# build 6764 could be set to open the vault only by typing its PIN into the chat-list search ("there is no visible
# gesture"), and a server search the code gate held back ended in a decoy toast worded as an ordinary Telegram failure
# ("Search on Telegram is unavailable right now. Try again later."). The title hold (2026-12-11): a long press on the
# root "Chats" title asked for the vault PIN (its recognizer, the chat list's handler, the setup hint that taught it
# and a sentence of the page notice); a simulator check of 6787 found that holding the title opened nothing. The vault
# now opens only from the visible "Open Secret Vault" row of Settings ▸ Zenlygram ▸ Secret Vault. Nothing of either
# ships: no string table holds one of their keys (SECRET_VAULT_CODE_KEY_PREFIXES: the secret code's switch, its
# description and notice, the setup hint that taught it; the title hold's setup hint) or one of their texts as any
# key's value (SECRET_VAULT_CODE_TEXTS, en / ru / uz: the switch, its notice, the paused row's notice, the decoy, the
# title hold's instruction and the listing's and the review notes' wording of it, the title quoted in any of
# TEXT_QUOTES or not at all), and no Mach-O names one of SECRET_VAULT_CODE_NAMES — the code gate and its answer, the
# mode and its accessor, the chat-list search's hooks, hold and answers, SearchUI's return-key hook, the setting and
# its keys, the paused row's captions, the credential-length hint and its store key; the title hold's recognizer,
# handler and hint key — or carries one of the texts, as bytes or as a Swift short-string immediate (6764 carried the
# gate, its hooks, the setting and the three decoy texts in TelegramUIFramework and the setting and the length hint in
# TelegramCoreFramework; a simulator build of the 6787 source carried the recognizer, its handler and the hint key in
# TelegramUIFramework; every hit there was the feature's own). Kept, and not searched: the Settings row
# (`secretVaultOpen`, "Open Secret Vault") and its setup alert (`Settings.SecretVault.RevealHint.Title` / `.Text`). Not
# searched either, and not live: what the removed reveal left in the security-reviewed ChatPincodeManager /
# ChatPincodeViewController, which stay unchanged until their next review — `checkVault` with its `SGVaultCheckResult`,
# `vaultCodeShape()` with the `zg.protect.vaultShape` hint it writes, and the `.vaultSearch` throttle scope (an alias of
# `.vault` since round 4, named only by the PIN screen's two switches). Nothing calls them, and the repository test
# (test_ipa_check_removed.py, SourceTests) fails when any other Swift source names them in code. They ship as dormant
# code until that review deletes them and adds their names here. (label, pattern)
SECRET_VAULT_CODE_KEY_PREFIXES = ('Settings.SecretVault.UseSecretCode', 'Settings.SecretVault.RevealHint.SecretCode',
                                  'Settings.SecretVault.RevealHint.LongTap')
SECRET_VAULT_CODE_TEXTS = (
    # the switch (the en / uz / ru tables, and the paused row's notice in code: its ru title differs)
    'Reveal with a secret code', 'Maxfiy kod bilan ochish', 'Открывать секретным кодом', 'Показывать по секретному коду',
    # the switch's notice
    'no visible gesture', 'видимого жеста нет', "ko'rinadigan imo-ishora yo'q",
    # the decoy toast
    'Search on Telegram is unavailable', "Telegram bo'ylab qidiruv hozir mavjud emas", 'Поиск по Telegram сейчас недоступен',
    # the title hold's instruction (the page notice and the setup hint: "press and hold the \"Chats\" title"; the
    # quotes match any of TEXT_QUOTES or none, so "hold the Chats title" and «Chatlar» fail too), and how the store
    # listing and the review notes put it ("by holding the Chats title", "удержанием заголовка «Чаты»", and the
    # Russian imperative of "hold")
    'hold the "Chats" title', 'зажмите заголовок «Чаты»', '"Chatlar" sarlavhasini bosib turing',
    'holding the "Chats" title', 'удержанием заголовка «Чаты»', 'удерживайте заголовок «Чаты»',
)
SECRET_VAULT_CODE_NAMES = (
    # the gate (SGSecretVault) and its answer, the mode it read and that mode's accessor (`secretCodeMode` only with no
    # letter in front)
    ('SecretVaultCodeGate', re.compile(rb'SecretVaultCode(?:Gate|Outcome)')),
    ('SecretVaultSecretCodeMode', re.compile(rb'SecretVaultSecretCodeMode|(?<![A-Za-z])secretCodeMode')),
    # the chat-list search: the answers it took from the gate, its two hooks, the toast's presenter, the held answers,
    # the hold itself, and SearchUI's return-key hook that fed it
    ('ChatListFenixSecretCodeCheck', re.compile(rb'ChatListFenix(?:SecretCodeCheck|ReleaseOutcome)')),
    ('fenixSearchText', re.compile(rb'fenixSearchText(?:Changed|Submitted)')),
    ('fenixPresentSearchUnavailable', re.compile(rb'fenixPresentSearchUnavailable')),
    ('holdExplained', re.compile(rb'hold(?:Remote)?Explained')),
    ('remoteHeld', re.compile(rb'(?<![A-Za-z])remoteHeld|setRemoteHeld')),
    ('searchTextReturned', re.compile(rb'searchTextReturned')),
    # the setting (`secretVaultUseSecretCode`) and its caption keys, the paused row's captions, the credential-length
    # hint (`vaultCodeLengthHint`, `SGVaultCodeLength`, the `zg.protect.vaultCodeLength` store key)
    ('UseSecretCode', re.compile(rb'UseSecretCode')),
    ('RevealHint.SecretCode', re.compile(rb'RevealHint\.SecretCode')),
    ('secretCodePaused', re.compile(rb'secretCodePaused')),
    ('vaultCodeLength', re.compile(rb'[Vv]aultCodeLength')),
    # the title hold: its recognizer (`_TtC13SGSecretVault34SecretVaultRevealGestureRecognizer`, mangled
    # `06SecretB23RevealGestureRecognizer`), the chat list's handler, and the setup hint's key
    ('SecretVaultRevealGestureRecognizer', re.compile(rb'RevealGestureRecognizer')),
    ('sgSecretVaultRequestOpen', re.compile(rb'sgSecretVaultRequestOpen')),
    ('RevealHint.LongTap', re.compile(rb'RevealHint\.LongTap')),
)


def check_no_secret_vault_code(report, app):
    """The vault's removed secret-code reveal and title hold ship nothing (every configuration): no string table holds
    one of their keys or texts, no Mach-O names them or carries one of their texts."""
    tables, notes, unreadable = tables_with(app, lambda key: key.startswith(SECRET_VAULT_CODE_KEY_PREFIXES),
                                            [('', text) for text in SECRET_VAULT_CODE_TEXTS])
    names = SECRET_VAULT_CODE_NAMES + tuple(('"{}"'.format(text), text_pattern(text, binary=True)) for text in SECRET_VAULT_CODE_TEXTS)
    binaries, binary_notes = binaries_naming(app, names)
    if binaries:
        notes.extend(binary_notes)
    if unreadable:
        notes.append('unreadable: ' + ', '.join(unreadable))
    if not tables:
        notes.append('no string table found')
    if not binaries:
        notes.extend(binary_notes)
    report.check('removed', not notes, 'no secret-code reveal or title hold of the vault: no {} key and none of their {} texts in {} string '
                 'tables, none of their {} names and {} texts in {} Mach-O binaries'.format(
                     ' / '.join(key + '*' for key in SECRET_VAULT_CODE_KEY_PREFIXES), len(SECRET_VAULT_CODE_TEXTS), len(tables),
                     len(SECRET_VAULT_CODE_NAMES), len(SECRET_VAULT_CODE_TEXTS), len(binaries))
                 if not notes else 'the removed secret-code reveal or title hold of the vault ships: ' + '; '.join(notes))


# What the features removed on 2026-12-10 (5.6 round 4) said, for the features whose own lines check their keys and
# names: no string table holds one of these texts as the value of any key, and no Mach-O carries one, as bytes or as a
# Swift short-string immediate, so none of them comes back under a new key or as a literal. Matched as text_pattern does
# (any case, any apostrophe). In build 6764 each text was only in the feature's own key of the en, ru and uz tables (pt
# for the New Year effects too). Not listed: the vault's secret code and title hold, whose line checks their texts
# itself, and the vault's screenshot notice ("Screenshot detected"), which the chat list still shows. (feature, text)
REMOVED_FEATURE_TEXTS = (
    # the New Year effects' block on the Name Colors page: its header and its notice
    ('New Year effects', 'HOLIDAY EFFECTS'),
    ('New Year effects', 'Available for a limited time only!'),
    ('New Year effects', 'НОВОГОДНИЕ ЭФФЕКТЫ'),
    ('New Year effects', 'Доступны только на ограниченное время!'),
    ('New Year effects', 'BAYRAM EFFEKTLARI'),
    ('New Year effects', 'Faqat cheklangan vaqt uchun mavjud!'),
    ('New Year effects', 'EFEITOS DE FERIADO'),
    ('New Year effects', 'Disponível por tempo limitado!'),
    # the client-side story stealth mode's description
    ('story stealth mode', 'View stories without leaving a trace'),
    ('story stealth mode', 'Просматривать истории, не оставляя следа'),
    ('story stealth mode', "iz qoldirmasdan hikoyalarni ko'rish"),
    # the debug UI's Data & consent row (a debug build's English literal now)
    ('debug UI', 'Reset consent on this device'),
    # the "consent required" mode: its summary, which made consent a condition of use (Consent.Wall.Summary / .Free:
    # "To use Zenlygram with this account, we need your consent to keep …"), its blocking sentence and its withdraw
    # sentence
    ('"consent required" mode', 'To use Zenlygram with this account'),
    ('"consent required" mode', 'Чтобы пользоваться Zenlygram с этим аккаунтом'),
    ('"consent required" mode', 'Zenlygramdan shu akkaunt bilan foydalanish uchun'),
    ('"consent required" mode', "can't be used with this Telegram account"),
    ('"consent required" mode', 'с этим аккаунтом Telegram нельзя'),
    ('"consent required" mode', 'Telegram akkaunti bilan Zenlygramdan foydalanib boʻlmaydi'),
    ('"consent required" mode', 'only after you agree again'),
    ('"consent required" mode', 'только снова дав согласие'),
    ('"consent required" mode', 'faqat qayta rozilik berib'),
    # the "Telegram Premium is not available for purchase in Zenlygram." stand-in
    ('Premium stand-in', 'Telegram Premium is not available for purchase'),
    ('Premium stand-in', 'Telegram Premium нельзя купить'),
    ('Premium stand-in', "Telegram Premium'ni Zenlygram'da sotib olib bo'lmaydi"),
)


def check_no_removed_feature_texts(report, app):
    """No text of a feature removed in round 4 ships (every configuration): none in a string table under any key, none
    in a Mach-O."""
    tables, notes, unreadable = tables_with(app, lambda key: False, REMOVED_FEATURE_TEXTS)
    names = tuple(('"{}" ({})'.format(text, feature), text_pattern(text, binary=True)) for feature, text in REMOVED_FEATURE_TEXTS)
    binaries, binary_notes = binaries_naming(app, names)
    if binaries:
        notes.extend(binary_notes)
    if unreadable:
        notes.append('unreadable: ' + ', '.join(unreadable))
    if not tables:
        notes.append('no string table found')
    if not binaries:
        notes.extend(binary_notes)
    features = []
    for feature, _text in REMOVED_FEATURE_TEXTS:
        if feature not in features:
            features.append(feature)
    report.check('removed', not notes, 'no text of a removed feature: none of {} texts ({}) in {} string tables or {} Mach-O binaries'.format(
                     len(REMOVED_FEATURE_TEXTS), ', '.join(features), len(tables), len(binaries))
                 if not notes else 'a removed feature\'s text ships: ' + '; '.join(notes))


# The bundle carries no font Apple provides with its operating systems (ITMS-91198, a warning on the upload of 6764;
# an upload that bundles one is refused from 2027-10-01). Up to build 6764 the app bundled Apple's SF Camera fonts as
# AremacFS-Regular.otf and AremacFS-Semibold.otf (SF Camera spelled backwards), registered them in UIAppFonts and looked
# them up by Caesar-shifted PostScript names ("TGDbnfsb.Sfhvmbs" is "SFCamera-Regular" one code point up; upstream
# Telegram's camera font, in Display's Font and LegacyComponents' TGCameraInterfaceAssets). Removed on 2026-12-10 (5.6
# round 4): the camera screens use the system font with tabular digits. The line reads the name table of every font
# file of the bundle — each .otf / .ttf / .ttc / .otc, and any other file that reads as an sfnt font or a font
# collection, so a renamed font is read too — and fails on a font whose name records name Apple (APPLE_FONT_NAME, any
# record) or a San Francisco family (SF_FONT_FAMILY, in the records that name the font: FONT_NAME_IDS), or whose OS/2
# vendor id is Apple's; on a font file it cannot read; on a UIAppFonts entry with no file in its bundle; and on a
# Mach-O that names the removed lookup (SF_CAMERA_NAMES), as bytes or as a Swift short-string immediate. Kept, and not
# searched in a Mach-O: "San Francisco", the caption of the system font in the Instant View and drawing font pickers.
# latinmodern-math.otf (Latin Modern Math, GUST Font License: the formula renderer's font) passes.
FONT_SUFFIXES = ('.otf', '.ttf', '.ttc', '.otc')
SFNT_VERSIONS = (b'\x00\x01\x00\x00', b'OTTO', b'true', b'typ1')
FONT_COLLECTION_TAG = b'ttcf'
APPLE_FONT_NAME = re.compile(r'(?<![A-Za-z])Apple\s+(?:Inc|Computer)\b', re.I)
# SF Pro, SFProText, .SFUI-Regular, .SF NS Display, SFCompactRounded, SFMono, SF Camera … — not a word that only starts
# like one (ShyFoundry's "SF Proverbial Gothic").
SF_FONT_FAMILY = re.compile(r'(?<![A-Za-z0-9])\.?SF ?(?:Pro|Compact|Mono|Camera|UI|NS|Arabic|Armenian|Georgian|Hebrew|'
                            r'Symbols)(?![a-z])|San ?Francisco')
# The name ids that name the font: family, unique id, full name, PostScript name, typographic family, compatible full
# name, CID findfont name, WWS family, variations PostScript name prefix.
FONT_NAME_IDS = frozenset((1, 3, 4, 6, 16, 18, 20, 21, 25))
APPLE_FONT_VENDOR = b'APPL'
# (label, pattern)
SF_CAMERA_NAMES = (
    ('TGDbnfsb', re.compile(rb'TGDbnfsb')),  # "SFCamera", each character one code point up
    ('SFCamera', re.compile(rb'SFCamera')),
    ('AremacFS', re.compile(rb'AremacFS')),  # "SF Camera" spelled backwards: the bundled files' names
)


def decode_font_name(platform, encoding, raw):
    """A name record's text: UTF-16BE on the Unicode and Windows platforms (and ISO 10646), Mac Roman for Macintosh
    Roman, Latin-1 otherwise; NUL characters dropped."""
    if platform in (0, 3) or (platform == 2 and encoding == 1):
        text = raw.decode('utf-16-be', 'replace')
    elif platform == 1 and encoding == 0:
        text = raw.decode('mac_roman', 'replace')
    else:
        text = raw.decode('latin-1')
    return text.replace('\0', '')


def sfnt_face(data, offset):
    """(name records as (name id, text), OS/2 vendor id or None) of the sfnt font whose table directory starts at
    `offset` of `data` (table offsets count from the start of the file, in a collection too), or None when it is not
    a readable sfnt font with a name table."""
    if offset + 12 > len(data) or data[offset:offset + 4] not in SFNT_VERSIONS:
        return None
    count = int.from_bytes(data[offset + 4:offset + 6], 'big')
    if not count or offset + 12 + 16 * count > len(data):
        return None
    tables = {}
    for index in range(count):
        entry = offset + 12 + 16 * index
        start = int.from_bytes(data[entry + 8:entry + 12], 'big')
        length = int.from_bytes(data[entry + 12:entry + 16], 'big')
        if start + length > len(data):
            return None
        tables[data[entry:entry + 4]] = (start, length)
    if b'name' not in tables:
        return None
    start, length = tables[b'name']
    table = data[start:start + length]
    if len(table) < 6:
        return None
    count = int.from_bytes(table[2:4], 'big')
    storage = int.from_bytes(table[4:6], 'big')
    if 6 + 12 * count > len(table):
        return None
    records = []
    for index in range(count):
        record = 6 + 12 * index
        platform, encoding, _language, name_id, size, at = (int.from_bytes(table[record + field:record + field + 2], 'big')
                                                            for field in range(0, 12, 2))
        if storage + at + size > len(table):
            return None
        records.append((name_id, decode_font_name(platform, encoding, table[storage + at:storage + at + size])))
    vendor = None
    if b'OS/2' in tables:
        start, length = tables[b'OS/2']
        if length >= 62:
            vendor = data[start + 58:start + 62]
    return records, vendor


def font_faces(data):
    """Each face of a font file as (name records, OS/2 vendor id): one for an sfnt font, one per member of a font
    collection (ttcf). None when `data` is not a readable font."""
    if data[:4] == FONT_COLLECTION_TAG:
        count = int.from_bytes(data[8:12], 'big') if len(data) >= 12 else 0
        if not count or 12 + 4 * count > len(data):
            return None
        faces = [sfnt_face(data, int.from_bytes(data[12 + 4 * index:16 + 4 * index], 'big')) for index in range(count)]
        return None if any(face is None for face in faces) else faces
    face = sfnt_face(data, 0)
    return None if face is None else [face]


def apple_font_evidence(faces):
    """What makes a font one of Apple's: Apple's vendor id, and each text that names Apple or a San Francisco family
    (with the name id of the first record that carries it)."""
    evidence, seen = [], set()
    for records, vendor in faces:
        if vendor == APPLE_FONT_VENDOR and vendor not in seen:
            seen.add(vendor)
            evidence.append('vendor APPL')
        for name_id, text in records:
            matches = [APPLE_FONT_NAME.search(text)] + ([SF_FONT_FAMILY.search(text)] if name_id in FONT_NAME_IDS else [])
            for match in matches:
                if match and match.group(0) not in seen:
                    seen.add(match.group(0))
                    evidence.append('"{}" (name {})'.format(match.group(0), name_id))
    return evidence


def bundle_fonts(app):
    """(path, faces) of every font file in the bundle: each file with a font suffix (faces None when it cannot be
    read) and each other file whose data reads as an sfnt font or a font collection."""
    fonts = []
    for dirpath, dirs, files in os.walk(app):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(dirpath, name)
            suffixed = name.lower().endswith(FONT_SUFFIXES)
            try:
                with open(path, 'rb') as f:
                    head = f.read(4)
                    if not suffixed and head not in SFNT_VERSIONS and head != FONT_COLLECTION_TAG:
                        continue
                    faces = font_faces(head + f.read())
            except OSError:
                faces = None
            if suffixed or faces is not None:
                fonts.append((path, faces))
    return fonts


def registered_fonts(app):
    """(UIAppFonts entries of the app and its extensions, notes for those that name no file of their bundle)."""
    entries, notes = [], []
    for label, bundle, _default_name in nested_bundles(app):
        plist = os.path.join(bundle, 'Info.plist')
        listed = read_plist(plist).get('UIAppFonts') if os.path.isfile(plist) else None
        if listed is None:
            continue
        if not isinstance(listed, list) or not all(isinstance(entry, str) for entry in listed):
            notes.append('{}: UIAppFonts is not a list of file names'.format(label))
            continue
        for entry in listed:
            entries.append(entry)
            if not os.path.isfile(os.path.join(bundle, entry)):
                notes.append('{}: UIAppFonts names {}, which is not in the bundle'.format(label, entry))
    return entries, notes


def check_no_apple_fonts(report, app):
    """ITMS-91198 (every configuration): no font Apple provides with its systems is bundled, registered or looked up."""
    rel = lambda path: os.path.relpath(path, app)
    fonts = bundle_fonts(app)
    notes = []
    for path, faces in fonts:
        if faces is None:
            notes.append('{}: not a readable font'.format(rel(path)))
            continue
        evidence = apple_font_evidence(faces)
        if evidence:
            notes.append('{}: {}'.format(rel(path), ', '.join(evidence)))
    registered, registered_notes = registered_fonts(app)
    notes.extend(registered_notes)
    binaries, binary_notes = binaries_naming(app, SF_CAMERA_NAMES)
    notes.extend(binary_notes)
    report.check('fonts', not notes, 'no Apple font: {} font files read ({}), none names Apple or a San Francisco family; {} UIAppFonts '
                 'entries, each in its bundle; none of the {} SF Camera names in {} Mach-O binaries'.format(
                     len(fonts), ', '.join(rel(path) for path, _faces in fonts) or 'none', len(registered), len(SF_CAMERA_NAMES),
                     len(binaries))
                 if not notes else 'an Apple font or its lookup is in the bundle (ITMS-91198): ' + '; '.join(notes))


# ---- A lite build (docs/lite.md, --lite) --------------------------------------------------------------------------

# What a lite build (Make.py build --zenlygramLite, //Telegram:zenlygramLite: the first App Store release, owner decision
# 2026-12-11) leaves out, by area (docs/lite.md, each area's "Gate names"), as an IPA would still show it:
#   names  what the area's code leaves in a binary (modules, types, members, settings, storage and Keychain names, log
#          tags, request paths), searched in every Mach-O as bytes and as a Swift short-string immediate, in every path
#          of the bundle and in every asset name of every Assets.car. A name matches in each case its words take in code
#          (`chatLock`, `ChatLock`, `chatlock`, `CHATLOCK`, `chat_lock`), not in any case: a mixed case such as
#          `cHaTlOcK` occurs in the mangled symbol names of unrelated code (lower-cased, 45 of 2000 random five-letter
#          words were in a full build's binaries, 9 in the case forms of a word);
#   roots  the roots of its string keys: a key under a root (the root itself, or the root, a dot and more) in any string
#          table of the bundle;
#   texts  what its screens said (en, ru, uz), matched as text_pattern does (any case, any apostrophe, any quotation mark
#          or none) in the values of every string table, in every Info.plist and in every Mach-O.
# A full build carries each of them; no code a lite build compiles and nothing it bundles does (LiteSourceTests in
# tests/test_ipa_check_lite.py read the sources as a lite build's compiler sees them, with the lite reader of
# build-system/Make/tests). Kept, and not searched: the neutral names both builds share (`sgServerCopyGone`,
# `fenixSetupProtectionIfNeeded`, `sgShowCallScreenAboveBarriers`, `dropsRootActions`, `tabSettings`), Telegram's own
# group call recording (`Call.RecordingDisabledMessage`, TDLib's `toggle_group_call_recording`) and the Privacy Policy
# row (`Settings.Data.PrivacyPolicy`, `privacy_policy_url`).
# (area, ((label, pattern), ...), key roots, texts)
LITE_EXCLUDED_AREAS = (
    ('Secret Vault', (
        # SGSecretVault and every vault name the kept modules had (`secretVaultEnabled`, `secretVaultMutedPeerIds`,
        # `sgOpenSecretVault`, `FenixSecretVaultChanged`, `SGVaultCodeShape`, `zg.protect.vaultConfigured`, the
        # Settings.SecretVault.* keys in code): nothing a lite build compiles says "vault"
        # upstream TelegramUI carries the BIP39 English word list (TON wallet mnemonics), one word per line:
        # 'various\nvast\nvault\nvehicle\nvelvet' is that list, not the vault (seen in the first lite IPA, 6810)
        ('vault', re.compile(rb'(?<!vast[\n\x00.])[Vv]ault(?![\n\x00.]vehicle)|VAULT')),
        ('hideCallsFromRecents', re.compile(rb'[Hh]ideCallsFromRecents')),
    ), ('Settings.SecretVault', 'Settings.HideCallsFromRecents'), (
        'Secret Vault', 'Hide Calls from Phone Recents',
        'Секретное хранилище', 'секретное хранилище', 'Скрывать звонки из «Недавних»',
        'Maxfiy seyf', "Qo'ng'iroqlarni Telefon tarixidan yashirish",
    )),
    ('Chat Lock', (
        # SGChatLock and SGChatLockFlows with their glue and screens (ChatLockSession, ChatLockControllerGate,
        # ChatLockedPreviewController, FenixuzChatLockStrings, SGChatLockCenterStrings ...), the `uz.fenixuz.app.ChatLock`
        # Keychain service, `zg.protect.chatLockConfigured`, `fenixChatLockLockedPeersDidChange`, and the usage
        # statistics' Chat Lock names (SGCustomerSyncCore: the `chat_lock` screens, feature, error domain and events)
        ('chat lock', re.compile(rb'[Cc]hat_?[Ll]ock|CHAT_?LOCK')),
        # ChatPincodeManager and ChatPincodeViewController
        ('pincode', re.compile(rb'[Pp]in[Cc]ode|PINCODE')),
        # the protection store's verdict, snapshot and recovery, and their copy
        ('SGProtection', re.compile(rb'SGProtection|SGPeerProtection')),
        # the store's module, which a lite build does not link: its name (in every symbol of the module), the store,
        # its Keychain helper and its settings migration with the migration bits
        ('SGProtectedStore', re.compile(rb'SGProtected(?:Store|Keychain|Migration)|SGSharedDefaultsMigration')),
        # the store's Keychain service and defaults keys, the settings migration's `zg.protect.migrations` among them
        ('protection store', re.compile(rb'uz\.zenlygram\.protected|zg\.protect\.')),
    ), ('Settings.ChatLock',), (
        'Chat Lock', 'Блокировка чатов', 'блокировка чатов', 'Chat qulfi',
    )),
    ('Deleted & Edited Messages', (
        # SGEditedHistory, EditedHistoryStrings, the edit history's settings (`editHistoryEnabled`,
        # `editHistoryPurgeBefore`) and helpers (`sgEditHistoryMessageCount`, `sgDeleteAllEditHistory`,
        # `sgMessageHasVisibleEditHistory`), the Settings.EditHistory* and ContextMenu.EditedHistory keys, the usage
        # statistics' `edit_history` screens, feature and event with `SGAnalyticsEditHistoryKind` (SGCustomerSyncCore)
        # and the entitlement's purchase-only `edithistory` capability
        ('edit history', re.compile(rb'[Ee]dit(?:ed)?_?[Hh]istory|EDIT(?:ED)?_?HISTORY')),
        # the two attributes (TelegramCore) and the history page
        ('EditedMessageHistory', re.compile(rb'EditedMessageHistory')),
        ('DeletedMessageAttribute', re.compile(rb'DeletedMessageAttribute')),
        # the kept copies' helpers, setting and keys (the gallery's local `sgKeptDeleted` is no name a binary keeps)
        ('kept deleted', re.compile(rb'sgIsKeptDeleted|[Kk]eptDeleted(?:MessageCount|Messages|PurgeBefore|UI|\.)')),
        # the retention engine with its log tag, the sweeper's index reads (Postbox), the settings migration's M6 case
        # (`m6RetentionSettings`) and the entitlement's purchase-only capture names (`createRetainedHistoryRecord`,
        # `SGEntitlementRetainedHistoryCapture`, `retainedHistoryCaptureBlockedFlag`)
        ('retention', re.compile(rb'SGRetention|sgRetention|SGDeletionReplay|sgTimestampBasedAttribute|sgScanMessageAttributes|'
                                 rb'[Rr]etentionSettings|[Rr]etainedHistory')),
        # the settings keys and the capture-defaults migration
        ('deleted-message settings', re.compile(rb'[Ss]howDeletedMessages|deletedMessagesRegistry|deletedMessagesLastSweep|'
                                                rb'migrated_captureDefaults')),
        # the usage statistics' feature name (SGCustomerSyncCore); not `deletedMessages`, a Postbox view of Telegram's
        ('deleted_messages', re.compile(rb'deleted_messages|DELETED_MESSAGES')),
    ), ('Settings.EditHistory', 'Settings.ShowDeletedMessages', 'Settings.DeletedMessages', 'Settings.Retention',
        'Settings.Hub.History', 'ContextMenu.EditedHistory', 'ContextMenu.KeptDeleted', 'Chat.KeptDeleted'), (
        'Deleted & Edited Messages', 'Show Deleted Messages', 'Save Edit History', 'Remove All Deleted in This Chat',
        'Удалённые и изменённые', 'Показывать удалённые сообщения', 'Сохранять историю изменений',
        "O'chirilgan va tahrirlangan", "O'chirilgan xabarlarni ko'rsatish", 'Tahrir tarixini saqlash',
    )),
    ('Call Recording', (
        # SGCallRecording, SGCallRecordingDelivery(Core), SGCallRecordingObjC, the recordings list
        # (`sgCallRecordingsController`), `updateCallRecordingIndicator`, the settings keys (`callRecordingConsentAccepted`,
        # `callRecordingNotifyOtherParty`, `callRecordingSendToSavedMessages`), the CallRecording.* keys in code;
        # Telegram's own group call recording (`…GroupCallRecording`, TDLib's) is not one
        ('call recording', re.compile(rb'(?<!roup)[Cc]all[Rr]ecording')),
        ('SGOggFileDataItem', re.compile(rb'SGOggFileDataItem')),
        ('SGRecordingBadgeView', re.compile(rb'SGRecordingBadge')),
        ('OutgoingLocalFileUploadGate', re.compile(rb'OutgoingLocalFileUploadGate')),
        # the shared audio device's tap (TelegramVoip, TgVoipWebrtc)
        ('audio tap', re.compile(rb'addAudioTap|setRecordingSink|SGCallAudioTap')),
        # the recordings' directory and the delivery's store
        ('zenlygram-call-recording', re.compile(rb'zenlygram-call-recording')),
    ), ('CallRecording', 'Settings.CallRecording', 'Settings.Hub.CallRecording'), (
        'Recording this call', 'Record this call?', 'Call recordings',
        # the full build's microphone purpose string: the Info.plist's and the en InfoPlist.strings'
        'call recordings you choose to start', 'record calls when you choose to start recording',
        'Идёт запись звонка', 'Записать этот звонок?', 'Записи звонков', 'Запись звонков',
        'Qoʻngʻiroq yozilmoqda', 'Bu qoʻngʻiroq yozilsinmi?', 'Qoʻngʻiroq yozuvlari', "Qo'ng'iroq yozuvi",
    )),
    ('Tasks', (
        # SGTasks (TasksTabController aside, every Tasks type is SGTasks…: SGTasksSyncCoordinator, SGTasksCloudRepository,
        # SGTasksL10n …), the `sgtasks.` defaults and `sgTasksLogoutNotice`
        ('SGTasks', re.compile(rb'[Ss][Gg][Tt]asks')),
        ('TasksTabController', re.compile(rb'[Tt]asksTabController')),
        # the task database and its queue
        ('task database', re.compile(rb'Todo(?:Storage|Database)|fenixuz_todo|uz\.fenixuz\.todo')),
        # the tab's setting and the customer-data module's Tasks hooks
        ('Tasks tab', re.compile(rb'[Ss]howTasksTab|installTasksConsentEntry|tasksPromptIfUndecided')),
        # the Cloud Tasks stores and queues
        ('Cloud Tasks storage', re.compile(rb'zenlygram-tasks-|uz\.zenlygram\.tasks\.')),
    ), ('Tasks', 'Settings.Tasks', 'Settings.Tabs.ShowTasks', 'Settings.Hub.Features'), (
        'Show Tasks Tab', 'Unsent changes to your tasks', 'Вкладка «Задачи»', 'Неотправленные изменения задач',
        "Vazifalar oynasini ko'rsatish", 'yuborilmagan oʻzgarishlar',
    )),
    ("Zenlygram's server", (
        # SGCustomerSync, SGCustomerSyncCore and the consent texts' bundle (SGCustomerSyncResources)
        ('customer sync', re.compile(rb'[Cc]ustomer[Ss]ync')),
        # SGEntitlement and SGEntitlementUI (`sgEntitlementGate`)
        ('SGEntitlement', re.compile(rb'[Ss][Gg]Entitlement')),
        # SGLinkAccount (`sgLinkTelegramAccountController`, `sgLinkAccountTelegram`)
        ('SGLinkAccount', re.compile(rb'[Ss][Gg]Link(?:Telegram)?Account')),
        ('bind attest', re.compile(rb'[Bb]ind[Aa]ttest')),
        # SGAppUpdateUI and its presenter (`sgAppUpdateSharedContext`)
        ('SGAppUpdate', re.compile(rb'[Ss][Gg]AppUpdate')),
        # the usage statistics, the consent's types and its wall (`sgShowCallScreenAboveConsentWall`, the old name)
        ('SGAnalytics', re.compile(rb'[Ss][Gg]Analytics')),
        ('SGConsent', re.compile(rb'[Ss][Gg]Consent|[Cc]onsentWall')),
        # the requests (each relative to sg_config api_url's /v1/), the app-update policy's path, the realtime socket's
        ('request paths', re.compile(rb'(?:bind/(?:start|poll|attest|revoke)|entitlement/refresh|profile/(?:sync|me|events|consents)|'
                                     rb'account/delete)(?![A-Za-z0-9_-])|/v1/app-policy|realtime/app/')),
        # what it stores: the entitlement's Keychain service and defaults, the customer data's store and queue (the
        # consent store's `zg.cs.` and `zg.autolink.` keys; its `zg.consent.` records are a screen name below), the
        # app-update policy (`zg.app.policy.v1` and its reminder marker `zg.app.policy.reminded`), the consent texts'
        # formats
        ('server storage', re.compile(rb'uz\.zenlygram\.(?:entitlement|customer)|zg\.(?:ent|cs|autolink)\.|zg\.app\.policy\.|'
                                      rb'zenlygram-(?:customer|consent-|app-policy|entitlement|monetization)')),
        # the usage statistics' screen names and the accessibility identifiers of the server's screens
        ('screen names', re.compile(rb'zg\.(?:hub|preferences|consent\.|mydata|delete|update\.|link_account)')),
        # the link bot's default username (a full build's SGConfig.botUsername)
        ('SwiftgramBot', re.compile(rb'SwiftgramBot')),
    ), ('Consent', 'DataConsent', 'MyData', 'AccountDelete', 'LinkAccount', 'Settings.LinkAccount', 'AppUpdate', 'Entitlement',
        'Settings.AccountData', 'Settings.Data.Header', 'Settings.Data.Consent', 'Settings.Data.State'), (
        'Link Telegram Account', 'Delete Zenlygram account', 'Data & consent', 'version of Zenlygram is no longer supported',
        'Привязать аккаунт Telegram', 'Удаление учётной записи Zenlygram', 'Данные и согласие',
        'Эта версия Zenlygram больше не поддерживается',
        'Telegram akkauntini bogʻlash', 'Zenlygram hisobini oʻchirish', 'Maʼlumotlar va rozilik',
        "Zenlygram'ning bu versiyasi endi qo'llab-quvvatlanmaydi",
    )),
)
# Bundle paths of an area besides its names: the consent texts' tree (manifest.json and v<N>/), under any bundle name.
LITE_EXCLUDED_PATHS = (
    ("Zenlygram's server", 'the consent texts', re.compile(r'(?:^|/)consent/(?:manifest\.json$|v\d+/)')),
)
# The string filter of a lite build (Swiftgram/SGStrings/BUILD, docs/lite.md "Strings and images"): its SGLocalizable
# tables lose every key of both lists. Read from the repository the IPA is checked from, so the gate follows a regenerated
# list. Telegram's own tables are not held to the lists: `Common.Cancel` and `Common.Close` are keys of the fork's table
# (lite-excluded: only the server's screens read them there) and of Telegram's en table alike.
LITE_FILTER_LISTS = ('Swiftgram/SGStrings/lite-excluded-keys.txt', 'Swiftgram/SGStrings/payments-only-keys.txt')
SG_LOCALIZABLE_TABLES = ('SGLocalizable.strings', 'SGLocalizable.stringsdict')
# Images only code a lite build leaves out shows: the Zenlygram Pro row's icon (Swiftgram/SGSettingsUI/ProImages.xcassets)
# and the paywall's (SGPayWallAssets).
LITE_EXCLUDED_IMAGES = ('SwiftgramPro', PAYWALL_IMAGE_NAME)
# The sg_config keys a lite build does not read: Make.py embeds `privacy_policy_url` alone into a lite build
# (BuildConfiguration.LITE_SG_CONFIG_KEYS), so no Mach-O carries another key of the JSON BuildConfig embeds — the
# server's address, the link bot, the entitlement and public-policy keys, the consent mode and operator, the Tasks wire,
# the purchase pair, Lenta's ids. A key counts as the JSON writes it, quoted and followed by a colon (Telegram's
# `verify_age_bot_username`, an app-configuration key, is not `bot_username`).
LITE_SERVER_CONFIG_KEYS = ('api_url', 'bot_username', 'public_key', 'entitlement_keys', 'public_policy_url', 'public_policy_keys',
                           'consent_mode', 'consent_operator', 'tasks_wire', 'iaps', 'apple_backend_enabled')
LITE_SERVER_CONFIG_KEY = re.compile(rb'"(' + rb'|'.join(re.escape(key.encode('ascii')) for key in LITE_SERVER_CONFIG_KEYS)
                                    + rb'|lenta_[a-z_]+)"\s*:')
# The microphone purpose string (docs/lite.md, "Call Recording"): a full build's names the call recordings, so a lite build
# carries lite variants. No InfoPlist.strings of the bundle may hold the full build's text of its language, and no
# Localizable.strings the full en mirror, both read from the repository (Telegram/Telegram-iOS/<lang>.lproj); the full
# Info.plist text is one of the Call Recording area's texts.
MICROPHONE_KEY = 'NSMicrophoneUsageDescription'
MICROPHONE_MIRROR_KEY = 'InfoPlist.' + MICROPHONE_KEY
FULL_STRINGS_SOURCE = os.path.join(ROOT, 'Telegram', 'Telegram-iOS')


def lite_key_under(key, roots):
    """Whether a string key is one of `roots` or lies under one (the root, a dot and more)."""
    return any(key == root or key.startswith(root + '.') for root in roots)


def plist_strings(value):
    """Every string of a property list value: the strings, and the keys and values of its dictionaries."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if isinstance(key, str):
                yield key
            yield from plist_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from plist_strings(item)


def lproj_language(path):
    """The language of a table under <language>.lproj, or None."""
    folder = os.path.basename(os.path.dirname(path))
    return folder[:-len('.lproj')] if folder.endswith('.lproj') else None


@functools.lru_cache(maxsize=None)
def full_microphone_texts(source=FULL_STRINGS_SOURCE):
    """({language: the full build's NSMicrophoneUsageDescription}, the full en mirror or None) from the repository (read
    once per source: the tables are text plists, which plutil converts)."""
    texts, mirror = {}, None
    for folder in sorted(os.listdir(source)) if os.path.isdir(source) else []:
        if not folder.endswith('.lproj'):
            continue
        table = os.path.join(source, folder, 'InfoPlist.strings')
        entries = read_strings_entries(table) if os.path.isfile(table) else None
        if entries and isinstance(entries.get(MICROPHONE_KEY), str):
            texts[folder[:-len('.lproj')]] = entries[MICROPHONE_KEY]
        if folder == 'en.lproj' and os.path.isfile(os.path.join(source, folder, 'Localizable.strings')):
            entries = read_strings_entries(os.path.join(source, folder, 'Localizable.strings')) or {}
            mirror = entries.get(MICROPHONE_MIRROR_KEY) if isinstance(entries.get(MICROPHONE_MIRROR_KEY), str) else None
    return texts, mirror


def read_list(path):
    """The words of a list file, or None when it cannot be read."""
    try:
        with open(path, encoding='utf-8') as f:
            return f.read().split()
    except OSError:
        return None


def lite_scan_binaries(app):
    """(Mach-O binaries, {area: notes}, config notes): each binary read once and its Swift short strings decoded once
    (joined by NULs, which no name or text matches), then searched for every area's names and texts and for the
    server's sg_config keys."""
    notes = {area: [] for area, _names, _roots, _texts in LITE_EXCLUDED_AREAS}
    searched = [(area, names + tuple(('"{}"'.format(text), text_pattern(text, binary=True)) for text in texts))
                for area, names, _roots, texts in LITE_EXCLUDED_AREAS]
    binaries, config_notes = bundle_binaries(app), []
    for path in binaries:
        with open(path, 'rb') as f:
            data = f.read()
        code_strings = set()
        for chunk in macho_arm64_code(data):
            code_strings |= swift_short_string_immediates(chunk)
        immediates = [b'\0'.join(sorted(code_strings))]
        name = os.path.basename(path)
        for area, patterns in searched:
            hits = find_names(patterns, data, immediates)
            if hits:
                notes[area].append('{} names {}'.format(name, ', '.join('{} ({})'.format(label, how) for label, how in sorted(hits.items()))))
        keys = sorted({match.group(1).decode('ascii') for match in LITE_SERVER_CONFIG_KEY.finditer(data)})
        if keys:
            config_notes.append('{} ({})'.format(name, ', '.join(keys)))
    return binaries, notes, config_notes


def check_lite(report, app, sg_config, root=ROOT, full_strings=FULL_STRINGS_SOURCE):
    """A lite build (docs/lite.md) contains none of the areas it leaves out: per area none of its names in a Mach-O, a
    bundle path or an asset name, no key under its roots in a string table and none of its texts in a table, an
    Info.plist or a Mach-O. Its SGLocalizable tables hold no key of the two filter lists, its catalogs no image only
    excluded code shows, its embedded sg_config no key of Zenlygram's server, its microphone purpose strings are the
    lite ones, and its configuration sells nothing."""
    rel = lambda path: os.path.relpath(path, app)
    sells_nothing = builds_without_payments(sg_config)
    report.check('lite', sells_nothing, 'the configuration sells nothing (a lite build never sells)' if sells_nothing
                 else 'the configuration sells (sg_config apple_backend_enabled with iaps): a lite build never sells, and Make.py '
                      'refuses --zenlygramLite with such a configuration (docs/lite.md)')
    binaries, notes, config_notes = lite_scan_binaries(app)
    problems = [] if binaries else ['no Mach-O binary found']

    # Bundle paths and asset names: the areas' names (and the consent texts' tree), and the excluded images.
    paths = sorted(rel(os.path.join(d, n)) for d, dirs, files in os.walk(app) for n in dirs + files)
    cars, catalogs, image_notes = bundle_files(app, ('Assets.car',)), [], []
    for car in cars:
        names = asset_catalog_names(car)
        if names is None:
            problems.append('assetutil could not read ' + rel(car))
            continue
        catalogs.append((rel(car), names))
        images = [image for image in LITE_EXCLUDED_IMAGES if image in names]
        if images:
            image_notes.append('{} in {}'.format(', '.join("'{}'".format(image) for image in images), rel(car)))
    if not cars:
        problems.append('no Assets.car found')
    for area, names, _roots, _texts in LITE_EXCLUDED_AREAS:
        patterns = [re.compile(pattern.pattern.decode('ascii')) for _label, pattern in names]
        patterns += [pattern for extra_area, _label, pattern in LITE_EXCLUDED_PATHS if extra_area == area]
        named = [path for path in paths if any(pattern.search(path) for pattern in patterns)]
        if named:
            notes[area].append('bundle paths ' + ', '.join(named[:4]) + (' …' if len(named) > 4 else ''))
        for car, asset_names in catalogs:
            assets = sorted(asset for asset in asset_names if any(pattern.search(asset) for pattern in patterns))
            if assets:
                notes[area].append('images {} in {}'.format(', '.join(assets[:4]), car))

    # String tables: every key under an area's roots and every text in a value; SGLocalizable against the filter
    # lists; the microphone purpose strings against the full build's.
    lists = [(name, read_list(os.path.join(root, name))) for name in LITE_FILTER_LISTS]
    listed = {word for _name, words in lists for word in words or []}
    full_texts, full_mirror = full_microphone_texts(full_strings)
    full_microphone = set(full_texts.values()) | ({full_mirror} if full_mirror else set())
    tables, localizable, filtered, microphone, microphone_notes = bundle_files(app, ('.strings', '.stringsdict')), 0, [], 0, []
    table_patterns = [(area, roots, [(text, text_pattern(text)) for text in texts]) for area, _names, roots, texts in LITE_EXCLUDED_AREAS]
    for path in tables:
        table = read_strings_entries(path)
        if table is None:
            problems.append('unreadable: ' + rel(path))
            continue
        values = [(key, value) for key in sorted(table, key=str) for value in strings_texts(table[key])]
        joined = '\0'.join(value for _key, value in values)
        for area, roots, texts in table_patterns:
            found = sorted(key for key in table if isinstance(key, str) and lite_key_under(key, roots))
            for text, pattern in texts:
                if pattern.search(joined):
                    found += sorted({'{} says "{}"'.format(key, text) for key, value in values if pattern.search(value)})
            if found:
                notes[area].append('{}: {}'.format(rel(path), ', '.join(found[:6]) + (' …' if len(found) > 6 else '')))
        if os.path.basename(path) in SG_LOCALIZABLE_TABLES:
            localizable += 1
            kept = sorted(key for key in table if key in listed)
            if kept:
                filtered.append('{}: {} key(s), e.g. {}'.format(rel(path), len(kept), ', '.join(kept[:3])))
        for key in (MICROPHONE_KEY, MICROPHONE_MIRROR_KEY):
            if isinstance(table.get(key), str):
                microphone += 1
                if table[key] in full_microphone:
                    microphone_notes.append('{}: {} is the full build\'s text'.format(rel(path), key))
    if not tables:
        problems.append('no string table found')

    # Info.plists: the areas' texts in any of their strings.
    plists = sorted(path for path in bundle_files(app, ('Info.plist',)) if os.path.basename(path) == 'Info.plist')
    for path in plists:
        try:
            plist = read_plist(path)
        except Exception:
            problems.append('unreadable: ' + rel(path))
            continue
        strings = list(plist_strings(plist))
        for area, _roots, texts in table_patterns:
            said = [text for text, pattern in texts if any(pattern.search(value) for value in strings)]
            if said:
                notes[area].append('{} says {}'.format(rel(path), ', '.join('"{}"'.format(text) for text in said)))
        if isinstance(plist, dict) and isinstance(plist.get(MICROPHONE_KEY), str):
            microphone += 1

    for area, names, roots, texts in LITE_EXCLUDED_AREAS:
        area_notes = notes[area] + problems
        report.check('lite', not area_notes, 'no {}: none of its {} names in {} Mach-O binaries, {} bundle paths or {} asset catalogs, no key '
                     'under its {} roots in {} string tables, none of its {} texts in them, in {} Info.plists or in the binaries'.format(
                         area, len(names), len(binaries), len(paths), len(catalogs), len(roots), len(tables), len(texts), len(plists))
                     if not area_notes else '{} ships in a lite build: '.format(area) + '; '.join(area_notes))

    notes = list(filtered)
    notes += ['cannot read ' + name for name, words in lists if words is None]
    if not localizable:
        notes.append('no SGLocalizable table found')
    counts = ' or '.join('{} ({})'.format(os.path.basename(name), len(words or [])) for name, words in lists)
    report.check('lite', not notes, 'the lite string filter: the {} SGLocalizable tables hold no key of {}'.format(localizable, counts)
                 if not notes else 'the lite string filter was not applied: ' + '; '.join(notes) + ' (Swiftgram/SGStrings/BUILD, docs/lite.md)')

    notes = image_notes + [problem for problem in problems if 'Assets.car' in problem or problem.startswith('assetutil')]
    report.check('lite', not notes, 'no image only excluded code shows ({}) in {} Assets.car'.format(', '.join(LITE_EXCLUDED_IMAGES), len(cars))
                 if not notes else 'an image only excluded code shows is bundled: ' + '; '.join(notes))

    notes = config_notes + ([] if binaries else ['no Mach-O binary found'])
    report.check('lite', not notes, "the embedded sg_config names no key of Zenlygram's server (none of {} keys or lenta_*: a lite build "
                 'embeds privacy_policy_url alone)'.format(len(LITE_SERVER_CONFIG_KEYS))
                 if not notes else "the embedded sg_config names keys of Zenlygram's server: " + '; '.join(notes)
                 + ' — Make.py embeds privacy_policy_url alone into a lite build (BuildConfiguration.LITE_SG_CONFIG_KEYS)')

    notes = list(microphone_notes)
    if not full_texts:
        notes.append('no full-build microphone text to compare with in ' + os.path.relpath(full_strings, root))
    if not microphone:
        notes.append('no microphone purpose string found')
    report.check('lite', not notes, "the {} microphone purpose strings are the lite ones (none is a full build's text; {} languages "
                 'compared)'.format(microphone, len(full_texts))
                 if not notes else "the full build's microphone purpose string ships: " + '; '.join(notes)
                 + ' (it names the call recordings; docs/lite.md, "Call Recording")')


def build_header(lite):
    """The report's first line: which build the IPA is checked as (docs/lite.md)."""
    if lite:
        return 'info {:8} {}'.format('build', 'lite (--lite): checked as a lite build (Make.py build --zenlygramLite, //Telegram:zenlygramLite)')
    return 'info {:8} {}'.format('build', 'full (no --lite): checked as a full build')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('artifact', help='.ipa or .app')
    ap.add_argument('--config', default='build-system/zenlygram-appstore.local.json')
    ap.add_argument('--build-number', type=int, default=None)
    ap.add_argument('--minimum-os', default='15.0')
    ap.add_argument('--expect-watch', action='store_true')
    ap.add_argument('--skip-boundary', action='store_true')
    ap.add_argument('--lite', action='store_true',
                    help='the IPA is a lite build (Make.py build --zenlygramLite, docs/lite.md); the report header records it, '
                         'the privacy label line reads APP_PRIVACY_LABEL_LITE, the consent lines want no consent bundle and no '
                         'embedded consent mode, and the lite lines fail on anything of the areas a lite build leaves out')
    args = ap.parse_args()

    cfg_path = os.path.join(ROOT, args.config) if not os.path.isabs(args.config) else args.config
    with open(cfg_path) as f:
        cfg = json.load(f)
    bundle_id = cfg['bundle_id']
    sg_config = configuration_sg_config(cfg)
    with open(os.path.join(ROOT, 'versions.json')) as f:
        expected_version = json.load(f)['app']

    report = Report()
    print(build_header(args.lite))
    tmp = None
    artifact = os.path.abspath(args.artifact)
    try:
        if artifact.endswith('.ipa'):
            tmp = tempfile.mkdtemp(prefix='zenlygram-ipa-check-')
            with zipfile.ZipFile(artifact) as z:
                names = z.namelist()
                z.extractall(tmp)
            payload = os.path.join(tmp, 'Payload')
            app = find_app(payload)
            report.check('bundle', app is not None, 'exactly one .app in Payload')
            if app is None:
                return 1
            swiftgram_named = [n for n in names if n.startswith('Payload/') and ('Swiftgram.app' in n or n.endswith('/Swiftgram'))]
            report.check('bundle', not swiftgram_named, 'no Swiftgram-named bundle or executable in Payload ({} hit(s))'.format(len(swiftgram_named)))
            xcprivacy = [n for n in names if n.endswith('PrivacyInfo.xcprivacy')]
            report.check('privacy', len(xcprivacy) == 11, '{} PrivacyInfo.xcprivacy files (expected 11)'.format(len(xcprivacy)))
            is_device = True
        else:
            app = artifact
            report.check('bundle', os.path.isdir(app) and app.endswith('.app'), 'artifact is an .app directory')
            count = 0
            for dirpath, _dirs, files in os.walk(app):
                count += files.count('PrivacyInfo.xcprivacy')
            report.check('privacy', count == 11, '{} PrivacyInfo.xcprivacy files (expected 11)'.format(count))
            is_device = os.path.exists(os.path.join(app, 'embedded.mobileprovision'))
        check_privacy_manifests(report, app, lite=args.lite)

        info = read_plist(os.path.join(app, 'Info.plist'))
        report.check('bundle', os.path.basename(app) == 'Zenlygram.app', 'app bundle is {}'.format(os.path.basename(app)))
        for key in ('CFBundleExecutable', 'CFBundleName'):
            value = info.get(key)
            report.check('bundle', value is not None and 'Swiftgram' not in str(value), '{} = {}'.format(key, value))
        # The icon name lives under CFBundleIcons / CFBundleIcons~ipad → CFBundlePrimaryIcon (asset catalog build).
        icon_names = []
        for icons_key in ('CFBundleIcons', 'CFBundleIcons~ipad'):
            icons = info.get(icons_key) or {}
            primary = (icons.get('CFBundlePrimaryIcon') or {}).get('CFBundleIconName')
            if primary:
                icon_names.append(primary)
            icon_names.extend((icons.get('CFBundleAlternateIcons') or {}).keys())
        if info.get('CFBundleIconName'):
            icon_names.append(info['CFBundleIconName'])
        bad_icons = sorted({n for n in icon_names if 'Swiftgram' in str(n)})
        report.check('bundle', bool(icon_names) and not bad_icons, 'icon names: primary {} + {} alternates{}'.format(
            (info.get('CFBundleIcons') or {}).get('CFBundlePrimaryIcon', {}).get('CFBundleIconName'), max(0, len(set(icon_names)) - 1),
            '' if not bad_icons else ' — Swiftgram-named: ' + ', '.join(bad_icons)))
        report.check('bundle', info.get('CFBundleIdentifier') == bundle_id, 'CFBundleIdentifier = {} (config {})'.format(info.get('CFBundleIdentifier'), bundle_id))
        families = sorted(info.get('UIDeviceFamily') or [])
        report.check('bundle', families == [1, 2], 'UIDeviceFamily = {} (iPhone + iPad expected)'.format(families))
        report.check('version', info.get('CFBundleShortVersionString') == expected_version, 'CFBundleShortVersionString = {} (versions.json {})'.format(info.get('CFBundleShortVersionString'), expected_version))
        if args.build_number is not None:
            report.check('version', str(info.get('CFBundleVersion')) == str(args.build_number), 'CFBundleVersion = {} (expected {})'.format(info.get('CFBundleVersion'), args.build_number))
        else:
            print('info version  CFBundleVersion = {}'.format(info.get('CFBundleVersion')))
        report.check('floor', info.get('MinimumOSVersion') == args.minimum_os, 'MinimumOSVersion = {} (expected {})'.format(info.get('MinimumOSVersion'), args.minimum_os))
        check_bundle_floors(report, app)
        report.check('export', info.get('ITSAppUsesNonExemptEncryption') is False, 'ITSAppUsesNonExemptEncryption = {}'.format(info.get('ITSAppUsesNonExemptEncryption')))
        has_watch = os.path.isdir(os.path.join(app, 'Watch'))
        report.check('watch', has_watch == args.expect_watch, 'embedded Watch app: {}'.format('present' if has_watch else 'absent'))

        plugins = os.path.join(app, 'PlugIns')
        ext_bundles = sorted(os.listdir(plugins)) if os.path.isdir(plugins) else []
        ext_ids = []
        for b in ext_bundles:
            p = os.path.join(plugins, b, 'Info.plist')
            if os.path.exists(p):
                ext_ids.append(read_plist(p).get('CFBundleIdentifier'))
        expected_ext = sorted(bundle_id + s for s in EXTENSION_SUFFIXES)
        report.check('bundle', sorted(ext_ids) == expected_ext, '{} extensions: {}'.format(len(ext_ids), ', '.join(i.replace(bundle_id, '…') for i in sorted(ext_ids))))

        if is_device:
            missing_profiles = [b for b in [app] + [os.path.join(plugins, b) for b in ext_bundles] if not os.path.exists(os.path.join(b, 'embedded.mobileprovision'))]
            report.check('signing', not missing_profiles, 'embedded.mobileprovision in app + {} extensions'.format(len(ext_bundles)) if not missing_profiles else 'missing embedded.mobileprovision in {}'.format(', '.join(os.path.basename(b) for b in missing_profiles)))
            ent = signed_entitlements(app)
            report.check('signing', ent is not None, 'signed entitlements readable')
            if ent:
                report.check('signing', ent.get('aps-environment') == 'production', 'aps-environment = {}'.format(ent.get('aps-environment')))
                group = 'group.' + bundle_id
                report.check('signing', group in (ent.get('com.apple.security.application-groups') or []), 'application-groups contains {}'.format(group))
                report.check('signing', not ent.get('get-task-allow'), 'get-task-allow = {}'.format(ent.get('get-task-allow')))
                report.check('signing', ent.get('application-identifier') == '{}.{}'.format(cfg['team_id'], bundle_id), 'application-identifier = {}'.format(ent.get('application-identifier')))
        else:
            print('info signing  simulator/unsigned bundle: provisioning and signed-entitlement checks skipped')

        check_iaps(report, app, sg_config, bundle_id)
        if builds_without_payments(sg_config):
            check_no_payments(report, app)
            check_consent_texts(report, app, lite=args.lite)
        else:
            print('info payments payments on (sg_config.apple_backend_enabled + iaps): the no-purchase-code checks are skipped')
        check_consent_mode(report, app, sg_config, lite=args.lite)
        check_consent_one_mode(report, app)
        check_no_holiday_effects(report, app)
        check_no_story_stealth(report, app)
        check_no_swiftgram_remote_settings(report, app)
        check_no_app_update_override(report, app)
        check_no_swiftgram_pro_tier(report, app)
        check_no_debug_ui(report, app)
        check_no_hosting_safe_area_patch(report, app)
        check_no_secret_vault_code(report, app)
        check_no_removed_feature_texts(report, app)
        check_no_apple_fonts(report, app)
        if args.lite:
            check_lite(report, app, sg_config)

        if not args.skip_boundary:
            script = os.path.join(ROOT, 'scripts', 'lenta-boundary-check.sh')
            proc = subprocess.run(['bash', script, artifact, '--configuration', cfg_path], capture_output=True, text=True)
            tail = (proc.stdout or '').strip().splitlines()[-1:] or ['']
            report.check('lenta', proc.returncode == 0, 'scripts/lenta-boundary-check.sh → {} (exit {})'.format(tail[0], proc.returncode))
            if proc.returncode != 0:
                print((proc.stdout or '')[-3000:])
                print((proc.stderr or '')[-1000:])
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)

    print('\n{}'.format('ALL CHECKS PASSED — ready for `asc.py validate`' if report.failures == 0 else '{} check(s) FAILED — do not upload'.format(report.failures)))
    return 1 if report.failures else 0


if __name__ == '__main__':
    sys.exit(main())
