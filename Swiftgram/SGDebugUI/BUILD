load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the QA override of the app-update decision is compiled into debug builds of a non-store
# configuration only (§4h).
load("//Swiftgram/SGAppUpdate:debug_override.bzl", "SG_APP_UPDATE_DEBUG_OVERRIDE_COPTS")
# Zenlygram — a lite build (docs/lite.md) has no app-update policy and no entitlement: the override row is not compiled
# (debug_override.bzl) and neither module is a dependency.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

# Zenlygram — this menu ("Zenlygram Debug") is linked into a DEBUG build only. The modules that open it take it through
# `SG_DEBUG_UI_DEPS` (debug_ui.bzl), which names it only in the two compilation modes below — the ones in which
# rules_swift defines DEBUG — and import and call it under `#if DEBUG`. A release build (`-c opt`) has none of it.
config_setting(
    name = "debug_build",
    values = {
        "compilation_mode": "dbg",
    },
    visibility = [
        "//visibility:public",
    ],
)

config_setting(
    name = "fastbuild_build",
    values = {
        "compilation_mode": "fastbuild",
    },
    visibility = [
        "//visibility:public",
    ],
)

flex_dependency = select({
    ":debug_build": [
        "@flex_sdk//:FLEX"
    ],
    ":fastbuild_build": [
        "@flex_sdk//:FLEX"
    ],
    "//conditions:default": [],
})


swift_library(
    name = "SGDebugUI",
    module_name = "SGDebugUI",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_APP_UPDATE_DEBUG_OVERRIDE_COPTS + select({
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }) + SG_LITE_COPTS,
    deps = [
        "//Swiftgram/SGItemListUI:SGItemListUI",
        "//Swiftgram/SGLogging:SGLogging",
        "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
        "//Swiftgram/SGStrings:SGStrings",
        "//Swiftgram/SGSwiftUI:SGSwiftUI",
        "//submodules/TelegramUIPreferences:TelegramUIPreferences",
        "//submodules/LegacyUI:LegacyUI",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Postbox:Postbox",
        "//submodules/Display:Display",
        "//submodules/TelegramCore:TelegramCore",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
        "//submodules/ItemListUI:ItemListUI",
        "//submodules/PresentationDataUtils:PresentationDataUtils",
        "//submodules/OverlayStatusController:OverlayStatusController",
        "//submodules/AccountContext:AccountContext",
        "//submodules/UndoUI:UndoUI"
    ] + sg_unless_lite([
        # Zenlygram — the app-update override row (update_policy_spec §4h): `SGAppUpdateDebugOverride`'s
        # three values, and `SGAppUpdate.decisionDidChange` so the presenter re-decides at once.
        "//Swiftgram/SGEntitlement:SGEntitlement",
        "//Swiftgram/SGAppUpdate:SGAppUpdateUI",
    ]) + flex_dependency + select({
        # Zenlygram — the debug Restore Purchases row exists only in a build that sells.
        "//Telegram:paymentsSetting": [
            "//Swiftgram/SGIAP:SGIAP",
            "//Swiftgram/SGPayWall:SGPayWall",
        ],
        "//conditions:default": [],
    }),
    visibility = [
        "//visibility:public",
    ],
)
