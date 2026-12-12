load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) has neither a Secret Vault nor Chat Lock: no protection verdict holds back a
# donation, and the protection store is not a dependency.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "TelegramIntents",
    module_name = "TelegramIntents",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = [
    	"//submodules/TelegramCore:TelegramCore",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Display:Display",
        "//submodules/AccountContext:AccountContext",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
        "//submodules/AvatarNode:AvatarNode",
    ] + sg_unless_lite([
        "//Swiftgram/SGProtectedStore:SGProtectedStore",
    ]),
    visibility = [
        "//visibility:public",
    ],
)
