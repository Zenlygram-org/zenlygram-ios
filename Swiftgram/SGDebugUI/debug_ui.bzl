# Zenlygram — the fork's debug menu (SGDebugUI, "Zenlygram Debug") is linked into a DEBUG build only: the compilation
# modes in which rules_swift defines DEBUG (`dbg`, `fastbuild`; `opt` defines NDEBUG instead), the config_settings in
# Swiftgram/SGDebugUI/BUILD. Every module that opens the menu (DebugSettingsUI, PeerInfoScreen, TelegramUI) takes it
# through this select instead of naming the module, and imports and calls it under `#if DEBUG`. A release build
# (`-c opt`: release_arm64, release_sim_arm64) links none of it, whatever its configuration; ipa_check.py's `removed`
# line "no debug UI" holds an App Store IPA to that.
SG_DEBUG_UI_DEPS = select({
    "//Swiftgram/SGDebugUI:debug_build": ["//Swiftgram/SGDebugUI:SGDebugUI"],
    "//Swiftgram/SGDebugUI:fastbuild_build": ["//Swiftgram/SGDebugUI:SGDebugUI"],
    "//conditions:default": [],
})
