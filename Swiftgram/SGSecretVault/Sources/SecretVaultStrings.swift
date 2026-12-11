import Foundation
import SGSimpleSettings

/// Localized strings for the Secret Vault feature (the vault screen, the chat context menu, its undo toast
/// and the folder-link notice). Self-contained en/uz/ru so the module never has to touch the central
/// FenixuzL10n. Every member has a reader: a text no screen shows does not stay here (5.6 round 4).
public enum SecretVaultStrings {

    // MARK: - Vault screen

    public static var screenTitle: String {
        localized(en: "Secret Vault", uz: "Maxfiy seyf", ru: "Секретное хранилище")
    }

    public static var emptyTitle: String {
        localized(en: "No hidden chats", uz: "Yashirin chatlar yo'q", ru: "Нет скрытых чатов")
    }

    public static var emptyText: String {
        localized(
            en: "Chats you hide will appear here and stay out of your main list.",
            uz: "Berkitgan chatlaringiz shu yerda ko'rinadi va asosiy ro'yxatda chiqmaydi.",
            ru: "Скрытые чаты появятся здесь и не будут показываться в основном списке."
        )
    }

    // MARK: - Chat context menu

    /// Chat-row long-press context-menu labels.
    public static var menuAddToVault: String {
        localized(en: "Add to Vault", uz: "Seyfga qo'shish", ru: "Добавить в хранилище")
    }

    public static var menuRemoveFromVault: String {
        localized(en: "Remove from Vault", uz: "Seyfdan olib tashlash", ru: "Убрать из хранилища")
    }

    /// Confirmation before a chat leaves the vault (there is no Undo: re-adding goes through the add path again).
    /// Neutral on purpose: it never names the chat.
    public static var removeFromVaultConfirmTitle: String {
        localized(en: "Remove from Vault?", uz: "Seyfdan olib tashlansinmi?", ru: "Убрать из хранилища?")
    }

    public static var removeFromVaultConfirmText: String {
        localized(
            en: "This chat will appear in your chat list again.",
            uz: "Bu chat yana chatlar ro'yxatingizda ko'rinadi.",
            ru: "Этот чат снова появится в списке чатов."
        )
    }

    public static var removeFromVaultConfirmAction: String {
        localized(en: "Remove", uz: "Olib tashlash", ru: "Убрать")
    }

    // MARK: - Undo toast

    public static func movedToVault(count: Int) -> String {
        if count <= 1 {
            return localized(en: "Chat hidden", uz: "Chat berkitildi", ru: "Чат скрыт")
        }
        return localized(
            en: "\(count) chats hidden",
            uz: "\(count) ta chat berkitildi",
            ru: "\(count) чатов скрыто"
        )
    }

    public static func removedFromVault(count: Int) -> String {
        if count <= 1 {
            return localized(en: "Chat unhidden", uz: "Chat ochildi", ru: "Чат показан")
        }
        return localized(
            en: "\(count) chats unhidden",
            uz: "\(count) ta chat ochildi",
            ru: "\(count) чатов показано"
        )
    }

    public static var undo: String {
        localized(en: "Undo", uz: "Bekor qilish", ru: "Отменить")
    }

    // MARK: - Folder invite link (audit #82)

    /// Confirmation before saving a changed folder link that still carries vault chats (they are not listed
    /// there, so saving drops them from the link). Generic on purpose: it names no chat and does not mention
    /// the vault.
    public static var folderLinkHiddenChatsRemoved: String {
        localized(
            en: "Chats that aren't shown here will be removed from this link.",
            uz: "Bu yerda ko'rsatilmagan chatlar ushbu havoladan olib tashlanadi.",
            ru: "Чаты, которые здесь не показаны, будут удалены из этой ссылки."
        )
    }

    // MARK: - Helper

    private static func localized(en: String, uz: String, ru: String) -> String {
        let lang = SGSimpleSettings.shared.languageCode
        switch lang {
        case "uz": return uz
        case "ru": return ru
        default:   return en
        }
    }
}
