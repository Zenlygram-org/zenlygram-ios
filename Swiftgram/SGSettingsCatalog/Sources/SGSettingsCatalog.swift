import Foundation

// Zenlygram — Settings → Zenlygram is a hub and twelve pages (settings IA, 2026-11). This module is
// the data-only inventory of that tree: the pages in hub order, the hub's own rows, the page every row
// lives on, the keys a deep link may name, and the strings the hub introduced. It is Foundation-only —
// no UIKit, no SG_LENTA (the two Lenta rows are compiled into SGSettingsUI behind the flag and are never
// listed here) — so it is tested hostless, and SGSettingsUI's DEBUG guard ties it to the real entries
// builder: every row the builder emits is in the catalog, every catalog row a build omits is gated.
//
// A row key is the row's setting / link case name in SGSettingsController (= its SGSimpleSettings key
// = its NEW-badge key = `SGItemListUIEntry.tagKey`). No key is ever renamed: persisted badges and deep
// links depend on them.
//
// A lite build (`SG_LITE`, docs/lite.md) has no Secret Vault: no Secret Vault page, no hub row for it, none of
// its rows ("Hide Calls from Phone Recents" included) and no focus key naming them. It has no Chat Lock either: no
// Chat Lock row, no "Restore protection" row (recovery exists only for Chat Lock and the vault) and no `chatLock`
// focus key. It keeps neither deleted nor edited messages: no Deleted & Edited Messages page, no hub row for it,
// neither of its switches, no focus key naming them and none of its strings. It has no call recording: no Call
// Recording page, no hub row for it, none of its rows (the recordings list and both switches), no focus key naming
// them and not its title; the hub then has nine pages, all of them group pages. It has no Tasks: no Tasks row on the
// hub, no Show Tasks Tab switch on the Tab Bar page, no focus key naming them and not the switch's edited text. With
// Tasks gone the hub's MAIN FEATURES block has no row left, so a lite build has no such block and not its header. It
// talks to no Zenlygram server: no ACCOUNT & DATA block (neither the Telegram Account row nor Data & Consent, no focus
// key naming them and not the block's header). Its Privacy Policy row closes the hub, below MORE SETTINGS.

/// One page of the hub, in hub order (= the order of the search index).
public enum SGSettingsPage: String, CaseIterable, Hashable {
    // The feature pages, pushed from MAIN FEATURES rows.
    #if !SG_LITE
    case secretVault
    #endif
    #if !SG_LITE
    case history
    #endif
    #if !SG_LITE
    case callRecording
    #endif
    // The group pages, pushed from MORE SETTINGS rows.
    case chats
    case messages
    case messageMenu
    case tabBar
    case privacy
    case translation
    case media
    case colors
    case callsAdvanced

    /// Group pages sit under MORE SETTINGS; in the hub's search results their section headers are
    /// prefixed with the page title ("TAB BAR — TABS"). Feature pages keep their headers verbatim.
    public var isGroup: Bool {
        switch self {
        #if !SG_LITE
        case .secretVault:
            return false
        #endif
        #if !SG_LITE
        case .history:
            return false
        #endif
        #if !SG_LITE
        case .callRecording:
            return false
        #endif
        case .chats, .messages, .messageMenu, .tabBar, .privacy, .translation, .media, .colors, .callsAdvanced:
            return true
        }
    }

    /// The SGLocalizable key of the page title: the hub row's title and the page's navigation-bar title.
    public var titleKey: String {
        switch self {
        #if !SG_LITE
        case .secretVault:
            return "Settings.SecretVault.Title"
        #endif
        #if !SG_LITE
        case .history:
            return "Settings.Hub.History"
        #endif
        #if !SG_LITE
        case .callRecording:
            return "Settings.Hub.CallRecording"
        #endif
        case .chats:
            return "Settings.Hub.Chats"
        case .messages:
            return "Settings.Hub.Messages"
        case .messageMenu:
            return "Settings.Hub.MessageMenu"
        case .tabBar:
            return "Settings.Hub.TabBar"
        case .privacy:
            return "Settings.Hub.Privacy"
        case .translation:
            return "Settings.Hub.Translation"
        case .media:
            return "Settings.Hub.Media"
        case .colors:
            return "Settings.Hub.Colors"
        case .callsAdvanced:
            return "Settings.Hub.CallsAdvanced"
        }
    }

