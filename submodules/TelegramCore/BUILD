load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
load("@build_bazel_rules_apple//apple:ios.bzl", "ios_unit_test")
load("@build_bazel_rules_apple//apple/testing/default_runner:ios_test_runner.bzl", "ios_test_runner")
# Zenlygram — the lite build (docs/lite.md) keeps neither deleted nor edited messages: the retention engine
# (State/SGMessageRetention.swift), its two attributes and their replay, validation, merge and sweeper call sites are
# `#if !SG_LITE`. A define only: no module, and nothing UIKit (TelegramCore stays shared with Telegram-Mac, rule 7).
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS")

sgdeps = [
    "//Swiftgram/SGGTranslate:SGGTranslate",
    "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
    "//Swiftgram/SGTranslationLangFix:SGTranslationLangFix",
]

# Zenlygram — SG_PAYMENTS (//Telegram:paymentsSetting, App Store Guideline 5.6): only a build that sells reads the
# entitlement's retained-history capture flag in the Postbox replay (State/SGMessageRetention.swift). A build that
# sells nothing keeps deleted and edited messages by the user's own settings alone. The test library takes the same
# define, so its paid-mode cases compile only where the flag exists.
SG_PAYMENTS_COPTS = select({
    "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
    "//conditions:default": [],
})

swift_library(
    name = "TelegramCore",
    module_name = "TelegramCore",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_PAYMENTS_COPTS + SG_LITE_COPTS,
    deps = sgdeps + [
        "//submodules/TelegramApi:TelegramApi",
        "//submodules/MtProtoKit:MtProtoKit",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Postbox:Postbox",
        "//submodules/CloudData:CloudData",
        "//submodules/EncryptionProvider:EncryptionProvider",
        "//submodules/CryptoUtils:CryptoUtils",
        "//submodules/NetworkLogging:NetworkLogging",
        "//submodules/Reachability:Reachability",
        "//submodules/ManagedFile:ManagedFile",
        "//submodules/Utils/RangeSet:RangeSet",
        "//submodules/Utils/DarwinDirStat",
        "//submodules/Emoji",
        "//submodules/TelegramCore/FlatBuffers",
        "//submodules/TelegramCore/FlatSerialization",
        "//submodules/MurMurHash32"
    ],
    visibility = [
        "//visibility:public",
    ],
)

# Zenlygram — retained message history on the real Postbox replay path (a temporary on-disk Postbox):
# the delete / global-id delete / validation / edit capture entrypoints, and in a build that sells
# (--enablePayments) the same entrypoints under the app-group capture flag. A lite build (--zenlygramLite) has no
# retention engine: the suite there checks that its settings do not exist and that no message is a kept copy.
#   Make.py test ... --target //submodules/TelegramCore:SGRetainedHistoryCaptureTests [--enablePayments | --zenlygramLite]
swift_library(
    name = "SGRetainedHistoryCaptureTestsLib",
    testonly = True,
    copts = SG_PAYMENTS_COPTS + SG_LITE_COPTS,
    srcs = [
        "Tests/SGRetainedHistoryCaptureTests.swift",
    ],
    deps = [
        ":TelegramCore",
        "//submodules/Postbox:Postbox",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//Swiftgram/SGAppGroupIdentifier:SGAppGroupIdentifier",
        "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
    ],
)

# An ios_unit_test here needs a runner pinned to a real device/OS: the default runner picks an
# invalid device and the test process exits 15 (see CLAUDE.md).
ios_test_runner(
    name = "SGRetainedHistoryCaptureTestRunner",
    device_type = "iPhone 17",
    os_version = "27.0",
)

# Test-only floor required by Xcode 27 libc++; the app's deployment target is unchanged.
ios_unit_test(
    name = "SGRetainedHistoryCaptureTests",
    minimum_os_version = "15.0",
    runner = ":SGRetainedHistoryCaptureTestRunner",
    deps = [
        ":SGRetainedHistoryCaptureTestsLib",
    ],
)
