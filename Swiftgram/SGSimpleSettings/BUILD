load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the app-update QA override's defaults key exists only where the override does: a debug build of a
# non-store configuration (update_policy_spec §4h).
load("//Swiftgram/SGAppUpdate:debug_override.bzl", "SG_APP_UPDATE_DEBUG_OVERRIDE_COPTS")
# Zenlygram — the lite build (docs/lite.md) has no Secret Vault keys and no "Hide Calls from Phone Recents" switch, and
# it links no SGProtectedStore (the settings migration's module: its call is `#if !SG_LITE`).
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "SGSimpleSettings",
    module_name = "SGSimpleSettings",
    srcs = glob([
		"Sources/**/*.swift",
    ]),
    # Zenlygram — SG_PAYMENTS (//Telegram:paymentsSetting, App Store Guideline 5.6): the entitlement's
    # retained-history capture flag (`editHistoryCaptureBlocked`) exists only in a build that sells; a build that
    # sells nothing has no such key.
    copts = [
        "-warnings-as-errors",
    ] + SG_APP_UPDATE_DEBUG_OVERRIDE_COPTS + select({
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }) + SG_LITE_COPTS,
    deps = [
        "//Swiftgram/SGAppGroupIdentifier:SGAppGroupIdentifier",
        "//Swiftgram/SGLogging:SGLogging",
    ] + sg_unless_lite([
        # Zenlygram — SGSharedDefaultsMigration (M0 / M6), run before the first cached read.
        "//Swiftgram/SGProtectedStore:SGProtectedStore",
    ]),
    visibility = [
        "//visibility:public",
    ],
)
