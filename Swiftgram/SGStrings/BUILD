load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
load("//Telegram:zenlygram_lite.bzl", "ZENLYGRAM_LITE_SETTING")

swift_library(
    name = "SGStrings",
    module_name = "SGStrings",
    srcs = glob([
		"Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ],
    deps = [
        "//submodules/AppBundle:AppBundle",
        "//Swiftgram/SGLogging:SGLogging"
    ],
    visibility = [
        "//visibility:public",
    ],
)

filegroup(
    name = "SGLocalizableStrings",
    srcs = glob(["Strings/*.lproj/SGLocalizable.strings"]),
    visibility = [
        "//visibility:public",
    ],
)

# Zenlygram — the purchase-text boundary (App Store Guideline 5.6). A build without
# //Telegram:paymentsSetting ships every SGLocalizable.strings without the keys only purchase code reads
# (paywall, trial, restore, subscription status), listed in payments-only-keys.txt, and without comments. The list is derived
# from the sources by scripts/payments-strings.py (`list` regenerates it, `check` fails when it is stale
# or when shipped code names a removed key, `orphans` fails on a key no code of the build that ships it
# reads); the filter below only drops those keys and the comments.
SG_LOCALIZABLE_FILES = glob(["Strings/*.lproj/SGLocalizable.strings"])

[genrule(
    name = "SGLocalizableShipped_{}".format(path.split("/")[1].replace(".lproj", "")),
    srcs = [
        path,
        "payments-only-keys.txt",
    ],
    outs = ["Shipped/{}/SGLocalizable.strings".format(path.split("/")[1])],
    tools = ["//scripts:payments-strings.py"],
    cmd = "python3 -I $(location //scripts:payments-strings.py) filter $(location payments-only-keys.txt) $(location {}) $@".format(path),
) for path in SG_LOCALIZABLE_FILES]

# Zenlygram — the lite build's text boundary (docs/lite.md, "Strings and images"). A lite build
# (//Telegram:zenlygramLite) never sells and leaves whole areas out (Secret Vault, Chat Lock, the kept deleted / edited
# messages, call recording, Tasks, everything that talks to Zenlygram's server), so its tables also lose the keys no code
# it compiles reads, listed in lite-excluded-keys.txt: the same tool derives that list (`list --lite` regenerates it,
# `check` fails when it is stale or when lite code names a removed key, `orphans` holds what a lite build ships to the
# code of a lite release build).
[genrule(
    name = "SGLocalizableLite_{}".format(path.split("/")[1].replace(".lproj", "")),
    srcs = [
        path,
        "payments-only-keys.txt",
        "lite-excluded-keys.txt",
    ],
    outs = ["Lite/{}/SGLocalizable.strings".format(path.split("/")[1])],
    tools = ["//scripts:payments-strings.py"],
    cmd = "python3 -I $(location //scripts:payments-strings.py) filter $(location payments-only-keys.txt) $(location lite-excluded-keys.txt) $(location {}) $@".format(path),
) for path in SG_LOCALIZABLE_FILES]

# A lite build never has :paymentsSetting on (Make.py refuses --zenlygramLite with a configuration that sells, with
# --enablePayments and with --enableLenta), so at most one of the first two keys matches.
filegroup(
    name = "SGLocalizableStringsShipped",
    srcs = select({
        "//Telegram:paymentsSetting": SG_LOCALIZABLE_FILES,
        ZENLYGRAM_LITE_SETTING: [
            ":SGLocalizableLite_{}".format(path.split("/")[1].replace(".lproj", ""))
            for path in SG_LOCALIZABLE_FILES
        ],
        "//conditions:default": [
            ":SGLocalizableShipped_{}".format(path.split("/")[1].replace(".lproj", ""))
            for path in SG_LOCALIZABLE_FILES
        ],
    }),
    visibility = [
        "//visibility:public",
    ],
)
