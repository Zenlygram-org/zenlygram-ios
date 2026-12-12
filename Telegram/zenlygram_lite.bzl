# Zenlygram — the lite build boundary (//Telegram:zenlygramLite, set by Make.py build|test --zenlygramLite;
# docs/lite.md). A lite build compiles out Secret Vault, Chat Lock, the kept deleted / edited messages, call
# recording, Tasks and everything that talks to Zenlygram's own server; its BUILD side is this file:
#
#     load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")
#
#     swift_library(
#         name = "SomeModule",
#         copts = ["-warnings-as-errors"] + SG_LITE_COPTS,
#         deps = [
#             "//submodules/TelegramCore:TelegramCore",
#         ] + sg_unless_lite([
#             "//Swiftgram/SGExcludedFeature:SGExcludedFeature",
#         ]),
#     )
#
# SG_LITE_COPTS           ["-DSG_LITE"] in a lite build, nothing otherwise: for every module whose sources branch on
#                         `#if SG_LITE` / `#if !SG_LITE` (entry points, call sites, the import of an excluded module),
#                         and for its test library, which takes the same define as the module it links.
# sg_unless_lite(values)  `values` in every build but a lite one: the deps (or srcs, data, resources) of an excluded
#                         feature, so a lite binary does not link it at all. A source that imports such a module keeps
#                         the import under `#if !SG_LITE`: a lite build must not import a module it does not depend on.
# sg_lite_only(values)    `values` in a lite build alone (a lite replacement, a lite string table).
# ZENLYGRAM_LITE_SETTING  the setting's label, for a select that needs more keys than lite and default. A lite build
#                         never has //Telegram:paymentsSetting or //Telegram:enableLentaSetting on (Make.py refuses
#                         both pairs), so such a select never matches lite together with one of them.

ZENLYGRAM_LITE_SETTING = "//Telegram:zenlygramLiteSetting"

SG_LITE_COPTS = select({
    ZENLYGRAM_LITE_SETTING: ["-DSG_LITE"],
    "//conditions:default": [],
})

def sg_unless_lite(values):
    """`values` in every build but a lite one (an excluded feature's deps, srcs, data or resources)."""
    return select({
        ZENLYGRAM_LITE_SETTING: [],
        "//conditions:default": values,
    })

def sg_lite_only(values):
    """`values` in a lite build alone."""
    return select({
        ZENLYGRAM_LITE_SETTING: values,
        "//conditions:default": [],
    })
