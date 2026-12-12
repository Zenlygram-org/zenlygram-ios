load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
load(
    "@build_bazel_rules_apple//apple:resources.bzl",
    "apple_resource_bundle",
    "apple_resource_group",
)
load("//build-system/bazel-utils:plist_fragment.bzl",
    "plist_fragment",
)
# Zenlygram — the lite build (docs/lite.md): no protection verdict (neither a Secret Vault nor Chat Lock), so no
# protection store, and no "Hide Calls from Phone Recents" hook; no call recording either, so neither recording
# module and neither the settings nor the strings module they brought here.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

filegroup(
    name = "TelegramCallsUIMetalResources",
    srcs = glob([
        "Resources/**/*.metal",
    ]),
    visibility = ["//visibility:public"],
)

plist_fragment(
    name = "TelegramCallsUIBundleInfoPlist",
    extension = "plist",
    template =
    """
    <key>CFBundleIdentifier</key>
    <string>org.telegram.TelegramCallsUI</string>
    <key>CFBundleDevelopmentRegion</key>
    <string>en</string>
    <key>CFBundleName</key>
    <string>TelegramCallsUI</string>
    """
)

apple_resource_bundle(
    name = "TelegramCallsUIBundle",
    infoplists = [
        ":TelegramCallsUIBundleInfoPlist",
    ],
    resources = [
        ":TelegramCallsUIMetalResources",
    ],
)

sgdeps = [
    "//Swiftgram/SGAppGroupIdentifier:SGAppGroupIdentifier",
] + sg_unless_lite([
    # Zenlygram — local call recording: the recorder itself, its settings flags (also the Secret Vault page's
    # "Hide Calls from Phone Recents" switch, CallKitIntegration) and its strings.
    "//Swiftgram/SGCallRecording:SGCallRecording",
    # Zenlygram — a finished recording is handed to the Saved Messages delivery, which does nothing
    # unless the user turned that setting on.
    "//Swiftgram/SGCallRecordingDelivery:SGCallRecordingDelivery",
    "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
    "//Swiftgram/SGStrings:SGStrings",
    # Zenlygram — Secret Vault / Chat Lock state: no call of a protected chat is donated to Siri / Contacts.
    "//Swiftgram/SGProtectedStore:SGProtectedStore",
])

swift_library(
    name = "TelegramCallsUI",
    module_name = "TelegramCallsUI",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    data = [
        ":TelegramCallsUIBundle",
    ],
    deps = sgdeps + [
        "//submodules/SSignalKit/SSignalKit",
    	"//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Display:Display",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
        "//submodules/TelegramUIPreferences:TelegramUIPreferences",
        "//submodules/PhotoResources:PhotoResources",
        "//submodules/TelegramNotices:TelegramNotices",
        "//submodules/MediaPlayer:UniversalMediaPlayer",
        "//submodules/DeviceAccess:DeviceAccess",
        "//submodules/TelegramAudio:TelegramAudio",
        "//submodules/TelegramVoip:TelegramVoip",
        "//submodules/ItemListUI:ItemListUI",
        "//submodules/OverlayStatusController:OverlayStatusController",
        "//submodules/AppBundle:AppBundle",
        "//submodules/PresentationDataUtils:PresentationDataUtils",
        "//submodules/TelegramCallsUI/CallsEmoji:CallsEmoji",
        "//submodules/SemanticStatusNode:SemanticStatusNode",
        "//submodules/TooltipUI:TooltipUI",
        "//submodules/ItemListPeerItem:ItemListPeerItem",
        "//submodules/MergeLists:MergeLists",
        "//submodules/RadialStatusNode:RadialStatusNode",
        "//submodules/ContextUI:ContextUI",
        "//submodules/ShareController:ShareController",
        "//submodules/LegacyComponents:LegacyComponents",
        "//submodules/DeleteChatPeerActionSheetItem:DeleteChatPeerActionSheetItem",
        "//submodules/AnimationUI:AnimationUI",
        "//submodules/UndoUI:UndoUI",
        "//submodules/AudioBlob:AudioBlob",
        "//submodules/AnimatedAvatarSetNode:AnimatedAvatarSetNode",
        "//submodules/AlertUI:AlertUI",
        "//submodules/DirectionalPanGesture:DirectionalPanGesture",
        "//submodules/AnimatedCountLabelNode:AnimatedCountLabelNode",
        "//submodules/DeviceProximity:DeviceProximity",
        "//submodules/ManagedAnimationNode:ManagedAnimationNode",
        "//submodules/TemporaryCachedPeerDataManager:TemporaryCachedPeerDataManager",
        "//submodules/PeerInfoAvatarListNode:PeerInfoAvatarListNode",
        "//submodules/MapResourceToAvatarSizes:MapResourceToAvatarSizes",
        "//submodules/TextFormat:TextFormat",
        "//submodules/Markdown:Markdown",
        "//submodules/ChatTitleActivityNode:ChatTitleActivityNode",
        "//third-party/LibYuvBinding",
        "//submodules/ComponentFlow:ComponentFlow",
        "//submodules/Components/LottieAnimationComponent:LottieAnimationComponent",
        "//submodules/Components/ActivityIndicatorComponent:ActivityIndicatorComponent",
        "//submodules/Components/ViewControllerComponent:ViewControllerComponent",
        "//submodules/Components/BundleIconComponent:BundleIconComponent",
        "//submodules/Components/MultilineTextComponent:MultilineTextComponent",
        "//submodules/Components/UndoPanelComponent:UndoPanelComponent",
        "//submodules/Components/HierarchyTrackingLayer:HierarchyTrackingLayer",
        "//submodules/PeerInfoUI/CreateExternalMediaStreamScreen:CreateExternalMediaStreamScreen",
        "//submodules/PhoneNumberFormat:PhoneNumberFormat",
        "//submodules/TelegramUI/Components/Calls/CallScreen",
        "//submodules/Components/ComponentDisplayAdapters",
        "//submodules/TinyThumbnail",
        "//submodules/ImageBlur",
        "//submodules/MetalEngine",
        "//submodules/TelegramUI/Components/Calls/VoiceChatActionButton",
        "//submodules/TelegramUI/Components/PlainButtonComponent",
        "//submodules/TelegramUI/Components/LottieComponent",
        "//submodules/TelegramUI/Components/Stories/PeerListItemComponent",
        "//submodules/TelegramUI/Components/BackButtonComponent",
        "//submodules/Components/BlurredBackgroundComponent",
        "//submodules/DirectMediaImageCache",
        "//submodules/FastBlur",
        "//submodules/InviteLinksUI",
        "//third-party/td:TdBinding",
        "//submodules/TelegramUI/Components/AnimatedTextComponent",
        "//submodules/TelegramUI/Components/GlassBackgroundComponent",
        "//submodules/ChatPresentationInterfaceState",
        "//submodules/TelegramUI/Components/MessageInputPanelComponent",
        "//submodules/TelegramUI/Components/TextFieldComponent",
        "//submodules/ReactionSelectionNode",
        "//submodules/TelegramUI/Components/EntityKeyboard",
        "//submodules/TelegramUI/Components/EdgeEffect",
        "//submodules/PremiumUI",
        "//submodules/TelegramUI/Components/Calls/VideoChatMicButtonComponent",
        "//submodules/TelegramUI/Components/AlertComponent",
        "//submodules/TelegramUI/Components/AlertComponent/AlertInputFieldComponent",
        "//submodules/TelegramUI/Components/GlassControls",
    ],
    visibility = [
        "//visibility:public",
    ],
)
