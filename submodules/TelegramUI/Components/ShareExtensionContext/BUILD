load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) links no Secret Vault.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "ShareExtensionContext",
    module_name = "ShareExtensionContext",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = [
        "//submodules/AsyncDisplayKit",
        "//submodules/Display",
        "//submodules/TelegramCore",
        "//submodules/SSignalKit/SwiftSignalKit",
        "//submodules/Postbox",
        "//submodules/TelegramPresentationData",
        "//submodules/TelegramUIPreferences",
        "//submodules/AccountContext",
        "//submodules/ShareController",
        "//submodules/LegacyUI",
        "//submodules/PeerInfoUI",
        "//submodules/ShareItems",
        "//submodules/ShareItems/Impl:ShareItemsImpl",
        "//submodules/SettingsUI",
        "//submodules/OpenSSLEncryptionProvider",
        "//submodules/AppLock",
        "//submodules/OverlayStatusController",
        "//submodules/PresentationDataUtils",
        "//submodules/ChatImportUI",
        "//third-party/ZipArchive",
        "//submodules/ActivityIndicator",
        "//submodules/DebugSettingsUI",
        "//submodules/ManagedFile",
        "//submodules/ContextUI",
        "//submodules/TelegramUI/Components/TelegramUIDeclareEncodables",
        "//submodules/TelegramUI/Components/AnimationCache",
        "//submodules/TelegramUI/Components/MultiAnimationRenderer",
        "//submodules/TelegramUI/Components/DCTAnimationCacheImpl:DCTAnimationCacheImpl",
        "//submodules/TelegramUI/Components/DCTMultiAnimationRendererImpl:DCTMultiAnimationRendererImpl",
        "//submodules/TelegramUI/Components/TelegramAccountAuxiliaryMethods",
        "//submodules/TelegramUI/Components/PeerSelectionController",
        "//submodules/TelegramUI/Components/ContextMenuScreen",
        "//submodules/TelegramUI/Components/ContextControllerImpl",
        "//submodules/TelegramUI/Components/NavigationBarImpl",
    ] + sg_unless_lite([
        "//Swiftgram/SGSecretVault:SGSecretVault",
    ]),
    visibility = [
        "//visibility:public",
    ],
)
