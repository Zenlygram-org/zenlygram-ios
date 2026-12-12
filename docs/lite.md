# The lite build (`SG_LITE`)

Apple rejected 12.9.2 three times under Guideline 5.6 ("features that appear to have been intentionally hidden
during the review process"). The owner decided on 2026-12-11 that the first App Store release is a minimal app: a
Telegram client with light, local differentiators. Zenlygram's own features come back later, one reviewed update at
a time. The lite build is that app, made from the same sources by one compile-time flag. A build without the flag
(the full build) keeps every feature exactly as before.

## What a lite build keeps

- the Telegram client and upstream Telegram's features;
- the Zenlygram name and icon;
- translation (Telegram's or Google Translate);
- the local interface settings under Settings ▸ Zenlygram ▸ MORE SETTINGS: Chats & Folders, Messages & Input,
  Message Menu, Tab Bar, Privacy & Profiles (with Hide Foreign Numbers and Auto-Accept Requests), Translation &
  Voice, Media, Account Colors, Calls;
- the Privacy Policy link.

## What a lite build leaves out

Compiled out, not hidden and not switched off at run time: the code, its strings, its images and its module
dependencies are not in the binary.

- Secret Vault;
- Chat Lock;
- Deleted & Edited Messages (the kept deleted messages and the edit history);
- Call Recording;
- Tasks (the tab, the module, the sync);
- everything that talks to Zenlygram's own server (sg_config `api_url`): data consent (the SGCustomerSync wall and
  the consent texts bundle), the account link (SGLinkAccount, SGBindAttest, the link bot), the entitlement and its
  session (SGEntitlement), the usage statistics upload, the server's app-update policy ("Update required" and the
  update reminders), My Data and deleting one's Zenlygram data.

With nothing sent to Zenlygram's server, a lite build collects no data for Zenlygram. It also never sells and never
carries Lenta (see the refusals below).

## The flag

- `//Telegram:zenlygramLite` (`bool_flag`, default off) and `//Telegram:zenlygramLiteSetting` (its public
  `config_setting`) in `Telegram/BUILD`.
- `Make.py build --zenlygramLite …` and `Make.py test --zenlygramLite …` pass `--//Telegram:zenlygramLite`; the
  test command then compiles every suite as a lite build compiles its module.
- Make.py refuses `--zenlygramLite` together with `--enableLenta` (build and test) and `--enablePayments` (test)
  before anything runs, and together with a configuration that sells (`sg_config.apple_backend_enabled: true` with a
  non-empty `iaps`, `BuildConfiguration.sells_in_app_purchases`) as soon as `resolve_configuration` has read it,
  before `variables.bzl` is written. `BazelCommandLine.get_define_arguments` never emits the flag next to
  `--//Telegram:enablePayments` or `--//Telegram:enableLenta`. So `//Telegram:paymentsSetting` is never on in a lite
  build. Nothing in the Bazel graph refuses the pair: set the flag through Make.py, not by hand.
- The embedded sg_config: `resolve_configuration` writes `privacy_policy_url` alone into a lite build's `variables.bzl`
  (`BuildConfiguration.LITE_SG_CONFIG_KEYS`, `sg_config_for_build(..., lite=True)`), whatever else the configuration
  holds, so BuildConfig's `APP_SG_CONFIG` carries no server address, link bot, entitlement or public-policy key,
  consent mode or operator, Tasks wire, purchase pair or Lenta id. The configuration is validated as for any build, so
  one file serves both builds, and a full build's embed is unchanged byte for byte.
- The App Store build is a lite build: the release recipe (CLAUDE.md, "Build"; its copies in `docs/ui-testing.md`
  and `docs/lenta.md`) passes `--zenlygramLite` to `Make.py build` and `--lite` to `ipa_check.py`. Without them the
  same commands build and pass the full app.
- Tests: `build-system/Make/tests/test_lite_configuration.py`: the flag, the helper, the refusals, the embedded
  sg_config through `resolve_configuration`, `Make.py build` and `Make.py test`, the define (next section) and the
  release recipe.

## The BUILD side: `//Telegram:zenlygram_lite.bzl`

```starlark
load("//Telegram:zenlygram_lite.bzl", "SG_LITE_COPTS", "sg_unless_lite")

swift_library(
    name = "SomeModule",
    copts = ["-warnings-as-errors"] + SG_LITE_COPTS,
    deps = [
        "//submodules/TelegramCore:TelegramCore",
    ] + sg_unless_lite([
        "//Swiftgram/SGExcludedFeature:SGExcludedFeature",
    ]),
)
```

- `SG_LITE_COPTS`: `["-DSG_LITE"]` in a lite build, nothing otherwise. Every module whose sources branch on
  `#if SG_LITE` / `#if !SG_LITE` adds it, and so does its test library (a suite takes the define of the module it
  links).
- `sg_unless_lite([...])`: the values in every build but a lite one: an excluded feature's deps (or srcs, data,
  resources), so a lite binary does not link it at all.
- `sg_lite_only([...])`: the values in a lite build alone.
- `ZENLYGRAM_LITE_SETTING`: the setting's label, for a `select` with more keys than lite and default.

**The define is not optional.** Without `-DSG_LITE`, `#if !SG_LITE` is true: the area's code compiles back in, and
when it imports no excluded module the build still succeeds (the kept deleted messages live in TelegramCore, Postbox
and TelegramUI, the recording tap in TgVoipWebrtc). So every library that compiles a source with an `SG_LITE`
directive takes `SG_LITE_COPTS`, or a `select` on `ZENLYGRAM_LITE_SETTING` that yields `-DSG_LITE`: a `swift_library`,
`objc_library` or `cc_library` that lists the source, directly or through a filegroup of its package, including a
library of another package that compiles that filegroup (SGChatLockUI's sources are compiled into TelegramUI). Swift
(`#if`, `#elseif`) and C-family sources (`#if`, `#ifdef`, `#ifndef`, `#elif`) count alike, and a test library counts
like its module. `LiteDefineCoverageTests` (`test_lite_configuration.py`) walks `Swiftgram/`, `submodules/` and
`Telegram/` (the watch app snapshot aside) and fails on any library without it, and on a source that branches but that
no library compiles. The define reaches only the compiles of the library that takes it: a public header's
`#ifndef SG_LITE` hides nothing from a target that includes it without the define, nor from Swift through the clang
importer (a Swift `-D` is no C macro), so the callers of what it declares sit under their own `#if !SG_LITE`.

## Taking an area out

Each area follows the same steps and records here, in its own section, its modules, its `#if !SG_LITE` sites, its
string keys and its gate lines.

1. Entry points and call sites in the modules that stay sit under `#if !SG_LITE`; those modules add
   `SG_LITE_COPTS`. Switches over an enum keep a case for every value in both modes.
2. An excluded module enters its dependents only through `sg_unless_lite`, and every `import` of it sits under
   `#if !SG_LITE`: a lite build must not import a module it does not depend on. Its bundles and images leave the
   app the same way.
3. The area's strings do not ship in a lite build (dormant text is exactly what Guideline 5.6 flags): they are
   filtered out of the shipped string tables the way purchase-only keys are (`Swiftgram/SGStrings`,
   `scripts/payments-strings.py`). Its packages join `LITE_EXCLUDED_MODULES`, `lite-excluded-keys.txt` is
   regenerated and the keys it gains are listed in the area's section and in `test_lite_strings.py`'s `AREAS`; an
   image only the area's code names leaves the app the same way (section "Strings and images").
4. What is not code leaves too, through the same selects. These carriers put an area into the IPA whatever its Swift
   guards do, so the area's section records each one and its gate names cover them:
   - its sg_config keys: a lite build embeds `privacy_policy_url` alone (`BuildConfiguration.LITE_SG_CONFIG_KEYS`,
     section "The flag"), and `ipa_check.py --lite` fails on any key of `LITE_SERVER_CONFIG_KEYS` in the embedded
     sg_config. A key the area's code reads stays out of `LITE_SG_CONFIG_KEYS` and out of the lite `SGConfig`;
   - its privacy-manifest entries: the app's and TelegramUIFramework's manifests have lite variants
     (`Telegram/LitePrivacy/`, picked by the `PrivacyManifest` filegroup and `TELEGRAM_UI_PRIVACY_MANIFEST` in
     `Telegram/BUILD` through `sg_unless_lite` / `sg_lite_only`) that declare only what lite code collects, held to
     `APP_PRIVACY_LABEL_LITE`. Data the area collects is not in them;
   - its Info.plist texts and entitlements: a `plist_fragment` or a strings table that names the area gets a lite
     variant chosen by `ZENLYGRAM_LITE_SETTING` (the microphone purpose string: `MicrophoneUsageInfoPlist` and
     `LiteInfoPlistStrings_<lang>`, section "Call Recording"). An entitlement only the area uses leaves the lite
     entitlements the same way; none does today (the default `TelegramEntitlements` holds no area's, and Lenta's are
     never in a lite build);
   - its deps in the extension targets: the libraries of `Telegram/BUILD` (`WidgetExtensionLib`, `IntentsExtensionLib`,
     `ShareExtensionLib`) and of the extension packages (`Telegram/NotificationService`, `ShareExtensionContext`) take
     the area's modules through `sg_unless_lite` like any dependent (SGProtectedStore left the widget and Siri libraries
     with Chat Lock).
5. `ipa_check.py --lite` proves the area absent from the IPA.
6. Both modes compile and both are tested: `Make.py test --zenlygramLite --target …` and the same command without
   the option.

## Checking a lite IPA

```sh
python3 build-system/appstore/ipa_check.py bazel-bin/Telegram/Swiftgram.ipa --build-number N --lite
```

The report's first line records the build it checks: `info build    lite (--lite): …`, or
`info build    full (no --lite): …` without the option.

**The gate** (`check_lite`, `build-system/appstore/ipa_check.py`). With `--lite` the report ends with eleven `lite`
lines:

- the configuration sells nothing;
- one line per area of `LITE_EXCLUDED_AREAS` (Secret Vault, Chat Lock, Deleted & Edited Messages, Call Recording, Tasks,
  Zenlygram's server). Each area lists the names its code leaves in a binary (modules, types, members, settings, storage
  and Keychain names, log tags, request paths: `vault` / `Vault`, `chatLock` / `ChatLock`, `SGEntitlement`,
  `bind/start`, `zg.hub`, `zenlygram-tasks-` …), searched in every Mach-O as bytes and as Swift short-string immediates,
  in every bundle path and in every asset name; the roots of its string keys (`Settings.SecretVault`, `CallRecording`,
  `Consent` …), in every string table; and what its screens said in en, ru and uz ("Secret Vault", "Record this call?",
  "Data & consent", the full microphone text …), in every table value, Info.plist and Mach-O. The consent texts' tree
  fails the server line under any bundle name. These are the "Gate names" of the area sections below;
- the string filter: no `SGLocalizable` table holds a key of `lite-excluded-keys.txt` or `payments-only-keys.txt`;
- no `Assets.car` holds `SwiftgramPro` or `pro`;
- the embedded sg_config names no key of Zenlygram's server (`LITE_SERVER_CONFIG_KEYS`): Make.py embeds
  `privacy_policy_url` alone into a lite build (`BuildConfiguration.LITE_SG_CONFIG_KEYS`, the one key a lite SGConfig
  decodes);
- no microphone purpose string is the full build's text of its language.

`--lite` also switches three earlier lines: the privacy line holds the label manifests to `APP_PRIVACY_LABEL_LITE`, the
consent texts line wants no `SGCustomerSyncResources.bundle` and the consent mode line no embedded `consent_mode`.

