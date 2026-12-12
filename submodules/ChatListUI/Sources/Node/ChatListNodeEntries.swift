import Foundation
import UIKit
import TelegramCore
import TelegramPresentationData
import MergeLists
import AccountContext
// MARK: Swiftgram
import SGSimpleSettings
import SGForeignUserBlock
#if !SG_LITE
import SGSecretVault
import SGChatLock
#endif

enum ChatListNodeEntryId: Hashable {
    case Header
    case Hole(Int64)
    case PeerId(Int64)
    case ThreadId(Int64)
    case GroupId(EngineChatList.Group)
    case ContactId(EnginePeer.Id)
    case ArchiveIntro
    case EmptyIntro
    case SectionHeader
    case Notice
    case additionalCategory(Int)
    case TopPeer(EnginePeer.Id)
}

enum ChatListNodeEntrySortIndex: Comparable {
    case index(EngineChatList.Item.Index)
    case additionalCategory(Int)
    case sectionHeader
    case contact(id: EnginePeer.Id, presence: EnginePeer.Presence)
    case topPeer(Int)
    
    static func <(lhs: ChatListNodeEntrySortIndex, rhs: ChatListNodeEntrySortIndex) -> Bool {
        switch lhs {
        case let .index(lhsIndex):
            switch rhs {
            case let .index(rhsIndex):
                return lhsIndex < rhsIndex
            case .additionalCategory:
                return false
            case .topPeer:
                return false
            case .sectionHeader:
                return true
            case .contact:
                return true
            }
        case let .additionalCategory(lhsIndex):
            switch rhs {
            case let .additionalCategory(rhsIndex):
                return lhsIndex < rhsIndex
            case .topPeer:
                return true
            case .index:
                return true
            case .sectionHeader:
                return true
            case .contact:
                return true
            }
        case let .topPeer(lhsIndex):
            switch rhs {
            case .additionalCategory:
                return false
            case let .topPeer(rhsIndex):
                return lhsIndex < rhsIndex
            case .index, .sectionHeader, .contact:
                return true
            }
        case .sectionHeader:
            switch rhs {
            case .additionalCategory, .topPeer, .index, .sectionHeader:
                return false
            case .contact:
                return true
            }
        case let .contact(lhsId, lhsPresense):
            switch rhs {
            case .sectionHeader:
                return false
            case let .contact(rhsId, rhsPresense):
                if lhsPresense != rhsPresense {
                    return rhsPresense.status > rhsPresense.status
                } else {
                    return lhsId < rhsId
                }
            default:
                return false
            }
        }
    }
}

public enum ChatListNodeEntryPromoInfo: Equatable {
    case proxy
    case psa(type: String, message: String?)
}

enum ChatListNodeEntry: Comparable, Identifiable {
    struct PeerEntryData: Equatable {
        var index: EngineChatList.Item.Index
        var presentationData: ChatListPresentationData
        var messages: [EngineMessage]
        var readState: EnginePeerReadCounters?
        var isRemovedFromTotalUnreadCount: Bool
        var draftState: ChatListItemContent.DraftState?
        var mediaDraftContentType: EngineChatList.MediaDraftContentType?
        var peer: EngineRenderedPeer
        var avatarPeer: EngineRenderedPeer?
        var threadInfo: ChatListItemContent.ThreadInfo?
        var presence: EnginePeer.Presence?
        var hasUnseenMentions: Bool
        var hasUnseenReactions: Bool
        var hasUnseenPollVotes: Bool
        var editing: Bool
        var hasActiveRevealControls: Bool
        var selected: Bool
        var inputActivities: [(EnginePeer, PeerInputActivity)]?
        var promoInfo: ChatListNodeEntryPromoInfo?
        var hasFailedMessages: Bool
        var isContact: Bool
        var autoremoveTimeout: Int32?
        var forumTopicData: EngineChatList.ForumTopicData?
        var topForumTopicItems: [EngineChatList.ForumTopicData]
        var revealed: Bool
        var storyState: ChatListNodeState.StoryState?
        var requiresPremiumForMessaging: Bool
        var displayAsTopicList: Bool
        var sgIsRedacted: Bool // SG: Chat Lock — forces a row update when the chat is locked/unlocked
        
        init(
            index: EngineChatList.Item.Index,
            presentationData: ChatListPresentationData,
            messages: [EngineMessage],
            readState: EnginePeerReadCounters?,
            isRemovedFromTotalUnreadCount: Bool,
            draftState: ChatListItemContent.DraftState?,
            mediaDraftContentType: EngineChatList.MediaDraftContentType?,
            peer: EngineRenderedPeer,
            avatarPeer: EngineRenderedPeer? = nil,
            threadInfo: ChatListItemContent.ThreadInfo?,
            presence: EnginePeer.Presence?,
            hasUnseenMentions: Bool,
            hasUnseenReactions: Bool,
            hasUnseenPollVotes: Bool,
            editing: Bool,
            hasActiveRevealControls: Bool,
            selected: Bool,
            inputActivities: [(EnginePeer, PeerInputActivity)]?,
            promoInfo: ChatListNodeEntryPromoInfo?,
            hasFailedMessages: Bool,
            isContact: Bool,
            autoremoveTimeout: Int32?,
            forumTopicData: EngineChatList.ForumTopicData?,
            topForumTopicItems: [EngineChatList.ForumTopicData],
            revealed: Bool,
            storyState: ChatListNodeState.StoryState?,
            requiresPremiumForMessaging: Bool,
            displayAsTopicList: Bool,
            sgIsRedacted: Bool = false // SG: Chat Lock
        ) {
            self.index = index
            self.presentationData = presentationData
            self.messages = messages
            self.readState = readState
            self.isRemovedFromTotalUnreadCount = isRemovedFromTotalUnreadCount
            self.draftState = draftState
            self.mediaDraftContentType = mediaDraftContentType
            self.peer = peer
            self.avatarPeer = avatarPeer
            self.threadInfo = threadInfo
            self.presence = presence
            self.hasUnseenMentions = hasUnseenMentions
            self.hasUnseenReactions = hasUnseenReactions
            self.hasUnseenPollVotes = hasUnseenPollVotes
            self.editing = editing
            self.hasActiveRevealControls = hasActiveRevealControls
            self.selected = selected
            self.inputActivities = inputActivities
            self.promoInfo = promoInfo
            self.hasFailedMessages = hasFailedMessages
            self.isContact = isContact
            self.autoremoveTimeout = autoremoveTimeout
            self.forumTopicData = forumTopicData
            self.topForumTopicItems = topForumTopicItems
            self.revealed = revealed
            self.storyState = storyState
            self.requiresPremiumForMessaging = requiresPremiumForMessaging
            self.displayAsTopicList = displayAsTopicList
            self.sgIsRedacted = sgIsRedacted // SG: Chat Lock
        }
        
