load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) has neither a Secret Vault nor Chat Lock: no push is redacted, and the
# protection store is not a dependency. It talks to no Zenlygram server either, so it does not link the entitlement.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

sgdeps = [
    "//Swiftgram/SGAppGroupIdentifier:SGAppGroupIdentifier",
    # Zenlygram — audit #49: "Keep deleted messages" (app-group suite, read uncached in extensions).
    # In a build that sells it also carries `editHistoryCaptureBlocked`, the entitlement flag the Postbox
    # replay reads here; a build that sells nothing has no such flag.
    "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
] + sg_unless_lite([
    # Zenlygram — the cached entitlement, read from the App Group, in a build that sells only (SG_PAYMENTS):
    # the extension uses ONLY `SGEntitlementMirrorStore` there; it must never construct `SGEntitlementClient`.
    # A build that sells nothing reads no entitlement in the extension, and a lite build does not link it.
    "//Swiftgram/SGEntitlement:SGEntitlement",
]) + sg_unless_lite([
    # Zenlygram — Secret Vault / Chat Lock state shared with the app (audit batch 3: push redaction).
    # Deduplicated through TelegramUIFramework (TelegramUI already links it).
    "//Swiftgram/SGProtectedStore:SGProtectedStore",
])

swift_library(
    name = "NotificationServiceExtensionLib",
    module_name = "NotificationServiceExtensionLib",
    srcs = glob([
        "Sources/*.swift",
    ]),
    # Zenlygram — SG_PAYMENTS (//Telegram:paymentsSetting) compiles the entitlement mirror read; a build that
    # sells nothing has none (App Store Guideline 5.6).
    copts = select({
        "//Telegram:paymentsSetting": ["-DSG_PAYMENTS"],
        "//conditions:default": [],
    }) + SG_LITE_COPTS,
    deps = sgdeps + [
        "//submodules/Postbox:Postbox",
        "//submodules/TelegramCore:TelegramCore",
        "//submodules/BuildConfig:BuildConfig",
        "//submodules/MtProtoKit:MtProtoKit",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/EncryptionProvider:EncryptionProvider",
        "//submodules/AppLockState:AppLockState",
        "//submodules/NotificationsPresentationData:NotificationsPresentationData",
        "//submodules/TelegramUIPreferences:TelegramUIPreferences",
        "//submodules/OpenSSLEncryptionProvider:OpenSSLEncryptionProvider",
        "//submodules/WebPBinding:WebPBinding",
        "//submodules/rlottie:RLottieBinding",
        "//submodules/GZip:GZip",
        "//submodules/PersistentStringHash:PersistentStringHash",
        "//submodules/Utils/RangeSet",
        "//submodules/Media/ConvertOpusToAAC",
    ],
    visibility = [
        "//visibility:public",
    ],
)
