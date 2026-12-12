load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) has no Chat Lock: the media lists are not filtered.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "StorageUsageScreen",
    module_name = "StorageUsageScreen",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = [
        "//submodules/AsyncDisplayKit:AsyncDisplayKit",
        "//submodules/Display:Display",
        "//submodules/TelegramCore:TelegramCore",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/ComponentFlow:ComponentFlow",
        "//submodules/Components/ViewControllerComponent:ViewControllerComponent",
        "//submodules/Components/ComponentDisplayAdapters:ComponentDisplayAdapters",
        "//submodules/Components/MultilineTextComponent:MultilineTextComponent",
        "//submodules/TelegramUI/Components/ButtonComponent",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
        "//submodules/AccountContext:AccountContext",
        "//submodules/AppBundle:AppBundle",
        "//submodules/TelegramStringFormatting:TelegramStringFormatting",
        "//submodules/PresentationDataUtils:PresentationDataUtils",
        "//submodules/TelegramUI/Components/EmojiStatusComponent",
        "//submodules/TelegramUI/Components/AnimatedTextComponent",
        "//submodules/TelegramUI/Components/BottomButtonPanelComponent",
        "//submodules/TelegramUI/Components/SliderComponent",
        "//submodules/TelegramUI/Components/SegmentControlComponent",
        "//submodules/CheckNode",
        "//submodules/Markdown",
        "//submodules/ContextUI",
        "//submodules/AnimatedAvatarSetNode",
        "//submodules/AvatarNode",
        "//submodules/PhotoResources",
        "//submodules/SemanticStatusNode",
        "//submodules/RadialStatusNode",
        "//submodules/UndoUI",
        "//submodules/AnimatedStickerNode",
        "//submodules/TelegramAnimatedStickerNode",
        "//submodules/LegacyComponents",
        "//submodules/GalleryData",
        "//submodules/SegmentedControlNode",
        "//submodules/TelegramUIPreferences",
        "//submodules/TelegramUI/Components/GlassBackgroundComponent",
        "//submodules/TelegramUI/Components/HorizontalTabsComponent",
        "//submodules/TelegramUI/Components/LiquidLens",
        "//submodules/TelegramUI/Components/EdgeEffect",
    ] + sg_unless_lite([
        "//Swiftgram/SGChatLock:SGChatLock",
    ]),
    visibility = [
        "//visibility:public",
    ],
)