`build-system/appstore/tests/test_ipa_check_lite.py` tests every line on a fake bundle (one sample per name, read from a
full build, and the neighbours a lite build keeps, which pass) and holds the gate to the repository: no name or text of
`LITE_EXCLUDED_AREAS` is in the code a lite build compiles (the Swift sources through the lite reader of
`build-system/Make/tests`, the Objective-C and C sources as a lite build's preprocessor sees them) or in a table it
bundles, each is in a full build's code or tables, the roots hold every lite-excluded key but Telegram's own
`Common.Cancel` / `Common.Close`, and the server keys are every key of the full SGConfig but `privacy_policy_url`. A
name a lite source gains fails there before it fails a release. On a full build every one of the area lines fails.

## Strings and images

A lite build ships no text and no image of an area it leaves out.

**The string tables.** `//Swiftgram/SGStrings:SGLocalizableStringsShipped` selects `SGLocalizableLite_<lang>` in a lite
build (`ZENLYGRAM_LITE_SETTING`): each `SGLocalizable.strings` without the purchase-only keys (`payments-only-keys.txt`),
without the lite-excluded keys (`lite-excluded-keys.txt`) and without comments. A full build that sells nothing bundles
`SGLocalizableShipped_<lang>` (the purchase-only keys out), a build that sells the full tables. At most one key of that
select matches: Make.py refuses lite together with a configuration that sells, `--enablePayments` or `--enableLenta`.

**The lite list.** `scripts/payments-strings.py` derives it from the sources the way it derives the purchase list. A key
is lite-excluded when it is not purchase-only and no code a lite build compiles names it. Lite code is every Swift source
a build without payments compiles (a debug build's included), without the packages a lite build does not link
(`LITE_EXCLUDED_MODULES`: the modules and glue filegroups each area section below lists) and without the `#if !SG_LITE`
branches. A key lite code names is never filtered, so a lite build never shows a raw key.

```sh
python3 scripts/payments-strings.py list --lite > Swiftgram/SGStrings/lite-excluded-keys.txt   # regenerate the list
python3 scripts/payments-strings.py check     # both lists current, and the code of their build names no key they remove
python3 scripts/payments-strings.py orphans   # each key a build ships is read by its code, a lite release build's too
```

Run `check` and `orphans` after touching any string key, any code that reads one or any `#if SG_LITE` /
`#if !SG_LITE` branch. `orphans` also fails on a key a lite build ships that only a lite debug build reads: make that
caption an English literal of the debug code, as for a full build.

The list holds 264 keys: exactly the keys the area sections below list under "Strings" (Secret Vault 9, Chat Lock 6,
Deleted & Edited Messages 21, Call Recording 68, Tasks 5, Zenlygram's server 155). The modules' own texts in code leave
with their modules, the microphone purpose string has lite variants (section "Call Recording") and the consent texts
bundle leaves with SGCustomerSync; none of them is in these tables.

**Images.** No image of a catalog a lite build bundles may be named only by code a lite build leaves out. Such an image
sits in a catalog of its own that the app bundles through `sg_unless_lite`: actool reads a whole `.xcassets` directory,
so a glob that skips one image set would not leave it out. The areas use SF Symbols, glyphs drawn in code or Telegram's
own images that lite code uses too (each section's "Images"), so the one such image is the Zenlygram Pro row's icon,
`SwiftgramPro`: only purchase code shows it, and a lite build never sells. It moved from
`Swiftgram/SGSettingsUI/Images.xcassets` to `Swiftgram/SGSettingsUI/ProImages.xcassets` (the filegroup `SGUIProAssets`),
which `//Telegram:Lib`'s `SGRESOURCES` bundles through `sg_unless_lite`. Its loader,
`PresentationResourcesSettings.swiftgramPro`, is `#if !SG_LITE`, and TelegramPresentationData gained `SG_LITE_COPTS` for
it. A full build bundles and loads the icon as before. The paywall's `pro` image is bundled with the purchase code only
(CLAUDE.md, "Purchase-code boundary").

**Gate names.** These must be absent from a lite IPA: every key of `lite-excluded-keys.txt` and of
`payments-only-keys.txt` in any `SGLocalizable` table, and the image `SwiftgramPro` in any `Assets.car`. Every listed
key but `Common.Cancel` and `Common.Close` (Telegram's own en table has both) lies under an area's root, which the gate
checks in every string table.

**Tests.** `build-system/Make/tests/test_lite_strings.py` fails when:

- the script's `LITE_EXCLUDED_MODULES` differs from the packages the area tests hold out of a lite build (their
  `NEVER_LITE_PACKAGES`, purchase packages aside);
- the lite list is not exactly the keys of the areas (`AREAS`, the keys the sections below list; a namespace stands for
  each of its keys that is not purchase-only), or a lite table is not its source without the two lists;
- `SGLocalizableStringsShipped` does not select the lite tables in a lite build, the lite genrule does not filter with
  both lists, or the app bundles the unfiltered tables;
- the Pro icon is in a catalog a lite build bundles, a lite source names an image of a catalog a lite build does not
  bundle, or only code a lite build leaves out names an image of a catalog it bundles.

`build-system/appstore/tests/test_strings_orphans.py` tests the script's lite mode on fixtures and runs `check` and
`orphans` on the repository.

**Bringing an area back.** Its packages leave `LITE_EXCLUDED_MODULES`, `list --lite` regenerates the list (its keys leave
it once lite code names them again) and its entry leaves `AREAS`. An image that comes back with it moves back into a
catalog a lite build bundles. The Pro icon stays out of a lite build as long as a lite build does not sell.

## Bringing an area back in an update

One area per reviewed update:

1. Remove the area's lite guards: its `sg_unless_lite([...])` values become plain ones, its `#if !SG_LITE` lines go
   (the code inside them is the full build's code, unchanged), its keys leave the lite string filter and its names
   leave the lite gate (its entry of `LITE_EXCLUDED_AREAS` in `ipa_check.py`, with the sample of each name in
   `test_ipa_check_lite.py`; a name it shares with an area still out stays in that area's entry). No other area's guards
   change. For the strings: its packages leave `LITE_EXCLUDED_MODULES`,
   `list --lite` regenerates `lite-excluded-keys.txt` (the keys leave it by themselves once lite code names them) and
   the area's entry leaves `AREAS` (section "Strings and images"). What is not code comes back with it (step 4 of
   "Taking an area out"): the sg_config keys its code reads move from `LITE_SERVER_CONFIG_KEYS` into
   `LITE_SG_CONFIG_KEYS` and the lite `SGConfig`, the data it collects joins the lite privacy manifests and
   `APP_PRIVACY_LABEL_LITE`, its Info.plist and entitlement lite variants go, and its extension deps become plain.
2. Build lite again and run `ipa_check.py --lite`: the returned area is in the binary, every other excluded area
   still is not.
3. On the store side of that update, the review notes describe the feature and its visible entry point. If the area
   sends data to Zenlygram's server, the App Privacy label and the privacy policy say so before the build is
   submitted, and the server knows the consent text before the app asks for consent.
4. Move the area in this file from "leaves out" to "keeps".

## Secret Vault

Left out of a lite build: the vault list, its Settings row and page, every place that keeps a vault chat out of
sight, the "Hide Calls from Phone Recents" switch and its CallKit hook, and the vault's part of protection recovery.

**Modules.** `Swiftgram/SGSecretVault` (SecretVaultManager and its recovery, SecretVaultStrings,
SecretVaultScreenshotStrings, SecretVaultBiometric) is not built. Each dependent lists it in `sg_unless_lite([...])`:
ChatListUI, SettingsUI, ShareController, ShareExtensionContext, ContactListUI, CallListUI,
ChatListSearchRecentPeersNode, InviteLinksUI, CommunityViewScreen, LiveLocationHeaderPanelComponent,
GlobalControlPanelsContext, StoryContainerScreen, PeerInfoScreen, TelegramUI, SGSettingsUI and SGAccountCleanup.
ChatListUI's SGEntitlementUI (the vault's CREATE gate) and StoryContainerScreen's SGChatLock (its vault session)
are in the same `sg_unless_lite` list. These modules add `SG_LITE_COPTS`, and so do the ones that only lose a vault
branch: SGProtectedStore, SGSimpleSettings, SGSettingsCatalog and its test library, AccountContext, TelegramIntents,
TelegramCallsUI, SGCallRecordingDelivery, ChatMessageNotificationItem, NotificationServiceExtensionLib,
WidgetExtensionLib and IntentsExtensionLib.

**Whole files under `#if !SG_LITE`.**

- `Swiftgram/SGChatLockChatListUI/Sources/ChatListControllerImpl+SecretVault.swift`: the vault list.
  `SGSecretVaultListController` is a `ChatListControllerImpl` subclass that overrides `fenixIsVaultList`, so
  `ChatListControllerImpl`'s init has no vault parameter in either build.
- `Swiftgram/SGChatLockUI/Sources/SecretVaultTelegramUIIntegration.swift`: the app glue (open intercepts, the vault's
  keep-alive and screenshot rules) and its coordinator, `SGSecretVaultCoordinator`, which does Chat Lock work too (see
  "Left inside Chat Lock's code" below).
- `Swiftgram/SGSettingsUI/Sources/SGVaultMutedChatsController.swift`.

**`#if !SG_LITE` sites.**

- Settings ▸ Zenlygram: the hub's Secret Vault row and the Secret Vault page (the switch, Open Secret Vault, Change
  PIN, Hide Calls from Phone Recents, the muted-chats review), and the vault's branch of the protection-recovery
  sheet. The catalog drops the page, its rows, focus keys and NEW badge
  (`SGSettingsCatalogTests.testLiteHasNoSecretVault`). SGSimpleSettings drops `secretVaultEnabled`,
  `secretVaultPeerIds`, `secretVaultMutedPeerIds` and `hideCallsFromRecents`.
- Chat list: the vault filter of the main list, folders, the Archive row and search. The context menu drops Add to /
  Remove from Vault (with its CREATE gate) and the vault's pin, mute, archive and folder guards. The vault list's
  empty state goes too, and so does AccountContext's `ChatListController.sgOpenSecretVault(from:)`.
- Everywhere else a vault chat is kept out: contacts and contact search, the calls list, recent peers, the share
  sheet and the share extension, folder invite links, notification exceptions, the live-location and birthday
  panels, stories (scope and picture in picture), peer info (groups in common, similar channels, the profile gate),
  the community screen, Spotlight, Siri donations and intents, the widget, in-app notification banners, the next
  unread channel, and the open-chat / open-app intercepts.
- Delivery and calls: the Notification Service's quiet delivery of a vault chat, and CallKit's
  `includesCallsInRecents` hook. A lite build puts every call into Recents, as Telegram does.
- Account cleanup: the vault's forget and reset calls.
- `SGPeerProtection.vaulted` (SGProtectedStore) does not exist in a lite build and `isVaultActive` is false. Every
  switch over the protection keeps its `.vaulted` arm under `#if !SG_LITE`.

Code that both builds keep uses neutral names: `ChatListNodeState.fenixFilterRevision`,
`ChatListNode(fenixScopedList:)`, `ChatListSearchContainerNode(fenixScopedList:)`,
`chatListViewForLocation(fenixScopePeerIds:)`, `sgFolderHidesPeer`, `sgBlocksPin`,
`fenixSetupProtectionIfNeeded()` and `sgShareSheetHidesPeer`.

**Left inside Chat Lock's code.** Some vault code lives in Chat Lock's modules and glue without a vault guard of its
own. None of it is in a lite build because Chat Lock left too (section "Chat Lock" below):

- the vault's storage and session: SGProtectedStore's vault store (with its `secretVaultEnabled` / `secretVaultPeerIds`
  keys), ChatLockSession's vault state (SGChatLock, including the `FenixSecretVaultChanged` name), the vault prompts of
  ChatLockPromptPresenter and the vault throttle scope and screen names of ChatPincodeViewController;
- copy that names the vault. SGProtectionStrings' recovery copy names it. So does the Chat Lock screen itself, in its
  normal states, in en, uz and ru (SGChatLockFlows' copy table): the LOCKED CHATS footer always ends with "Chats hidden
  in the Secret Vault are locked from inside the vault." (`vaultFooter`, added by `lockedChatsFooter`), and the turn-off
  footer with "The Secret Vault is not affected." (`turnOffFooter`). The screen's vault-hidden rule (`vaultHidden`,
  `isVaultHidden`) is there too;
- the Chat Lock work of the vault's coordinator. `SGSecretVaultCoordinator` (started by `sgSecretVaultConfigure` from
  `sgChatLockConfigure`) is the only code that does any of this for Chat Lock:
  - when a chat is locked, it deletes the chat's Siri / share-sheet donations and its delivered notifications and
    reloads the widget (`lockedPeersDidChange`);
  - when a locked basic group is upgraded, it copies the lock to the new supergroup (`copyLock` in the per-account
    watcher);
  - it runs the protection store's migrations M1 / M3 (`runMainAppMigrations`) and M2 (`reconcileProtectionFlags`)
    and sets the biometric baselines (`prepareBiometricBaselinesIfNeeded`), retrying on
    protectedDataDidBecomeAvailable / didBecomeActive until they are done;
  - after the vault's M4, it runs the one-time M5 cleanup of old donations and delivered notifications, locked chats'
    included.

`ChatPincodeManager` and `ChatPincodeViewController` are not changed for lite. If Chat Lock comes back before the vault,
the update that brings it back gives all of this a guard of its own first (section "Chat Lock", "Bringing it back").
`test_ipa_check_lite.py` fails on the storage, the session and the copy as soon as a lite build compiles them (the
gate's `vault` name and the vault's texts, "Gate names" below). The coordinator's work would not leak a name, it would
just be missing. So `test_lite_secret_vault.py` fails when code a lite build compiles names `ChatPincodeManager` and any
one of these is missing from that code: a `lockedPeersDidChangeNotification` observer that deletes the newly locked
chats' donations, `copyLock`, `runMainAppMigrations`, `reconcileProtectionFlags` or
`prepareBiometricBaselinesIfNeeded`.

**Strings.** In SGLocalizable: `Settings.SecretVault.Title`, `.Desc`, `.Notice`, `.Open`, `.ChangePin`,
`.RevealHint.Title`, `.RevealHint.Text`, `Settings.HideCallsFromRecents` and
`Settings.HideCallsFromRecents.Notice`. The module's own texts (SecretVaultStrings, SecretVaultScreenshotStrings)
leave with the module. **Images:** none. The vault's rows use SF Symbols.

Two keys of another area name the vault: the link screen's intro, `LinkAccount.Intro.Free` ("Your hidden chats and
locked chats stay on this device."), and its unlink confirmation, `LinkAccount.Unlink.Text.Free` ("Your vault, locked
chats, tasks and saved versions are never touched."). Their ru and uz texts call the vault "Хранилище" / "Xazina" and
its chats "скрытые" / "yashirin", which no text of the gate matches. Both are in the lite list as keys of Zenlygram's
server (`LinkAccount.`, counted there). If the account link comes back to a lite build while the vault is out, the link
screen takes lite-neutral keys under `#if SG_LITE` instead of these two (for example `LinkAccount.Intro.Lite` and
`LinkAccount.Unlink.Text.Lite`). Those texts leave out the hidden chats, and the locked chats or tasks too while those
areas are out. `test_lite_secret_vault.py` fails when a lite build would ship either key, or any SGLocalizable value
that names the vault: "vault" in en, "seyf" or "xazina" in uz, "секретн… хранилищ…" in ru.

The vault's analytics names leave with the usage statistics (SGCustomerSyncCore, section "Zenlygram's server"). They
are the screens `vault.unlock`, `vault.chats` and `vault.settings`, the `vault` feature and error domain, and the events
`vault.unlocked`, `vault.chat_added` and `vault.chat_removed` with their payloads and registry rows. SGSecretVault,
ChatLockPromptPresenter and ChatPincodeViewController emit them (no iOS code records `vault.chats`, which is vocabulary
only). If the usage statistics come back to a lite build
before the vault, these cases go under `#if !SG_LITE` first, with `SG_LITE_COPTS` on SGCustomerSyncCore and
SGCustomerSyncCoreTestsLib (neither takes it today); the gate's `vault` name fails until they do.

**Gate names.** The gate searches every Mach-O, bundle path and asset name for the word `vault` (`vault`, `Vault`,
`VAULT`) and for `hideCallsFromRecents` / `HideCallsFromRecents`. So these must be absent from a lite IPA:
`SGSecretVault`, `SecretVaultManager`, `SecretVaultStrings`, `SecretVaultScreenshotStrings`, `SecretVaultBiometric`,
`SecretVaultMuteRecord`, `SGSecretVaultListController`, `sgOpenSecretVault`, the `secretVaultMutedPeerIds` /
`hideCallsFromRecents` settings keys, the analytics names above, and every vault name left inside Chat Lock's code.
The gate also fails on a key under `Settings.SecretVault` or `Settings.HideCallsFromRecents` in any string table. It
fails on the vault's texts in any table value, Info.plist or Mach-O: "Secret Vault" and "Hide Calls from Phone
Recents", "Секретное хранилище" and "Скрывать звонки из «Недавних»", "Maxfiy seyf" and "Qo'ng'iroqlarni Telefon
tarixidan yashirish".

**Tests.** `build-system/Make/tests/test_lite_secret_vault.py` fails when:

- a BUILD names SGSecretVault outside `sg_unless_lite`;
- a source compiled into a lite build imports the module or names one of its public declarations;
- a source that branches on `SG_LITE` is compiled without `SG_LITE_COPTS`;
- code a lite build compiles has Chat Lock (it names `ChatPincodeManager`) but none of it does the coordinator's Chat
  Lock work ("Left inside Chat Lock's code");
- a lite build would ship `LinkAccount.Intro.Free`, `LinkAccount.Unlink.Text.Free` or another SGLocalizable value that
  names the vault.

`SGSettingsCatalogTests` runs in both modes.

**Bringing it back.** Turn the vault entries of the `sg_unless_lite([...])` lists above into plain deps. Drop the
`#if !SG_LITE` lines around the vault code in the files above, and only those: Chat Lock's guards stay until Chat
Lock comes back. Take the keys out of the lite string filter and the names out of the lite gate, and drop the two
leftover checks of `test_lite_secret_vault.py` (`SecretVaultLeftoversTests`): a lite build then ships the vault's
words and runs its coordinator again. The neutral names and the subclass stay as they are, since they are the full
build's code. The vault needs Chat Lock's core (its session lives in SGChatLock, its storage in SGProtectedStore's
store), so it comes back together with Chat Lock or after it.

## Chat Lock

Left out of a lite build: locking a chat (the chat-list long-press "Lock Chat" / "Remove Lock" and the profile's
"Lock Chat" / "Chat Lock…" items), the Chat Lock row and screens of Settings ▸ Zenlygram, every PIN screen and gate,
the preview hiding of a locked chat (chat list, in-app banners, pushes, the widget, Siri), protection recovery, and
the protection store the extensions read.

**Modules.** `Swiftgram/SGChatLock` (ChatLockSession and its vault layer, ChatPincodeManager,
ChatPincodeViewController, ChatLockControllerGate, the prompt presenter, ChatLockThrottle, the privacy shield and
activity monitor, ChatLockedPreviewController, FenixuzChatLockStrings, SGProtectionStrings, ChatLockNotificationStrings)
and `Swiftgram/SGChatLockFlows` (the single flow site with SGChatLockCenterStrings and its copy table) are not built.
Their dependents list them in `sg_unless_lite([...])`: ChatListUI, GalleryUI, HashtagSearchUI, TelegramUI,
AttachmentFileController, ChatMessageNotificationItem, StorageUsageScreen, StoryContainerScreen, PeerInfoScreen,
SGSettingsUI and SGAccountCleanup; GalleryUI, HashtagSearchUI, AttachmentFileController and StorageUsageScreen gained
`SG_LITE_COPTS` for it. The two glue filegroups are not compiled: `//Swiftgram/SGChatLockUI:SGChatLockUI` (into
TelegramUI: the session wiring, the chat's gate and cover, the navigation intercept, the vault's app glue) and
`//Swiftgram/SGChatLockChatListUI:SGChatLockChatListUI` (into ChatListUI: the list gate, the tap preflight, the
protection-recovery notice, the vault list) sit in `sg_unless_lite` in their `sgsrcs`. `ChatPincodeManager` and
`ChatPincodeViewController` are part of SGChatLock, so a lite build does not link them; neither file is changed.
SGSettingsUI's ItemListPeerItem and ItemListPeerActionItem (only the Chat Lock screen and the vault's muted-chats
review use them) are behind `sg_unless_lite` too.

**The protection store.** A lite build links no `Swiftgram/SGProtectedStore`. TelegramUI, SGSettingsUI,
SGSimpleSettings, SGCallRecordingDelivery, TelegramCallsUI, TelegramIntents and the Notification Service, widget and
Siri libraries depend on the module only through `sg_unless_lite`, and SGSimpleSettings' import of it and its call of
the settings migration (`SGSharedDefaultsMigration.runIfNeeded()`, M0 / M6) are `#if !SG_LITE`. Only SGEntitlement and
Lenta's SGFeedAPI name it plainly, and a lite build carries neither. So a lite build has no `SGProtectedStore` class, no
`SGPeerProtection` verdict, no snapshot, no recovery state, no keychain helper (`SGProtectedKeychain`), no settings
migration (`SGSharedDefaultsMigration`, `SGProtectedMigration`, `zg.protect.migrations`) and none of their keychain
services and defaults keys. The module is one of the packages a lite build does not link (`LITE_EXCLUDED_MODULES`, the
area tests' `NEVER_LITE_PACKAGES`). Its own `SG_LITE` branches stay as a second line, for a compile with the define (a
test of a library a lite build leaves out, run with `--zenlygramLite`): `SGProtectedStore.swift`,
`SGProtectionSnapshot.swift` and `SGProtectionRecovery.swift` are whole-file `#if !SG_LITE`, the migration owns
`SGProtectedMigration` and `isAppExtension` (`SGProtectedStore.isAppExtension` forwards to it), and with the define it
moves nothing (section "Deleted & Edited Messages").

**Whole files under `#if !SG_LITE`.** `Swiftgram/SGSettingsUI/Sources/SGChatLockController.swift` (the Chat Lock
screen and the per-chat screen) and the three store files above.

**`#if !SG_LITE` sites.**

- Settings ▸ Zenlygram: the hub's Chat Lock row, the "Restore protection" notice and row (with their stable ids), the
  recovery sheet and the device-authentication alert, the PIN presenter, the `chatLock` / `protectionRecovery` links
  and the Chat Lock fields of `SGEntryInputs`. The catalog drops `chatLock`, `protectionRecovery` and
  `SGSettingsFocus.chatLock` (`SGSettingsCatalogTests.testLiteHasNoChatLock`).
- Chat list: the long-press item, the list gate and tap preflight, the "locked forum is always pushed" rule, the
  long-press preview placeholder, the recovery notice, the lock observer, the row redaction (text, VoiceOver, draft,
  typing, topics, the Archive row's message), the collapsed-community exclusion and the search's content filter.
- Chat: the gate (cover and its hit test, the read-history input, drop, key shortcuts, deferred input, preview
  promotion), the navigation intercept, the session wiring, the music list's gate.
- Profile: the "…" item, the gated pushes (statistics, Recent Actions, members, admins, boosts, Stars revenue,
  appearance and reactions push directly) and the media, Saved Messages and members gating.
- Other surfaces: in-app banners (redaction, tap and expansion routing), the video PiP rules, hashtag search, the
  attachment picker's recent files and music, the storage usage lists, the expanded notification
  (NotificationContentContext) and the call recordings' protection verdict and PIN prompts.
- Extensions and system surfaces: the Notification Service's redaction (verdict, redacted content, media suppression,
  fallback content), the widget's hiding and redaction, Siri's verdicts and its unreadable-state refusal, share-sheet /
  Siri donations (TelegramIntents) and CallKit donations.
- Account cleanup: the last logout's Chat Lock reset and the recovery reset.

Code that both builds keep uses neutral names, and in a lite build it answers "nothing is protected":
`sgRowRedactionText` (ChatListItem), `sgRowIsRedacted` and `PeerEntryData.sgIsRedacted` (ChatListNodeEntries),
`sgPreviewPlaceholderController` (ChatListController), `ChatListSearchFenixScope.contentExemptPeer` and
`excludesContent(_:accountPeerId:exemptPeerId:)`, `sgPushProtected` (PeerInfoScreen), `sgGatedHasSavedMessages`
(PeerInfoData), and the existing `fenixSetupProtectionIfNeeded()`, `sgIntentsHidesPeer` / `sgIntentsProtectsContent`
(Siri) and `sgPrivacyRedaction` (widget). The Notification Service's `SGNotificationProtectionBox` is a private
typealias of `Void` in a lite build, so no type of it is compiled there: its handler's initializer takes it in both
builds, and a lite build passes `()`. A type's name ships in its metadata even when nothing uses the type, so a lite
build declares no protection type (and links none of the store module's).

The Secret Vault commit (967171df7) kept Chat Lock alone in `#if SG_LITE` branches of shared code (the banner tap and
expansion in ApplicationContext and ChatMessageNotificationItem, PeerInfoScreen's gated push, the community gate in
ChatListNodeLocation, and the widget's and Siri's verdicts that hid a chat only while the state was unreadable). With
Chat Lock out those branches are gone: a lite build has neither feature there. The vault's own guards inside code
that is now Chat Lock's alone (the `.vaulted` arms, the quiet delivery) stay as they are.

**Strings.** In SGLocalizable: `Settings.ChatLock`, `Settings.ChatLock.On`, `Settings.ChatLock.Off` (the vault row
reads these two as well), `Settings.ChatLock.Disable.Title`, `.Text` and `.Action`. The modules' own texts
(FenixuzChatLockStrings, SGProtectionStrings, ChatLockNotificationStrings, SGChatLockCenterStrings, the copy table)
leave with the modules. **Images:** none. Chat Lock's own icons are SF Symbols; "Chat/Context Menu/Lock" is Telegram's
asset, which the profile menu uses as well.

Chat Lock's analytics names leave with the usage statistics (SGCustomerSyncCore, section "Zenlygram's server"), which
a lite build does not link at all (`test_lite_server.py`). They are the screens `chat_lock.unlock` and
`chat_lock.settings`, the `chat_lock` feature and error domain, the events `chat_lock.lock_set`, `chat_lock.unlocked`
and `chat_lock.lock_removed` with their payloads and registry rows, and `SGAnalyticsLockMethod`, the lock_set method
(`SGAnalyticsUnlockMethod` is the vault's as well). SGChatLock, SGChatLockFlows and the Chat Lock screen emit them; the
feature and the error domain are vocabulary only (no iOS code records them). If the usage statistics come back to a
lite build before Chat Lock, these go under `#if !SG_LITE` first, with `SG_LITE_COPTS` on SGCustomerSyncCore and
SGCustomerSyncCoreTestsLib (neither takes it today). Until they are, `test_ipa_check_lite.py` fails on the gate's
`chat lock` name (which matches `chat_lock` too) and `test_lite_chat_lock.py` on all of them, `SGAnalyticsLockMethod`
included (`ChatLockLeftoversTests`).

**Gate names.** These must be absent from a lite IPA: `SGChatLock`, `SGChatLockFlows`, `ChatLockSession`,
`ChatPincodeManager`, `ChatPincodeViewController`, `ChatLockControllerGate`, `ChatLockPromptNavigationController`,
`ChatLockThrottle`, `ChatLockedPreviewController`, `FenixuzChatLockStrings`, `SGProtectionStrings`,
`ChatLockNotificationStrings`, `SGChatLockCenterStrings`, `SGPeerProtection`, `SGProtectionSnapshot`,
`SGProtectionRecovery`, `SGVaultCodeShape`, the store module (`SGProtectedStore`, in every symbol of the module, with
`SGProtectedKeychain`, `SGProtectedMigration` and `SGSharedDefaultsMigration`), the store's keychain services
(`uz.zenlygram.protected`, `uz.fenixuz.app.ChatLock`) and defaults keys (every `zg.protect.` key:
`zg.protect.chatLockConfigured`, `zg.protect.vaultConfigured`, `zg.protect.recovery`, the migration's
`zg.protect.migrations`), the `fenixChatLockLockedPeersDidChange` and `FenixSecretVaultChanged` names, the usage
statistics' `chat_lock` names above (the gate's `chat lock` name matches `chatLock`, `ChatLock`, `chatlock`, `CHATLOCK`,
`chat_lock` and `CHAT_LOCK`), and the keys above.

**Tests.** `build-system/Make/tests/test_lite_chat_lock.py` fails when:

- a BUILD names a Chat Lock module or glue filegroup outside `sg_unless_lite`, or the protection store's module
  plainly in a library a lite build may compile (the ones that name it plainly, SGEntitlement and SGFeedAPI, are among
  the packages no lite build compiles, and so is the module's own);
- a source compiled into a lite build (a test of a library it keeps included) imports SGChatLock or SGChatLockFlows,
  names one of their public declarations, a glue function or the Chat Lock screens, or imports SGProtectedStore or
  names one of its public types (the store, its verdicts, its snapshot, its keychain helper, its migration);
- a store file or `SGChatLockController.swift` compiles code with `SG_LITE`, or the migration moves
  `secretVaultEnabled` with it;
- a source compiled into a lite build declares an `SG…Protect…` class, struct, enum, protocol or actor, or the
  Notification Service's lite box is not `Void`;
- a lite build compiles the usage statistics' core and, in it, one of Chat Lock's analytics names
  (`ChatLockLeftoversTests`).

`SGSettingsCatalogTests` runs in both modes; `test_lite_secret_vault.py` checks that every `SG_LITE` branch is
compiled with the define.

**Bringing it back.** Turn the Chat Lock entries of the `sg_unless_lite([...])` lists above (SGChatLock,
SGChatLockFlows, the two filegroups, SGProtectedStore where it was a plain dep, SGSimpleSettings' included,
ItemListPeerItem and ItemListPeerActionItem) into plain values, take SGProtectedStore out of the packages a lite build
does not link with Chat Lock's, drop the `#if !SG_LITE` lines around the Chat Lock code and the store (the code inside
is the full build's, SGSimpleSettings' migration call too) and the `#if SG_LITE` stand-ins of shared code (the
Notification Service's `Void` box), and take the keys out of the lite string filter and the names out of the lite gate
(and out of `test_lite_chat_lock.py`: its protection-type check and `ChatLockLeftoversTests`). If the Secret Vault stays
out, restore the Chat-Lock-only `#if SG_LITE` branches that 967171df7 wrote in the files named above, and keep the
vault's own guards (inside the Chat Lock files too). Then give what the vault left inside Chat Lock's code (section
"Secret Vault", "Left inside Chat Lock's code") a guard of its own:

- Move the coordinator's Chat Lock work out of `SecretVaultTelegramUIIntegration.swift` into Chat Lock's glue, outside
  the vault's `#if !SG_LITE` (for example a `sgChatLockGlueStart(sharedContext)` that `sgChatLockConfigure` calls). That
  work is:
  - the `lockedPeersDidChangeNotification` observer with its donation, delivered-notification and widget cleanup;
  - the per-account watcher that copies a locked basic group's lock to its supergroup;
  - M1 / M3, M2 and the biometric baselines, with their retry;
  - the locked chats' half of the one-time M5 cleanup, which today waits for the vault's M4.

  The vault's parts (M4 with its Archive and pin repairs, the vault's half of M5, the vault effects, the keep-alive)
  stay under the vault's guard. Without the move, a lite build would lock chats whose previews stay in Notification
  Center and in Siri / share-sheet suggestions, unlock a locked group once it is upgraded, and never run the store's
  migrations.
- Put the vault's store, session, prompts and copy under `#if !SG_LITE`, SGProtectionStrings' recovery copy included.
  On the Chat Lock screen that means the `vaultFooter` sentence (its key, its case and its place in
  `lockedChatsFooter`) and the vault-hidden rule. The turn-off footer gets a lite text in en, uz and ru that drops its
  last sentence, "The Secret Vault is not affected." SGChatLockFlows then takes `SG_LITE_COPTS`, and
  `Tests/run-host-tests.sh` gets a lite pass. `ChatPincodeManager` and `ChatPincodeViewController` change only at their
  next security review.

`test_lite_secret_vault.py` and `test_ipa_check_lite.py` fail until both are done. The neutral names stay.

## Deleted & Edited Messages

Left out of a lite build: keeping a copy of a message someone else deletes, recording the earlier versions of an
edited message, the Deleted & Edited Messages page of Settings ▸ Zenlygram and its hub row, the message menu's "Edit
History" item and its page, "Remove All Deleted in This Chat", the 🗑 mark and the VoiceOver announcement of a kept
copy, the "Unavailable" badge and toast of its media, the retention limits (30 days, 5,000 copies per account, 20
versions per message) with their sweeper, and the settings behind all of it. In a lite build a deleted message
disappears and an edit replaces the text, exactly as in Telegram.

**Modules.** `Swiftgram/SGEditedHistory` (EditedMessageHistoryController, EditedHistoryStrings) is not built: TelegramUI,
its only dependent, lists it in `sg_unless_lite([...])`. The rest of the area lives in modules a lite build keeps and
is compiled out there; TelegramCore, Postbox, ChatMessageDateAndStatusNode, ChatMessageItemView,
ChatMessageInteractiveMediaNode and PhotoResources gained `SG_LITE_COPTS` for it. TelegramCore and Postbox take the
define only: no module and nothing UIKit enters them (CLAUDE.md rule 7), and both stay shared with Telegram-Mac.

**Whole files under `#if !SG_LITE`.**

- `submodules/TelegramCore/Sources/State/SGMessageRetention.swift`: the retention engine (the keep policy, the delete
  and validation hooks, the edit capture, the merge seed, the sweepers, the legacy migration, the count and purge
  API).
- `submodules/TelegramCore/Sources/Message/DeletedMessageAttribute.swift` and
  `submodules/TelegramCore/Sources/SyncCore/SyncCore_EditedMessageHistoryAttribute.swift`: the two attributes, the
  retention constants and the two index tags.
- `submodules/Postbox/Sources/SGTimestampBasedMessageAttributesTable.swift`: the index reads of the sweeper.
- `submodules/TelegramUI/Sources/SGKeptDeletedUI.swift`: the chat helpers of a kept copy.

**`#if !SG_LITE` sites.**

- TelegramCore: the attributes' `declareEncodable` (AccountManager), the sweeper start (Account), the delete and
  global-id delete replay and the edit capture (AccountStateManagementUtils: a lite build deletes every id the server
  names), history validation's skip of a kept copy and its keep-on-confirmed-removal (HistoryViewStateValidation), the
  merge seed (SyncCore_StandaloneAccountTransaction) and the kept-copy guards of forwarding (EnqueueMessage), reactions
  and paid reactions (MessageReactions) and deleting (DeleteMessagesInteractively).
- Postbox: `Transaction.sgTimestampBasedAttributeEntries`, `sgTimestampBasedAttributeCount` and
  `sgScanMessageAttributes` with its range read.
- Chat: the message menu's Edit History item and the SGEditedHistory import, "Remove All Deleted in This Chat"
  (ChatInterfaceStateContextMenus), the toast for undownloaded media (ChatController's openMessage), the in-chat search
  cut (ChatControllerUpdateSearch passes the results through), the hidden-copy filter (ChatHistoryEntriesForView), the
  🗑 mark and `sgMessageHasVisibleEditHistory` (StringForMessageTimestampStatus), the VoiceOver line
  (ChatMessageItemView) and the "Unavailable" badge (ChatMessageInteractiveMediaNode).
- Media: the HLS thumbnail path's stop for a kept copy (PhotoResources' `chatMessageVideoDatas`, no playlist fetch).
  The chat media node passes `!message.sgServerCopyGone` into it as a parameter, which the shared check below cannot
  fold away; in a lite build the path fetches as Telegram's does.
- Chat list search: the hidden-copy filter of both result paths (ChatListSearchListPaneNode).
- Notification Service: the keep-deleted bypass of the `deleteMessage` push, which a lite build applies as Telegram
  does.
- Settings ▸ Zenlygram: the hub row, the page (both switches and the notice), the turn-off confirmation and its purge
  (`SGRetentionFeature`, `sgConfirmRetentionDisable`), the switches' handlers and feature toggles, the page's analytics
  screen name, `pendingRetentionDisable`, the `.deletedMessages` / `.editHistory` sections and the description-key
  helpers. The catalog drops `SGSettingsPage.history`, `pageHistory`, both switches, the three focus keys and the page's
  two strings: a lite build has 90 row keys on 10 pages (`SGSettingsCatalogTests.testLiteHasNoDeletedAndEditedMessages`).
- SGSimpleSettings: the keys `showDeletedMessages`, `deletedMessagesRegistry`, `deletedMessagesLastSweep`,
  `editHistoryEnabled`, `editHistoryPurgeBefore` and `keptDeletedPurgeBefore` (with the purchase-only
  `editHistoryCaptureBlocked`), their group defaults, the capture-defaults migration (`migrated_captureDefaultsOnV1`),
  the accessors, the purge requests and the legacy registry.
- SGSharedDefaultsMigration: a lite build has none of the settings M0 and M6 move and does not run it (it links no
  SGProtectedStore, section "Chat Lock"), so the bitmask is left alone and a full build installed over it later runs
  both migrations as on a new device. Compiled with `SG_LITE` all the same, its `runIfNeeded()` moves nothing and M6's
  case of `SGProtectedMigration` (`m6RetentionSettings`) is compiled out, since a case's name ships in the enum's
  metadata.
- Account cleanup: dropping the legacy registry and turning both switches off at the last logout.

**The shared check.** Code both builds compile asks whether the server still has a message before it sends anything
about it or fetches its media (reply, reactions, polls, to-dos, edit, pin, links, threads, forwarding, translation by
id, fetching, streaming, prefetching, sharing). It asks the neutral `Message.sgServerCopyGone` /
`EngineMessage.sgServerCopyGone` (TelegramCore, `Message/SGServerCopy.swift`), which replaced `sgIsKeptDeleted` in both
builds: a full build answers from `DeletedMessageAttribute`, a lite build answers `false`. Both getters are
`@_alwaysEmitIntoClient`, so their body is compiled into each caller rather than called in TelegramCore. Every caller of
a lite build therefore sees the constant `false`, and an optimized lite build drops the callers' kept-copy branches: the
reply, reaction, poll, to-do, edit, pin, link and thread guards, the `.deleteLocally` option, the share and translation
guards, and the fetch, streaming and prefetch stops. A debug build keeps them, dead. Without the attribute, only
cross-module optimization could drop them: a lite build compiled module by module (not whole-module) keeps every branch
and calls TelegramCore's getter. Only public API may appear in the bodies, which still holds in both builds and in
Telegram-Mac. TelegramCore's own checks are `#if !SG_LITE` instead, and so is the one stop that only reads a parameter
(PhotoResources, above).

**A device that ran a full build.** A lite build installed over a full build of the same bundle id does not declare the
two attributes, so Postbox drops them when it reads a message: a copy the full build kept reads as an ordinary message
and its edit history is gone. History validation removes such copies from channels and supergroups as Telegram does;
in other chats they stay until the history is cleared or the app is reinstalled. The index entries of the two
retention tags stay unread in Postbox.

**Strings.** In SGLocalizable: `Settings.Hub.History`, `Settings.DeletedMessages.Header`, `Settings.ShowDeletedMessages`,
`.Desc.Free`, `.Notice`, `.Disable.Title`, `.Disable.Text`, `.Disable.Action`, `Settings.EditHistory`, `.Desc.Free`,
`.Disable.Title`, `.Disable.Text`, `.Disable.Action`, `Settings.Retention.Removed`, `ContextMenu.EditedHistory`,
`ContextMenu.KeptDeleted.RemoveAllInChat`, `.Text`, `Chat.KeptDeleted.VoiceOver`, `.NoDate`,
`Chat.KeptDeleted.MediaUnavailable` and `.Text`. `Settings.ShowDeletedMessages.Desc`, `Settings.EditHistory.Desc` and
`PayWall.EditHistory.*` are purchase-only already. EditedHistoryStrings leaves with its module. **Images:** none. The
rows use SF Symbols; "Chat/Context Menu/Info" and "Chat/Context Menu/Delete" are Telegram's.

**Names in other modules.** The usage statistics name the area (SGCustomerSyncCore). These names are the screens
`edit_history.message` and `edit_history.settings`, the features `edit_history` and `deleted_messages` (`editHistory`
and `deletedMessages` in `SGAnalyticsFeature`), and the event `edit_history.viewed` with its payload, its registry row
and `SGAnalyticsEditHistoryKind`. The edit history page and the settings page emit them. They leave with the usage
statistics, which a lite build does not link at all (section "Zenlygram's server", `test_lite_server.py`). If the usage
statistics come back to a lite build before this area, put these names under `#if !SG_LITE` first, with
`SG_LITE_COPTS` on SGCustomerSyncCore and SGCustomerSyncCoreTestsLib (neither takes it today). Until they are guarded,
`DeletedEditedLeftoversTests` (`test_lite_deleted_edited.py`) and `test_ipa_check_lite.py` fail. The entitlement's names
for the area are purchase-only (`#if SG_PAYMENTS`) and were never in a build that sells nothing. They are
`SGEntitlementCapability.editHistory` (`edithistory`), `SGEntitlementGatedAction.createRetainedHistoryRecord`, the
capture flag's reduction `SGEntitlementRetainedHistoryCapture`, `retainedHistoryCaptureBlockedFlag` with its mirror, and
SGSimpleSettings' `editHistoryCaptureBlocked`. A lite build never sells, so no part of the entitlement that comes back
to it brings them. The payments gate (`PURCHASE_ENGINE_NAMES`) checks their types and the flag's names on every build
that sells nothing, and the lite gate checks the names too. `DeletedEditedLeftoversTests` fails on any line naming the
area that the entitlement compiles without `SG_PAYMENTS`.

**Gate names.** These must be absent from a lite IPA: `SGEditedHistory`, `EditedMessageHistoryController`,
`EditedHistoryStrings`, `DeletedMessageAttribute`, `EditedMessageHistoryAttribute`, `EditedMessageHistoryEntry`,
`SGDeletionReplayContext`, `SGRetentionSweepHelper`, `SGRetentionFeature`, `sgIsKeptDeleted`, `sgRetentionNow`,
`sgKeptDeletedMessageCount`, `sgRemoveKeptDeletedMessages`, `sgEditHistoryMessageCount`, `sgDeleteAllEditHistory`,
`sgMessageHasVisibleEditHistory`, `sgTimestampBasedAttributeEntries`, `sgScanMessageAttributes`, the log tag
`SGRetention`, the settings keys `showDeletedMessages`, `editHistoryEnabled`, `editHistoryPurgeBefore`,
`keptDeletedPurgeBefore`, `deletedMessagesRegistry`, `deletedMessagesLastSweep` and `migrated_captureDefaultsOnV1`, the
migration case `m6RetentionSettings`, the names in other modules above (the usage statistics' `edit_history.*`,
`edit_history`, `deleted_messages` and `SGAnalyticsEditHistoryKind`; the entitlement's `edithistory`,
`createRetainedHistoryRecord`, `SGEntitlementRetainedHistoryCapture` and `retainedHistoryCaptureBlockedFlag`), and the
keys above. The gate's `edit history` name matches `editHistory`, `EditHistory`, `edithistory`, `edit_history`,
`EDIT_HISTORY` and `EditedHistory`. It does not search for `deletedMessages`, Telegram's own name of a Postbox view.

The neutral `sgServerCopyGone` stays, and the gate does not search for it. Callers both builds compile still name it,
a debug build calls its emitted copy, and TelegramCore keeps a descriptor of each property, a symbol named after it, in
every build. What its `false` removes from an optimized lite build is the callers' kept-copy branches (section "The
shared check").

**Tests.** `build-system/Make/tests/test_lite_deleted_edited.py` fails when:

- a BUILD names SGEditedHistory outside `sg_unless_lite`, or TelegramCore, its retention test library or Postbox lacks
  the define (or takes a module for the area);
- a source compiled into a lite build imports SGEditedHistory, or names the retention engine, the chat helpers of a
  kept copy or of the edit history, the settings behind them, the page, or one of the area's string keys;
- a whole file above compiles code in a lite build, the shared check reads an attribute there, a source still names
  `sgIsKeptDeleted`, or the lite settings migration moves anything or has M6's case;
- a getter of the shared check is not `@_alwaysEmitIntoClient`, or PhotoResources compiles its kept-copy stop in a lite
  build or lacks the define;
- a lite build compiles the usage statistics' core and, in it, one of the area's analytics names, or the entitlement
  names the area in a line it compiles without `SG_PAYMENTS` (`DeletedEditedLeftoversTests`).

`test_ipa_check_lite.py` fails each of the names in other modules and the M6 case on the area's line, and finds none of
them in lite code. `SGSettingsCatalogTests` runs in both modes. `//submodules/TelegramCore:SGRetainedHistoryCaptureTests`
runs the retention suite in a full build and `SGRetainedHistoryLiteTests` (no retention setting exists, no message is a
kept copy) in a lite one.

**Bringing it back.** Turn TelegramUI's `sg_unless_lite([...])` entry for SGEditedHistory into a plain dep and drop the
area's `#if !SG_LITE` lines in the files above, with the `#if SG_LITE` branches that stand in for them (the replay's
`let ids = sgAllIds`, EnqueueMessage's and MessageReactions' plain lines, the search pass-through and
`sgServerCopyGone`'s `return false`). That includes PhotoResources' stop and the M6 case. Take the keys out of the
lite string filter and the names out of the lite gate (and out of `test_lite_deleted_edited.py`, its
`DeletedEditedLeftoversTests` included). The neutral `sgServerCopyGone` stays, and so does its `@_alwaysEmitIntoClient`
(a full build only compiles the short attribute loop into its callers). Both features are on by default in a full build
(`migrated_captureDefaultsOnV1`) and keep messages other people deleted: the review notes, the store listing and the
privacy policy say so, and how to turn them off, before the build is submitted. The kept copies and versions never
leave the device (the area's analytics events belong to the usage statistics and come back with them).

## Call Recording

Left out of a lite build: the Record button of a 1:1 call and its consent prompt, every recording indicator (the
"Recording this call" notice and the REC badge of the call screen, the Picture-in-Picture marker, the red dot of the
minimised call bar, the "● REC" CallKit caller name and the VoiceOver announcements), the "tell the other party"
message and its tone, the recorder and the shared audio device's tap, the recordings on the device, sending them to
Saved Messages (with TelegramCore's gate on uploading a recording), the Call Recording page of Settings ▸ Zenlygram
with its hub row, its two switches and the recordings list, and the settings behind all of it. A lite build's calls are
Telegram's calls, and its microphone purpose string does not name call recordings.

**Modules.** `Swiftgram/SGCallRecording` (the recorder, store, player, consent flow, account ledger and its
`SGCallRecordingObjC` writer) and `Swiftgram/SGCallRecordingDelivery` (the Saved Messages delivery and its
`SGCallRecordingDeliveryCore`) are not built. Their dependents list them in `sg_unless_lite([...])`: TelegramCallsUI,
TelegramUI (for AppDelegate and SGDBReset's Reset All), SGSettingsUI and SGAccountCleanup. Two more deps moved into
those lists because only the area used them there: TelegramCallsUI's SGSimpleSettings and SGStrings (the recorder's
settings and strings; the Secret Vault's "Hide Calls from Phone Recents" hook, also out of lite, read SGSimpleSettings)
and SGSettingsUI's TelegramCallsUI (the recordings list's CallKit check). A lite TelegramCallsUI imports no Zenlygram
module but SGAppGroupIdentifier. CallScreen, TelegramVoip and TgVoipWebrtc gained `SG_LITE_COPTS` for the area
(TgVoipWebrtc is an `objc_library`: there it is a C define, `#ifndef SG_LITE`); AccountContext, TelegramCallsUI,
TelegramCore, TelegramUI, SGSettingsUI, SGSettingsCatalog, SGSimpleSettings and SGAccountCleanup had it already.

**Whole files under `#if !SG_LITE`.**

- `Swiftgram/SGSettingsUI/Sources/SGCallRecordingsController.swift`: the recordings list. The Chat Lock guards inside
  it stay for the day call recording comes back before Chat Lock.
- `submodules/TelegramUI/Components/Calls/CallScreen/Sources/Components/SGRecordingBadgeView.swift`: the REC badge.
- `submodules/TelegramCore/Sources/PendingMessages/OutgoingLocalFileUploadGate.swift`: the gate on uploading a file
  from the recordings directory.

**`#if !SG_LITE` sites.**

- The call protocol (AccountContext `PresentationCallManager.swift`): `SGCallRecordingOutcome` and the recording
  members of `PresentationCall` (`isRecording`, `isRecordingValue`, `canStartRecording`, `callRecordingRequiresCallKit`,
  `callRecordingOutcome`, `startRecording()`, `stopRecording()`).
- The call (`PresentationCall.swift`): the recorder session, its outcome alerts (`sgCallRecordingOutcomeText`, the
  main-window fallback), the peer lookup for a recording's title, the stops on conference upgrade, hang-up, termination
  and deinit, the mute forwarding, the "tell the other party" message with its tone, the hand-off to Saved Messages
  and the CallKit marker. Its `SGStrings` and `PresentationDataUtils` imports went with them: the lite code is Telegram's.
- The call screen (`CallControllerNodeV2.swift`, `CallController.swift`, `LegacyCallControllerNode.swift`): the Record
  button's action, the consent prompt, the iOS Call Integration explanation, the problem alerts, the VoiceOver
  announcements and `presentInCallWindow` (the protocol requirement and both conformances). `PrivateCallScreen.State`'s
  five recording fields are properties the caller sets after creating the state (`init` takes the upstream parameters
  in both builds), and with them the Record button, the notice, the badge under the timer, the weak-signal pill's
  placement below it and the Picture-in-Picture marker (`PrivateCallPictureInPictureView`). `ButtonGroupView` drops the
  `.record` button and its two drawn glyphs.
- The minimised call bar (`CallStatusBarNode.swift`): the red dot and its VoiceOver label. A lite build subscribes to
  the call's peer, state and mute alone, as Telegram does (an `#if SG_LITE` branch).
- CallKit (`CallKitIntegration.swift`): `updateCallRecordingIndicator` and the caller-name bookkeeping behind it
  (`sgReportedCallerNames`, `sgRecordingMarkedCalls`, the name put back before a call ends).
- The audio tap: `OngoingCallContext.AudioDevice.addAudioTap` (TelegramVoip) and, under `#ifndef SG_LITE`,
  `SharedCallAudioDevice -addAudioTap:`, `SGCallAudioTapDirection` / `SGCallAudioTapBlock` and
  `WrappedAudioDeviceModuleIOS`'s recording sink in both directions (TgVoipWebrtc
  `OngoingCallThreadLocalContext.h` / `.mm`). The Swift importer of a lite TelegramVoip may still see the header's
  declarations (it does not take the target's copts); nothing calls them, and the implementation is not compiled.
- Uploads (TelegramCore): `messageContentToUpload` uploads every message as Telegram does (an `#if SG_LITE` branch
  calls `messageContentToUploadUnchecked`), and `TelegramEngine.Messages.messageId(peerId:globallyUniqueId:)`, the
  delivery's lookup, is not compiled.
- App start (AppDelegate): the gate's decider and the delivery's start. Reset All (SGDBReset): the recordings wipe.
  Logout (SGAccountCleanup): the recordings, the queued sends and the recording consent of a removed account or the
  last one, with their retry observers.
- Settings ▸ Zenlygram: the hub's Call Recording row (and its stable-id reservation), the Call Recording page (both
  switches and the notice), the recordings list link, the `.callRecording` section and the `callRecordingVisible`
  input. The catalog drops `SGSettingsPage.callRecording`, `pageCallRecording`, `callRecordings`, both switches, the two
  focus keys and the page's title: a lite build has 86 row keys on 9 pages, all of them group pages
  (`SGSettingsCatalogTests.testLiteHasNoCallRecording`). SGSimpleSettings drops `callRecordingConsentAccepted`,
  `callRecordingNotifyOtherParty` and `callRecordingSendToSavedMessages` with their defaults.

Code both builds keep is neutral and names no recording: `ButtonGroupView`'s derived button spacing (a row of four
buttons keeps 36 pt) and its drawn-glyph notices (`Notice.iconImage`), the VoiceOver labels of the call buttons
(`ContentOverlayButton`) and of the notices (`NoticeView`), and `messageContentToUploadUnchecked`.

**The microphone purpose string.** iOS shows it in the permission prompt, so a lite build's must not promise call
recordings. Three places carry it, and each has a lite variant selected by the flag (Telegram/BUILD):

- the Info.plist value: the `MicrophoneUsageInfoPlist` fragment, merged into every app that merges
  `TelegramInfoPlist` (which no longer has the key): "Zenlygram uses your microphone for calls, voice messages and videos
  with sound." in a lite build;
- the localized values: `InfoPlistStringResources` takes `LiteInfoPlistStrings_<lang>` in a lite build, each the
  language's `InfoPlist.strings` with only `NSMicrophoneUsageDescription` replaced;
- the en table's mirror `InfoPlist.NSMicrophoneUsageDescription`: `LiteLocalizable_en.strings`, bundled
  (`AppStringResources`) and compiled into PresentationStrings (`GeneratedPresentationStrings`) in a lite build.

`scripts/lite-purpose-strings.py` makes the copies and holds the lite text of every language (`LITE_MICROPHONE_USAGE`:
the full text without the call recordings); a build fails on a language it lacks, so a new `InfoPlist.strings`
language needs its lite text there first. Each text names calls once, as calls you make (a verb), and never inside a
list that the word for recording governs: Korean "통화, 음성 메시지와 … 비디오의 녹음" reads as recording the calls too. A
new or changed text needs its phrase in the test's `LITE_CALL_PHRASES`. The full build's texts are unchanged.

**A device that ran a full build.** A lite build installed over a full build of the same bundle id does not know the
recordings: they stay in the app's container (`Library/Application Support/zenlygram-call-recordings`, excluded from
backups), unlisted and untouched, and neither Reset All nor a logout removes them there; a full build installed later
lists them again. A recording still queued for Saved Messages is uploaded by Telegram's pending-message manager without
the gate (the delivery that would have confirmed it is not running). The three settings keys stay in the defaults,
unread.

**Strings.** In SGLocalizable: `Settings.Hub.CallRecording`, `Settings.CallRecording.Notify`, `.Notify.Desc`, `.Notice`,
`.SendToSaved`, `.SendToSaved.Desc`, and the 62 keys of the `CallRecording.` namespace (68 keys, none purchase-only).
The area's analytics names (`calls.recordings`, the `call_recording` feature, SGCustomerSyncCore) leave with the usage
statistics. **Images:** none. The Record glyph and the notice glyph are drawn in code (`ButtonGroupView`), the rows use
SF Symbols ("waveform", "bell.badge", "bookmark") and the notice tone is generated (`sgCallRecordingNoticeToneData`).

**Gate names.** These must be absent from a lite IPA: `SGCallRecording`, `SGCallRecordingDelivery`,
`SGCallRecordingDeliveryCore`, `SGCallRecordingObjC`, `SGOggFileDataItem`, `SGCallRecordingSession`,
`SGCallRecordingStore`, `SGCallRecordingPlayer`, `SGCallRecordingGate`, `SGCallRecordingOutcome`,
`SGRecordingBadgeView`, `OutgoingLocalFileUploadGate`, `addAudioTap`, `setRecordingSink`, `updateCallRecordingIndicator`,
`sgCallRecordingsController`, the directory name `zenlygram-call-recordings`, the settings keys
`callRecordingConsentAccepted`, `callRecordingNotifyOtherParty` and `callRecordingSendToSavedMessages`, the keys above,
and the full build's microphone texts ("call recordings you choose to start", "record calls when you choose to start
recording").

**Tests.** `build-system/Make/tests/test_lite_call_recording.py` fails when:

- a BUILD names a recording module outside `sg_unless_lite`, or a library imports in a lite source a module it lists
  only in `sg_unless_lite` (TelegramCallsUI, TelegramUI with SGDBReset, SGSettingsUI, SGAccountCleanup);
- a source compiled into a lite build imports a recording module or names one of their public declarations, the
  area's names in the modules a lite build keeps, or one of its string keys (SGCustomerSync, which holds the area's
  analytics names, is not part of a lite build since the server areas left);