        static func ==(lhs: PeerEntryData, rhs: PeerEntryData) -> Bool {
            if lhs.index != rhs.index {
                return false
            }
            if lhs.presentationData !== rhs.presentationData {
                return false
            }
            if lhs.readState != rhs.readState {
                return false
            }
            if lhs.messages.count != rhs.messages.count {
                return false
            }
            for i in 0 ..< lhs.messages.count {
                if lhs.messages[i].stableVersion != rhs.messages[i].stableVersion {
                    return false
                }
                if lhs.messages[i].id != rhs.messages[i].id {
                    return false
                }
                if lhs.messages[i].associatedMessages.count != rhs.messages[i].associatedMessages.count {
                    return false
                }
                for (id, message) in lhs.messages[i].associatedMessages {
                    if let otherMessage = rhs.messages[i].associatedMessages[id] {
                        if message.stableVersion != otherMessage.stableVersion {
                            return false
                        }
                    } else {
                        return false
                    }
                }
            }
            if lhs.isRemovedFromTotalUnreadCount != rhs.isRemovedFromTotalUnreadCount {
                return false
            }
            if let lhsPeerPresence = lhs.presence, let rhsPeerPresence = rhs.presence {
                if lhsPeerPresence != rhsPeerPresence {
                    return false
                }
            } else if (lhs.presence != nil) != (rhs.presence != nil) {
                return false
            }
            if let lhsEmbeddedState = lhs.draftState, let rhsEmbeddedState = rhs.draftState {
                if lhsEmbeddedState != rhsEmbeddedState {
                    return false
                }
            } else if (lhs.draftState != nil) != (rhs.draftState != nil) {
                return false
            }
            if lhs.mediaDraftContentType != rhs.mediaDraftContentType {
                return false
            }
            if lhs.editing != rhs.editing {
                return false
            }
            if lhs.hasActiveRevealControls != rhs.hasActiveRevealControls {
                return false
            }
            if lhs.selected != rhs.selected {
                return false
            }
            if lhs.peer != rhs.peer {
                return false
            }
            if lhs.avatarPeer != rhs.avatarPeer {
                return false
            }
            if lhs.threadInfo != rhs.threadInfo {
                return false
            }
            if lhs.hasUnseenMentions != rhs.hasUnseenMentions {
                return false
            }
            if lhs.hasUnseenReactions != rhs.hasUnseenReactions {
                return false
            }
            if lhs.hasUnseenPollVotes != rhs.hasUnseenPollVotes {
                return false
            }
            if let lhsInputActivities = lhs.inputActivities, let rhsInputActivities = rhs.inputActivities {
                if lhsInputActivities.count != rhsInputActivities.count {
                    return false
                }
                for i in 0 ..< lhsInputActivities.count {
                    if lhsInputActivities[i].0 != rhsInputActivities[i].0 {
                        return false
                    }
                    if lhsInputActivities[i].1 != rhsInputActivities[i].1 {
                        return false
                    }
                }
            } else if (lhs.inputActivities != nil) != (rhs.inputActivities != nil) {
                return false
            }
            if lhs.promoInfo != rhs.promoInfo {
                return false
            }
            if lhs.hasFailedMessages != rhs.hasFailedMessages {
                return false
            }
            if lhs.isContact != rhs.isContact {
                return false
            }
            if lhs.autoremoveTimeout != rhs.autoremoveTimeout {
                return false
            }
            if lhs.forumTopicData != rhs.forumTopicData {
                return false
            }
            if lhs.topForumTopicItems != rhs.topForumTopicItems {
                return false
            }
            if lhs.revealed != rhs.revealed {
                return false
            }
            if lhs.storyState != rhs.storyState {
                return false
            }
            if lhs.requiresPremiumForMessaging != rhs.requiresPremiumForMessaging {
                return false
            }
            if lhs.displayAsTopicList != rhs.displayAsTopicList {
                return false
            }
            if lhs.sgIsRedacted != rhs.sgIsRedacted { // SG: Chat Lock
                return false
            }
            return true
        }
    }
    
    struct ContactEntryData: Equatable {
        var presentationData: ChatListPresentationData
        var peer: EnginePeer
        var presence: EnginePeer.Presence
        
        init(presentationData: ChatListPresentationData, peer: EnginePeer, presence: EnginePeer.Presence) {
            self.presentationData = presentationData
            self.peer = peer
            self.presence = presence
        }
        
