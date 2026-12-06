import Foundation
import TelegramPresentationData

// MARK: - Public API
//
// Usage:
//   SGTasksL10n(presentationData.strings).tab_tasks
//   SGTasksL10n.from(languageCode: "uz").tasks_relative_today
//
// Languages shipped: en (default), uz, ru. Anything else falls back to en.
//
// Why this lives in a Fenixuz submodule (not in Telegram/Telegram-iOS/*.lproj/Localizable.strings):
// adding our keys to Telegram's strings file would conflict on every `git pull upstream`.
// All Fenixuz strings live here so upstream merges stay clean.

public struct SGTasksL10n {
    private let langCode: String

    public init(_ strings: PresentationStrings) {
        self.langCode = strings.primaryComponent.languageCode
    }

    public init(languageCode: String) {
        self.langCode = languageCode
    }

    public static func from(languageCode: String) -> SGTasksL10n {
        SGTasksL10n(languageCode: languageCode)
    }

    // Internal (not private) so the per-screen extensions (SGTasksL10n+Board.swift) share them.
    func pick(en: String, uz: String, ru: String) -> String {
        switch langCode {
        case "uz": return uz
        case "ru": return ru
        default:   return en
        }
    }

    // MARK: - Tab + Tasks screens

    public var tab_tasks: String {
        pick(en: "Tasks", uz: "Vazifalar", ru: "Задачи")
    }

    public var tasks_segment_scheduled: String {
        pick(en: "Scheduled", uz: "Rejalashtirilgan", ru: "Запланированные")
    }

    public var tasks_segment_todo: String {
        pick(en: "To-Do", uz: "Vazifalar", ru: "Задачи")
    }

    public var tasks_relative_today: String {
        pick(en: "Today", uz: "Bugun", ru: "Сегодня")
    }

    public var tasks_relative_tomorrow: String {
        pick(en: "Tomorrow", uz: "Ertaga", ru: "Завтра")
    }

    public var tasks_relative_yesterday: String {
        pick(en: "Yesterday", uz: "Kecha", ru: "Вчера")
    }

    public var tasks_scheduled_empty: String {
        pick(
            en: "📅\n\nNo scheduled messages\n\nTap the “+” button above\nto add your first plan.",
            uz: "📅\n\nRejalashtirilgan xabarlar yoʻq\n\nYuqoridagi “+” tugmasini bosib\nbirinchi rejani qoʻshing.",
            ru: "📅\n\nНет запланированных сообщений\n\nНажмите кнопку «+» выше,\nчтобы добавить первый план."
        )
    }

    public var tasks_scheduled_empty_short: String {
        pick(
            en: "No scheduled messages.\nTap “+” to add a new task.",
            uz: "Rejalashtirilgan xabarlar yoʻq.\n\"+\" tugmasini bosib yangi task qoʻshing.",
            ru: "Запланированных сообщений нет.\nНажмите «+», чтобы добавить новую задачу."
        )
    }

    // Zenlygram — Tasks redesign: a task's container is called a "list" everywhere in the UI (the
    // storage keeps calling it a folder). The legacy folder screen reads the same strings.
    public var tasks_folders_empty: String {
        pick(
            en: "No lists yet. Tap “+” to create one.",
            uz: "Hozircha roʻyxatlar yoʻq. Yaratish uchun “+” tugmasini bosing.",
            ru: "Списков пока нет. Нажмите «+», чтобы создать список."
        )
    }

    public var tasks_folders_empty_short: String {
        pick(
            en: "You don't have any lists yet. Add one.",
            uz: "Sizda hozircha roʻyxatlar yoʻq. Yangi qoʻshing.",
            ru: "У вас пока нет списков. Добавьте новый."
        )
    }

    public var tasks_items_empty: String {
        pick(
            en: "No tasks yet. Add a new one.",
            uz: "Sizda hozircha vazifalar yoʻq. Yangi qoʻshing.",
            ru: "Задач пока нет. Добавьте новую."
        )
    }

    public var tasks_newFolder_title: String {
        pick(en: "New List", uz: "Yangi roʻyxat", ru: "Новый список")
    }

    public var tasks_newFolder_prompt: String {
        pick(en: "Enter list name", uz: "Roʻyxat nomini kiriting", ru: "Введите название списка")
    }

    public var tasks_newTask_title: String {
        pick(en: "New Task", uz: "Yangi Vazifa", ru: "Новая задача")
    }

    public var tasks_newTask_prompt: String {
        pick(en: "Enter task name", uz: "Vazifa nomini kiriting", ru: "Введите название задачи")
    }

    // MARK: - SG: Tasks — audit #36 / #45 (free-text alert, rename, delete confirmation)

    public var tasks_newFolder_placeholder: String {
        pick(en: "List name", uz: "Roʻyxat nomi", ru: "Название списка")
    }

    public var tasks_newTask_placeholder: String {
        pick(en: "Task", uz: "Vazifa", ru: "Задача")
    }

