load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) has no Chat Lock: the recent files and music lists are not filtered.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "AttachmentFileController",
    module_name = "AttachmentFileController",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = [
        "//submodules/SSignalKit/SwiftSignalKit",
        "//submodules/AsyncDisplayKit",
        "//submodules/Display",
        "//submodules/TelegramCore",
        "//submodules/Postbox",
        "//submodules/AccountContext",
        "//submodules/TelegramPresentationData",
        "//submodules/TelegramStringFormatting",
        "//submodules/TelegramUIPreferences",
        "//submodules/LegacyComponents",
        "//submodules/SolidRoundedButtonNode",
        "//submodules/PresentationDataUtils",
        "//submodules/UIKitRuntimeUtils",
        "//submodules/ComponentFlow",
        "//submodules/ItemListPeerActionItem",
        "//submodules/ListMessageItem",
        "//submodules/AttachmentUI",
        "//submodules/SearchBarNode",
        "//submodules/MergeLists",
        "//submodules/ChatListSearchItemHeader",
        "//submodules/ItemListUI",
        "//submodules/SearchUI",
        "//submodules/ContextUI",
        "//submodules/AnimatedStickerNode",
        "//submodules/TelegramAnimatedStickerNode",
        "//submodules/Components/BundleIconComponent",
        "//submodules/TelegramUI/Components/GlassBarButtonComponent",
        "//submodules/TelegramUI/Components/GlassBackgroundComponent",
        "//submodules/TelegramUI/Components/SearchInputPanelComponent",
        "//submodules/TelegramUI/Components/EdgeEffect",
        "//submodules/TelegramUI/Components/MediaManager/PeerMessagesMediaPlaylist",
    ] + sg_unless_lite([
        "//Swiftgram/SGChatLock:SGChatLock",
    ]),
    visibility = [
        "//visibility:public",
    ],
)

