load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")

# Zenlygram — the edit history page (EditedMessageHistoryController) behind the message menu's "Edit History" item.
# A lite build (docs/lite.md) records no edit history and does not build it: TelegramUI lists it in
# `sg_unless_lite([...])`.
swift_library(
    name = "SGEditedHistory",
    module_name = "SGEditedHistory",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ],
    deps = [
        "//Swiftgram/SGCustomerSync:SGCustomerSyncCore",
        "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
        "//submodules/AsyncDisplayKit:AsyncDisplayKit",
        "//submodules/Display:Display",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Postbox:Postbox",
        "//submodules/TelegramCore:TelegramCore",
        "//submodules/AccountContext:AccountContext",
        "//submodules/TelegramPresentationData:TelegramPresentationData",
        "//submodules/AppBundle:AppBundle",
        "//submodules/ContextUI:ContextUI",
        "//submodules/Markdown:Markdown",
        "//submodules/PhotoResources:PhotoResources",
    ],
    visibility = [
        "//visibility:public",
    ],
)
