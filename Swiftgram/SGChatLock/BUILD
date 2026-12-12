load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")

# Zenlygram — Chat Lock's core (the session, ChatPincodeManager, ChatPincodeViewController, the gate and the prompt).
# A lite build (docs/lite.md) does not build it: every dependent lists it in `sg_unless_lite([...])`.
swift_library(
    name = "SGChatLock",
    module_name = "SGChatLock",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ],
    deps = [
        "//Swiftgram/SGCustomerSync:SGCustomerSyncCore",
        "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
        "//Swiftgram/SGProtectedStore:SGProtectedStore",
        "//submodules/Display:Display",
        "//submodules/AsyncDisplayKit:AsyncDisplayKit",
        "//submodules/Postbox:Postbox",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
    ],
    visibility = [
        "//visibility:public",
    ],
)
