import Foundation
import UniformTypeIdentifiers
import SGItemListUI
import UndoUI
import AccountContext
import Display
import TelegramCore
import Postbox
import ItemListUI
import SwiftSignalKit
import TelegramPresentationData
import PresentationDataUtils
import TelegramUIPreferences
import SettingsUI

// Optional
import SGSimpleSettings
import SGLogging


private enum SGProControllerSection: Int32, SGItemListSection {
    case base
    case appearance
    case footer
}

private enum SGProDisclosureLink: String {
    case sessionBackupManager
    case appIcons
}

// MARK: Zenlygram — no switches and no one-from-many rows on this screen: upstream Swiftgram's input toolbar,
// message filter and custom app badge were removed on 2026-12-10, its pinned-message and mention/reply
// notification settings on 2026-12-11. Caseless, like `SGProAction` below, because `SGItemListArguments` is
// generic over them.
private enum SGProToggles: Hashable {
}

private enum SGProOneFromManySetting: Hashable {
}

// MARK: Zenlygram — no actions on this screen.
//
// It used to carry a "Reset Pro" row for upstream Swiftgram's own Pro flag (design §8.3 item 16), a
// DEBUG-only row wired to a handler that was compiled into RELEASE. That flag was not the Zenlygram
// subscription and is gone; Zenlygram Pro is `SGEntitlement`, and the one debug affordance that
// resets the local purchase state lives in `SGDebugUI` under `#if DEBUG`, where a debug affordance
// belongs.
//
// The enum stays (caseless) because `SGItemListArguments` is generic over it; its `action:` closure
// now takes its default no-op.
private enum SGProAction: Hashable {
}

private typealias SGProControllerEntry = SGItemListUIEntry<SGProControllerSection, SGProToggles, AnyHashable, SGProOneFromManySetting, SGProDisclosureLink, SGProAction>

private func SGProControllerEntries(presentationData: PresentationData) -> [SGProControllerEntry] {
    var entries: [SGProControllerEntry] = []
    let lang = presentationData.strings.baseLanguageCode
    
    let id = SGItemListCounter()
    
    entries.append(.disclosure(id: id.count, section: .base, link: .sessionBackupManager, text: "SessionBackup.Title".i18n(lang)))
    
    entries.append(.header(id: id.count, section: .appearance, text: presentationData.strings.Appearance_Title.uppercased(), badge: nil))
    entries.append(.disclosure(id: id.count, section: .appearance, link: .appIcons, text: presentationData.strings.Appearance_AppIcon))

    return entries
}

public func okUndoController(_ text: String, _ presentationData: PresentationData) -> UndoOverlayController {
    return UndoOverlayController(presentationData: presentationData, content: .succeed(text: text, timeout: nil, customUndoText: nil), elevatedLayout: false, action: { _ in return false })
}

public func sgProController(context: AccountContext) -> ViewController {
    var pushControllerImpl: ((ViewController) -> Void)?

    let simplePromise = ValuePromise(true, ignoreRepeated: false)
    
    let arguments = SGItemListArguments<SGProToggles, AnyHashable, SGProOneFromManySetting, SGProDisclosureLink, SGProAction>(context: context, openDisclosureLink: { link in
        let presentationData = context.sharedContext.currentPresentationData.with { $0 }
        switch (link) {
            case .sessionBackupManager:
                pushControllerImpl?(sgSessionBackupManagerController(context: context, presentationData: presentationData))
            case .appIcons:
                pushControllerImpl?(themeSettingsController(context: context, focusOnItemTag: .icon))
        }
    })
    
    let signal = combineLatest(context.sharedContext.presentationData, simplePromise.get())
    |> map { presentationData, _ ->  (ItemListControllerState, (ItemListNodeState, Any)) in
        
        let entries = SGProControllerEntries(presentationData: presentationData)
        
        let controllerState = ItemListControllerState(presentationData: ItemListPresentationData(presentationData), title: .text("Zenlygram Pro"), leftNavigationButton: nil, rightNavigationButton: nil, backNavigationButton: ItemListBackButton(title: presentationData.strings.Common_Back))
        
        let listState = ItemListNodeState(presentationData: ItemListPresentationData(presentationData), entries: entries, style: .blocks, ensureVisibleItemTag: /*focusOnItemTag*/ nil, initialScrollToItem: nil /* scrollToItem*/ )
        
        return (controllerState, (listState, arguments))
    }
    
    let controller = ItemListController(context: context, state: signal)
    pushControllerImpl = { [weak controller] c in
        (controller?.navigationController as? NavigationController)?.pushViewController(c)
    }
    // Workaround
    let _ = pushControllerImpl
    
    return controller
}


