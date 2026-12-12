load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
load("@build_bazel_rules_apple//apple:ios.bzl", "ios_unit_test")
load("@build_bazel_rules_apple//apple/testing/default_runner:ios_test_runner.bzl", "ios_test_runner")
# Zenlygram — a lite build (docs/lite.md) has neither the Secret Vault page, the Deleted & Edited Messages page nor the
# Call Recording page, no Chat Lock or Tasks row, no Show Tasks Tab switch on the Tab Bar page, and no Telegram Account
# or Data & Consent row (it talks to no Zenlygram server); the tests take the same define.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS")

# The two subscription rows (`proSubscription`, `proRestorePurchases`) are catalog rows only of a build
# that sells (`#if SG_PAYMENTS`, //Telegram:paymentsSetting, App Store Guideline 5.6); the tests take the
# same define, so the frozen inventory they pin is the one of the build they link.
SG_PAYMENTS_COPTS = select({
    "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
    "//conditions:default": [],
})

# Zenlygram — the Settings → Zenlygram hub-and-pages inventory (settings IA, 2026-11): the pages in hub
# order, the hub's own rows, every row key's page, the deep-link focus keys and the string keys the hub
# introduced. Data only — Foundation, no UIKit, no SG_LENTA (the catalog never names Lenta) — so its tests
# run hostless, and SGSettingsUI's DEBUG guard ties the inventory to the real entries builder.
swift_library(
    name = "SGSettingsCatalog",
    module_name = "SGSettingsCatalog",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_PAYMENTS_COPTS + SG_LITE_COPTS,
    deps = [],
    visibility = [
        "//visibility:public",
    ],
)

# Hostless XCTest over the catalog: every row placed once, the frozen 102-key inventory (100 without
# SG_PAYMENTS, 82 in a lite build, which has no Secret Vault, no Chat Lock, no Deleted & Edited Messages page, no
# Call Recording page, no Tasks row or Show Tasks Tab switch and no server rows), page(containing:), the id bases,
# the NEW-badge oracle and the en/ru/uz tables (the app's SGLocalizable.strings land at the bundle root as
# `<lang>.lproj/SGLocalizable.strings`, the SGCustomerSyncCoreTests pattern).
swift_library(
    name = "SGSettingsCatalogTestsLib",
    testonly = True,
    copts = SG_PAYMENTS_COPTS + SG_LITE_COPTS,
    srcs = glob([
        "Tests/**/*.swift",
    ]),
    data = [
        "//Swiftgram/SGStrings:SGLocalizableStrings",
    ],
    deps = [
        ":SGSettingsCatalog",
    ],
)

# An ios_unit_test here needs a runner pinned to a real device/OS: the default runner picks an
# invalid device and the test process exits 15 (see CLAUDE.md).
ios_test_runner(
    name = "SGSettingsCatalogTestRunner",
    device_type = "iPhone 17",
    os_version = "27.0",
)

# Test-only floor required by Xcode 27 libc++; the app's deployment target is unchanged.
#   Make.py test ... --target //Swiftgram/SGSettingsCatalog:SGSettingsCatalogTests
ios_unit_test(
    name = "SGSettingsCatalogTests",
    minimum_os_version = "15.0",
    runner = ":SGSettingsCatalogTestRunner",
    deps = [
        ":SGSettingsCatalogTestsLib",
    ],
    visibility = [
        "//visibility:public",
    ],
)
