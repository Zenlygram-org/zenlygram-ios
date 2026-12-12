load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) keeps neither deleted nor edited messages: the fork's reads of the
# timestamp-based attribute index and its bounded attribute scan, which only that retention engine uses, are
# `#if !SG_LITE`. A define only (Postbox stays shared with Telegram-Mac).
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS")

swift_library(
    name = "Postbox",
    module_name = "Postbox",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = [
        "//submodules/Crc32:Crc32",
    	"//submodules/SSignalKit/SwiftSignalKit:SwiftSignalKit",
    	"//submodules/sqlcipher:sqlcipher",
        "//submodules/MurMurHash32:MurMurHash32",
        "//submodules/StringTransliteration:StringTransliteration",
        "//submodules/ManagedFile:ManagedFile",
        "//submodules/Utils/RangeSet:RangeSet",
        "//submodules/CryptoUtils",
        "//submodules/Utils/DarwinDirStat",
    ],
    visibility = [
        "//visibility:public",
    ],
)
