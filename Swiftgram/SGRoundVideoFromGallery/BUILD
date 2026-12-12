load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) sends no usage statistics: no `feature.used round_video_from_gallery` event,
# and the customer-data core is not a dependency.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "SGRoundVideoFromGallery",
    module_name = "SGRoundVideoFromGallery",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = [
        "//submodules/Display:Display",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Postbox:Postbox",
        "//submodules/TelegramCore:TelegramCore",
        "//submodules/AccountContext:AccountContext",
        "//submodules/LocalMediaResources:LocalMediaResources",
        "//submodules/TelegramUI/Components/MediaEditor:MediaEditor",
        "//Swiftgram/SGSimpleSettings:SGSimpleSettings",
    ] + sg_unless_lite([
        "//Swiftgram/SGCustomerSync:SGCustomerSyncCore",
    ]),
    visibility = [
        "//visibility:public",
    ],
)
