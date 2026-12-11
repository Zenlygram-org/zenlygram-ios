load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the fork's debug menu (SGDebugUI), and so this controller's "Zenlygram Debug" row, is in a debug build
# only (debug_ui.bzl).
load("//Swiftgram/SGDebugUI:debug_ui.bzl", "SG_DEBUG_UI_DEPS")

# Zenlygram — the controller's other row of the fork, "Send Zenlygram Logs" (SGLogger's own log files, collected by
# SGLoggingComposer), is in a debug build only too: its two modules are linked in the same two compilation modes as
# the menu (Swiftgram/SGDebugUI/BUILD). Nothing else links SGLoggingComposer, and a release build of this upstream
# module takes no Swiftgram module of its own.
sgdeps = select({
    "//Swiftgram/SGDebugUI:debug_build": [
        "//Swiftgram/SGLogging:SGLogging",
        "//Swiftgram/SGLoggingComposer:SGLoggingComposer",
    ],
    "//Swiftgram/SGDebugUI:fastbuild_build": [
        "//Swiftgram/SGLogging:SGLogging",
        "//Swiftgram/SGLoggingComposer:SGLoggingComposer",
    ],
    "//conditions:default": [],
})

swift_library(
    name = "DebugSettingsUI",
    module_name = "DebugSettingsUI",
    srcs = glob([
		"Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ],
    deps = sgdeps + [
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Display:Display",
        "//submodules/TelegramCore:TelegramCore",
        "//submodules/MtProtoKit:MtProtoKit",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
        "//submodules/TelegramUIPreferences:TelegramUIPreferences",
        "//submodules/ItemListUI:ItemListUI",
        "//submodules/PresentationDataUtils:PresentationDataUtils",
        "//submodules/OverlayStatusController:OverlayStatusController",
        "//submodules/AccountContext:AccountContext",
        "//submodules/AppBundle:AppBundle",
        "//submodules/GZip:GZip",
        "//third-party/ZipArchive:ZipArchive",
        "//submodules/InAppPurchaseManager:InAppPurchaseManager",
        "//submodules/TelegramVoip",
    ] + SG_DEBUG_UI_DEPS,
    visibility = [
        "//visibility:public",
    ],
)