    /// The key of the hub row that opens this page: "page" + the case name with its first letter
    /// uppercased ("pageSecretVault"), which is the row's `SGDisclosureLink` case name in SGSettingsUI.
    public var hubRowKey: String {
        return "page" + self.rawValue.prefix(1).uppercased() + self.rawValue.dropFirst()
    }

    /// The page's position in `allCases` (hub order).
    public var index: Int {
        return SGSettingsPage.allCases.firstIndex(of: self)!
    }

    /// The row-id base the page's entries are built on when they are appended to the hub's for search
    /// (`SGItemListCounter(base:)`): 1000 for the first page, 2000 for the second, … Every page has
    /// fewer than 1000 rows (tested), so the ids stay strictly increasing across the whole list and a
    /// page whose row count varies never shifts another page's stable ids.
    public var searchIdBase: Int {
        return (self.index + 1) * 1000
    }
}

/// What `sgSettingsController(context:focus:)` scrolls to and flashes: a row key. The statics name the
/// rows other screens link to; any other row key works through `init(rawValue:)` (the `?row=` query of
/// `tg://sg/settings`). A key the catalog places on a page opens that page first; a key that is hidden
/// in the current state, or unknown, lands on the plain hub.
public struct SGSettingsFocus: RawRepresentable, Hashable {
    public let rawValue: String

    public init(rawValue: String) {
        self.rawValue = rawValue
    }

    // The two subscription rows exist only in a build that sells (`SG_PAYMENTS`,
    // //Telegram:paymentsSetting, App Store Guideline 5.6): a build that sells nothing has no such
    // rows and does not name them.
    #if SG_PAYMENTS
    public static let proSubscription = SGSettingsFocus(rawValue: "proSubscription")
    public static let proRestorePurchases = SGSettingsFocus(rawValue: "proRestorePurchases")
    #endif
    /// "Link Telegram Account": an identity step, and Data & Consent: rows of every build but a lite one, which talks to
    /// no Zenlygram server.
    #if !SG_LITE
    public static let linkAccount = SGSettingsFocus(rawValue: "linkAccount")
    public static let dataConsent = SGSettingsFocus(rawValue: "dataConsent")
    #endif
    public static let privacyPolicy = SGSettingsFocus(rawValue: "privacyPolicy")
    #if !SG_LITE
    public static let secretVault = SGSettingsFocus(rawValue: "pageSecretVault")
    public static let secretVaultEnabled = SGSettingsFocus(rawValue: "secretVaultEnabled")
    public static let chatLock = SGSettingsFocus(rawValue: "chatLock")
    #endif
    // The Tasks row (none in a lite build).
    #if !SG_LITE
    public static let tasks = SGSettingsFocus(rawValue: "tasks")
    #endif
    // The Deleted & Edited Messages page and its two switches (none in a lite build).
    #if !SG_LITE
    public static let history = SGSettingsFocus(rawValue: "pageHistory")
    public static let showDeletedMessages = SGSettingsFocus(rawValue: "showDeletedMessages")
    public static let editHistoryEnabled = SGSettingsFocus(rawValue: "editHistoryEnabled")
    #endif
    // The Call Recording page and its recordings list (none in a lite build).
    #if !SG_LITE
    public static let callRecording = SGSettingsFocus(rawValue: "pageCallRecording")
    public static let callRecordings = SGSettingsFocus(rawValue: "callRecordings")
    #endif
    // The Tab Bar page's Tasks switch (none in a lite build).
    #if !SG_LITE
    public static let showTasksTab = SGSettingsFocus(rawValue: "showTasksTab")
    #endif
    public static let unreadReminderEnabled = SGSettingsFocus(rawValue: "unreadReminderEnabled")
}