        static func ==(lhs: ContactEntryData, rhs: ContactEntryData) -> Bool {
            if lhs.presentationData !== rhs.presentationData {
                return false
            }
            if lhs.peer != rhs.peer {
                return false
            }
            if lhs.presence != rhs.presence {
                return false
            }
            return true
        }
    }
    
    struct GroupReferenceEntryData: Equatable {
        var index: EngineChatList.Item.Index
        var presentationData: ChatListPresentationData
        var groupId: EngineChatList.Group
        var peers: [EngineChatList.GroupItem.Item]
        var message: EngineMessage?
        var editing: Bool
        var unreadCount: Int
        var revealed: Bool
        var hiddenByDefault: Bool
        var appearsPinned: Bool
        var storyState: ChatListNodeState.StoryState?
        
        init(
            index: EngineChatList.Item.Index,
            presentationData: ChatListPresentationData,
            groupId: EngineChatList.Group,
            peers: [EngineChatList.GroupItem.Item],
            message: EngineMessage?,
            editing: Bool,
            unreadCount: Int,
            revealed: Bool,
            hiddenByDefault: Bool,
            appearsPinned: Bool,
            storyState: ChatListNodeState.StoryState?
        ) {
            self.index = index
            self.presentationData = presentationData
            self.groupId = groupId
            self.peers = peers
            self.message = message
            self.editing = editing
            self.unreadCount = unreadCount
            self.revealed = revealed
            self.hiddenByDefault = hiddenByDefault
            self.appearsPinned = appearsPinned
            self.storyState = storyState
        }
        
        static func ==(lhs: GroupReferenceEntryData, rhs: GroupReferenceEntryData) -> Bool {
            if lhs.index != rhs.index {
                return false
            }
            if lhs.presentationData !== rhs.presentationData {
                return false
            }
            if lhs.groupId != rhs.groupId {
                return false
            }
            if lhs.peers != rhs.peers {
                return false
            }
            if lhs.message?.stableId != rhs.message?.stableId {
                return false
            }
            if lhs.editing != rhs.editing {
                return false
            }
            if lhs.unreadCount != rhs.unreadCount {
                return false
            }
            if lhs.revealed != rhs.revealed {
                return false
            }
            if lhs.hiddenByDefault != rhs.hiddenByDefault {
                return false
            }
            if lhs.appearsPinned != rhs.appearsPinned {
                return false
            }
            if lhs.storyState != rhs.storyState {
                return false
            }
            
            return true
        }
    }
    
    case HeaderEntry
    case PeerEntry(PeerEntryData)
    case HoleEntry(EngineMessage.Index, theme: PresentationTheme)
    case GroupReferenceEntry(GroupReferenceEntryData)
    case ContactEntry(ContactEntryData)
    case ArchiveIntro(presentationData: ChatListPresentationData)
    case EmptyIntro(presentationData: ChatListPresentationData)
    case SectionHeader(presentationData: ChatListPresentationData, displayHide: Bool)
    case AdditionalCategory(index: Int, id: Int, title: String, image: UIImage?, appearance: ChatListNodeAdditionalCategory.Appearance, selected: Bool, presentationData: ChatListPresentationData)
    case TopPeer(index: Int, peer: EnginePeer)
    
    var sortIndex: ChatListNodeEntrySortIndex {
        switch self {
        case .HeaderEntry:
            return .index(.chatList(.absoluteUpperBound))
        case let .PeerEntry(peerEntry):
            return .index(peerEntry.index)
        case let .HoleEntry(holeIndex, _):
            return .index(.chatList(EngineChatList.Item.Index.ChatList(pinningIndex: nil, messageIndex: holeIndex)))
        case let .GroupReferenceEntry(groupReferenceEntry):
            return .index(groupReferenceEntry.index)
        case let .ContactEntry(contactEntry):
            return .contact(id: contactEntry.peer.id, presence: contactEntry.presence)
        case .ArchiveIntro:
            return .index(.chatList(EngineChatList.Item.Index.ChatList.absoluteUpperBound.successor))
        case .EmptyIntro:
            return .index(.chatList(EngineChatList.Item.Index.ChatList.absoluteUpperBound.successor))
        case .SectionHeader:
            return .sectionHeader
        case let .AdditionalCategory(index, _, _, _, _, _, _):
            return .additionalCategory(index)
        case let .TopPeer(index, _):
            return .topPeer(index)
        }
    }
    
    var stableId: ChatListNodeEntryId {
        switch self {
        case .HeaderEntry:
            return .Header
        case let .PeerEntry(peerEntry):
            switch peerEntry.index {
            case let .chatList(index):
                return .PeerId(index.messageIndex.id.peerId.toInt64())
            case let .forum(_, _, threadId, _, _):
                return .ThreadId(threadId)
            }
        case let .HoleEntry(holeIndex, _):
            return .Hole(Int64(holeIndex.id.id))
        case let .GroupReferenceEntry(groupReferenceEntry):
            return .GroupId(groupReferenceEntry.groupId)
        case let .ContactEntry(contactEntry):
            return .ContactId(contactEntry.peer.id)
        case .ArchiveIntro:
            return .ArchiveIntro
        case .EmptyIntro:
            return .EmptyIntro
        case .SectionHeader:
            return .SectionHeader
        case let .AdditionalCategory(_, id, _, _, _, _, _):
            return .additionalCategory(id)
        case let .TopPeer(_, peer):
            return .TopPeer(peer.id)
        }
    }
    
