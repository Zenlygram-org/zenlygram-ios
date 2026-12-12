import Foundation
import XCTest
import SGSettingsCatalog

/// Zenlygram — the Settings → Zenlygram hub tree as data (settings IA, 2026-11): every row of the old
/// flat list is placed exactly once (the shared recovery row twice, declared), the inventory is the
/// frozen set below, deep-link keys resolve, the per-page search id bases hold, the NEW-badge oracle
/// only names rows of its page, and the three string tables carry every key the hub reads.
///
/// The tables come from this test bundle (`<lang>.lproj/SGLocalizable.strings` at its root, the Bazel
/// target's `data`) or, on a host run, from `SG_SETTINGS_STRINGS_ROOT` (the `Strings` directory of
/// SGStrings).
final class SGSettingsCatalogTests: XCTestCase {
    private static let locales = ["en", "ru", "uz"]

    // MARK: - The frozen inventory (spec §1.4, less the removed proxy row; the secret-code switch replaced by
    // "Hide Calls from Phone Recents" and the "Open Secret Vault" row added, and the two New Year effect switches
    // removed, 5.6 round 4): 71 + 4 + 3 + 12 + 12 = 102 keys in a build that sells; 100 in a build that sells
    // nothing, which has neither subscription row (10 disclosure links). A lite build (SG_LITE, docs/lite.md) sells
    // nothing and has neither the Secret Vault (its page row, its two switches and its two links) nor Chat Lock (its
    // row and the recovery row), keeps neither deleted nor edited messages (the Deleted & Edited Messages page row
    // and its two switches), has no call recording (the Call Recording page row, its two switches and the
    // recordings list), no Tasks (the Tasks row and the Show Tasks Tab switch) and talks to no Zenlygram server (the
    // Telegram Account row and Data & Consent): 64 + 4 + 3 + 2 + 9 = 82 keys.

    #if SG_PAYMENTS
    private static let inventoryCount = 102
    #elseif SG_LITE
    private static let inventoryCount = 82
    #else
    private static let inventoryCount = 100
    #endif

    /// The Secret Vault's keys: its hub row, its two switches and its two links. A lite build has none of them.
    private static let secretVaultKeys: [String] = [
        "pageSecretVault", "secretVaultEnabled", "secretVaultOpen", "secretVaultChangePin", "hideCallsFromRecents",
    ]

    /// Chat Lock's keys: its hub row and the recovery row (recovery exists only for Chat Lock and the vault). A lite
    /// build has neither.
    private static let chatLockKeys: [String] = ["chatLock", "protectionRecovery"]

    /// The Deleted & Edited Messages page's keys: its hub row and its two switches. A lite build has none of them.
    private static let historyKeys: [String] = ["pageHistory", "showDeletedMessages", "editHistoryEnabled"]

    /// The Call Recording page's keys: its hub row, the recordings list and its two switches. A lite build has none of
    /// them.
    private static let callRecordingKeys: [String] = [
        "pageCallRecording", "callRecordings", "callRecordingNotifyOtherParty", "callRecordingSendToSavedMessages",
    ]

    /// Tasks' keys: its hub row and the Tab Bar page's Show Tasks Tab switch. A lite build has neither.
    private static let tasksKeys: [String] = ["tasks", "showTasksTab"]

    /// The rows that talk to Zenlygram's server: the Telegram Account row (the account link) and Data & Consent. A lite
    /// build has neither; its Privacy Policy row stays.
    private static let serverKeys: [String] = ["linkAccount", "dataConsent"]

    /// Every `SGBoolSetting` case of the flag-off build, in declaration order (`showLentaTab` is flag-on).
    private static let boolSettings: [String] = [
        "hidePhoneInSettings", "showTabNames", "showContactsTab", "showCallsTab",
    ] + SGSettingsCatalogTests.tasksBoolSettings + [
        "wideTabBar", "foldersAtBottom", "startTelescopeWithRearCam", "hideStories", "uploadSpeedBoost", "showProfileId",
        "warnOnStoriesOpen", "sendWithReturnKey", "rememberLastFolder", "sendLargePhotos", "disableSwipeToRecordStory",
        "disableDeleteChatSwipeOption", "quickTranslateButton", "hideReactions", "showRepostToStory",
        "contextShowSelectFromUser", "contextShowSaveToCloud", "contextShowHideForwardName", "contextShowRestrict",
        "contextShowReport", "contextShowReply", "contextShowPin", "contextShowSaveMedia", "contextShowMessageReplies",
        "contextShowJson",
    ] + SGSettingsCatalogTests.editHistoryBoolSettings + [
        "disableScrollToNextChannel", "disableScrollToNextTopic",
        "disableChatSwipeOptions", "disableGalleryCamera", "disableGalleryCameraPreview", "disableSendAsButton",
        "disableSnapDeletionEffect", "stickerTimestamp", "hideRecordingButton", "hideTabBar", "showDC",
        "showCreationDate", "showRegDate", "compactChatList", "unlimitedPinnedChats", "unreadReminderEnabled",
        "blockForeignUsers", "sendRoundVideoFromGallery", "compactMessagePreview",
        "compactFolderNames", "allChatsHidden", "defaultEmojisFirst", "messageDoubleTapActionOutgoingEdit",
        "wideChannelPosts", "forceEmojiTab", "forceBuiltInMic", "secondsInMessages", "hideChannelBottomButton",
        "confirmCalls", "swipeForVideoPIP", "enableVoipTcp", "autoDownloadDisabled",
        "autoAcceptRequests", "showViewFirstMessage",
    ] + SGSettingsCatalogTests.deletedMessagesBoolSettings + [
        "tabBarSearchEnabled",
    ] + SGSettingsCatalogTests.secretVaultBoolSettings + SGSettingsCatalogTests.callRecordingBoolSettings

