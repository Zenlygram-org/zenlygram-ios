load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
load("@build_bazel_rules_apple//apple:ios.bzl", "ios_application", "ios_ui_test", "ios_unit_test")
load("@build_bazel_rules_apple//apple/testing/default_runner:ios_test_runner.bzl", "ios_test_runner")
load("@build_bazel_rules_apple//apple:resources.bzl", "apple_resource_bundle")
load("//build-system/bazel-utils:plist_fragment.bzl", "plist_fragment")
# Zenlygram — the lite build (docs/lite.md) has no Tasks: the app-side module does not link SGTasks there (its Tasks
# calls, the Tasks consent hooks and the withdrawal's unsent Tasks changes sit under `#if !SG_LITE`), and its app tests,
# the views' preview and its UI tests take the same define. A lite build talks to no Zenlygram server, so it does not
# build this package at all (every dependent lists it in `sg_unless_lite([...])`, docs/lite.md "Zenlygram's server");
# the Tasks guards stay for the day the module comes back before Tasks.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

# Zenlygram — customer data on our own server (design 40): the PURE core — consent text + hash,
# the consent store and state machine, upload ordering, clearance, auto-link and deletion policies,
# the coordinator reducer, backoff, the profile snapshot and digest, analytics taxonomy v1 + pipeline
# + queue, wire DTOs. Foundation + CryptoKit only, no module dependency, extension-safe: every feature
# module may import it for `SGAnalytics`, `SGCustomerDataGate` and `SGCustomerLinkEvents`; nothing here
# runs unless the main app installs the pipeline.
swift_library(
    name = "SGCustomerSyncCore",
    module_name = "SGCustomerSyncCore",
    srcs = glob([
        "Core/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + select({
        # The purchase part of the analytics taxonomy (`pro.*`, `zg.pro`, `zg.paywall`, `rail`, the
        # paywall entry) exists only in a build that sells (App Store Guideline 5.6).
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }),
    deps = [],
    visibility = [
        "//visibility:public",
    ],
)

plist_fragment(
    name = "SGCustomerSyncResourcesInfoPlist",
    extension = "plist",
    template =
    """
    <key>CFBundleIdentifier</key>
    <string>org.zenlygram.SGCustomerSyncResources</string>
    <key>CFBundleDevelopmentRegion</key>
    <string>en</string>
    <key>CFBundleName</key>
    <string>SGCustomerSyncResources</string>
    """
)

# The vendored consent tree (contract §5.1), paths kept: SGCustomerSyncResources.bundle/consent/manifest.json,
# .../consent/v{1,2,3}/{uz,ru,en}.md. Copied byte for byte by `B/tools/consent/vendor.sh`, never edited here
# (v3 was written here first; see docs/customer-data.md). Only a build that sells (//Telegram:paymentsSetting)
# bundles it whole: see SG_CUSTOMER_SYNC_SHIPPED_RESOURCES.
apple_resource_bundle(
    name = "SGCustomerSyncResources",
    infoplists = [
        ":SGCustomerSyncResourcesInfoPlist",
    ],
    structured_resources = glob([
        "Resources/consent/**",
    ]),
    strip_structured_resources_prefixes = [
        "Resources",
    ],
)

# Zenlygram — the consent boundary (App Store Guideline 5.6). Versions 1 and 2 of the consent text describe the
# subscription, purchase and Pro processing of a build that sells, so a build WITHOUT purchase code bundles only the
# current text: Tools/consent-shipped-tree.py copies v3/{uz,ru,en}.md byte for byte and writes a manifest listing
# version 3 alone, with current_version and min_valid_version both 3 (the same schema, placeholders and v3 entry,
# its template_sha256 values included). A v1/v2 grant is then below the bundled minimum: the wall asks for v3 in
# both modes (design 40 §4.6 row 5) and the grant clears nothing meanwhile (§6.4) — no upload, sync or link with it.
# The tool refuses a vendored tree whose current_version is not SG_CONSENT_SHIPPED_VERSION: move it on purpose when
# a newer text is vendored. Tests/SGConsentShippedTreeTests.swift checks the generated tree (also on the host:
# Tests/run-core-tests.sh).
SG_CONSENT_SHIPPED_VERSION = "3"