    static func <(lhs: ChatListNodeEntry, rhs: ChatListNodeEntry) -> Bool {
        return lhs.sortIndex < rhs.sortIndex
    }
    
    static func ==(lhs: ChatListNodeEntry, rhs: ChatListNodeEntry) -> Bool {
        switch lhs {
            case .HeaderEntry:
                if case .HeaderEntry = rhs {
                    return true
                } else {
                    return false
                }
            case let .PeerEntry(peerEntry):
                if case .PeerEntry(peerEntry) = rhs {
                    return true
                } else {
                    return false
                }
            case let .HoleEntry(lhsHole, lhsTheme):
                switch rhs {
                    case let .HoleEntry(rhsHole, rhsTheme):
                        return lhsHole == rhsHole && lhsTheme === rhsTheme
                    default:
                        return false
                }
            case let .GroupReferenceEntry(groupReferenceEntry):
                if case .GroupReferenceEntry(groupReferenceEntry) = rhs {
                    return true
                } else {
                    return false
                }
            case let .ContactEntry(contactEntry):
                if case .ContactEntry(contactEntry) = rhs {
                    return true
                } else {
                    return false
                }
            case let .ArchiveIntro(lhsPresentationData):
                if case let .ArchiveIntro(rhsPresentationData) = rhs {
                    if lhsPresentationData !== rhsPresentationData {
                        return false
                    }
                    return true
                } else {
                    return false
                }
            case let .EmptyIntro(lhsPresentationData):
                if case let .EmptyIntro(rhsPresentationData) = rhs {
                    if lhsPresentationData !== rhsPresentationData {
                        return false
                    }
                    return true
                } else {
                    return false
                }
            case let .SectionHeader(lhsPresentationData, lhsDisplayHide):
                if case let .SectionHeader(rhsPresentationData, rhsDisplayHide) = rhs {
                    if lhsPresentationData !== rhsPresentationData {
                        return false
                    }
                    if lhsDisplayHide != rhsDisplayHide {
                        return false
                    }
                    return true
                } else {
                    return false
                }
            case let .AdditionalCategory(lhsIndex, lhsId, lhsTitle, lhsImage, lhsAppearance, lhsSelected, lhsPresentationData):
                if case let .AdditionalCategory(rhsIndex, rhsId, rhsTitle, rhsImage, rhsAppearance, rhsSelected, rhsPresentationData) = rhs {
                    if lhsIndex != rhsIndex {
                        return false
                    }
                    if lhsId != rhsId {
                        return false
                    }
                    if lhsTitle != rhsTitle {
                        return false
                    }
                    if lhsImage !== rhsImage {
                        return false
                    }
                    if lhsAppearance != rhsAppearance {
                        return false
                    }
                    if lhsSelected != rhsSelected {
                        return false
                    }
                    if lhsPresentationData !== rhsPresentationData {
                        return false
                    }
                    return true
                } else {
                    return false
                }
            case let .TopPeer(index, peer):
                if case .TopPeer(index, peer) = rhs {
                    return true
                } else {
                    return false
                }
        }
    }
}

private func offsetPinnedIndex(_ index: EngineChatList.Item.Index, offset: UInt16) -> EngineChatList.Item.Index {
    if case let .chatList(index) = index, let pinningIndex = index.pinningIndex {
        return .chatList(EngineChatList.Item.Index.ChatList(pinningIndex: pinningIndex + offset, messageIndex: index.messageIndex))
    } else {
        return index
    }
}

/// SG: Chat Lock — whether a chat-list row is redacted: one of the peers whose content it shows (its own, or the linked
/// chat a collapsed community row borrows its message from) is Chat-Locked. A lite build has no Chat Lock
/// (docs/lite.md): no row is.
private func sgRowIsRedacted(sourcePeerIds: [EnginePeer.Id], accountPeerId: EnginePeer.Id) -> Bool {
    #if SG_LITE
    return false
    #else
    return sourcePeerIds.contains(where: { ChatLockSession.shared.isProtected(peerId: $0, accountPeerId: accountPeerId) })
    #endif
}

struct ChatListContactPeer {
    var peer: EnginePeer
    var presence: EnginePeer.Presence
    
    init(peer: EnginePeer, presence: EnginePeer.Presence) {
        self.peer = peer
        self.presence = presence
    }
}