- the call's files compile `startRecording` / `stopRecording` in a lite build, a whole file above compiles code there,
  CallScreen, TelegramVoip or TgVoipWebrtc lacks the define, or the Objective-C++ tap is compiled with `SG_LITE`;
- an `InfoPlist.strings` language has no lite text, a lite copy changes more than the microphone line, the English
  lite texts name a recording of calls, a lite text of any language names calls other than once through its "make
  calls" phrase (`LITE_CALL_PHRASES`), the main Info.plist fragment keeps the key, an app merges `TelegramInfoPlist`
  without `MicrophoneUsageInfoPlist`, or a lite build would bundle the full tables.

`SGSettingsCatalogTests` runs in both modes. `SGCallRecordingTests` and `SGCallRecordingDeliveryTests` run in a full
build only: their modules are not part of a lite build, and the delivery suite drives TelegramCore's upload gate.

**Bringing it back.** Turn the recording entries of the four `sg_unless_lite([...])` lists into plain deps (with
TelegramCallsUI's SGSimpleSettings and SGStrings and SGSettingsUI's TelegramCallsUI), drop the area's `#if !SG_LITE` /
`#ifndef SG_LITE` lines in the files above together with the `#if SG_LITE` branches that stand in for them
(CallStatusBarNode's subscription and title, PrivateCallScreen's weak-signal placement, PendingMessageUploadedContent's
direct upload), and remove CallScreen's, TelegramVoip's and TgVoipWebrtc's `SG_LITE_COPTS` if nothing else branches
there. For the purpose string drop the lite branch of `MicrophoneUsageInfoPlist`, the `LiteInfoPlistStrings_*` and
`LiteLocalizable_en.strings` genrules with their selects, and `scripts/lite-purpose-strings.py`. Take the keys out of the
lite string filter and the names out of the lite gate. The Chat Lock guards inside the recordings list and
SGCallRecordingDelivery stay as they are while Chat Lock is out (no recording is protected then). On the store side the
review notes show the Record button with its one-time consent and its indicators (Guideline 2.5.14), and the App
Privacy label and the privacy policy cover the opt-in upload to Saved Messages, before the build is submitted.