    /// The Tab Bar page's Tasks switch (none in a lite build).
    #if SG_LITE
    private static let tasksBoolSettings: [String] = []
    #else
    private static let tasksBoolSettings: [String] = ["showTasksTab"]
    #endif

    /// The Call Recording page's two switches (none in a lite build).
    #if SG_LITE
    private static let callRecordingBoolSettings: [String] = []
    #else
    private static let callRecordingBoolSettings: [String] = ["callRecordingNotifyOtherParty", "callRecordingSendToSavedMessages"]
    #endif

    /// The Secret Vault page's two switches (none in a lite build).
    #if SG_LITE
    private static let secretVaultBoolSettings: [String] = []
    #else
    private static let secretVaultBoolSettings: [String] = ["secretVaultEnabled", "hideCallsFromRecents"]
    #endif

    /// The Deleted & Edited Messages page's two switches, each in its declaration place (none in a lite build).
    #if SG_LITE
    private static let editHistoryBoolSettings: [String] = []
    private static let deletedMessagesBoolSettings: [String] = []
    #else
    private static let editHistoryBoolSettings: [String] = ["editHistoryEnabled"]
    private static let deletedMessagesBoolSettings: [String] = ["showDeletedMessages"]
    #endif

    /// Every `SGOneFromManySetting` case (each renders a row; the row-less `bottomTabStyle` is gone, 5.6 round 4).
    private static let oneFromManySettings: [String] = [
        "downloadSpeedBoost", "allChatsTitleLengthOverride", "translationBackend", "transcriptionBackend",
    ]

    private static let sliderSettings: [String] = [
        "accountColorsSaturation", "outgoingPhotoQuality", "stickerSize",
    ]

    /// Every `SGDisclosureLink` case of the flag-off build that renders a row (`lenta` is flag-on).
    private static let disclosureLinks: [String] = [
        "languageSettings",
    ] + SGSettingsCatalogTests.tasksLinks + SGSettingsCatalogTests.chatLockLinks + SGSettingsCatalogTests.callRecordingLinks + SGSettingsCatalogTests.serverLinks + [
        "privacyPolicy",
    ] + SGSettingsCatalogTests.secretVaultLinks + SGSettingsCatalogTests.purchaseLinks

    /// The Telegram Account row and Data & Consent (none in a lite build, which talks to no Zenlygram server).
    #if SG_LITE
    private static let serverLinks: [String] = []
    #else
    private static let serverLinks: [String] = ["linkAccount", "dataConsent"]
    #endif

    /// The Tasks row (none in a lite build).
    #if SG_LITE
    private static let tasksLinks: [String] = []
    #else
    private static let tasksLinks: [String] = ["tasks"]
    #endif

    /// The recordings list (none in a lite build).
    #if SG_LITE
    private static let callRecordingLinks: [String] = []
    #else
    private static let callRecordingLinks: [String] = ["callRecordings"]
    #endif

    /// Chat Lock's row and the recovery row (none in a lite build).
    #if SG_LITE
    private static let chatLockLinks: [String] = []
    #else
    private static let chatLockLinks: [String] = ["chatLock", "protectionRecovery"]
    #endif

    /// The Secret Vault page's two links (none in a lite build).
    #if SG_LITE
    private static let secretVaultLinks: [String] = []
    #else
    private static let secretVaultLinks: [String] = ["secretVaultOpen", "secretVaultChangePin"]
    #endif

    /// The two subscription rows: only a build that sells has them (`SG_PAYMENTS`).
    #if SG_PAYMENTS
    private static let purchaseLinks: [String] = ["proSubscription", "proRestorePurchases"]
    #else
    private static let purchaseLinks: [String] = []
    #endif

    /// The hub rows that open a page, in hub order (a lite build has neither the Secret Vault page, the Deleted &
    /// Edited Messages page nor the Call Recording page).
    #if SG_LITE
    private static let pageKeys: [String] = [
        "pageChats", "pageMessages", "pageMessageMenu",
        "pageTabBar", "pagePrivacy", "pageTranslation", "pageMedia", "pageColors", "pageCallsAdvanced",
    ]
    #else
    private static let pageKeys: [String] = [
        "pageSecretVault", "pageHistory", "pageCallRecording", "pageChats", "pageMessages", "pageMessageMenu",
        "pageTabBar", "pagePrivacy", "pageTranslation", "pageMedia", "pageColors", "pageCallsAdvanced",
    ]
    #endif

    private static var frozenInventory: [String] {
        return self.boolSettings + self.oneFromManySettings + self.sliderSettings + self.disclosureLinks + self.pageKeys
    }

    /// The `SGSettingsFocus` statics (§2.3).
    #if SG_PAYMENTS
    private static let purchaseFocusStatics: [SGSettingsFocus] = [.proSubscription, .proRestorePurchases]
    #else
    private static let purchaseFocusStatics: [SGSettingsFocus] = []
    #endif

