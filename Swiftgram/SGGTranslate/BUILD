load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) sends no usage statistics: no `feature.used translation` event, and the
# customer-data core is not a dependency.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "SGGTranslate",
    module_name = "SGGTranslate",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = [
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//Swiftgram/SwiftSoup:SwiftSoup",
    ] + sg_unless_lite([
        "//Swiftgram/SGCustomerSync:SGCustomerSyncCore",
    ]),
    visibility = [
        "//visibility:public",
    ],
)
