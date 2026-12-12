load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) links no Secret Vault.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "CommunityViewScreen",
    module_name = "CommunityViewScreen",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = [
        "//submodules/AccountContext",
        "//submodules/AlertUI",
        "//submodules/AsyncDisplayKit",
        "//submodules/SearchUI",
        "//submodules/ChatListUI",
        "//submodules/ComponentFlow",
        "//submodules/Components/BundleIconComponent",
        "//submodules/Components/MultilineTextComponent",
        "//submodules/Components/ResizableSheetComponent",
        "//submodules/Components/ViewControllerComponent",
        "//submodules/ContextUI",
        "//submodules/Display",
        "//submodules/ItemListUI",
        "//submodules/Postbox",
        "//submodules/SSignalKit/SwiftSignalKit",
        "//submodules/TelegramCore",
        "//submodules/TelegramPresentationData",
        "//submodules/TelegramUIPreferences",
        "//submodules/PresentationDataUtils",
        "//submodules/UndoUI",
        "//submodules/TelegramUI/Components/AvatarComponent",
        "//submodules/TelegramUI/Components/AlertComponent",
        "//submodules/TelegramUI/Components/ButtonComponent",
        "//submodules/TelegramUI/Components/ChatListHeaderComponent",
        "//submodules/TelegramUI/Components/ChatListTitleView",
        "//submodules/TelegramUI/Components/Communities/CommunityPrivateChatScreen",
        "//submodules/TelegramUI/Components/EdgeEffect",
        "//submodules/TelegramUI/Components/ListActionItemComponent",
        "//submodules/TelegramUI/Components/ListItemComponentAdaptor",
        "//submodules/TelegramUI/Components/ListSectionComponent",
        "//submodules/TelegramUI/Components/Settings/PeerSelectionScreen",
        "//submodules/TelegramUI/Components/Stories/PeerListItemComponent",
    ] + sg_unless_lite([
        # SG: Secret Vault — the community screen lists linked chats, so it needs the vault filter.
        "//Swiftgram/SGSecretVault:SGSecretVault",
    ]),
    visibility = [
        "//visibility:public",
    ],
)
