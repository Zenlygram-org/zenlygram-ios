import Foundation
import Postbox
import SGProtectedStore

public extension SecretVaultManager {
    /// The vault may be opened and changed: it is active AND no vault-side recovery is pending. Every
    /// mutating or revealing entry point (context menu "Add to Vault", the vault list, the Settings
    /// "Open Secret Vault" row, the title hold) asks this instead of `isActive`.
    var isOperable: Bool {
        return self.isActive && SGProtectedStore.shared.recovery.intersection(.vaultAny).isEmpty
    }

    /// Audit #74: vault members with no mute record left, but ONLY once the bookkeeping itself is provably
    /// gone — after a restore the records (an app-private, device-only keychain blob) are lost while the chats
    /// stay muted forever on the server. Empty otherwise, because a member with no record is the normal case
    /// for a chat the user had already muted themselves when they vaulted it: nothing was recorded then and
    /// nothing may be unmuted now. The Settings teardown unmutes exactly what this returns, and only while the
    /// chats are still muted forever, so a mute the user set in the meantime is never clobbered either.
    func vaultMembersMissingMuteRecords(accountPeerId: PeerId) -> Set<PeerId> {
        guard self.vaultMuteBookkeepingIsLost(accountPeerId: accountPeerId) else {
            return Set()
        }
        let members = SGProtectedStore.shared.vaultMemberIds(accountPeerId: accountPeerId.toInt64()) ?? []
        guard !members.isEmpty else {
            return Set()
        }
        let recorded = Set((self.vaultMuteRecords()[accountPeerId] ?? [:]).keys.map { $0.toInt64() })
        return Set(members.subtracting(recorded).map { PeerId($0) })
    }
}