## Tasks

Left out of a lite build: the Tasks tab of the tab bar and the Tab Bar page's "Show Tasks Tab" switch, the Tasks row of
Settings ▸ Zenlygram (MAIN FEATURES) and every Tasks screen (the board, the lists, the task editor and its deadline
picker, the calendar, Cloud Tasks with its import, issues and invitations, the legacy assignee sheet), the task database
on the device, the Cloud Tasks sync (its coordinator, repository, store, realtime connection, migration, invitation
pacer and answers), the Tasks notice of the logout confirmation and the cleanup of task data at logout. A lite build's
tab bar is Telegram's: Contacts, Calls, Chats and Settings.

**Modules.** `Swiftgram/SGTasks` (the whole area: `TasksTabController` and the board, `TodoStorage` / `TodoDatabase`,
the Cloud Tasks repository, store, sync coordinator, realtime client, migration and import, the invitations, the
consent entry, `SGTasksL10n`) is not built. Its dependents list it in `sg_unless_lite([...])`: TelegramUI (the tab and
the start of the sync), SettingsUI (the logout notice), SGSettingsUI (the Tasks row), SGAccountCleanup (the cleanup)
and SGCustomerSync (its Tasks hooks). SGCustomerSync gained `SG_LITE_COPTS` for it, with its app tests, and so did
TelegramUIPreferences, with its tests. SGProUI names SGTasks plainly: it is a purchase module, which a lite build never
links.