    private static let focusStatics: [SGSettingsFocus] = SGSettingsCatalogTests.purchaseFocusStatics + SGSettingsCatalogTests.secretVaultFocusStatics + SGSettingsCatalogTests.chatLockFocusStatics + SGSettingsCatalogTests.historyFocusStatics + SGSettingsCatalogTests.callRecordingFocusStatics + SGSettingsCatalogTests.tasksFocusStatics + SGSettingsCatalogTests.serverFocusStatics + [
        .privacyPolicy,
        .unreadReminderEnabled,
    ]

    /// The Telegram Account row's and Data & Consent's `SGSettingsFocus` statics (none in a lite build).
    #if SG_LITE
    private static let serverFocusStatics: [SGSettingsFocus] = []
    #else
    private static let serverFocusStatics: [SGSettingsFocus] = [.linkAccount, .dataConsent]
    #endif

    /// Tasks' two `SGSettingsFocus` statics (none in a lite build).
    #if SG_LITE
    private static let tasksFocusStatics: [SGSettingsFocus] = []
    #else
    private static let tasksFocusStatics: [SGSettingsFocus] = [.tasks, .showTasksTab]
    #endif

    /// The Call Recording page's two `SGSettingsFocus` statics (none in a lite build).
    #if SG_LITE
    private static let callRecordingFocusStatics: [SGSettingsFocus] = []
    #else
    private static let callRecordingFocusStatics: [SGSettingsFocus] = [.callRecording, .callRecordings]
    #endif

    /// The Deleted & Edited Messages page's three `SGSettingsFocus` statics (none in a lite build).
    #if SG_LITE
    private static let historyFocusStatics: [SGSettingsFocus] = []
    #else
    private static let historyFocusStatics: [SGSettingsFocus] = [.history, .showDeletedMessages, .editHistoryEnabled]
    #endif

    /// Chat Lock's `SGSettingsFocus` static (none in a lite build).
    #if SG_LITE
    private static let chatLockFocusStatics: [SGSettingsFocus] = []
    #else
    private static let chatLockFocusStatics: [SGSettingsFocus] = [.chatLock]
    #endif

    /// The Secret Vault's two `SGSettingsFocus` statics (none in a lite build).
    #if SG_LITE
    private static let secretVaultFocusStatics: [SGSettingsFocus] = []
    #else
    private static let secretVaultFocusStatics: [SGSettingsFocus] = [.secretVault, .secretVaultEnabled]
    #endif

    // MARK: - Tests

    func testEveryRowIsPlacedExactlyOnce() {
        var placements: [String: Int] = [:]
        for key in SGSettingsCatalog.hubRowKeys {
            placements[key, default: 0] += 1
        }
        for page in SGSettingsPage.allCases {
            let keys = SGSettingsCatalog.rowKeys(on: page)
            XCTAssertEqual(Set(keys).count, keys.count, "\(page) lists a row twice")
            for key in keys {
                placements[key, default: 0] += 1
            }
        }
        for (key, count) in placements.sorted(by: { $0.key < $1.key }) {
            if SGSettingsCatalog.sharedRowKeys.contains(key) {
                XCTAssertGreaterThan(count, 1, "\(key) is declared shared but renders on one screen")
            } else {
                XCTAssertEqual(count, 1, "\(key) is placed \(count) times")
            }
        }
        #if SG_LITE
        XCTAssertEqual(SGSettingsCatalog.sharedRowKeys, [], "a lite build has no Secret Vault page to share the recovery row with")
        XCTAssertNil(placements["protectionRecovery"], "a lite build has nothing to recover: neither Chat Lock nor the vault")
        #else
        XCTAssertEqual(SGSettingsCatalog.sharedRowKeys, ["protectionRecovery"])
        XCTAssertEqual(placements["protectionRecovery"], 2, "the hub (Chat Lock recovery) and the Secret Vault page (vault recovery)")
        #endif
        XCTAssertEqual(Set(SGSettingsCatalog.hubRowKeys).count, SGSettingsCatalog.hubRowKeys.count)
    }