SG_CONSENT_SHIPPED_TEMPLATES = [
    "v{}/{}.md".format(SG_CONSENT_SHIPPED_VERSION, locale)
    for locale in [
        "uz",
        "ru",
        "en",
    ]
]

genrule(
    name = "SGConsentShippedTree",
    srcs = ["Resources/consent/manifest.json"] + ["Resources/consent/" + template for template in SG_CONSENT_SHIPPED_TEMPLATES],
    outs = ["ShippedConsent/consent/manifest.json"] + ["ShippedConsent/consent/" + template for template in SG_CONSENT_SHIPPED_TEMPLATES],
    tools = [
        "Tools/consent-shipped-tree.py",
    ],
    cmd = "python3 -I $(location Tools/consent-shipped-tree.py) {} $(location Resources/consent/manifest.json) $(location ShippedConsent/consent/manifest.json)".format(SG_CONSENT_SHIPPED_VERSION),
)

# The same bundle name and paths as `:SGCustomerSyncResources` (SGCustomerSyncConfig.bundledConsentRootURL), the
# current text only.
apple_resource_bundle(
    name = "SGCustomerSyncResourcesCurrentText",
    bundle_name = "SGCustomerSyncResources",
    infoplists = [
        ":SGCustomerSyncResourcesInfoPlist",
    ],
    structured_resources = [
        ":SGConsentShippedTree",
    ],
    strip_structured_resources_prefixes = [
        "ShippedConsent",
    ],
)

# The consent bundle this configuration ships: the `data` of `:SGCustomerSync`, its app tests and the views' preview
# (a select inside the attribute, as //Swiftgram/SGStrings:SGLocalizableStringsShipped and SGRESOURCES in
# //Telegram:BUILD do). None of them names `:SGCustomerSyncResources` itself: two bundles of the same name with
# different files fail the app's packaging.
SG_CUSTOMER_SYNC_SHIPPED_RESOURCES = select({
    "//Telegram:paymentsSetting": [":SGCustomerSyncResources"],
    "//conditions:default": [":SGCustomerSyncResourcesCurrentText"],
})

# Zenlygram — the app-side half: the coordinator driver (lifecycle, auto-link, profile sync, event
# flush), the Telegram reads and every screen (consent wall, decline, Data & consent, My data,
# deletion). Main app only; never call it from an extension.
#
# Its sources arrive with I-3 (design 40 §17). swift_library refuses an empty `srcs`, and that error
# would fail every target of this package (the core tests included), so the target is declared
# exactly when `Sources/` holds a file.
[swift_library(
    name = "SGCustomerSync",
    module_name = "SGCustomerSync",
    srcs = sources,
    copts = [
        "-warnings-as-errors",
    ] + select({
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }) + SG_LITE_COPTS,
    data = SG_CUSTOMER_SYNC_SHIPPED_RESOURCES,
    deps = [
        ":SGCustomerSyncCore",
        "//Swiftgram/SGEntitlement:SGEntitlement",
        "//Swiftgram/SGBindAttest:SGBindAttest",
        "//Swiftgram/SGConfig:SGConfig",
        "//Swiftgram/SGStrings:SGStrings",
        "//Swiftgram/SGSwiftUI:SGSwiftUI",
        "//Swiftgram/SGLogging:SGLogging",
        "//submodules/BuildConfig:BuildConfig",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/TelegramCore:TelegramCore",
        "//submodules/AccountContext:AccountContext",
        "//submodules/Display:Display",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
        "//submodules/LegacyUI:LegacyUI",
        "//submodules/PresentationDataUtils:PresentationDataUtils",
        "//submodules/UndoUI:UndoUI",
    ] + sg_unless_lite([
        # Zenlygram — the Tasks consent hooks (`SGTasksConsentEntry`), the withdrawal's unsent Tasks changes and the
        # coordinator's Tasks retire / erase effects (`SGTasksCloudRepository`).
        "//Swiftgram/SGTasks:SGTasks",
    ]),
    visibility = [
        "//visibility:public",
    ],
) for sources in [glob(["Sources/**/*.swift"], allow_empty = True)] if sources]

# The tree a build without purchase code bundles, under its own name for the core's tests: they check it against
# the whole vendored tree, which they bundle as SGCustomerSyncResources.bundle in every configuration.
plist_fragment(
    name = "SGConsentShippedTestResourcesInfoPlist",
    testonly = True,
    extension = "plist",
    template =
    """
    <key>CFBundleIdentifier</key>
    <string>org.zenlygram.SGConsentShippedResources</string>
    <key>CFBundleDevelopmentRegion</key>
    <string>en</string>
    <key>CFBundleName</key>
    <string>SGConsentShippedResources</string>
    """
)