// SG: Secret Vault / Foreign User Block — audit #31 follow-up: the third tuple member reports how many rows
// the SG filters (vault hiding, Foreign User Block) removed from `view.items`. ChatListNode pages off that
// number, and it must count ONLY SG drops: inferring it from the entry array also counted upstream's own
// drops (`state.pendingRemovalItemIds` during the delete-undo window) and was skewed the other way by the
// proxy-promo / PSA rows, which are entries without a matching `view.items` entry.
func chatListNodeEntriesForView(view: EngineChatList, state: ChatListNodeState, savedMessagesPeer: EnginePeer?, foundPeers: [(EnginePeer, EnginePeer?)], hideArchivedFolderByDefault: Bool, displayArchiveIntro: Bool, mode: ChatListNodeMode, chatListLocation: ChatListControllerLocation, contacts: [ChatListContactPeer], accountPeerId: EnginePeer.Id, isMainTab: Bool) -> (entries: [ChatListNodeEntry], loading: Bool, fenixHiddenItemCount: Int) {
    var groupItems = view.groupItems
    if isMainTab && state.archiveStoryState != nil && groupItems.isEmpty {
        groupItems.append(EngineChatList.GroupItem(
            id: .archive,
            topMessage: nil,
            items: [],
            unreadCount: 0
        ))
    }
    #if !SG_LITE
    // SG: Secret Vault — audit #8: the vault screen lists only vaulted chats, so it has no Archive row (the row
    // would name non-vault chats and lead out of the vault). Emptied here so the pinned-index offset below agrees.
    if state.fenixVaultMode {
        groupItems = []
    }
    #endif
    
    var result: [ChatListNodeEntry] = []
    var fenixHiddenItemCount = 0 // SG: rows of `view.items` dropped by the SG filters below
    
    var hasContacts = false
    if !view.hasEarlier {
        var existingPeerIds = Set<EnginePeer.Id>()
        for item in view.items {
            existingPeerIds.insert(item.renderedPeer.peerId)
        }
        
        for contact in contacts {
            if existingPeerIds.contains(contact.peer.id) {
                continue
            }
            #if !SG_LITE
            // SG: Secret Vault — the contact suggestions follow the list's vault rule: none on the vault screen, and
            // no vault peer of this account anywhere else.
            if state.fenixVaultMode || SecretVaultManager.shared.shouldHide(contact.peer.id, accountPeerId: accountPeerId) {
                continue
            }
            #endif
            result.append(.ContactEntry(ChatListNodeEntry.ContactEntryData(
                presentationData: state.presentationData,
                peer: contact.peer,
                presence: contact.presence
            )))
            hasContacts = true
        }
        if hasContacts {
            result.append(.SectionHeader(presentationData: state.presentationData, displayHide: !view.items.isEmpty))
        }
    }
    
    var pinnedIndexOffset: UInt16 = 0
    
    if !view.hasLater, case .chatList = mode {
        var groupEntryCount = 0
        for _ in groupItems {
            groupEntryCount += 1
        }
        pinnedIndexOffset += UInt16(groupEntryCount)
    }
    
    let filteredAdditionalItemEntries = view.additionalItems.filter { item -> Bool in
        return item.item.renderedPeer.peerId != state.hiddenPsaPeerId
    }
    
    var foundPeerIds = Set<EnginePeer.Id>()
    for peer in foundPeers {
        foundPeerIds.insert(peer.0.id)
    }
    
    if !view.hasLater && savedMessagesPeer == nil {
        pinnedIndexOffset += UInt16(filteredAdditionalItemEntries.count)
    }
    
    var hiddenGeneralThread: ChatListNodeEntry?
    
    var hasPinned = false
    
    loop: for entry in view.items {
        var peerId: EnginePeer.Id?
        var threadId: Int64?
        var activityItemId: ChatListNodePeerInputActivities.ItemId?
        if case let .chatList(index) = entry.index {
            peerId = index.messageIndex.id.peerId
            activityItemId = ChatListNodePeerInputActivities.ItemId(peerId: index.messageIndex.id.peerId, threadId: nil)
        } else if case let .forum(_, _, threadIdValue, _, _) = entry.index, case let .forum(peerIdValue) = chatListLocation {
            peerId = peerIdValue
            activityItemId = ChatListNodePeerInputActivities.ItemId(peerId: peerIdValue, threadId: threadIdValue)
            threadId = threadIdValue
        }
        
        if let savedMessagesPeer = savedMessagesPeer, let peerId = peerId, savedMessagesPeer.id == peerId || foundPeerIds.contains(peerId) {
            continue loop
        }
        if let peerId = peerId, state.pendingRemovalItemIds.contains(ChatListNodeState.ItemId(peerId: peerId, threadId: threadId)) {
            continue loop
        }

        #if !SG_LITE
        // MARK: - Secret Vault. Hide vaulted chats from EVERY non-vault view (the All-chats
        // list AND custom folders/filters); the vault screen (fenixVaultMode) inverts this to
        // show ONLY vaulted chats. SG: Secret Vault — keyed by account (audit #19 / #47).
        if let peerId = peerId {
            if state.fenixVaultMode {
                if !SecretVaultManager.shared.isVaulted(peerId, accountPeerId: accountPeerId) {
                    fenixHiddenItemCount += 1
                    continue loop
                }
            } else if SecretVaultManager.shared.shouldHide(peerId, accountPeerId: accountPeerId) {
                fenixHiddenItemCount += 1
                continue loop
            }
        }
        #endif

        // MARK: Swiftgram — Foreign User Block (hide 1:1 chats whose phone country code differs from your own)
        // Never apply inside the vault view (fenixVaultMode): the user explicitly vaulted these chats and must
        // be able to reach a vaulted foreign contact there, otherwise it becomes permanently inaccessible.
        #if SG_LITE
        let sgForeignUserBlockApplies = isMainTab && SGSimpleSettings.shared.blockForeignUsers
        #else
        let sgForeignUserBlockApplies = isMainTab && !state.fenixVaultMode && SGSimpleSettings.shared.blockForeignUsers
        #endif
        if sgForeignUserBlockApplies {
            if case let .user(user) = entry.renderedPeer.peer, user.botInfo == nil {
                let userId = user.id.id._internalGetInt64Value()
                let isServiceAccount = user.id.isReplies || userId == 777000 || userId == 333000 || user.id == accountPeerId
                if !isServiceAccount {
                    let myPhone = SGSimpleSettings.shared.ownPhoneNumber
                    let peerPhone = user.phone
                    if !myPhone.isEmpty, let peerP = peerPhone, !peerP.isEmpty {
                        let myDigits = myPhone.filter { $0.isNumber }
                        let peerDigits = peerP.filter { $0.isNumber }
                        if !myDigits.isEmpty && !peerDigits.isEmpty {
                            let myCode = sgExtractCountryCode(from: myDigits)
                            let peerCode = sgExtractCountryCode(from: peerDigits)
                            if let mc = myCode, let pc = peerCode, mc != pc {
                                fenixHiddenItemCount += 1
                                continue loop
                            }
                        }
                    }
                }
            }
        }

        var updatedMessages = entry.messages
        var updatedCombinedReadState = entry.readCounters
        if let peerId = peerId, state.pendingClearHistoryPeerIds.contains(ChatListNodeState.ItemId(peerId: peerId, threadId: threadId)) {
            updatedMessages = []
            updatedCombinedReadState = nil
        }

        // MARK: - Secret Vault / Chat Lock. Upstream 12.9.2 collapses a community's member channels into one
        // community row that borrows a LINKED chat's newest message and their combined unread count, so the
        // gates above and below — which key off the row's OWN peer id — never see the hidden chat. The summary
        // that feeds the row is already filtered in ChatListNodeLocation; these checks are the last resort for
        // a summary that has not been recomputed since the chat was locked or vaulted.
        var sgCommunityLinkedPeerIds: [EnginePeer.Id] = []
        if case .community = entry.renderedPeer.peer {
            sgCommunityLinkedPeerIds = updatedMessages.map { $0.id.peerId }.filter { $0 != peerId }
        }
        #if !SG_LITE
        if !state.fenixVaultMode, sgCommunityLinkedPeerIds.contains(where: { SecretVaultManager.shared.shouldHide($0, accountPeerId: accountPeerId) }) {
            // The vault hides a chat's activity from every non-vault list; the community row keeps its title
            // and avatar (the community itself is not vaulted) but loses the borrowed preview and badge.
            updatedMessages = []
            updatedCombinedReadState = nil
        }
        #endif

        var draftState: ChatListItemContent.DraftState?
        if let draft = entry.draft {
            draftState = ChatListItemContent.DraftState(draft: draft)
        }
                
        var hasActiveRevealControls = false
        if let peerId {
            hasActiveRevealControls = ChatListNodeState.ItemId(peerId: peerId, threadId: threadId) == state.peerIdWithRevealedOptions
        }
        var inputActivities: [(EnginePeer, PeerInputActivity)]?
        if let activityItemId {
            inputActivities = state.peerInputActivities?.activities[activityItemId]
        }
        
        // SG: Chat Lock — a locked chat's row carries no draft, typing or topic previews (ChatListItem redacts the text).
        // A collapsed community's row is tested against the linked peer whose message it shows as well (see above).
        var sgRedacted = false
        if case .chatList = chatListLocation {
            var sgRedactionSourcePeerIds = sgCommunityLinkedPeerIds
            if let peerId {
                sgRedactionSourcePeerIds.append(peerId)
            }
            if sgRowIsRedacted(sourcePeerIds: sgRedactionSourcePeerIds, accountPeerId: accountPeerId) {
                sgRedacted = true
                draftState = nil
                inputActivities = nil
            }
        }
        
        var isSelected = false
        if let threadId, threadId != 0 {
            isSelected = state.selectedThreadIds.contains(threadId)
        } else if let peerId {
            isSelected = state.selectedPeerIds.contains(peerId)
        }
        
        var threadInfo: ChatListItemContent.ThreadInfo?
        if let threadData = entry.threadData, let threadId {
            threadInfo = ChatListItemContent.ThreadInfo(id: threadId, info: threadData.info, isOwnedByMe: threadData.isOwnedByMe, isClosed: threadData.isClosed, isHidden: threadData.isHidden, threadPeer: nil)
        }
        
        switch entry.index {
        case let .chatList(chatList):
            if chatList.pinningIndex != nil {
                hasPinned = true
            }
        case let .forum(pinnedIndex, _, _, _, _):
            if case .index = pinnedIndex {
                hasPinned = true
            }
        }

        let entry: ChatListNodeEntry = .PeerEntry(ChatListNodeEntry.PeerEntryData(
            index: offsetPinnedIndex(entry.index, offset: pinnedIndexOffset),
            presentationData: state.presentationData,
            messages: updatedMessages,
            readState: updatedCombinedReadState,
            isRemovedFromTotalUnreadCount: entry.isMuted,
            draftState: draftState,
            mediaDraftContentType: sgRedacted ? nil : entry.mediaDraftContentType, // SG: Chat Lock
            peer: entry.renderedPeer,
            threadInfo: threadInfo,
            presence: entry.presence,
            hasUnseenMentions: entry.hasUnseenMentions,
            hasUnseenReactions: entry.hasUnseenReactions,
            hasUnseenPollVotes: entry.hasUnseenPollVotes,
            editing: state.editing,
            hasActiveRevealControls: hasActiveRevealControls,
            selected: isSelected,
            inputActivities: inputActivities,
            promoInfo: nil,
            hasFailedMessages: entry.hasFailed,
            isContact: entry.isContact,
            autoremoveTimeout: entry.autoremoveTimeout,
            forumTopicData: sgRedacted ? nil : entry.forumTopicData, // SG: Chat Lock
            topForumTopicItems: sgRedacted ? [] : entry.topForumTopicItems, // SG: Chat Lock
            revealed: threadId == 1 && (state.hiddenItemShouldBeTemporaryRevealed || state.editing),
            storyState: entry.renderedPeer.peerId == accountPeerId ? nil : entry.storyStats.flatMap { stats -> ChatListNodeState.StoryState in
                return ChatListNodeState.StoryState(
                    stats: stats,
                    hasUnseenCloseFriends: stats.hasUnseenCloseFriends
                )
            },
            requiresPremiumForMessaging: entry.isPremiumRequiredToMessage,
            displayAsTopicList: entry.displayAsTopicList,
            sgIsRedacted: sgRedacted // SG: Chat Lock
        ))
        
        if let threadInfo, threadInfo.isHidden {
            hiddenGeneralThread = entry
        } else {
            result.append(entry)
        }
    }
    
    if let hiddenGeneralThread {
        result.append(hiddenGeneralThread)
    }
    
    if !view.hasLater {
        var pinningIndex: UInt16 = UInt16(pinnedIndexOffset == 0 ? 0 : (pinnedIndexOffset - 1))
        
        if let savedMessagesPeer = savedMessagesPeer {
            if !foundPeers.isEmpty {
                var foundPinningIndex: UInt16 = UInt16(foundPeers.count)
                for peer in foundPeers.reversed() {
                    var peers: [EnginePeer.Id: EnginePeer] = [peer.0.id: peer.0]
                    if let chatPeer = peer.1 {
                        peers[chatPeer.id] = chatPeer
                    }
                    
                    let messageIndex = EngineMessage.Index(id: EngineMessage.Id(peerId: peer.0.id, namespace: 0, id: 0), timestamp: 1)
                    result.append(.PeerEntry(ChatListNodeEntry.PeerEntryData(
                        index: .chatList(EngineChatList.Item.Index.ChatList(pinningIndex: foundPinningIndex, messageIndex: messageIndex)),
                        presentationData: state.presentationData,
                        messages: [],
                        readState: nil,
                        isRemovedFromTotalUnreadCount: false,
                        draftState: nil,
                        mediaDraftContentType: nil,
                        peer: EngineRenderedPeer(peerId: peer.0.id, peers: peers, associatedMedia: [:]),
                        threadInfo: nil,
                        presence: nil,
                        hasUnseenMentions: false,
                        hasUnseenReactions: false,
                        hasUnseenPollVotes: false,
                        editing: state.editing,
                        hasActiveRevealControls: false,
                        selected: state.selectedPeerIds.contains(peer.0.id),
                        inputActivities: nil,
                        promoInfo: nil,
                        hasFailedMessages: false,
                        isContact: false,
                        autoremoveTimeout: nil,
                        forumTopicData: nil,
                        topForumTopicItems: [],
                        revealed: false,
                        storyState: nil,
                        requiresPremiumForMessaging: false,
                        displayAsTopicList: false
                    )))
                    if foundPinningIndex != 0 {
                        foundPinningIndex -= 1
                        hasPinned = true
                    }
                }
            }
            
            result.append(.PeerEntry(ChatListNodeEntry.PeerEntryData(
                index: .chatList(EngineChatList.Item.Index.ChatList.absoluteUpperBound.predecessor),
                presentationData: state.presentationData,
                messages: [],
                readState: nil,
                isRemovedFromTotalUnreadCount: false,
                draftState: nil,
                mediaDraftContentType: nil,
                peer: EngineRenderedPeer(peerId: savedMessagesPeer.id, peers: [savedMessagesPeer.id: savedMessagesPeer], associatedMedia: [:]),
                threadInfo: nil,
                presence: nil,
                hasUnseenMentions: false,
                hasUnseenReactions: false,
                hasUnseenPollVotes: false,
                editing: state.editing,
                hasActiveRevealControls: false,
                selected: state.selectedPeerIds.contains(savedMessagesPeer.id),
                inputActivities: nil,
                promoInfo: nil,
                hasFailedMessages: false,
                isContact: false,
                autoremoveTimeout: nil,
                forumTopicData: nil,
                topForumTopicItems: [],
                revealed: false,
                storyState: nil,
                requiresPremiumForMessaging: false,
                displayAsTopicList: false
            )))
        } else {
            if !filteredAdditionalItemEntries.isEmpty {
                for item in filteredAdditionalItemEntries.reversed() {
                    guard case let .chatList(index) = item.item.index else {
                        continue
                    }
                    
                    let promoInfo: ChatListNodeEntryPromoInfo
                    switch item.promoInfo.content {
                    case .proxy:
                        promoInfo = .proxy
                    case let .psa(type, message):
                        promoInfo = .psa(type: type, message: message)
                    }
                    let draftState = item.item.draft.flatMap(ChatListItemContent.DraftState.init)
                    
                    let peerId = index.messageIndex.id.peerId
                    let isSelected = state.selectedPeerIds.contains(peerId)
                    
                    var threadId: Int64 = 0
                    switch item.item.index {
                    case let .forum(_, _, threadIdValue, _, _):
                        threadId = threadIdValue
                    default:
                        break
                    }
                    result.append(.PeerEntry(ChatListNodeEntry.PeerEntryData(
                        index: .chatList(EngineChatList.Item.Index.ChatList(pinningIndex: pinningIndex, messageIndex: index.messageIndex)),
                        presentationData: state.presentationData,
                        messages: item.item.messages,
                        readState: item.item.readCounters,
                        isRemovedFromTotalUnreadCount: item.item.isMuted,
                        draftState: draftState,
                        mediaDraftContentType: item.item.mediaDraftContentType,
                        peer: item.item.renderedPeer,
                        threadInfo: item.item.threadData.flatMap {
                            return ChatListItemContent.ThreadInfo(id: threadId, info: $0.info, isOwnedByMe: $0.isOwnedByMe, isClosed: $0.isClosed, isHidden: $0.isHidden, threadPeer: nil)
                        },
                        presence: item.item.presence,
                        hasUnseenMentions: item.item.hasUnseenMentions,
                        hasUnseenReactions: item.item.hasUnseenReactions,
                        hasUnseenPollVotes: item.item.hasUnseenPollVotes,
                        editing: state.editing,
                        hasActiveRevealControls: ChatListNodeState.ItemId(peerId: peerId, threadId: threadId) == state.peerIdWithRevealedOptions,
                        selected: isSelected,
                        inputActivities: state.peerInputActivities?.activities[ChatListNodePeerInputActivities.ItemId(peerId: peerId, threadId: nil)],
                        promoInfo: promoInfo,
                        hasFailedMessages: item.item.hasFailed,
                        isContact: item.item.isContact,
                        autoremoveTimeout: item.item.autoremoveTimeout,
                        forumTopicData: item.item.forumTopicData,
                        topForumTopicItems: item.item.topForumTopicItems,
                        revealed: state.hiddenItemShouldBeTemporaryRevealed || state.editing,
                        storyState: nil,
                        requiresPremiumForMessaging: false,
                        displayAsTopicList: false
                    )))
                    if pinningIndex != 0 {
                        pinningIndex -= 1
                        hasPinned = true
                    }
                }
            }
        }
        
        if !view.hasLater, case .chatList = mode {
            for groupReference in groupItems {
                let messageIndex = EngineMessage.Index(id: EngineMessage.Id(peerId: EnginePeer.Id(0), namespace: 0, id: 0), timestamp: 1)
                var mappedStoryState: ChatListNodeState.StoryState?
                if let archiveStoryState = state.archiveStoryState {
                    mappedStoryState = archiveStoryState
                }
                #if SG_LITE
                let sgArchivePeers = groupReference.items
                #else
                let sgArchivePeers = groupReference.items.filter { !SecretVaultManager.shared.shouldHide($0.peer.peerId, accountPeerId: accountPeerId) } // SG: Secret Vault — audit #8: the Archive row never names a vault chat
                #endif
                #if SG_LITE
                let sgArchiveMessage = groupReference.topMessage
                #else
                // SG: Chat Lock / Secret Vault — the archive row lists chat names instead of a locked or vault chat's last
                // message (a lite build has neither, docs/lite.md).
                let sgArchiveMessage = groupReference.topMessage.flatMap { ChatLockSession.shared.shouldHideContentGlobally(peerId: $0.id.peerId, accountPeerId: accountPeerId) ? nil : $0 }
                #endif
                result.append(.GroupReferenceEntry(ChatListNodeEntry.GroupReferenceEntryData(
                    index: .chatList(EngineChatList.Item.Index.ChatList(pinningIndex: pinningIndex, messageIndex: messageIndex)),
                    presentationData: state.presentationData,
                    groupId: groupReference.id,
                    peers: sgArchivePeers,
                    message: sgArchiveMessage, // SG: Chat Lock / Secret Vault
                    editing: state.editing,
                    unreadCount: groupReference.unreadCount,
                    revealed: state.hiddenItemShouldBeTemporaryRevealed,
                    hiddenByDefault: hideArchivedFolderByDefault,
                    appearsPinned: hasPinned,
                    storyState: mappedStoryState
                )))
                if pinningIndex != 0 {
                    pinningIndex -= 1
                    hasPinned = true
                }
            }
            
            if displayArchiveIntro {
                //result.append(.ArchiveIntro(presentationData: state.presentationData))
            } else if !contacts.isEmpty && !result.contains(where: { entry in
                if case .PeerEntry = entry {
                    return true
                } else {
                    return false
                }
            }) {
                result.append(.EmptyIntro(presentationData: state.presentationData))
            }
            
            result.append(.HeaderEntry)
        }
        
        if !view.hasLater {
            if case let .peers(_, _, additionalCategories, topPeers, _, _, _) = mode {
                var index = 0
                for category in additionalCategories.reversed() {
                    result.append(.AdditionalCategory(index: index, id: category.id, title: category.title, image: category.icon, appearance: category.appearance, selected: state.selectedAdditionalCategoryIds.contains(category.id), presentationData: state.presentationData))
                    index += 1
                }
                
                index = 0
                for topPeer in topPeers {
                    #if !SG_LITE
                    // Secret Vault: hide vaulted peers from the picker's frequently-contacted row.
                    if SecretVaultManager.shared.shouldHide(topPeer.id, accountPeerId: accountPeerId) { // SG: Secret Vault — keyed (#19)
                        continue
                    }
                    #endif
                    result.append(.TopPeer(index: index, peer: topPeer))
                    index += 1
                }
            } else if case let .peerType(types, hasCreate, _, _) = mode, !result.isEmpty && hasCreate {
                for type in types {
                    switch type {
                    case .group:
                        result.append(.AdditionalCategory(index: 0, id: 0, title: state.presentationData.strings.RequestPeer_CreateNewGroup, image: PresentationResourcesItemList.createGroupIcon(state.presentationData.theme), appearance: .action, selected: false, presentationData: state.presentationData))
                    case .channel:
                        result.append(.AdditionalCategory(index: 0, id: 0, title: state.presentationData.strings.RequestPeer_CreateNewChannel, image: PresentationResourcesItemList.createGroupIcon(state.presentationData.theme), appearance: .action, selected: false, presentationData: state.presentationData))
                    default:
                        break
                    }
                }
            }
        }
    }

    if result.count >= 1, case .HoleEntry = result[result.count - 1] {
        return ([.HeaderEntry], true, fenixHiddenItemCount)
    } else if result.count == 1, case .HoleEntry = result[0] {
        return ([.HeaderEntry], true, fenixHiddenItemCount)
    }
    return (result, view.isLoading, fenixHiddenItemCount)
}