/// The hub tree as key tables. Read by the deep-link routing (`page(containing:)`), the DEBUG guard in
/// SGSettingsUI and the catalog tests; never by the entries builder, which stays the source of truth
/// for what a state renders.
public enum SGSettingsCatalog {
    /// The hub's own rows in hub order: the MAIN FEATURES rows (with the Chat Lock recovery row), the
    /// ACCOUNT & DATA rows, the ZENLYGRAM PRO rows, then the nine MORE SETTINGS rows. `protectionRecovery`
    /// also renders on the Secret Vault page (see `sharedRowKeys`); its hub copy is the one a deep link
    /// lands on. A lite build has neither the Secret Vault row nor the Chat Lock row and its recovery row, no
    /// Deleted & Edited Messages row, no Call Recording row and no Tasks row. It has no ACCOUNT & DATA block
    /// either: the nine MORE SETTINGS rows, then the Privacy Policy row, which closes the hub.
    public static let hubRowKeys: [String] = {
        var keys: [String] = []
        #if !SG_LITE
        keys.append("pageSecretVault")
        #endif
        #if !SG_LITE
        // Chat Lock and its recovery row.
        keys += [
            "chatLock",
            "protectionRecovery",
        ]
        #endif
        #if !SG_LITE
        keys.append("tasks")
        #endif
        #if !SG_LITE
        keys.append("pageHistory")
        #endif
        #if !SG_LITE
        keys.append("pageCallRecording")
        #endif
        // ACCOUNT & DATA: none in a lite build, which talks to no Zenlygram server.
        #if !SG_LITE
        keys += [
            "linkAccount",
            "dataConsent",
            "privacyPolicy",
        ]
        #endif
        // The two ZENLYGRAM PRO rows: only a build that sells has them (a literal cannot hold `#if`).
        #if SG_PAYMENTS
        keys += ["proSubscription", "proRestorePurchases"]
        #endif
        keys += [
            "pageChats",
            "pageMessages",
            "pageMessageMenu",
            "pageTabBar",
            "pagePrivacy",
            "pageTranslation",
            "pageMedia",
            "pageColors",
            "pageCallsAdvanced",
        ]
        // A lite build's Privacy Policy row closes the hub, below MORE SETTINGS.
        #if SG_LITE
        keys.append("privacyPolicy")
        #endif
        return keys
    }()

