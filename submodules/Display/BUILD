load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
load("@build_bazel_rules_apple//apple:ios.bzl", "ios_unit_test")
load("@build_bazel_rules_apple//apple/testing/default_runner:ios_test_runner.bzl", "ios_test_runner")
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS")

sgsrc = [
    "//Swiftgram/SGAppBadgeOffset:SGAppBadgeOffset"
]

sgdeps = [
    "//submodules/Utils/DeviceModel",
]

swift_library(
    name = "Display",
    module_name = "Display",
    srcs = sgsrc + glob([
        "Source/**/*.swift",
    ]),
    # Zenlygram — the in-call bar's lift above the consent wall and the "Update required" block is not in a lite build
    # (docs/lite.md, "Zenlygram's server").
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = sgdeps + [
    	"//submodules/ObjCRuntimeUtils:ObjCRuntimeUtils",
    	"//submodules/UIKitRuntimeUtils:UIKitRuntimeUtils",
        "//submodules/AppBundle:AppBundle",
    	"//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
        "//submodules/Markdown:Markdown",
        "//submodules/AsyncDisplayKit:AsyncDisplayKit",
    ],
    visibility = [
        "//visibility:public",
    ],
)

swift_library(
    name = "DisplayTestsLib",
    testonly = True,
    srcs = glob(["Tests/**/*.swift"]),
    # The same define as the module it links.
    copts = SG_LITE_COPTS,
    deps = [
        ":Display",
        "//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
    ],
)

ios_test_runner(
    name = "DisplayTestRunner",
    device_type = "iPhone 17",
    os_version = "27.0",
)

# Test-only deployment floor; the app's deployment target is unchanged.
ios_unit_test(
    name = "DisplayTests",
    minimum_os_version = "15.0",
    runner = ":DisplayTestRunner",
    deps = [":DisplayTestsLib"],
)
