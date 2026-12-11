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
// The vault list is a `.master` screen pushed above the root chat list and registered with the Chat Lock
// session as the vault's holder; chats opened from it keep it on the stack (`parentGroupId: nil`), so the
// stack is `[Tabs, Vault, Chat]` on iPhone and master `[Tabs, Vault]` + detail `[Chat]` on iPad. Closing the
// vault (resign, background, inactivity, turning it off) evicts all of it at once.
//
// Two ways in, both through the vault PIN (`requireVault(.reveal)`): the visible "Open Secret Vault" row in
// Settings ▸ Zenlygram ▸ Secret Vault (`sgOpenSecretVault(from:)` below, on the root chat list) and, as a
// shortcut, holding the root "Chats" title (`sgSecretVaultRequestOpen`).

/// The title-hold shortcut: the vault PIN, then the vault list. The prompt and recovery sheet are presented
/// from the visible chat-list host, and the vault list is pushed onto its stack. An open vault with an already
/// attached list is reused without a prompt (`requireVault(.reveal)`), popping to that list. Repeated requests
/// join the one prompt on screen. False when nothing was started.
@discardableResult
func sgSecretVaultRequestOpen(_ controller: ChatListControllerImpl, from host: ViewController) -> Bool {
    guard SecretVaultManager.shared.isActive else {
        return false
    }
    // SG: Secret Vault — the vault is on, but the credential a prompt would ask for is not on this iPhone
    // (audit #70). Prompting anyway is a dead end nothing can satisfy, so explain and offer a new PIN.
    guard SecretVaultManager.shared.isOperable else {
        return sgProtectionRecoveryPresentVaultLost(controller, from: host)
    }
    ChatLockSession.shared.requireVault(accountPeerId: controller.context.account.peerId, purpose: .reveal, from: host, completion: { [weak controller, weak host] result in
        guard let controller, let host, case .unlocked = result else {
            return
        }
        sgSecretVaultPresentList(controller, from: host)
    })
    return true
}

extension ChatListControllerImpl {
    /// The visible way in: the "Open Secret Vault" row of Settings ▸ Zenlygram ▸ Secret Vault
    /// (AccountContext `ChatListController`), called on the ROOT chat list. It ends where the title hold ends
    /// — the vault PIN, then the vault list above the Chats tab — but the PIN screen (or the recovery alert) is
    /// shown over `host`, the Settings page that was tapped, so a cancel leaves the user there. Only once the
    /// vault is open are the Settings pages popped, the Chats tab selected and the vault list pushed.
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
        // While another tab is selected this list is not the tab bar's child and has no navigation controller
        // of its own: the root stack is the one the Settings page is in.
        guard let navigationController = host.navigationController as? NavigationController else {
            return
        }
        ChatLockSession.shared.requireVault(accountPeerId: self.context.account.peerId, purpose: .reveal, from: host, completion: { [weak self, weak navigationController] result in
            guard let self, let navigationController, case .unlocked = result else {
                return
            }
            navigationController.popToRoot(animated: false)
            if let tabBarController = navigationController.viewControllers.first as? TabBarController, let index = tabBarController.controllers.firstIndex(where: { $0 === self }) {
                tabBarController.selectedIndex = index
            }
            sgSecretVaultPresentList(self, in: navigationController)
        })
    }
}

/// Pushes the vault list (`.master`) onto `host`'s stack, or pops to the one already in that stack for this
/// account. Only while this account's vault is open: a `.reveal` completion may arrive after the vault closed
/// again (fail closed).
func sgSecretVaultPresentList(_ controller: ChatListControllerImpl, from host: ViewController) {
    guard let navigationController = host.navigationController as? NavigationController else {
        return
    }
    sgSecretVaultPresentList(controller, in: navigationController)
}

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
    let vaultController = ChatListControllerImpl(
        context: controller.context,
        location: .chatList(groupId: .root),
        controlsHistoryPreload: false,
        enableDebugActions: false,
        fenixIsVaultList: true
    )
    vaultController.navigationPresentation = .master
    navigationController.pushViewController(vaultController)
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