    /// The rows of a page in page order, section by section.
    public static func rowKeys(on page: SGSettingsPage) -> [String] {
        switch page {
        #if !SG_LITE
        case .secretVault:
            return [
                "secretVaultEnabled",
                "secretVaultOpen",
                "secretVaultChangePin",
                "protectionRecovery",
                // Its own block below the vault's: the vault does not drive it.
                "hideCallsFromRecents",
            ]
        #endif
        #if !SG_LITE
        case .history:
            return [
                "showDeletedMessages",
                "editHistoryEnabled",
            ]
        #endif
        #if !SG_LITE
        case .callRecording:
            return [
                "callRecordings",
                "callRecordingNotifyOtherParty",
                "callRecordingSendToSavedMessages",
            ]
        #endif
        case .chats:
            return [
                // Chat list
                "compactChatList",
                "compactMessagePreview",
                "unlimitedPinnedChats",
                "disableChatSwipeOptions",
                "disableDeleteChatSwipeOption",
                // Chat folders
                "foldersAtBottom",
                "rememberLastFolder",
                "allChatsHidden",
                "compactFolderNames",
                "allChatsTitleLengthOverride",
                // Stories
                "hideStories",
                "disableSwipeToRecordStory",
                "showRepostToStory",
                // Reminders
                "unreadReminderEnabled",
            ]
        case .messages:
            return [
                // Messages & bubbles
                "hideReactions",
                "secondsInMessages",
                "wideChannelPosts",
                "hideChannelBottomButton",
                "disableSnapDeletionEffect",
                "disableScrollToNextChannel",
                "disableScrollToNextTopic",
                // Composing & input
                "sendWithReturnKey",
                "messageDoubleTapActionOutgoingEdit",
                "disableSendAsButton",
                "hideRecordingButton",
                "forceEmojiTab",
                "defaultEmojisFirst",
            ]
        case .messageMenu:
            return [
                "contextShowSaveToCloud",
                "contextShowSaveMedia",
                "contextShowReply",
                "contextShowPin",
                "contextShowSelectFromUser",
                "contextShowMessageReplies",
                "contextShowHideForwardName",
                "contextShowReport",
                "contextShowRestrict",
                "contextShowJson",
            ]
        case .tabBar:
            var keys = [
                "hideTabBar",
                "showTabNames",
                "tabBarSearchEnabled",
                "showContactsTab",
                "showCallsTab",
            ]
            // The Tasks tab's switch: a lite build has no Tasks.
            #if !SG_LITE
            keys.append("showTasksTab")
            #endif
            keys.append("wideTabBar")
            return keys
        case .privacy:
            return [
                // Who can reach you
                "blockForeignUsers",
                "autoAcceptRequests",
                "confirmCalls",
                // Stay invisible
                "hidePhoneInSettings",
                "warnOnStoriesOpen",
                // Profiles
                "showRegDate",
                "showCreationDate",
                "showDC",
                "showProfileId",
                "showViewFirstMessage",
            ]
        case .translation:
            return [
                "translationBackend",
                "quickTranslateButton",
                "languageSettings",
                "transcriptionBackend",
                "forceBuiltInMic",
            ]
        case .media:
            return [
                // Downloads & speed
                "autoDownloadDisabled",
                "downloadSpeedBoost",
                "uploadSpeedBoost",
                // Photos & stickers
                "outgoingPhotoQuality",
                "sendLargePhotos",
                "stickerSize",
                "stickerTimestamp",
                // Video & round video
                "swipeForVideoPIP",
                "startTelescopeWithRearCam",
                "sendRoundVideoFromGallery",
                // Camera & gallery picker
                "disableGalleryCamera",
                "disableGalleryCameraPreview",
            ]
        case .colors:
            return [
                "accountColorsSaturation",
            ]
        case .callsAdvanced:
            return [
                "enableVoipTcp",
            ]
        }
    }

    /// Rows that render on more than one screen: the "Restore protection" row is on the hub for Chat
    /// Lock recovery and on the Secret Vault page for vault recovery. A lite build has no Secret Vault page,
    /// so no row is shared there.
    public static let sharedRowKeys: Set<String> = {
        #if SG_LITE
        return []
        #else
        return ["protectionRecovery"]
        #endif
    }()

    /// Every row key once: the hub rows, then the pages in hub order (a shared key keeps its first place).
    public static var allRowKeys: [String] {
        var seen = Set<String>()
        var result: [String] = []
        for key in self.hubRowKeys + SGSettingsPage.allCases.flatMap({ self.rowKeys(on: $0) }) where seen.insert(key).inserted {
            result.append(key)
        }
        return result
    }

    /// The page a row lives on: nil for the hub's own rows (the shared `protectionRecovery` included)
    /// and for keys the catalog does not know.
    public static func page(containing key: String) -> SGSettingsPage? {
        if self.hubRowKeys.contains(key) {
            return nil
        }
        return SGSettingsPage.allCases.first { self.rowKeys(on: $0).contains(key) }
    }

    /// Rows the builder emits only in some states — gated on an entitlement, the app configuration, a
    /// device capability or a recovery state. The DEBUG guard allows these, and only these, to be
    /// missing from a build of the whole tree.
    public static let gatedRowKeys: Set<String> = {
        // The privacy policy: shown while the build carries a valid https URL.
        var keys: Set<String> = [
        "privacyPolicy",
        ]
        #if !SG_LITE
        // Data & Consent: shown while the customer-data pipeline runs; a lite build has no such row.
        keys.insert("dataConsent")
        #endif
        #if !SG_LITE
        // The Call Recording page and its rows: shown while recordings can be made or old ones exist; a lite build has
        // no call recording.
        keys.formUnion([
            "pageCallRecording",
            "callRecordings",
            "callRecordingNotifyOtherParty",
            "callRecordingSendToSavedMessages",
        ])
        #endif
        #if !SG_LITE
        // Shown only while Chat Lock or the vault waits for recovery; a lite build has neither.
        keys.insert("protectionRecovery")
        #endif
        #if !SG_LITE
        keys.formUnion(["secretVaultOpen", "secretVaultChangePin"])
        #endif
        #if SG_PAYMENTS
        keys.formUnion(["proSubscription", "proRestorePurchases"])
        #endif
        return keys
    }()