    func testInventoryIsComplete() {
        let frozen = Self.frozenInventory
        #if SG_LITE
        XCTAssertEqual(Self.boolSettings.count, 64, "no Secret Vault, Deleted & Edited Messages, Call Recording or Show Tasks Tab switches")
        XCTAssertEqual(Self.disclosureLinks.count, 2, "no Secret Vault links, no Chat Lock or recovery row, no recordings list, no Tasks row, no Telegram Account or Data & Consent row and no subscription rows")
        #else
        XCTAssertEqual(Self.boolSettings.count, 71)
        XCTAssertEqual(Self.disclosureLinks.count, 10 + Self.purchaseLinks.count, "ten links of every build, and the two subscription rows of a build that sells")
        #endif
        XCTAssertEqual(Self.oneFromManySettings.count, 4)
        XCTAssertEqual(Self.sliderSettings.count, 3)
        #if SG_PAYMENTS
        XCTAssertEqual(Self.purchaseLinks, ["proSubscription", "proRestorePurchases"])
        #else
        XCTAssertEqual(Self.purchaseLinks, [])
        XCTAssertEqual(Set(SGSettingsCatalog.allRowKeys).intersection(["proSubscription", "proRestorePurchases", "proLinkAccount"]), [], "a build that sells nothing has no subscription row")
        #if SG_LITE
        XCTAssertFalse(SGSettingsCatalog.allRowKeys.contains("linkAccount"), "a lite build talks to no Zenlygram server")
        #else
        XCTAssertTrue(SGSettingsCatalog.allRowKeys.contains("linkAccount"))
        #endif
        #endif
        #if SG_LITE
        XCTAssertEqual(Self.pageKeys.count, 9)
        #else
        XCTAssertEqual(Self.pageKeys.count, 12)
        #endif
        XCTAssertEqual(frozen.count, SGSettingsCatalogTests.inventoryCount)
        XCTAssertEqual(Set(frozen).count, frozen.count, "the frozen list repeats a key")

        let all = SGSettingsCatalog.allRowKeys
        XCTAssertEqual(Set(all).count, all.count, "allRowKeys lists a key twice")
        XCTAssertEqual(Set(all).subtracting(frozen).sorted(), [], "the catalog places rows the inventory does not know")
        XCTAssertEqual(Set(frozen).subtracting(all).sorted(), [], "the catalog forgets rows of the inventory")
        XCTAssertEqual(all.count, SGSettingsCatalogTests.inventoryCount)

        for absent in ["helperBots", "lenta", "showLentaTab", "aiAssistantEnabled", "aiAssistantApiKey", "contentSettings"] {
            XCTAssertFalse(all.contains(absent), "\(absent) must not be in the catalog")
            XCTAssertNil(SGSettingsCatalog.page(containing: absent))
        }
        XCTAssertEqual(SGSettingsPage.allCases.map { $0.hubRowKey }, Self.pageKeys)
        XCTAssertEqual(Array(all.prefix(SGSettingsCatalog.hubRowKeys.count)), SGSettingsCatalog.hubRowKeys, "hub rows come first, in hub order")
    }

    func testPageContainingIsConsistent() {
        for page in SGSettingsPage.allCases {
            for key in SGSettingsCatalog.rowKeys(on: page) where !SGSettingsCatalog.sharedRowKeys.contains(key) {
                XCTAssertEqual(SGSettingsCatalog.page(containing: key), page, key)
            }
        }
        for key in SGSettingsCatalog.hubRowKeys {
            XCTAssertNil(SGSettingsCatalog.page(containing: key), "\(key) is a hub row")
        }
        XCTAssertNil(SGSettingsCatalog.page(containing: "protectionRecovery"), "the shared recovery row resolves to its hub copy")
        XCTAssertNil(SGSettingsCatalog.page(containing: "noSuchRow"))
        XCTAssertNil(SGSettingsCatalog.page(containing: ""))

        let known = Set(SGSettingsCatalog.allRowKeys)
        for focus in Self.focusStatics {
            XCTAssertTrue(known.contains(focus.rawValue), "\(focus.rawValue) is not a catalog row")
            if let page = SGSettingsCatalog.page(containing: focus.rawValue) {
                XCTAssertTrue(SGSettingsCatalog.rowKeys(on: page).contains(focus.rawValue))
            } else {
                XCTAssertTrue(SGSettingsCatalog.hubRowKeys.contains(focus.rawValue), "\(focus.rawValue) resolves to neither a page nor the hub")
            }
        }
        #if !SG_LITE
        XCTAssertEqual(SGSettingsFocus.secretVault.rawValue, SGSettingsPage.secretVault.hubRowKey)
        #endif
        #if !SG_LITE
        XCTAssertEqual(SGSettingsFocus.history.rawValue, SGSettingsPage.history.hubRowKey)
        #endif
        #if !SG_LITE
        XCTAssertEqual(SGSettingsFocus.callRecording.rawValue, SGSettingsPage.callRecording.hubRowKey)
        #endif
        #if !SG_LITE
        XCTAssertEqual(SGSettingsCatalog.page(containing: SGSettingsFocus.showDeletedMessages.rawValue), .history)
        #endif
        #if !SG_LITE
        XCTAssertEqual(SGSettingsCatalog.page(containing: SGSettingsFocus.showTasksTab.rawValue), .tabBar)
        #endif
        XCTAssertEqual(SGSettingsCatalog.page(containing: SGSettingsFocus.unreadReminderEnabled.rawValue), .chats)
        #if SG_LITE
        XCTAssertEqual(SGSettingsFocus(rawValue: "privacyPolicy"), .privacyPolicy, "any row key works by raw string")
        #else
        XCTAssertEqual(SGSettingsFocus(rawValue: "chatLock"), .chatLock, "any row key works by raw string")
        #endif
    }