    public var tasks_renameFolder_title: String {
        pick(en: "Rename List", uz: "Roʻyxatni qayta nomlash", ru: "Переименовать список")
    }

    public var tasks_renameTask_title: String {
        pick(en: "Rename Task", uz: "Vazifani qayta nomlash", ru: "Переименовать задачу")
    }

    public var tasks_action_rename: String {
        pick(en: "Rename", uz: "Qayta nomlash", ru: "Переименовать")
    }

    public var tasks_deleteFolder_title: String {
        pick(en: "Delete List?", uz: "Roʻyxat oʻchirilsinmi?", ru: "Удалить список?")
    }

    /// Delete-confirmation body; names how many tasks disappear with the list.
    public func tasks_deleteFolder_text(taskCount: Int) -> String {
        if taskCount == 0 {
            return pick(
                en: "This will delete the list. This cannot be undone.",
                uz: "Roʻyxat oʻchiriladi. Buni qaytarib boʻlmaydi.",
                ru: "Список будет удалён. Это действие нельзя отменить."
            )
        }
        switch langCode {
        case "uz":
            return "Roʻyxat va undagi \(taskCount) ta vazifa oʻchiriladi. Buni qaytarib boʻlmaydi."
        case "ru":
            // Nominative (it is part of the subject): 1 задача, 2 задачи, 5 задач.
            let word = countRuWord(taskCount, one: "задача", few: "задачи", many: "задач")
            return "Список и \(taskCount) \(word) в нём будут удалены. Это действие нельзя отменить."
        default:
            let word = taskCount == 1 ? "task" : "tasks"
            return "This will delete the list and its \(taskCount) \(word). This cannot be undone."
        }
    }

    public var tasks_action_openChat: String {
        pick(en: "Go to Chat", uz: "Chatga oʻtish", ru: "Перейти в чат")
    }

    public var tasks_action_open: String {
        pick(en: "Open", uz: "Ochish", ru: "Открыть")
    }

    public var tasks_sendTo_title: String {
        pick(en: "Send to whom?", uz: "Kimga yuborish?", ru: "Кому отправить?")
    }

    public var tasks_listTitle: String {
        pick(en: "Task List", uz: "Vazifalar roʻyxati", ru: "Список задач")
    }

    // MARK: - Section headers (with formatted counts)

    public var tasks_section_scheduled_header: String {
        pick(en: "SCHEDULED", uz: "REJALASHTIRILGAN", ru: "ЗАПЛАНИРОВАНО")
    }

    public func tasks_section_scheduled_headerWithCount(_ count: Int) -> String {
        let pluralWord: String
        switch langCode {
        case "uz": pluralWord = "TA"
        case "ru": pluralWord = countRuWord(count, one: "ЗАДАЧА", few: "ЗАДАЧИ", many: "ЗАДАЧ")
        default:   pluralWord = count == 1 ? "TASK" : "TASKS"
        }
        return "\(tasks_section_scheduled_header) — \(count) \(pluralWord)"
    }

    public var tasks_section_folders_header: String {
        pick(en: "LISTS", uz: "ROʻYXATLAR", ru: "СПИСКИ")
    }

    public func tasks_section_folders_headerWithCount(_ count: Int) -> String {
        let word: String
        switch langCode {
        case "uz": word = "TA"
        case "ru": word = countRuWord(count, one: "СПИСОК", few: "СПИСКА", many: "СПИСКОВ")
        default:   word = count == 1 ? "LIST" : "LISTS"
        }
        return "\(tasks_section_folders_header) — \(count) \(word)"
    }

    public func tasks_section_folders_headerWithProgress(folders: Int, done: Int, total: Int) -> String {
        let suffix: String
        switch langCode {
        case "uz": suffix = "\(done)/\(total) BAJARILDI"
        case "ru": suffix = "\(done)/\(total) ВЫПОЛНЕНО"
        default:   suffix = "\(done)/\(total) DONE"
        }
        return "\(tasks_section_folders_headerWithCount(folders)) · \(suffix)"
    }

    // Russian plural helper: 1 → one, 2-4 → few, 0 / 5+ → many. Internal for SGTasksL10n+Board.swift.
    func countRuWord(_ count: Int, one: String, few: String, many: String) -> String {
        let mod10 = count % 10
        let mod100 = count % 100
        if mod10 == 1 && mod100 != 11 { return one }
        if mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14) { return few }
        return many
    }

    // MARK: - Date helpers

    /// Returns the appropriate `Locale` for date formatting in the user's language.
    public var dateLocale: Locale {
        switch langCode {
        case "uz": return Locale(identifier: "uz_UZ")
        case "ru": return Locale(identifier: "ru_RU")
        default:   return Locale(identifier: "en_US")
        }
    }

    public func tasks_relative_format(today: Bool, tomorrow: Bool, yesterday: Bool, time: String) -> String {
        if today { return "\(tasks_relative_today), \(time)" }
        if tomorrow { return "\(tasks_relative_tomorrow), \(time)" }
        if yesterday { return "\(tasks_relative_yesterday), \(time)" }
        return time
    }
}
