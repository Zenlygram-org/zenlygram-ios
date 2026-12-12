load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) links neither the Secret Vault nor Chat Lock, and has no call recording,
# no Tasks and no entitlement (it talks to no Zenlygram server).
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "SGAccountCleanup",
    module_name = "SGAccountCleanup",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    # Zenlygram — SG_LENTA only switches the launch sweep of the optional feature's storage from
    # "remove everything" (builds without it) to "remove signed-out accounts". No feature module is
    # linked here: the cleanup works on neutral Keychain / folder names.
    # SG_PAYMENTS (//Telegram:paymentsSetting, Guideline 5.6) compiles the accessibility sweep of the
    # Accounts Backup Keychain store: its only screen is in SGProUI, which only a build that sells links.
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
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/TelegramCore:TelegramCore",
        "//submodules/AccountContext:AccountContext",
        "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
        "//Swiftgram/SGUnreadReminder:SGUnreadReminder",
        "//Swiftgram/SGAutoAccept:SGAutoAccept",
        # Zenlygram — the app-group container is one of the roots SGFeatureStorageCleanup sweeps.
        "//Swiftgram/SGAppGroupIdentifier:SGAppGroupIdentifier",
    ] + sg_unless_lite([
        # Zenlygram — a removed account's Pro entitlement session (binding, refresh token, cached
        # JWS) is logged out here.
        "//Swiftgram/SGEntitlement:SGEntitlement",
    ]) + sg_unless_lite([
        # Zenlygram — a removed account's Secret Vault state is forgotten here (the last logout resets it).
        "//Swiftgram/SGSecretVault:SGSecretVault",
        # Zenlygram — and the device-wide Chat Lock configuration and its recovery state with it.
        "//Swiftgram/SGChatLock:SGChatLock",
    ]) + sg_unless_lite([
        # Zenlygram — call recordings outlive every Postbox, so the last logout wipes them here.
        "//Swiftgram/SGCallRecording:SGCallRecording",
        # Zenlygram — and a recording being deleted here may have an upload to Saved Messages in
        # flight, which has to be cancelled before its file is unlinked.
        "//Swiftgram/SGCallRecordingDelivery:SGCallRecordingDelivery",
    ]) + sg_unless_lite([
        # Zenlygram — a removed account's cloud tasks are purged here, and the last logout wipes the Tasks
        # database, the cloud stores and their markers.
        "//Swiftgram/SGTasks:SGTasks",
    ]) + select({
        # Zenlygram — the Accounts Backup Keychain store (a build that sells only, see copts).
        "//Telegram:paymentsSetting": ["//Swiftgram/SGKeychainBackupManager:SGKeychainBackupManager"],
        "//conditions:default": [],
    }),
    visibility = [
        "//visibility:public",
    ],
)