    func testIdBases() {
        XCTAssertLessThan(SGSettingsCatalog.hubRowKeys.count, 1000)
        var previousBase = 0
        for (index, page) in SGSettingsPage.allCases.enumerated() {
            XCTAssertLessThan(SGSettingsCatalog.rowKeys(on: page).count, 1000, "\(page)")
            XCTAssertEqual(page.index, index)
            XCTAssertEqual(page.searchIdBase, (index + 1) * 1000)
            XCTAssertGreaterThan(page.searchIdBase, previousBase, "\(page): bases must strictly increase in hub order")
            XCTAssertGreaterThanOrEqual(page.searchIdBase - previousBase, 1000)
            previousBase = page.searchIdBase
        }
        XCTAssertEqual(SGSettingsPage.allCases.first?.searchIdBase, 1000)
        #if SG_LITE
        XCTAssertEqual(SGSettingsPage.allCases.last?.searchIdBase, 9000)
        #else
        XCTAssertEqual(SGSettingsPage.allCases.last?.searchIdBase, 12000)
        #endif

        #if SG_LITE
        let expectedHubRowKeys: [SGSettingsPage: String] = [
            .chats: "pageChats",
            .messages: "pageMessages",
            .messageMenu: "pageMessageMenu",
            .tabBar: "pageTabBar",
            .privacy: "pagePrivacy",
            .translation: "pageTranslation",
            .media: "pageMedia",
            .colors: "pageColors",
            .callsAdvanced: "pageCallsAdvanced",
        ]
        #else
        let expectedHubRowKeys: [SGSettingsPage: String] = [
            .secretVault: "pageSecretVault",
            .history: "pageHistory",
            .callRecording: "pageCallRecording",
            .chats: "pageChats",
            .messages: "pageMessages",
            .messageMenu: "pageMessageMenu",
            .tabBar: "pageTabBar",
            .privacy: "pagePrivacy",
            .translation: "pageTranslation",
            .media: "pageMedia",
            .colors: "pageColors",
            .callsAdvanced: "pageCallsAdvanced",
        ]
        #endif
        XCTAssertEqual(expectedHubRowKeys.count, SGSettingsPage.allCases.count)
        for page in SGSettingsPage.allCases {
            XCTAssertEqual(page.hubRowKey, expectedHubRowKeys[page], "\(page)")
            XCTAssertEqual(page.hubRowKey, "page" + page.rawValue.prefix(1).uppercased() + page.rawValue.dropFirst())
            XCTAssertTrue(SGSettingsCatalog.hubRowKeys.contains(page.hubRowKey))
        }
        #if SG_LITE
        XCTAssertEqual(SGSettingsPage.allCases.filter { !$0.isGroup }, [], "a lite build has no feature page")
        #else
        XCTAssertEqual(SGSettingsPage.allCases.filter { !$0.isGroup }, [.secretVault, .history, .callRecording])
        #endif
        XCTAssertEqual(SGSettingsPage.allCases.filter { $0.isGroup }.count, 9)
    }

    func testNewBadgeOracle() {
        for page in SGSettingsPage.allCases {
            let oracle = try? XCTUnwrap(SGSettingsCatalog.newBadgeKeys[page], "\(page) has no oracle entry")
            let rows = Set(SGSettingsCatalog.rowKeys(on: page))
            for key in oracle ?? [] {
                XCTAssertTrue(rows.contains(key), "\(page): \(key) is not a row of the page")
            }
        }
        XCTAssertEqual(SGSettingsCatalog.newBadgeKeys.count, SGSettingsPage.allCases.count)
        // Two disclosure rows; the eleven switches born NEW show no badge since 5.6 round 4. Both are the Secret
        // Vault's, so a lite build has none.
        #if SG_LITE
        XCTAssertEqual(SGSettingsCatalog.newBadgeKeys.values.flatMap { $0 }.count, 0)
        #else
        XCTAssertEqual(SGSettingsCatalog.newBadgeKeys.values.flatMap { $0 }.count, 2)
        #endif
    }

