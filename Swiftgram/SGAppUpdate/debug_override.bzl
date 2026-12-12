load("@build_configuration//:variables.bzl", "telegram_is_appstore_build")

# Zenlygram — the QA override of the app-update decision (update_policy_spec §4h) exists only in a DEBUG build of a
# NON-STORE configuration, at compile time: `SGAppUpdateDebugOverride`, the presenter's read of it
# (`SGAppUpdate.debugOverrideDidChange`), its defaults key (`SGSimpleSettings.appUpdateDebugOverride`) and the Debug
# Settings row are compiled under this define. It is set only in the compilation modes that also define DEBUG
# (`dbg`, `fastbuild`: the config_settings in Swiftgram/SGAppUpdate/BUILD) and only when the build configuration does
# not say `is_appstore_build` (the same value `BuildConfig.isAppStoreBuild` / `GlobalExperimentalSettings
# .isAppStoreBuild` carry at run time). A release build (`-c opt`: release_arm64, release_sim_arm64) and an App Store
# build therefore have none of it, not even the key's name. The runtime guard (`resolve(raw:isAppStoreBuild:)`)
# stays as the belt. A lite build (//Telegram:zenlygramLite, docs/lite.md) has no app-update policy, so none of it in
# any compilation mode: both config_settings require the lite flag off.
SG_APP_UPDATE_DEBUG_OVERRIDE_COPTS = [] if telegram_is_appstore_build == "true" else select({
    "//Swiftgram/SGAppUpdate:debug_compilation_mode": ["-DSG_APP_UPDATE_DEBUG_OVERRIDE"],
    "//Swiftgram/SGAppUpdate:fastbuild_compilation_mode": ["-DSG_APP_UPDATE_DEBUG_OVERRIDE"],
    "//conditions:default": [],
})
