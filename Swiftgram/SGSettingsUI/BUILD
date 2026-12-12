load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) has no Secret Vault page and no Chat Lock row or screens, and links neither
# feature. It has no Call Recording page and no recordings list either, and links no recording module. It has no Tasks
# row and no Show Tasks Tab switch, and does not link SGTasks. It talks to no Zenlygram server: no Telegram Account row,
# no Data & Consent row and no usage statistics, and none of the entitlement, link or customer-data modules; its
# Privacy Policy row reads the address from SGConfig.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_lite_only", "sg_unless_lite")

filegroup(
    name = "SGUIAssets",
    srcs = glob(["Images.xcassets/**"]),
    visibility = ["//visibility:public"],
)

# Zenlygram — the "Zenlygram Pro" row's icon (`PresentationResourcesSettings.swiftgramPro`; the row is compiled under
# SG_PAYMENTS only). A lite build never sells and does not bundle it (//Telegram:Lib's SGRESOURCES), so the image sits in
# a catalog of its own: actool reads a whole `.xcassets` directory, so an image cannot be left out of a catalog that is
# bundled.
filegroup(
    name = "SGUIProAssets",
    srcs = glob(["ProImages.xcassets/**"]),
    visibility = ["//visibility:public"],
)

swift_library(
    name = "SGSettingsUI",
    module_name = "SGSettingsUI",
    srcs = glob([
		"Sources/**/*.swift",
    ]),
    # Zenlygram — SG_LENTA compiles the hub's Lenta row and the Tab Bar page's Show Lenta Tab switch
    # (--//Telegram:enableLenta only).
    copts = [
        "-warnings-as-errors",
    ] + select({
        "//Telegram:enableLentaSetting": ["-DSG_LENTA"],
        "//conditions:default": [],
    }) + select({
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }) + SG_LITE_COPTS,
    deps = [
        "//Swiftgram/SGItemListUI:SGItemListUI",
        # Zenlygram — the Settings → Zenlygram hub-and-pages inventory (pages, hub rows, focus keys).
        "//Swiftgram/SGSettingsCatalog:SGSettingsCatalog",
        "//Swiftgram/SGLogging:SGLogging",
        "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
        "//Swiftgram/SGStrings:SGStrings",
        "//Swiftgram/SGAutoAccept:SGAutoAccept",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Display:Display",
        "//submodules/Postbox:Postbox",
        "//submodules/TelegramCore:TelegramCore",
        "//submodules/MtProtoKit:MtProtoKit",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
        "//submodules/TelegramUIPreferences:TelegramUIPreferences",
        "//submodules/ItemListUI:ItemListUI",
        "//submodules/PresentationDataUtils:PresentationDataUtils",
        "//submodules/TelegramUI/Components/AlertComponent",
        "//submodules/OverlayStatusController:OverlayStatusController",
        "//submodules/AccountContext:AccountContext",
        "//submodules/AppBundle:AppBundle",
        "//submodules/TelegramUI/Components/Settings/PeerNameColorScreen",
        "//submodules/UndoUI:UndoUI",
    ] + sg_unless_lite([
        # Zenlygram — the linked session (the Telegram Account row), in a build that sells also the
        # entitlement's CREATE gates on the four Pro rows, and the screens the account rows push.
        "//Swiftgram/SGEntitlement:SGEntitlement",
        "//Swiftgram/SGEntitlementUI:SGEntitlementUI",
        # Restore Purchases goes straight to the StoreKit 2 façade so the outcome (restored /
        # nothing-to-restore / cancelled / failed) can be told apart in the copy.
        "//Swiftgram/SGLinkAccount:SGLinkAccount",
        "//Swiftgram/SGBindAttest:SGBindAttest",
        # Zenlygram — Settings → Data & privacy (design 40 §11.1): the Data & Consent row and its live
        # value, the privacy policy URL; and the analytics emitters (§10.2: zg.hub / calls.recordings /
        # chat_lock.settings screen views, feature.toggle, pro.restore; the chat_lock.lock_set /
        # lock_removed emitters live in SGChatLockFlows).
        "//Swiftgram/SGCustomerSync:SGCustomerSync",
        "//Swiftgram/SGCustomerSync:SGCustomerSyncCore",
    ]) + sg_lite_only([
        # Zenlygram — the Privacy Policy row of a lite build reads `sg_config.privacy_policy_url` here (a full build
        # reads it through SGCustomerSync).
        "//Swiftgram/SGConfig:SGConfig",
    ]) + sg_unless_lite([
        # Zenlygram — the Secret Vault page, its PIN switches and the "Review muted chats" screen.
        "//Swiftgram/SGSecretVault:SGSecretVault",
        "//Swiftgram/SGChatLock:SGChatLock",
        # Zenlygram — Chat Lock Center (wf14-chatlock): the hub and per-chat screens render the pure row
        # layer and run every action through the shared flows (the single Chat Lock flow site).
        "//Swiftgram/SGChatLockFlows:SGChatLockFlows",
        # Zenlygram — the recordings list checks Secret Vault / Chat Lock protection for the pair a
        # recording was made with (fail-closed verdicts), and redacts / gates it accordingly.
        "//Swiftgram/SGProtectedStore:SGProtectedStore",
        # Zenlygram — the "Review muted chats" recovery screen (audit #74) lists peers with a checkmark;
        # the Chat Lock screen lists the locked chats of this account with a swipe-to-remove.
        "//submodules/ItemListPeerItem:ItemListPeerItem",
        # Zenlygram — the Chat Lock screen's "Add a Chat…" row.
        "//submodules/ItemListPeerActionItem:ItemListPeerActionItem",
    ]) + sg_unless_lite([
        # Zenlygram — the recordings list and the call-recording settings rows.
        "//Swiftgram/SGCallRecording:SGCallRecording",
        # Zenlygram — the "Send to Saved Messages" action, its row label and its cancel-on-delete.
        "//Swiftgram/SGCallRecordingDelivery:SGCallRecordingDelivery",
        # Zenlygram — the export grant and manual-send result types the list hands to / reads from it.
        "//Swiftgram/SGCallRecordingDelivery:SGCallRecordingDeliveryCore",
        # Zenlygram — the recordings list reads `CallKitIntegration.isAvailable` (same source the call
        # screen uses) so an empty list never points at a Record button that cannot appear here.
        "//submodules/TelegramCallsUI:TelegramCallsUI",
    ]) + sg_unless_lite([
        # Zenlygram — the hub's Tasks row pushes the Tasks screen (`tasksTabController`).
        "//Swiftgram/SGTasks:SGTasks",
    ]) + select({
        # Zenlygram — the Pro section's status screen and Restore exist only in a build that sells.
        "//Telegram:paymentsSetting": [
            "//Swiftgram/SGIAP:SGIAP",
            "//Swiftgram/SGPayWall:SGPayWall",
        ],
        "//conditions:default": [],
    }) + select({
        # Zenlygram — the Lenta tab controller / availability rule and its strings.
        "//Telegram:enableLentaSetting": [
            "//Swiftgram/SGFeedUI:SGFeedUI",
            "//Swiftgram/SGFeedStrings:SGFeedStrings",
        ],
        "//conditions:default": [],
    }),
    visibility = [
        "//visibility:public",
    ],
)