apple_resource_bundle(
    name = "SGConsentShippedTestResources",
    testonly = True,
    bundle_name = "SGConsentShippedResources",
    infoplists = [
        ":SGConsentShippedTestResourcesInfoPlist",
    ],
    structured_resources = [
        ":SGConsentShippedTree",
    ],
    strip_structured_resources_prefixes = [
        "ShippedConsent",
    ],
)

# The core's tests (design 40 §15.2), also run on the macOS host by Tests/run-core-tests.sh. The
# fixtures and the app's string tables land at the bundle root, the whole vendored consent tree inside
# SGCustomerSyncResources.bundle and the shipped one (`:SGConsentShippedTree`) inside
# SGConsentShippedResources.bundle (Tests/SGCustomerSyncTestFixtures.swift resolves them).
swift_library(
    name = "SGCustomerSyncCoreTestsLib",
    testonly = True,
    copts = select({
        # The suite compiles for the module it links: the purchase tests only with payments.
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }),
    srcs = glob(
        [
            "Tests/**/*.swift",
        ],
        exclude = [
            "Tests/UI/**",
            "Tests/App/**",
        ],
    ),
    data = glob([
        "Tests/Fixtures/**",
    ]) + [
        ":SGCustomerSyncResources",
        ":SGConsentShippedTestResources",
        "//Swiftgram/SGStrings:SGLocalizableStrings",
    ],
    deps = [
        ":SGCustomerSyncCore",
    ],
)

# An ios_unit_test here needs a runner pinned to a real device/OS: the default runner picks an
# invalid device and the test process exits 15 (see CLAUDE.md).
ios_test_runner(
    name = "SGCustomerSyncTestRunner",
    device_type = "iPhone 17",
    os_version = "27.0",
)

# Test-only floor required by Xcode 27 libc++; the app's deployment target is unchanged.
#   Make.py test ... --target //Swiftgram/SGCustomerSync:SGCustomerSyncCoreTests
ios_unit_test(
    name = "SGCustomerSyncCoreTests",
    minimum_os_version = "15.0",
    runner = ":SGCustomerSyncTestRunner",
    deps = [
        ":SGCustomerSyncCoreTestsLib",
    ],
    visibility = [
        "//visibility:public",
    ],
)

# Zenlygram — the app-side module's own checks (Tests/App, one subject per file):
# `SGCustomerSyncConfig` (consent keys, activation); `SGCustomerSync.bindPermission` (stale grants
# read as needs_reconsent included) / `myData` / `sessionEnd`; `SGCustomerTransportLive.rawAnswer`,
# and the driver's per-account turn with its clearance re-check after the turn and inside
# SGEntitlement's gate (`performIfCleared`, over a scripted facade); `SGCustomerSyncReceipts` (a
# cleared receipt drops the snapshot in flight); the call screen above the consent wall
# (`SGCallScreenPlacement`, `SGConsentWallPresenter.raisesCallScreen`);
# `SGProfileReader.accountLine` / `maskedPhone`. A logic test (no test host) over the real module,
# so it links the module's whole graph; the consent tree comes with the module's own `data` — the one this
# configuration ships, so the suite reads the current text only (never a fixed older version).
#   Make.py test ... --target //Swiftgram/SGCustomerSync:SGCustomerSyncAppTests
swift_library(
    name = "SGCustomerSyncAppTestsLib",
    testonly = True,
    copts = select({
        # The suite compiles for the module it links: the purchase tests only with payments, the Tasks hooks' test
        # only outside a lite build.
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }) + SG_LITE_COPTS,
    srcs = glob([
        "Tests/App/**/*.swift",
    ]),
    data = SG_CUSTOMER_SYNC_SHIPPED_RESOURCES,
    deps = [
        ":SGCustomerSync",
        ":SGCustomerSyncCore",
        "//Swiftgram/SGEntitlement:SGEntitlement",
    ],
)

ios_unit_test(
    name = "SGCustomerSyncAppTests",
    minimum_os_version = "15.0",
    runner = ":SGCustomerSyncTestRunner",
    deps = [
        ":SGCustomerSyncAppTestsLib",
    ],
    visibility = [
        "//visibility:public",
    ],
)

