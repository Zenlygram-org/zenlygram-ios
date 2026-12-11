load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the app-update QA override's defaults key exists only where the override does: a debug build of a
# non-store configuration (update_policy_spec §4h).
load("//Swiftgram/SGAppUpdate:debug_override.bzl", "SG_APP_UPDATE_DEBUG_OVERRIDE_COPTS")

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
    }),
    deps = [
        "//Swiftgram/SGAppGroupIdentifier:SGAppGroupIdentifier",
        "//Swiftgram/SGLogging:SGLogging",
        "//Swiftgram/SGProtectedStore:SGProtectedStore",
    ],
    visibility = [
        "//visibility:public",
    ],
)
