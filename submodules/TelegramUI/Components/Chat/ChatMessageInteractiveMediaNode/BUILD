load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) keeps no deleted message: no "Unavailable" badge for a kept copy's media.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS")

sgdeps = [
    "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
    "//Swiftgram/SGStrings:SGStrings",
]

swift_library(
    name = "ChatMessageInteractiveMediaNode",
    module_name = "ChatMessageInteractiveMediaNode",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = sgdeps + [
        "//submodules/AsyncDisplayKit",
        "//submodules/Postbox",
        "//submodules/SSignalKit/SwiftSignalKit",
        "//submodules/Display",
        "//submodules/ComponentFlow",
        "//submodules/TelegramCore",
        "//submodules/TelegramPresentationData",
        "//submodules/TelegramUIPreferences",
        "//submodules/MediaPlayer:UniversalMediaPlayer",
        "//submodules/TextFormat",
        "//submodules/AccountContext",
        "//submodules/RadialStatusNode",
        "//submodules/StickerResources",
        "//submodules/PhotoResources",
        "//submodules/TelegramUniversalVideoContent",
        "//submodules/TelegramStringFormatting",
        "//submodules/GalleryUI",
        "//submodules/AnimatedStickerNode",
        "//submodules/TelegramAnimatedStickerNode",
        "//submodules/LocalMediaResources",
        "//submodules/WallpaperResources",
        "//submodules/ChatMessageInteractiveMediaBadge",
        "//submodules/ContextUI",
        "//submodules/InvisibleInkDustNode",
        "//submodules/TelegramUI/Components/ChatControllerInteraction",
        "//submodules/TelegramUI/Components/Stories/StoryContainerScreen",
        "//submodules/TelegramUI/Components/Chat/ChatMessageDateAndStatusNode",
        "//submodules/TelegramUI/Components/Chat/ChatHistoryEntry",
        "//submodules/TelegramUI/Components/Chat/ChatMessageItemCommon",
        "//submodules/TelegramUI/Components/WallpaperPreviewMedia",
        "//submodules/TelegramUI/Components/TextNodeWithEntities",
        "//submodules/TelegramUI/Components/Gifts/GiftItemComponent",
        "//submodules/Utils/RangeSet",
        "//submodules/MediaResources",
        "//submodules/UIKitRuntimeUtils",
    ],
    visibility = [
        "//visibility:public",
    ],
)
