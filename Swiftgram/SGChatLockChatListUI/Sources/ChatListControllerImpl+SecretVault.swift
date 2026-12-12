// Zenlygram — the whole file is the Secret Vault's: a lite build (docs/lite.md) has no Secret Vault and compiles none
// of it; its hooks in ChatListController.swift (and the `sgOpenSecretVault` requirement of AccountContext's
// ChatListController) sit under `#if !SG_LITE` too.
#if !SG_LITE
import Foundation
import UIKit
import Display
import TelegramCore
import AccountContext
import SGChatLock
import SGSecretVault

// Zenlygram — Secret Vault glue for ChatListUI (audit batch 3, #12; compiled into ChatListUI; hooks in
// ChatListController.swift are tagged `// SG: Secret Vault`).
//
// The vault list is a `.master` screen pushed above the Settings page that opened it and registered with the Chat
// Lock session as the vault's holder. The first chat opened from it keeps it on the stack (`parentGroupId: nil`)
// and, by navigateToChatController's default, drops the Settings pages beneath it (only the tab bar and chat lists
// stay), so the stack is `[Tabs, Vault, Chat]` on iPhone and master `[Tabs, Vault]` + detail `[Chat]` on iPad.
// Closing the vault (resign, background, inactivity, turning it off) evicts the vault list and everything above it.
//
// One way in, through the vault PIN (`requireVault(.reveal)`): the "Open Secret Vault" row in Settings ▸ Zenlygram ▸
// Secret Vault (`sgOpenSecretVault(from:)` below, on the root chat list). The chat list itself carries no vault
// gesture (5.6 round 4).

extension ChatListControllerImpl {
    /// The way in: the "Open Secret Vault" row of Settings ▸ Zenlygram ▸ Secret Vault (AccountContext
    /// `ChatListController`), called on the ROOT chat list, which builds the vault list. The PIN screen (or the
    /// recovery alert) is shown over `host`, the Settings page that was tapped, so a cancel leaves the user there.
    /// Once the vault is open the vault list is pushed onto `host`'s stack, above that page. No tab is switched (a
    /// switch made here left the tab bar highlighting Settings over the Chats list): Back returns to the page.
    public func sgOpenSecretVault(from host: ViewController) {
        guard !self.fenixIsVaultList, case .chatList(groupId: .root) = self.location else {
            return
        }
        guard SecretVaultManager.shared.isActive else {
            return
        }
        // Audit #70: no PIN screen for a credential that is not on this iPhone; the recovery alert instead.
        guard SecretVaultManager.shared.isOperable else {
            sgProtectionRecoveryPresentVaultLost(self, from: host)
            return
        }
        guard let navigationController = host.navigationController as? NavigationController else {
            return
        }
        ChatLockSession.shared.requireVault(accountPeerId: self.context.account.peerId, purpose: .reveal, from: host, completion: { [weak self, weak navigationController] result in
            guard let self, let navigationController, case .unlocked = result else {
                return
            }
            sgSecretVaultPresentList(self, in: navigationController)
        })
    }
}

/// Pushes the vault list (`.master`) onto `navigationController`, or pops to the one already in that stack for this
/// account. Only while this account's vault is open: a `.reveal` completion may arrive after the vault closed
/// again (fail closed).
private func sgSecretVaultPresentList(_ controller: ChatListControllerImpl, in navigationController: NavigationController) {
    let accountPeerId = controller.context.account.peerId
    guard ChatLockSession.shared.isVaultOpen(accountPeerId: accountPeerId) else {
        return
    }
    if let existing = navigationController.viewControllers.first(where: { candidate in
        guard let candidate = candidate as? ChatListControllerImpl else {
            return false
        }
        return candidate.fenixIsVaultList && candidate.context.account.peerId == accountPeerId
    }) {
        let _ = navigationController.popToViewController(existing, animated: true)
        return
    }
    let vaultController = SGSecretVaultListController(context: controller.context)
    vaultController.navigationPresentation = .master
    navigationController.pushViewController(vaultController)
}

/// The vault list: the root chat list with `fenixIsVaultList` set. A subclass rather than an init parameter, so the
/// chat list's public initializer names no vault (the base class reads the flag in its own init, for the title).
final class SGSecretVaultListController: ChatListControllerImpl {
    override var fenixIsVaultList: Bool {
        return true
    }

    init(context: AccountContext) {
        super.init(context: context, location: .chatList(groupId: .root), controlsHistoryPreload: false, enableDebugActions: false)
    }

    required init(coder aDecoder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }
}

/// Fail closed: a vault list on screen without an open vault removes itself from its stack. Called from
/// viewDidAppear and from layout updates, so the removal itself runs on the next runloop (never inside a
/// navigation layout pass) after re-checking.
func sgSecretVaultListDidAppear(_ controller: ChatListControllerImpl) {
    guard controller.fenixIsVaultList, !ChatLockSession.shared.isVaultOpen(accountPeerId: controller.context.account.peerId) else {
        return
    }
    DispatchQueue.main.async { [weak controller] in
        guard let controller, !ChatLockSession.shared.isVaultOpen(accountPeerId: controller.context.account.peerId) else {
            return
        }
        guard let navigationController = controller.navigationController as? NavigationController, let index = navigationController.viewControllers.firstIndex(where: { $0 === controller }) else {
            return
        }
        navigationController.setViewControllers(Array(navigationController.viewControllers.prefix(index)), animated: false)
    }
}

/// The navigate call's `parentGroupId`: nil from the vault list, so the vault list stays on the stack.
func sgSecretVaultParentGroupId(_ controller: ChatListControllerImpl, _ defaultValue: EnginePeerGroupId) -> EnginePeerGroupId? {
    return controller.fenixIsVaultList ? nil : defaultValue
}
#endif
