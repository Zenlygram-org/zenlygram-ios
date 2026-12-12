load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")

# Zenlygram — "Link Telegram Account": the screen, its bind lifecycle and its analytics. Split out of
# SGPayWall so every build links it (Tasks, Settings, the consent flow and SGBindAttest use it) while
# the paywall, StoreKit and every purchase text stay behind //Telegram:paymentsSetting (Guideline 5.6:
# a build that sells nothing does not contain the code that would sell). SG_PAYMENTS only chooses the
# screen's copy: without it the subscription wording is not compiled in. A lite build (docs/lite.md) talks to no
# Zenlygram server and does not build it: every dependent lists it in `sg_unless_lite([...])`.
swift_library(
    name = "SGLinkAccount",
    module_name = "SGLinkAccount",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + select({
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }),
    deps = [
        "//Swiftgram/SGConfig:SGConfig",
        "//Swiftgram/SGCustomerSync:SGCustomerSyncCore",
        "//Swiftgram/SGEntitlement:SGEntitlement",
        "//Swiftgram/SGLogging:SGLogging",
        "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
        "//Swiftgram/SGSwiftUI:SGSwiftUI",
        "//Swiftgram/SGStrings:SGStrings",
        "//submodules/BuildConfig:BuildConfig",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Display:Display",
        "//submodules/LegacyUI:LegacyUI",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
    ],
    visibility = [
        "//visibility:public",
    ],
)
