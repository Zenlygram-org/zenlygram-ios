import Foundation
import Postbox

// Zenlygram — whether the server still has a message. Code that both builds compile (the chat bubbles, the context
// menus, media fetches, reactions, translation, forwarding) asks this before it sends anything about a message or
// fetches its media. A full build keeps a copy of a message someone else deleted (Message/DeletedMessageAttribute.swift,
// State/SGMessageRetention.swift): the server copy of that message is gone. A lite build (`SG_LITE`, docs/lite.md)
// keeps no deleted message, so the answer there is always false, as in Telegram.
//
// Both getters are `@_alwaysEmitIntoClient`: their body is compiled into every caller instead of being called in
// TelegramCore. In a lite build each caller sees the constant `false`, and an optimized build drops the caller's
// kept-copy branch with it, whole-module or not (without the attribute only cross-module optimization could). The
// bodies may name public API only, in both builds and in Telegram-Mac, which shares this module.

public extension Message {
    /// True for a message this device keeps after the server deleted it: nothing may be sent about it, and media it
    /// never downloaded cannot be fetched. Always false in a lite build.
    @_alwaysEmitIntoClient
    var sgServerCopyGone: Bool {
        #if SG_LITE
        return false
        #else
        for attribute in self.attributes {
            if attribute is DeletedMessageAttribute {
                return true
            }
        }
        return false
        #endif
    }
}

public extension EngineMessage {
    /// See `Message.sgServerCopyGone`. Always false in a lite build.
    @_alwaysEmitIntoClient
    var sgServerCopyGone: Bool {
        #if SG_LITE
        return false
        #else
        for attribute in self.attributes {
            if attribute is DeletedMessageAttribute {
                return true
            }
        }
        return false
        #endif
    }
}