**`#if !SG_LITE` sites.**

- The tab (TelegramUIPreferences): `RootTab.tasks`, `CallListSettings.showTasksTab` with its decoding, encoding,
  equality and `withUpdatedShowTasksTab`, and `visibleRootTabs(showContactsTab:showCallsTab:showTasksTab:)`. A lite
  build has `visibleRootTabs(showContactsTab:showCallsTab:)` and `CallListSettings(showContactsTab:showTab:)` instead
  (`#if SG_LITE` branches, with `defaultSettings`' own).
- The root (TelegramUI): `TelegramRootController`'s Tasks controller, its `.tasks` arms and the SGTasks import, and
  AppDelegate's start of `SGTasksSyncCoordinator`.
- Settings ▸ Zenlygram (SGSettingsUI): the hub's Tasks row (its link, its NEW badge, the push of the Tasks screen) and
  the Tab Bar page's Show Tasks Tab switch with its handler. Tasks was the last row of the hub's MAIN FEATURES block in
  a lite build, so the block goes too: its header and its section (`SGControllerSection.hubFeatures`). The catalog drops
  `tasks`, `showTasksTab`, their focus keys, the switch's edited text and the block's header key
  (`SGSettingsCatalogTests.testLiteHasNoTasks`): Tasks left a lite build 84 row keys on 9 pages, 82 since the server
  rows left too (section "Zenlygram's server").
- The logout confirmation (SettingsUI, `LogoutOptionsController`): the Cloud Tasks notice. A lite build shows
  Telegram's text alone.
- Account cleanup (SGAccountCleanup): the launch reconciliation and the per-account purge of the cloud tasks, and the
  last logout's wipe of the task database, the cloud stores and the `sgtasks.*` markers.
- The customer-data module (SGCustomerSync): the Tasks consent hooks (`installTasksConsentEntry`,
  `tasksPromptIfUndecided`; only the first open of Tasks armed the first consent prompt, so nothing arms it in a lite
  build), the withdraw confirmation's unsent Tasks changes and the coordinator's Tasks retire / erase effects (one no-op
  arm in a lite build keeps the switch over the core's effects exhaustive). The unsent changes are compiled out, not set
  to 0: `SGCustomerAlert.withdrawConfirmation` (the views, `SGCustomerSyncComponents.swift`) has no `unsentChanges`
  parameter in a lite build, so neither the count, its lines nor their four keys, and the app's flow
  (`SGCustomerFlows.confirmWithdrawal`) reads no Tasks count there. The views are compiled into the test-only preview
  too, so its library (`SGCustomerSyncViewsPreviewLib`, with the scenarios) takes the define as well, and so do its UI
  tests (`SGCustomerSyncPreviewUITestsLib`), which expect no unsent line in a lite build.

Code both builds keep is neutral: `TelegramRootController.addRootControllers(hidePhoneInSettings:tabSettings:)` and
`updateRootControllers(tabSettings:)` take the stored `CallListSettings` (they took a Tasks flag of their own next to
Contacts and Calls), `AuthorizedApplicationContext` keeps that value (`tabSettings`) and rebuilds the tab bar when its
`visibleRootTabs` change, and AppDelegate passes the settings it read.

**Entry points.** Tasks has no deep link of its own: `tg://sg/settings?row=tasks` and `?row=showTasksTab` name catalog
keys a lite build does not have, so they land on the plain hub. No chat menu item opens Tasks. The invitations are
SGTasks' own (the Cloud Tasks inbox, the invitation pacer and answers) and leave with it.

**Left to the server areas.** The parts of Tasks that live in the modules talking to Zenlygram's server leave a lite
build with those areas, not with this one:

- SGEntitlement: the Tasks wire, transport, realtime socket and errors (`SGEntitlementTasks.swift`, `SGTasksWire*`,
  `SGTasksTransport` with its `X-Tasks-Wire` header, `SGTasksRealtime*`, `SGTasksError`, `SGTasksShippedWire`;
  `SGTasksCreationProof` is purchase-only already) and the entitlement's `tasks` capability;
- SGConfig: `tasks_wire` (`SGConfig.tasksWire`, `BuildConfiguration.py`), which a lite SGConfig does not declare and
  Make.py does not embed;
- SGCustomerSyncCore: the coordinator core's `tasksRetire` / `tasksErased` effects, the clearance
  `SGCustomerDataGate.Clearance.tasksSync`, the consent scope `SGConsentScope.tasksSync` (`tasks_sync`) and the usage
  statistics' Tasks names: the screens `tasks.board`, `tasks.lists`, `tasks.task_editor`, `tasks.calendar`,
  `tasks.unsent_changes`, `tasks.invitations` and `tasks.archive`; the features `tasks`, `tasks_cloud` and
  `tasks_calendar`; the error domains `tasks_sync` and `tasks_migration`; the registry enum `tasks_scope` and the enums
  `SGAnalyticsTasksScope`, `SGAnalyticsTasksSharedAction`, `SGAnalyticsTasksMigrationPhase` and
  `SGAnalyticsTasksSyncIssueKind`; the events `tasks.task_created`, `tasks.task_completed`, `tasks.task_deleted`,
  `tasks.list_created`, `tasks.list_deleted`, `tasks.shared`, `tasks.migration` and `tasks.sync_issue` with their
  registry rules; and `SGAnalytics.tasksSyncIssue`;
- the consent, link, entitlement and account-deletion texts that mention tasks (`Consent.*`, `DataConsent.*` with the
  withdrawal's four unsent-changes keys, `LinkAccount.*`, `Entitlement.Message.*`, `AccountDelete.Deleted`). The
  `PayWall.Tasks.*` texts are purchase-only already.

They are all gone since those areas left a lite build too (section "Zenlygram's server"): the modules are not built, a
lite build embeds no `tasks_wire`, and the gate's server line matches them (below, "Gate names"). A server module that
comes back to a lite build before Tasks brings its Tasks names back with it, as dormant code, unless it compiles them
out: the module takes `SG_LITE_COPTS` and puts them under `#if !SG_LITE` (SGCustomerSyncCore's two effects with them,
so the coordinator's no-op arm goes), and the names join the Tasks line of the gate.

**The privacy manifests.** Other User Content (`NSPrivacyCollectedDataTypeOtherUserContent`, linked, App Functionality)
is on the full label for Cloud Tasks alone: the names and descriptions of lists and tasks, deadlines, priorities, order,
completion and the Telegram IDs of invitees and assignees (`appstore/CHECKLIST.md`, "App Privacy"). The full manifests
(`Telegram/Telegram-iOS/PrivacyInfo.xcprivacy`, `Telegram/ExtensionPrivacy/TelegramUI/PrivacyInfo.xcprivacy`) declare
it and `APP_PRIVACY_LABEL` requires it. A lite build bundles the lite manifests (section "Zenlygram's server", "The
privacy manifests"), which do not declare it, and `APP_PRIVACY_LABEL_LITE` has no such type.

**A device that ran a full build.** A lite build installed over a full build of the same bundle id ignores the stored
`showTasksTab` key and does not write it back: a hidden Tasks tab is forgotten once the lite build stores its tab
settings, and a full build installed later shows the tab again (its default). The task database
(`Documents/fenixuz_todo.sqlite`), the Cloud Tasks stores (`Application Support/zenlygram-tasks-cloud*`) and the
`sgtasks.*` defaults stay on the device, unread and untouched: neither a logout nor the last logout removes them in a
lite build, and a full build installed later finds them again.

**Strings.** In SGLocalizable: `Settings.Tasks`, `Settings.Tabs.ShowTasks`, `Settings.Tabs.ShowTasks.Desc` and
`Tasks.Cloud.LogoutNotice` (the `Tasks.` namespace), and the hub's `Settings.Hub.Features.Header` (MAIN FEATURES has no
row left in a lite build). The module's own texts (`SGTasksL10n`, en / uz / ru in code) leave with it. The customer-data
module holds four Tasks texts of its own, the withdraw confirmation's `DataConsent.Withdraw.Confirm.Unsent.One`, `.Few`,
`.Many` and `DataConsent.Withdraw.Confirm.UnsentUnknown`: they leave with SGCustomerSync and count among the server's
`DataConsent.` keys (section "Zenlygram's server"), and since the lines that read them are compiled out, `list --lite`
keeps them out of a lite build's tables even if SGCustomerSync comes back before Tasks. **Images:** none. The rows use
the SF Symbol "checklist"; the tab's icon is Telegram's "Chat/Context Menu/FormatChecklist", which the formatting menu
uses as well.

**Gate names.** These must be absent from a lite IPA (the Tasks line of `LITE_EXCLUDED_AREAS`): the module `SGTasks` and
every name with its prefix, in each case code writes it (`SGTasksSyncCoordinator`, `SGTasksCloudRepository`,
`SGTasksCloudStore`, `SGTasksConsentEntry`, `SGTasksLocalMarkers`, `SGTasksInvitationPacer`, `SGTasksInviteAnswers`,
`SGTasksL10n`, `sgTasksLogoutNotice`, the defaults prefix `sgtasks.`, and SGEntitlement's `SGTasksWire*`,
`SGTasksTransport`, `SGTasksRealtime*` and `SGTasksError`, which left with the entitlement), `TasksTabController` /
`tasksTabController`, the task database (`TodoStorage`, `TodoDatabase`, `fenixuz_todo.sqlite`, its queue
`uz.fenixuz.todo`), the tab's setting and the hooks (`showTasksTab`, `withUpdatedShowTasksTab`,
`installTasksConsentEntry`, `tasksPromptIfUndecided`), the Cloud Tasks stores and queues (`zenlygram-tasks-…`,
`uz.zenlygram.tasks.`), the keys above under their roots (`Tasks`, `Settings.Tasks`, `Settings.Tabs.ShowTasks`,
`Settings.Hub.Features`) and the switch's "Show Tasks Tab" and the logout notice's "Unsent changes to your tasks" in en,
ru and uz. The Tasks names of the server modules (above, "Left to the server areas") are not on this line: while those
modules stay out of a lite build, the server line matches the modules themselves (`customer sync`, `SGAnalytics`,
`SGConsent`, `SGEntitlement`) and the `Consent` / `DataConsent` roots, and `LITE_SERVER_CONFIG_KEYS` holds `tasks_wire`.
They join this line when a server module comes back before Tasks.

**Tests.** `build-system/Make/tests/test_lite_tasks.py` fails when:

- a BUILD names SGTasks outside `sg_unless_lite` (the purchase module SGProUI aside), or a library imports in a lite
  source a module it lists only in `sg_unless_lite` (TelegramUI, SettingsUI, SGSettingsUI, SGAccountCleanup,
  SGCustomerSync);
- a source compiled into a lite build imports SGTasks, names one of its public declarations, `showTasksTab`, the Tasks
  controller or the consent hooks, or one of the area's string keys (the server modules, which hold the Tasks wire, are
  not part of a lite build since the server areas left);
- the tab files or the settings compile a Tasks case, row key or switch, or the empty MAIN FEATURES block, in a lite
  build, the customer-data coordinator loses its lite arm, or the root controller takes a Tasks flag of its own again;
- the views, the app's flow, the preview's scenarios or its UI tests compile the withdraw confirmation's unsent Tasks
  changes (the parameter, the count or the four keys) in a lite build, or a full build loses them;
- a lite manifest declares Other User Content, or a full one no longer does;
- TelegramUIPreferences, SGCustomerSync (with the views' preview and its UI tests) or SGSettingsCatalog (or their test
  libraries) lacks the define.

`SGSettingsCatalogTests` and `TelegramUIPreferencesTests` run in both modes; the Tasks hooks' suite of
`SGCustomerSyncAppTests` (`SGTasksConsentEntryTests`) runs in a full build only, and so do the preview's UI tests
(`SGCustomerSyncPreviewTests`), like every suite of the server modules, though they compile in both modes and expect the
withdraw confirmation of their build. The shared reader of `test_lite_secret_vault.py` resolves a comprehension-bound
`srcs` (SGCustomerSync declares its library in one), so its define check covers SGCustomerSync's sources too.

**Bringing it back.** Turn the five `sg_unless_lite([...])` entries for SGTasks (TelegramUI, SettingsUI, SGSettingsUI,
SGAccountCleanup, SGCustomerSync) into plain deps and drop the area's `#if !SG_LITE` lines in the files above (the MAIN
FEATURES block's too, unless another feature row brings it back first), together with the `#if SG_LITE` branches that
stand in for them (the two-argument `visibleRootTabs` and `CallListSettings` init with `defaultSettings`' branch, the
logout text's `let`, the lite `withdrawConfirmation(lang:isLinked:…)` of the views with the lite calls of the app's flow
and the preview's scenarios, and the coordinator's no-op arm). Take the keys out of the lite string filter and the names
out of the lite gate. The neutral `tabSettings` API stays. SGTasks depends on SGEntitlement (the Tasks wire and the
linked session), SGLinkAccount, SGBindAttest and SGCustomerSyncCore, so it comes back with the server areas or after
them; until it does, the server modules that come back keep their Tasks names compiled out ("Left to the server areas").
Other User Content comes back with Tasks: server areas that come back first keep a lite build's own manifests and
`APP_PRIVACY_LABEL_LITE`, as the full label without that type (section "Zenlygram's server", "Bringing it back"), and
Tasks adds it back, after which the lite manifests, their selects and `APP_PRIVACY_LABEL_LITE` go. On the store side the
review notes show the Tasks tab and its Settings row, and, since Cloud Tasks sync through Zenlygram's server with the
data consent, the App Privacy label (Other User Content) and the privacy policy cover synced tasks before the build is
submitted.

## Zenlygram's server

Left out of a lite build: everything that sends a request to Zenlygram's own server (sg_config `api_url`) and every
screen that exists only for it. That is the data consent (the consent wall and its prompt, the consent store, the
profile sync, the bundled consent texts), the ACCOUNT & DATA block of Settings ▸ Zenlygram (the Telegram Account row
with its link screen, the silent Mini App attestation and the link bot; the Data & Consent row with the consent status
and text, My data, the withdrawal and the deletion of one's Zenlygram data), the entitlement and its session (bind,
rotation, logout and revoke, the device identity, the policy fetches), the usage statistics (screen views, feature use
and toggles, sessions, the event queue and its upload) and the app-update policy (the signed policy fetch, the "Update
required" block, the "Update available" reminder and the debug QA override). A lite build's Settings ▸ Zenlygram is the
MORE SETTINGS block and the Privacy Policy row. A lite build makes no request to Zenlygram's server, so it collects no
data for Zenlygram.

**Modules.** These are not built: `Swiftgram/SGCustomerSync` (the app-side module, its core `SGCustomerSyncCore` and the
consent texts bundle `SGCustomerSyncResources`, which is the module's `data`), `Swiftgram/SGEntitlement`,
`Swiftgram/SGEntitlementUI`, `Swiftgram/SGLinkAccount`, `Swiftgram/SGBindAttest` and `Swiftgram/SGAppUpdate`
(`SGAppUpdateUI`). The lite-kept dependents list them in `sg_unless_lite([...])`:

- TelegramUI: SGEntitlement, SGBindAttest, SGLinkAccount, SGCustomerSync and SGAppUpdateUI;
- SGSettingsUI: SGEntitlement, SGEntitlementUI, SGLinkAccount, SGBindAttest, SGCustomerSync and SGCustomerSyncCore;
- SGAccountCleanup and NotificationServiceExtensionLib: SGEntitlement;
- SGDebugUI: SGEntitlement and SGAppUpdateUI;
- SGGTranslate and SGRoundVideoFromGallery: SGCustomerSyncCore;
- ChatListUI: SGEntitlementUI, which was already in the vault's list.

SGDebugUI, SGGTranslate, SGRoundVideoFromGallery and SGConfig (with its tests) gained `SG_LITE_COPTS`. The modules no
lite build reaches (the other excluded areas, the purchase modules, Lenta) still name these modules plainly. Since
SGCustomerSync is out, its Tasks guards (section "Tasks") no longer matter in a lite build. They stay for the day the
customer-data module comes back before Tasks.

**SGConfig.** In a lite build, `SGConfig` (`#if SG_LITE` in `Swiftgram/SGConfig/Sources/File.swift`) declares and
decodes `privacy_policy_url` alone. It has no `api_url`, pinned keys, public policy, consent mode or operator, Tasks
wire or link bot, so no code of a lite build reads them. SGSettingsUI links SGConfig in a lite build only
(`sg_lite_only`). Make.py embeds `privacy_policy_url` alone into a lite build (`BuildConfiguration.sg_config_for_build`
with `lite=True`, `LITE_SG_CONFIG_KEYS`; `build-system/Make/tests/test_lite_configuration.py`), so the binary carries
neither the server's address nor the link bot, the entitlement keys or the consent operator; `ipa_check.py --lite` fails
on any other key, and its consent-mode line wants none embedded. `SGConfigTests` runs `SGConfigLiteTests` in a lite build
and the decoding suites in a full one.

**`#if !SG_LITE` sites.**

- App launch (AppDelegate): the entitlement's configuration and its prewarm; the app-update presenter's configuration
  with `sgAppUpdateSharedContext`, its block over the login root, `rootDidAppear` and the four `noteExternalActivation`
  calls; the start of the customer-data pipeline. The push token and the silent refresh push were purchase-only already.
- Each account root (ApplicationContext): the consent wall and the update block (`attachRoot` and the overlay hooks of
  both roots). In a lite build `wallsReady` is `.single(true)`, so the root is ready when its tabs are, as in Telegram.
  `dropsRootActions` is false there, so deep links, notification taps and shortcuts are never dropped.
- SharedAccountContext: the entitlement's accounts wire and its disposable, and the imports of the link modules (only
  purchase code used them). The call-screen placement helper is `sgShowCallScreenAboveBarriers` in both builds (it was
  `sgShowCallScreenAboveConsentWall`), and it is always false in a lite build. The two call branches that exist only
  for a wall are `#if !SG_LITE`: the in-call bar's tap holding a live stream back while the bar is lifted (a lite build
  pushes the stream as Telegram does, `#if SG_LITE`), and the dismissal of a 1:1 call screen shown above a wall once
  its group call screen is up (no call screen is a global overlay of a lite build's root).
- Display's lift of Telegram's in-call bar above the wall and the block (`NavigationController`; Display and
  `DisplayTestsLib` take `SG_LITE_COPTS`): `sgInCallStatusBarAboveGlobalOverlays`, its raiser set and
  `sgSetInCallStatusBarAboveGlobalOverlays(_:for:)`, `sgLiftInCallStatusBarIfNeeded()` with its calls in
  `updateContainers`, `loadView` and `setForceInCallStatusBar`, `sgInsertInCallStatusBarAtTelegramPlace`, and in
  `updateContainers` the white status bar over a lifted bar and the modal insertion that skips a lifted bar. The wall's
  and the block's presenters are its only raisers, so a lite build keeps Telegram's place for the bar, and its modal
  insertion is Telegram's own chain (`#if SG_LITE`). `NavigationControllerInCallBarTests` runs its two tests of
  Telegram's order alone there.
- Usage statistics: the tab screen views (TelegramRootController), `feature.used` of translation (SGGTranslate) and of
  round video from the gallery (SGRoundVideoFromGallery), and Settings ▸ Zenlygram's screen views and `feature.toggle`
  (SGSettingsUI). OpenUrl's paywall entry was purchase-only already.
- Account cleanup: the entitlement's logout of a removed account.
- Settings ▸ Zenlygram: the ACCOUNT & DATA block (its header, the Telegram Account row and its link screen, the Data &
  Consent row and its page), the `linkAccount` / `dataConsent` links, the `zenlygramAccount` section,
  `SGEntryInputs.accountPeerId`, and the list's consent and link observers. In a lite build the Privacy Policy row
  closes the hub below MORE SETTINGS, in the `zenlygramData` section with no header, whenever the build carries a valid
  https URL. `sgPrivacyPolicyURL()` gives that URL in both builds: a full build reads it from SGCustomerSync, a lite
  build from SGConfig with the same rule. The catalog drops `linkAccount`, `dataConsent`, their focus keys and the
  ACCOUNT & DATA header, and lists `privacyPolicy` as the hub's last row. A lite build has 82 row keys on 9 pages
  (`SGSettingsCatalogTests.testLiteHasNoServerRows`).
- The imports of SGEntitlement in the Notification Service, ChatInterfaceStateContextMenus and
  SGEntitlementMirroredFlags.swift (what used it there was purchase-only already) and in SGDebugUI.
- The app-update QA override (its Debug Settings row and SGSimpleSettings' `appUpdateDebugOverride` key) is never
  compiled into a lite build: the two config_settings in `Swiftgram/SGAppUpdate/BUILD` that define
  `SG_APP_UPDATE_DEBUG_OVERRIDE` require `//Telegram:zenlygramLite` off. The lite reader of the tests knows this.

Code both builds keep is neutral: `dropsRootActions`, `sgShowCallScreenAboveBarriers`, `sgPrivacyPolicyURL()` and
TabBarController's `selectedIndexUpdated` hook, which nothing sets in a lite build. The in-call bar's lift is not among
them: it is compiled out (above).

The names other areas left behind for this one are gone with it: the Secret Vault, Chat Lock, retention, call recording
and Tasks analytics names (SGCustomerSyncCore), the entitlement's retained-history capture flag, the Tasks wire,
transport and realtime socket (SGEntitlement), the entitlement's `tasks` capability and SGConfig's `tasks_wire`. So is
the link screen's copy that names the vault (`LinkAccount.Intro.Free`, `LinkAccount.Unlink.Text.Free`, section "Secret
Vault"), which a lite build must not ship while the vault is out.

**The privacy manifests.** Two manifests carry collected data, the app's and TelegramUIFramework's. In a lite build both
are lite variants, selected in `Telegram/BUILD`: `Telegram/LitePrivacy/App/PrivacyInfo.xcprivacy` (the `PrivacyManifest`
filegroup) and its byte-identical twin `Telegram/LitePrivacy/TelegramUI/PrivacyInfo.xcprivacy`
(`TELEGRAM_UI_PRIVACY_MANIFEST`). They declare only what the code a lite build keeps collects: Google reCAPTCHA's Device
ID and Product Interaction, for Telegram's own sign-up check, linked, not tracking, App Functionality. PerformanceData
stays off, as on the full label (owner decision 2026-12-06). The accessed-API reasons are the full manifests' own. The
full build's manifests are unchanged. `ipa_check.py --lite` holds the two manifests to `APP_PRIVACY_LABEL_LITE` and asks
for no `SGCustomerSyncResources.bundle` at all (`tests/test_ipa_check_privacy.py`, `tests/test_ipa_check_consent.py`).
On the store side, the App Privacy label of a lite release is these two types for App Functionality, set in App Store
Connect before the build is submitted. The privacy policy should say that this version sends nothing to Zenlygram.

**A device that ran a full build.** A lite build installed over a full build of the same bundle id neither reads nor
removes the full build's server state. That is the consent records and the event queue (`Application
Support/zenlygram-customer.o-*`), the entitlement's Keychain items (service `uz.zenlygram.entitlement`: binding, refresh
token, signed token, device identity) and its `zg.ent.*` defaults, and the stored app-update policy with its reminder
marker. Nothing is uploaded, refreshed or revoked. An account removed in a lite build keeps its server session until it
expires. A full build installed later finds all of it again. What the server already holds stays there: a lite build
cannot reach it.

**Strings.** In SGLocalizable (155 keys): the namespaces `Consent.`, `DataConsent.`, `MyData.`, `AccountDelete.`,
`LinkAccount.`, `AppUpdate.` and `Entitlement.` (each key of them that is not purchase-only already);
`Settings.LinkAccount`, `.Linked`, `.NotLinked`; `Settings.AccountData.Header`; `Settings.Data.Header`,
`Settings.Data.Consent` and the five `Settings.Data.State.*`; and `Common.Cancel` and `Common.Close`, which only these
modules read. `Settings.Data.PrivacyPolicy` stays: it is the Privacy Policy row's title. The modules' own texts in code
leave with them. **Images:** none. The rows use SF Symbols, and the consent and link screens draw in SwiftUI.

**Gate names.** These must be absent from a lite IPA (the server line of `LITE_EXCLUDED_AREAS`): the modules
`SGCustomerSync`, `SGCustomerSyncCore`, `SGEntitlement`, `SGEntitlementUI`, `SGLinkAccount`, `SGBindAttest` and
`SGAppUpdateUI` (with `SGAnalytics`, `SGConsent*`, `SGAppUpdate*`, `sgLinkTelegramAccountController`,
`sgLinkAccountTelegram`, `sgEntitlementGate`); the bundle `SGCustomerSyncResources.bundle` and the consent texts' tree
under any bundle name; the wire paths `bind/start`, `bind/poll`, `bind/attest`, `bind/revoke`, `entitlement/refresh`,
`profile/sync`, `profile/me`, `profile/events`, `profile/consents`, `account/delete`, `/v1/app-policy` and
`realtime/app/`; the Keychain service `uz.zenlygram.entitlement` and the usage statistics' queue
`uz.zenlygram.customer.analytics`; the defaults and storage names `zg.ent.`, the consent store's `zg.cs.` and
`zg.autolink.`, the stored app-update policy and its reminder marker `zg.app.policy.`, `zenlygram-customer.o-`,
`zenlygram-app-policy`, `zenlygram-entitlement` and `zenlygram-monetization`, and the consent texts' formats
`zenlygram-consent-`; the screen and accessibility names
`zg.hub`, `zg.preferences`, `zg.consent.` (also the consent store's records), `zg.mydata`, `zg.delete`, `zg.update.`
and `zg.link_account`; the link bot's default `SwiftgramBot`; the old name `sgShowCallScreenAboveConsentWall` (any
`ConsentWall`); and the en, ru and uz texts of the Telegram Account row, the Data & Consent row, the deletion and the
"Update required" block. These names are searched in every Mach-O (bytes and Swift short-string immediates), bundle
path and asset name; the texts in every string table, Info.plist and Mach-O.

The keys above are held to the string tables, not to the binaries (`payments-strings.py check` already fails when code
a lite build compiles names a key the filter removes). No `SGLocalizable` table may hold one of them (the string filter
line), and every one of them but `Common.Cancel` and `Common.Close` lies under one of the area's roots (`Consent`,
`DataConsent`, `MyData`, `AccountDelete`, `LinkAccount`, `Settings.LinkAccount`, `AppUpdate`, `Entitlement`,
`Settings.AccountData`, `Settings.Data.Header`, `Settings.Data.Consent`, `Settings.Data.State`), which the gate checks
in every string table. `Common.Cancel` and `Common.Close` are Telegram's own keys too: Telegram's en
`Localizable.strings` has both, in every IPA. So the gate looks for these two in the `SGLocalizable` tables alone.

**Tests.** `build-system/Make/tests/test_lite_server.py` fails when:

- a BUILD the lite build keeps names a server module outside `sg_unless_lite`, or a dependent lacks `SG_LITE_COPTS`;
- a source compiled into a lite build imports a server module or names one of their public declarations, or imports a
  module its library lists only in `sg_unless_lite`;
- the app's launch, roots or call screens compile a server call in a lite build, `dropsRootActions` or
  `sgShowCallScreenAboveBarriers` is not false there, or a source still names `sgShowCallScreenAboveConsentWall`;
- a lite build compiles the in-call bar's lift: Display's members or calls of it in `NavigationController` or any other
  lite source, a modal insertion other than Telegram's, SharedAccountContext's held-back live stream or wall-overlay
  dismissal, or a lift test of `NavigationControllerInCallBarTests` (Display and `DisplayTestsLib` take the define);
- the settings or the catalog compile a server row, its keys or the usage statistics in a lite build, or a lite SGConfig
  declares a server key;
- the override's config_settings lose their lite condition, the consent bundle enters the app outside SGCustomerSync, or
  the lite manifests are not selected or collect more than reCAPTCHA's two types.

`SGSettingsCatalogTests` and `SGConfigTests` run in both modes. The server modules' own suites (SGCustomerSync,
SGEntitlement, SGLinkAccount, SGAppUpdate) and their host scripts run in a full build only: their modules are not part
of a lite build, and a lite SGConfig has none of the keys they read. `test_lite_tasks.py` now counts the server modules
among the packages no lite build compiles.

**Bringing it back.** The server areas hang together: the consent gates the uploads, the link and the statistics, and
all of them ride on the entitlement's session. Bring back the entitlement and the consent first, and the link, the
statistics and the app-update policy with them or after them. Turn the `sg_unless_lite([...])` entries above into plain
deps (SGSettingsUI's lite-only SGConfig goes back to coming through SGCustomerSync). Drop the area's `#if !SG_LITE`
lines in the files above, with the `#if SG_LITE` branches that stand in for them: SGConfig's lite struct, `wallsReady`'s
`.single(true)`, `dropsRootActions`' and `sgShowCallScreenAboveBarriers`' `return false`, the list's `.single(Void())`
observer, the lite `SGEntryInputs`, the hub's lite Privacy Policy block with its catalog key and `sgPrivacyPolicyURL`'s
lite branch, NavigationController's lite modal insertion and SharedAccountContext's lite live-stream push. The in-call
bar's lift comes back with the first of the wall and the block (they are its only raisers); Display then branches on
SG_LITE no more, and its define and `DisplayTestsLib`'s may go. Remove the lite privacy manifests with their selects,
`APP_PRIVACY_LABEL_LITE` and the `--lite` branches of the three `ipa_check.py` checks (privacy label, consent texts,
consent mode), and the `flag_values` of the override's config_settings. While Tasks stays out, the lite manifests,
`APP_PRIVACY_LABEL_LITE` and the privacy line's `--lite` branch stay instead, as the full label without Other User
Content, which is Cloud Tasks' (section "Tasks"). The keys the returning code reads move from `LITE_SERVER_CONFIG_KEYS`
(ipa_check.py) into `LITE_SG_CONFIG_KEYS` (BuildConfiguration.py), or the lite branch of `sg_config_for_build` goes once
all of them are back. Take the keys out of the lite string filter and the names out of the lite gate. The neutral names
stay. On the store side, before the build is submitted: the App Privacy label goes back to the full label (App Store
Connect, the CHECKLIST table, `APP_PRIVACY_LABEL` and the full manifests; without Other User Content while Tasks stays
out), the hosted privacy policy describes the consent, the link and the statistics, the server knows the consent text
the app bundles, and the review notes show the consent prompt and the ACCOUNT & DATA rows.
