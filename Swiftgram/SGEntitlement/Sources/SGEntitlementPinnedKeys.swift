import Foundation

/// Zenlygram — the entitlement signing keys, pinned in the build (design §4.6).
///
/// **There is no JWKS endpoint and there must never be one.** Fetching keys over the network turns a
/// TLS compromise or a DNS takeover into full entitlement forgery. Two keys ship in every build —
/// the currently active one and the next one — so a server-side key rotation lands without an App
/// Store release, and both `kid`s verify during the overlap.
///
/// Source: `SG_CONFIG.entitlementKeys` (`sg_config.entitlement_keys`, a `kid -> PEM` map). A config
/// that predates the map may carry a single `sg_config.public_key`; it is then used for ANY `kid`,
/// because a one-key config cannot say which kid it is. As soon as `entitlement_keys` is non-empty
/// it is authoritative and an unlisted `kid` is unknown.
///
/// **`public_key` only counts when it parses as a P-256 key.** A config written for upstream
/// Swiftgram can carry a 32-byte Curve25519/Ed25519 key in that slot (upstream's signed inline-query
/// answers read it; this fork has no such protocol), and that is not an entitlement trust anchor.
/// Counting it anyway made `isEmpty` false, which brought the transport live against whatever
/// `api_url` said (upstream Swiftgram's host, by default) and then failed every token as
/// `.malformed`. One `p256X963` parse keeps another algorithm's key out of the trust decision.
public struct SGEntitlementPinnedKeys: Equatable {
    /// `kid` -> PEM or base64 SPKI DER.
    public let keysByKid: [String: String]
    /// The legacy single-key slot, used only while `keysByKid` is empty.
    public let fallbackKey: String?

    public init(keysByKid: [String: String], fallbackKey: String? = nil) {
        self.keysByKid = keysByKid
        self.fallbackKey = fallbackKey
    }

    public var isEmpty: Bool {
        return self.keysByKid.isEmpty && self.fallbackKey == nil
    }

    public func value(forKid kid: String) -> String? {
        if let value = self.keysByKid[kid] {
            return value
        }
        if self.keysByKid.isEmpty {
            return self.fallbackKey
        }
        return nil
    }
}