    #if SG_LITE
    /// A lite build (docs/lite.md) has no Secret Vault: no page, no row, no focus key, no badge and no gate names one
    /// of its keys, and a deep link to one lands on the plain hub.
    func testLiteHasNoSecretVault() {
        let all = Set(SGSettingsCatalog.allRowKeys)
        for key in Self.secretVaultKeys {
            XCTAssertFalse(all.contains(key), "\(key) must not be a row of a lite build")
            XCTAssertNil(SGSettingsCatalog.page(containing: key), key)
            XCTAssertFalse(SGSettingsCatalog.hubRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.sharedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.newBadgeKeys.values.contains(where: { $0.contains(key) }), key)
            XCTAssertFalse(Self.focusStatics.contains(SGSettingsFocus(rawValue: key)), key)
        }
        XCTAssertNil(SGSettingsPage(rawValue: "secretVault"))
        XCTAssertFalse(SGSettingsPage.allCases.contains(where: { $0.titleKey.hasPrefix("Settings.SecretVault.") }))
        XCTAssertEqual(SGSettingsPage.allCases.count, 9, "no Secret Vault page, no Deleted & Edited Messages page and no Call Recording page")
    }
    #else
    /// 5.6 round 4: the Secret Vault page has a visible "Open Secret Vault" row (gated on a usable vault) and
    /// its own "Hide Calls from Phone Recents" switch (every state), and nothing else besides the vault switch,
    /// Change PIN and the shared recovery row.
    func testSecretVaultPageRows() {
        XCTAssertEqual(SGSettingsCatalog.rowKeys(on: .secretVault), ["secretVaultEnabled", "secretVaultOpen", "secretVaultChangePin", "protectionRecovery", "hideCallsFromRecents"])
        XCTAssertEqual(SGSettingsCatalog.page(containing: "secretVaultOpen"), .secretVault)
        XCTAssertEqual(SGSettingsCatalog.page(containing: "hideCallsFromRecents"), .secretVault)
        XCTAssertTrue(SGSettingsCatalog.gatedRowKeys.contains("secretVaultOpen"), "shown only while a vault PIN is set and usable")
        XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains("hideCallsFromRecents"), "the Recents switch is shown in every state")
        XCTAssertTrue(Set(SGSettingsCatalog.allRowKeys).isSuperset(of: Self.secretVaultKeys))
    }
    #endif

    #if SG_LITE
    /// A lite build (docs/lite.md) has no Chat Lock: no Chat Lock row, no recovery row, no focus key and no gate
    /// names one of them, and a deep link to one lands on the plain hub.
    func testLiteHasNoChatLock() {
        let all = Set(SGSettingsCatalog.allRowKeys)
        for key in Self.chatLockKeys {
            XCTAssertFalse(all.contains(key), "\(key) must not be a row of a lite build")
            XCTAssertNil(SGSettingsCatalog.page(containing: key), key)
            XCTAssertFalse(SGSettingsCatalog.hubRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.sharedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.newBadgeKeys.values.contains(where: { $0.contains(key) }), key)
            XCTAssertFalse(Self.focusStatics.contains(SGSettingsFocus(rawValue: key)), key)
        }
    }
    #else
    /// Chat Lock's row and the recovery row are hub rows: the Chat Lock row in every state, the recovery row only
    /// while a protection waits for recovery.
    func testChatLockHubRows() {
        for key in Self.chatLockKeys {
            XCTAssertTrue(SGSettingsCatalog.hubRowKeys.contains(key), key)
            XCTAssertNil(SGSettingsCatalog.page(containing: key), key)
        }
        XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains("chatLock"), "the Chat Lock row is shown in every state")
        XCTAssertTrue(SGSettingsCatalog.gatedRowKeys.contains("protectionRecovery"), "shown only while a protection waits for recovery")
    }
    #endif

    #if SG_LITE
    /// A lite build (docs/lite.md) keeps neither deleted nor edited messages: no Deleted & Edited Messages page, no row,
    /// no focus key, no badge and no gate names one of its keys, a deep link to one lands on the plain hub, and the
    /// page's strings are not in the catalog's inventory.
    func testLiteHasNoDeletedAndEditedMessages() {
        let all = Set(SGSettingsCatalog.allRowKeys)
        for key in Self.historyKeys {
            XCTAssertFalse(all.contains(key), "\(key) must not be a row of a lite build")
            XCTAssertNil(SGSettingsCatalog.page(containing: key), key)
            XCTAssertFalse(SGSettingsCatalog.hubRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.sharedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.newBadgeKeys.values.contains(where: { $0.contains(key) }), key)
            XCTAssertFalse(Self.focusStatics.contains(SGSettingsFocus(rawValue: key)), key)
        }
        XCTAssertNil(SGSettingsPage(rawValue: "history"))
        XCTAssertFalse(SGSettingsPage.allCases.contains(where: { $0.titleKey == "Settings.Hub.History" }))
        for key in ["Settings.Hub.History", "Settings.DeletedMessages.Header"] {
            XCTAssertFalse(SGSettingsCatalog.newStringKeys.contains(key), key)
        }
    }
    #else
    /// The Deleted & Edited Messages page: its hub row in MAIN FEATURES (every state) and its two switches.
    func testHistoryPageRows() {
        XCTAssertEqual(SGSettingsCatalog.rowKeys(on: .history), ["showDeletedMessages", "editHistoryEnabled"])
        XCTAssertTrue(SGSettingsCatalog.hubRowKeys.contains("pageHistory"))
        XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains("pageHistory"), "the page row is shown in every state")
        XCTAssertTrue(Set(SGSettingsCatalog.allRowKeys).isSuperset(of: Self.historyKeys))
    }
    #endif

    #if SG_LITE
    /// A lite build (docs/lite.md) has no call recording: no Call Recording page, no row, no focus key, no badge and no
    /// gate names one of its keys, a deep link to one lands on the plain hub, and the page's title is not in the catalog's
    /// inventory.
    func testLiteHasNoCallRecording() {
        let all = Set(SGSettingsCatalog.allRowKeys)
        for key in Self.callRecordingKeys {
            XCTAssertFalse(all.contains(key), "\(key) must not be a row of a lite build")
            XCTAssertNil(SGSettingsCatalog.page(containing: key), key)
            XCTAssertFalse(SGSettingsCatalog.hubRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.sharedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.newBadgeKeys.values.contains(where: { $0.contains(key) }), key)
            XCTAssertFalse(Self.focusStatics.contains(SGSettingsFocus(rawValue: key)), key)
        }
        XCTAssertNil(SGSettingsPage(rawValue: "callRecording"))
        XCTAssertFalse(SGSettingsPage.allCases.contains(where: { $0.titleKey == "Settings.Hub.CallRecording" }))
        XCTAssertFalse(SGSettingsCatalog.newStringKeys.contains("Settings.Hub.CallRecording"))
    }
    #else
    /// The Call Recording page: its hub row in MAIN FEATURES and its three rows, all of them gated (shown while recordings
    /// can be made or old ones exist).
    func testCallRecordingPageRows() {
        XCTAssertEqual(SGSettingsCatalog.rowKeys(on: .callRecording), ["callRecordings", "callRecordingNotifyOtherParty", "callRecordingSendToSavedMessages"])
        XCTAssertTrue(SGSettingsCatalog.hubRowKeys.contains("pageCallRecording"))
        XCTAssertNil(SGSettingsCatalog.page(containing: "pageCallRecording"))
        XCTAssertEqual(SGSettingsCatalog.page(containing: "callRecordings"), .callRecording)
        XCTAssertTrue(Set(SGSettingsCatalog.gatedRowKeys).isSuperset(of: Self.callRecordingKeys))
        XCTAssertTrue(Set(SGSettingsCatalog.allRowKeys).isSuperset(of: Self.callRecordingKeys))
        XCTAssertTrue(SGSettingsCatalog.newStringKeys.contains("Settings.Hub.CallRecording"))
    }
    #endif

    #if SG_LITE
    /// A lite build (docs/lite.md) has no Tasks: neither the hub's Tasks row nor the Tab Bar page's Show Tasks Tab
    /// switch, no focus key, no badge and no gate names one of them, a deep link to one lands on the plain hub, and the
    /// switch's edited text is not in the catalog's inventory.
    func testLiteHasNoTasks() {
        let all = Set(SGSettingsCatalog.allRowKeys)
        for key in Self.tasksKeys {
            XCTAssertFalse(all.contains(key), "\(key) must not be a row of a lite build")
            XCTAssertNil(SGSettingsCatalog.page(containing: key), key)
            XCTAssertFalse(SGSettingsCatalog.hubRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.sharedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.newBadgeKeys.values.contains(where: { $0.contains(key) }), key)
            XCTAssertFalse(Self.focusStatics.contains(SGSettingsFocus(rawValue: key)), key)
        }
        XCTAssertEqual(SGSettingsCatalog.rowKeys(on: .tabBar), ["hideTabBar", "showTabNames", "tabBarSearchEnabled", "showContactsTab", "showCallsTab", "wideTabBar"])
        XCTAssertFalse(SGSettingsCatalog.editedStringKeys.contains("Settings.Tabs.ShowTasks.Desc"))
        XCTAssertFalse(SGSettingsCatalog.editedStringKeys.contains(where: { $0.hasPrefix("Settings.Tasks") || $0.hasPrefix("Tasks.") }))
        // Tasks was the last row of MAIN FEATURES in a lite build: no block, so not its header either.
        XCTAssertFalse(SGSettingsCatalog.newStringKeys.contains("Settings.Hub.Features.Header"))
        let featureRows: Set<String> = ["pageSecretVault", "chatLock", "protectionRecovery", "tasks", "pageHistory", "pageCallRecording"]
        XCTAssertTrue(featureRows.isDisjoint(with: SGSettingsCatalog.hubRowKeys), "no feature row is left on the hub")
    }
    #else
    /// Tasks: its row in MAIN FEATURES and the Show Tasks Tab switch on the Tab Bar page, both in every state.
    func testTasksRows() {
        XCTAssertTrue(SGSettingsCatalog.hubRowKeys.contains("tasks"))
        XCTAssertNil(SGSettingsCatalog.page(containing: "tasks"))
        XCTAssertEqual(SGSettingsCatalog.page(containing: "showTasksTab"), .tabBar)
        XCTAssertEqual(SGSettingsCatalog.rowKeys(on: .tabBar), ["hideTabBar", "showTabNames", "tabBarSearchEnabled", "showContactsTab", "showCallsTab", "showTasksTab", "wideTabBar"])
        XCTAssertTrue(SGSettingsCatalog.gatedRowKeys.isDisjoint(with: Self.tasksKeys), "both are shown in every state")
        XCTAssertTrue(Set(SGSettingsCatalog.allRowKeys).isSuperset(of: Self.tasksKeys))
        XCTAssertTrue(SGSettingsCatalog.editedStringKeys.contains("Settings.Tabs.ShowTasks.Desc"))
        XCTAssertTrue(SGSettingsCatalog.newStringKeys.contains("Settings.Hub.Features.Header"))
    }
    #endif

    #if SG_LITE
    /// A lite build (docs/lite.md) talks to no Zenlygram server: neither the Telegram Account row nor Data & Consent, no
    /// focus key, badge or gate names one of them, a deep link to one lands on the plain hub, and the ACCOUNT & DATA
    /// header is not in the catalog's inventory. The Privacy Policy row stays, gated on the build's URL, and closes the
    /// hub below the MORE SETTINGS rows.
    func testLiteHasNoServerRows() {
        let all = Set(SGSettingsCatalog.allRowKeys)
        for key in Self.serverKeys {
            XCTAssertFalse(all.contains(key), "\(key) must not be a row of a lite build")
            XCTAssertNil(SGSettingsCatalog.page(containing: key), key)
            XCTAssertFalse(SGSettingsCatalog.hubRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.sharedRowKeys.contains(key), key)
            XCTAssertFalse(SGSettingsCatalog.newBadgeKeys.values.contains(where: { $0.contains(key) }), key)
            XCTAssertFalse(Self.focusStatics.contains(SGSettingsFocus(rawValue: key)), key)
        }
        XCTAssertFalse(SGSettingsCatalog.newStringKeys.contains("Settings.AccountData.Header"))
        XCTAssertEqual(SGSettingsCatalog.hubRowKeys, Self.pageKeys + ["privacyPolicy"], "the MORE SETTINGS rows, then the Privacy Policy row")
        XCTAssertTrue(SGSettingsCatalog.gatedRowKeys.contains("privacyPolicy"), "shown while the build carries a valid https URL")
        XCTAssertEqual(SGSettingsCatalog.gatedRowKeys, ["privacyPolicy"], "every other row of a lite build is shown in every state")
    }
    #else
    /// ACCOUNT & DATA: the Telegram Account row in every state, Data & Consent while the customer-data pipeline runs and
    /// the Privacy Policy row while the build carries a valid https URL, between the feature rows and the Pro rows.
    func testServerRows() {
        let hub = SGSettingsCatalog.hubRowKeys
        for key in Self.serverKeys + ["privacyPolicy"] {
            XCTAssertTrue(hub.contains(key), key)
            XCTAssertNil(SGSettingsCatalog.page(containing: key), key)
        }
        XCTAssertFalse(SGSettingsCatalog.gatedRowKeys.contains("linkAccount"), "the Telegram Account row is shown in every state")
        XCTAssertTrue(SGSettingsCatalog.gatedRowKeys.isSuperset(of: ["dataConsent", "privacyPolicy"]))
        if let link = hub.firstIndex(of: "linkAccount"), let consent = hub.firstIndex(of: "dataConsent"), let policy = hub.firstIndex(of: "privacyPolicy"), let chats = hub.firstIndex(of: "pageChats") {
            XCTAssertEqual([link, consent, policy], [link, link + 1, link + 2], "one block, in this order")
            XCTAssertLessThan(policy, chats, "ACCOUNT & DATA sits above MORE SETTINGS")
        } else {
            XCTFail("an ACCOUNT & DATA or MORE SETTINGS row is missing")
        }
        XCTAssertTrue(SGSettingsCatalog.newStringKeys.contains("Settings.AccountData.Header"))
    }
    #endif

    func testStringsEnRuUz() throws {
        let tables = try Self.locales.map { try self.table($0) }
        let keys = SGSettingsPage.allCases.map { $0.titleKey } + SGSettingsCatalog.newStringKeys + SGSettingsCatalog.editedStringKeys
        // A lite build has no Deleted & Edited Messages page (neither its title nor its section header), no Call
        // Recording page (not its title), no MAIN FEATURES block and no ACCOUNT & DATA block (not their headers).
        #if SG_LITE
        let newStringKeyCount = 11
        #else
        let newStringKeyCount = 16
        #endif
        XCTAssertEqual(SGSettingsCatalog.newStringKeys.count, newStringKeyCount)
        XCTAssertEqual(Set(SGSettingsCatalog.newStringKeys).count, newStringKeyCount)
        for (index, locale) in Self.locales.enumerated() {
            for key in keys {
                let value = try XCTUnwrap(tables[index][key], "\(locale): \(key) is missing")
                XCTAssertFalse(value.isEmpty, "\(locale): \(key) is empty")
            }
            for key in SGSettingsCatalog.newStringKeys {
                let value = (tables[index][key] ?? "").lowercased()
                XCTAssertFalse(value.contains("lenta"), "\(locale): \(key) names Lenta (the flag-off binary must not)")
                XCTAssertFalse(value.contains("sgfeed"), "\(locale): \(key) names SGFeed")
            }
        }

        // uz: the Settings.* family is written with ASCII apostrophes; the ACCOUNT & DATA header alone
        // keeps ʼ (U+02BC) because the row beneath it reads "Maʼlumotlar va rozilik".
        let uz = tables[2]
        let apostropheAllowList: Set<String> = ["Settings.AccountData.Header"]
        for key in SGSettingsCatalog.newStringKeys where key.hasPrefix("Settings.") {
            let value = uz[key] ?? ""
            if apostropheAllowList.contains(key) {
                XCTAssertTrue(value.contains("\u{02BC}"), "uz: \(key) is allow-listed for ʼ but does not use it")
            } else {
                XCTAssertFalse(value.contains("\u{02BB}") || value.contains("\u{02BC}"), "uz: \(key) uses a non-ASCII apostrophe: \(value)")
            }
        }
        XCTAssertTrue((uz["Settings.Pro.Notice"] ?? "").contains("Maxfiy seyf"), "uz: the Pro notice names the vault as the row does")
        XCTAssertFalse((uz["Settings.Pro.Notice"] ?? "").contains("xazina"), "uz: one name for the vault")
        XCTAssertTrue((tables[0]["Settings.Translation.EntireChat.PremiumRequired"] ?? "").contains("Translation & Voice"), "en: the path names the hub page")
    }

    // MARK: - Helpers

    /// The app's `SGLocalizable.strings` for `lang`.
    private func table(_ lang: String) throws -> [String: String] {
        var url: URL?
        if let root = ProcessInfo.processInfo.environment["SG_SETTINGS_STRINGS_ROOT"], !root.isEmpty {
            url = URL(fileURLWithPath: root, isDirectory: true).appendingPathComponent("\(lang).lproj/SGLocalizable.strings")
        } else if let path = Bundle(for: SGSettingsCatalogTests.self).path(forResource: "SGLocalizable", ofType: "strings", inDirectory: nil, forLocalization: lang) {
            url = URL(fileURLWithPath: path)
        }
        let found = try XCTUnwrap(url, "SGLocalizable.strings for \(lang) not found")
        return try XCTUnwrap(NSDictionary(contentsOf: found) as? [String: String], "\(lang): SGLocalizable.strings does not parse")
    }
}
