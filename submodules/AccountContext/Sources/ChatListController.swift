import Foundation
import UIKit
import Display
import TelegramCore

public enum ChatListControllerLocation: Equatable {
    case chatList(groupId: EngineChatList.Group)
    case forum(peerId: EnginePeer.Id)
    case savedMessagesChats(peerId: EnginePeer.Id)
}

public protocol ChatListController: ViewController {
    var context: AccountContext { get }
    var location: ChatListControllerLocation { get }
    var lockViewFrame: CGRect? { get }
    
    var isSearchActive: Bool { get }
    func activateSearch(filter: ChatListSearchFilter, query: String?)
    func deactivateSearch(animated: Bool)
    func activateCompose()
    func maybeAskForPeerChatRemoval(peer: EngineRenderedPeer, joined: Bool, deleteGloballyIfPossible: Bool, completion: @escaping (Bool) -> Void, removed: @escaping () -> Void)
    
    func playSignUpCompletedAnimation()
    
    func navigateToFolder(folderId: Int32, completion: @escaping () -> Void)
    
    func openStories(peerId: EnginePeer.Id)
    func openStoriesFromNotification(peerId: EnginePeer.Id, storyId: Int32)
    
    func resetForumStackIfOpen()
    
    func activateEdit()
    func openEmojiStatusSetup()

    // MARK: Zenlygram — Secret Vault: the "Open Secret Vault" row of Settings ▸ Zenlygram ▸ Secret Vault, called on
    // the root chat list (the Chats tab). Asks for the vault PIN over `host`, then shows the vault list above the
    // Chats tab, as holding the "Chats" title does. Does nothing while the vault is off.
    func sgOpenSecretVault(from host: ViewController)
}

public protocol CommunityViewScreen: ViewController {
    
}
