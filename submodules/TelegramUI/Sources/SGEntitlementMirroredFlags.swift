import Foundation
// Zenlygram — a lite build has no entitlement (docs/lite.md); it never sells either, so this file compiles to nothing
// there.
#if !SG_LITE
import SGEntitlement
#endif
import SGSimpleSettings

// MARK: Zenlygram — a build that sells only (`SG_PAYMENTS`, App Store Guideline 5.6).
//
// A build that sells nothing has no entitlement decision and no capture flag (`SGSimpleSettings` and
// `TelegramCore` compile `editHistoryCaptureBlocked` only with `SG_PAYMENTS`): whether deleted and edited
// messages are kept is decided by the user's own settings alone, and this file compiles to nothing there.
//
// In a build that sells, this is the one app-group flag the Postbox replay reads before it keeps a NEW
// deleted or edited message (`SGSimpleSettings.editHistoryCaptureBlocked`). Reading or removing what was
// already kept never reads it, and nothing here touches the network. `SGEntitlement` mirrors its whole
// decision for the extensions (`SGEntitlementMirrorStore`), and this file mirrors the one derived flag a
// place that cannot link `SGEntitlement` needs: new retained-history capture (`createRetainedHistoryRecord`)
// runs inside `TelegramCore`'s Postbox replay, in the app and in the Notification Service, and
// `TelegramCore` must not pull in a UIKit module. An unknown decision (no account yet) leaves the stored
// value alone — see `SGEntitlementRetainedHistoryCapture`.
//
// Called once at startup and again on every `SGEntitlement.didChangeNotification`.
#if SG_PAYMENTS
func sgUpdateEntitlementMirroredFlags() {
    guard let blocked = SGEntitlement.shared.retainedHistoryCaptureBlockedFlag else {
        return
    }
    if SGSimpleSettings.shared.editHistoryCaptureBlocked != blocked {
        SGSimpleSettings.shared.editHistoryCaptureBlocked = blocked
    }
}
#endif