# ---- TEST-ONLY preview of the consent screens (design 40 §15.6, WP I-4). The SAME `Sources/UI/Views/**` as the app
# module compiled into a separate module over fixture states (`PreviewHost/Scenarios`; precedent
# //Swiftgram/SGPayWall:SGPayWallStatusPreviewTests). Never linked into the app: no SGEntitlement, no consent store,
# no network, no persistence. The views depend on SwiftUI, the core and SGStrings only.
swift_library(
    name = "SGCustomerSyncViewsPreviewLib",
    testonly = True,
    module_name = "SGCustomerSyncViewsPreview",
    srcs = glob([
        "Sources/UI/Views/**/*.swift",
        "PreviewHost/Scenarios/**/*.swift",
        "PreviewHost/Catalog/**/*.swift",
    ]),
    # The views compile as the app module compiles them: a lite build's withdraw confirmation has no unsent Tasks
    # changes, and the scenarios call the one their build has.
    copts = [
        "-warnings-as-errors",
    ] + select({
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }) + SG_LITE_COPTS,
    # The tree the app of this configuration bundles: the scenarios render its current text.
    data = SG_CUSTOMER_SYNC_SHIPPED_RESOURCES,
    deps = [
        ":SGCustomerSyncCore",
        "//Swiftgram/SGStrings:SGStrings",
    ],
)

swift_library(
    name = "SGCustomerSyncPreviewHostLib",
    testonly = True,
    copts = select({
        # The suite compiles for the module it links: the purchase tests only with payments.
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }),
    srcs = glob([
        "PreviewHost/App/**/*.swift",
    ]),
    deps = [
        ":SGCustomerSyncViewsPreviewLib",
    ],
)

# Its own bundle id and data container, iPhone and iPad. Bundles the app's `SGLocalizable.strings` as the app does,
# so SGStrings resolves the real copy. Launch `-scenario <name> -lang uz|ru|en` (see SGCustomerSyncPreviewHostApp.swift).
ios_application(
    name = "SGCustomerSyncPreviewHost",
    testonly = True,
    bundle_id = "org.zenlygram.SGCustomerSyncPreviewHost",
    families = [
        "iphone",
        "ipad",
    ],
    infoplists = [
        "PreviewHost/App/Info.plist",
    ],
    minimum_os_version = "15.0",
    strings = [
        "//Swiftgram/SGStrings:SGLocalizableStrings",
    ],
    deps = [
        ":SGCustomerSyncPreviewHostLib",
    ],
)

swift_library(
    name = "SGCustomerSyncPreviewUITestsLib",
    testonly = True,
    copts = select({
        # The suite compiles for the views it drives: the purchase tests only with payments, the withdraw
        # confirmation's unsent Tasks changes only outside a lite build.
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }) + SG_LITE_COPTS,
    srcs = glob([
        "Tests/UI/**/*.swift",
    ]) + [
        "PreviewHost/Catalog/SGCustomerSyncPreviewCatalog.swift",
    ],
    data = [
        "//Swiftgram/SGStrings:SGLocalizableStrings",
    ],
)

ios_test_runner(
    name = "SGCustomerSyncPreviewPadRunner",
    device_type = "iPad Pro 13-inch (M5)",
    os_version = "27.0",
)

# Cross-process accessibility queries exercise SwiftUI's actual accessibility bridge, on iPhone and on iPad.
#   Make.py test ... --target //Swiftgram/SGCustomerSync:SGCustomerSyncPreviewTests (and ...PreviewPadTests)
ios_ui_test(
    name = "SGCustomerSyncPreviewTests",
    size = "large",
    minimum_os_version = "15.0",
    runner = ":SGCustomerSyncTestRunner",
    test_host = ":SGCustomerSyncPreviewHost",
    deps = [
        ":SGCustomerSyncPreviewUITestsLib",
    ],
)

ios_ui_test(
    name = "SGCustomerSyncPreviewPadTests",
    size = "large",
    minimum_os_version = "15.0",
    runner = ":SGCustomerSyncPreviewPadRunner",
    test_host = ":SGCustomerSyncPreviewHost",
    deps = [
        ":SGCustomerSyncPreviewUITestsLib",
    ],
)