    /// Test oracle for the NEW-badge roll-up: the rows of each page that show a NEW badge (a disclosure row
    /// born with one, `SGNewBadgeTracker.shouldShow` at the entry site). Never read by the builder — the hub
    /// rolls a page row's badge up from the page's built entries (`SGItemListUIEntry.isNew`), so a gated row
    /// cannot raise a pill while it is hidden. A switch row shows no badge and so raises none (5.6 round 4:
    /// ItemListSwitchItem laid the pill over the switch); the switches whose entry sites still ask the
    /// tracker (secretVaultEnabled, hideCallsFromRecents, showDeletedMessages, editHistoryEnabled,
    /// unlimitedPinnedChats, unreadReminderEnabled, blockForeignUsers, autoAcceptRequests, showViewFirstMessage,
    /// autoDownloadDisabled, sendRoundVideoFromGallery) are not listed.
    public static let newBadgeKeys: [SGSettingsPage: [String]] = {
        var keys: [SGSettingsPage: [String]] = [
            .chats: [],
            .messages: [],
            .messageMenu: [],
            .tabBar: [],
            .privacy: [],
            .translation: [],
            .media: [],
            .colors: [],
            .callsAdvanced: [],
        ]
        #if !SG_LITE
        keys[.secretVault] = ["secretVaultOpen", "secretVaultChangePin"]
        #endif
        #if !SG_LITE
        keys[.history] = []
        #endif
        #if !SG_LITE
        keys[.callRecording] = []
        #endif
        return keys
    }()

    /// The SGLocalizable keys the hub introduced, carried by en, ru and uz: the three hub block headers,
    /// the nine group titles and the two feature-page titles that had no key, and the two new section
    /// headers. (The Secret Vault row reuses `Settings.SecretVault.Title` and `Settings.ChatLock.On/Off`.) A lite
    /// build has no Deleted & Edited Messages page (neither its title nor its DELETED MESSAGES header), no Call
    /// Recording page (not its title), no MAIN FEATURES block and no ACCOUNT & DATA block (not their headers).
    public static let newStringKeys: [String] = {
        var keys: [String] = []
        #if !SG_LITE
        keys.append("Settings.Hub.Features.Header")
        #endif
        #if !SG_LITE
        keys.append("Settings.AccountData.Header")
        #endif
        keys.append("Settings.Hub.Groups.Header")
        #if !SG_LITE
        keys.append("Settings.Hub.History")
        #endif
        #if !SG_LITE
        keys.append("Settings.Hub.CallRecording")
        #endif
        keys += [
            "Settings.Hub.Chats",
            "Settings.Hub.Messages",
            "Settings.Hub.MessageMenu",
            "Settings.Hub.TabBar",
            "Settings.Hub.Privacy",
            "Settings.Hub.Translation",
            "Settings.Hub.Media",
            "Settings.Hub.Colors",
            "Settings.Hub.CallsAdvanced",
        ]
        #if !SG_LITE
        keys.append("Settings.DeletedMessages.Header")
        #endif
        keys.append("Settings.Reminders.Header")
        return keys
    }()

    /// Existing keys whose text changed with the hub because it named a place in the old flat list. A lite build has no
    /// Tasks switch, so not its text.
    public static let editedStringKeys: [String] = {
        var keys: [String] = []
        #if !SG_LITE
        keys.append("Settings.Tabs.ShowTasks.Desc")
        #endif
        keys.append("Settings.Translation.EntireChat.PremiumRequired")
        // The Pro notice exists (and is bundled) only in a build that sells.
        #if SG_PAYMENTS
        keys.insert("Settings.Pro.Notice", at: 0)
        #endif
        return keys
    }()
}
