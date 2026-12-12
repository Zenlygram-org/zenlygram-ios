load("@build_bazel_rules_swift//swift:swift.bzl", "swift_library")
# Zenlygram — the lite build (docs/lite.md) has neither a Secret Vault nor Chat Lock and links no SGProtectedStore: every
# library it keeps lists the module in sg_unless_lite([...]) only (test_lite_chat_lock.py). Compiled with SG_LITE all
# the same (a test of a library a lite build leaves out, run with --zenlygramLite), the module keeps only the keychain
# helper (SGProtectedKeychain) and the settings migration (SGSharedDefaultsMigration): the protection store, its
# snapshot and its recovery state are whole-file `#if !SG_LITE`.
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS")

# Zenlygram — Secret Vault / Chat Lock state shared by the app and its extensions (audit batch 3).
# Extension-safe: Foundation + Security + notify only (UIKit is imported for notification names, never
# for UIApplication.shared). Keep the dependency list minimal: it is linked into the NSE, Widget and Intents.
swift_library(
    name = "SGProtectedStore",
    module_name = "SGProtectedStore",
    srcs = glob([
        "Sources/**/*.swift",
    ]),
    copts = [
        "-warnings-as-errors",
    ] + SG_LITE_COPTS,
    deps = [
        "//Swiftgram/SGAppGroupIdentifier:SGAppGroupIdentifier",
    ],
    visibility = [
        "//visibility:public",
    ],
)
