import Foundation

/// Zenlygram — how one account's refresh ended.
enum SGEntitlementRefreshAttempt: Equatable {
    /// The scheduler decided not to send, or the account holds no session.
    case notAttempted
    /// A verified token was stored under the captured session.
    case adopted
    /// The server answered, but nothing was stored: the captured session was logged out, re-bound or
    /// rotated past meanwhile, or the token did not verify. The stored session stands.
    case notAdopted
    /// Transport failure, a refusal or a 401 (or, in a build that sells, the push deadline). The
    /// stored session stands (I2).
    case failed
}

/// Zenlygram — what became of a `POST /entitlement/refresh` (`SGEntitlementClient.rotateEntitlement`).
enum SGEntitlementRotationOutcome: Equatable {
    /// The successor refresh token is persisted for the presented session.
    case rotated(SGEntitlementRefreshResult)
    /// The server rotated, but the presented session is no longer the account's (a logout or a
    /// re-bind landed meanwhile): nothing was stored. Not a transport failure.
    case sessionChanged
    /// The Keychain refused the successor, after one retry. The old token stays (60 s overlap).
    case notPersisted
    /// The request itself failed.
    case failed(SGEntitlementRequestError)
}

/// Zenlygram — the refresh calls, injectable so the response handling runs in tests against the real
/// store, verifier and session precondition (a fake `rotate` stubs only the HTTP answer and persists
/// it with `SGEntitlementClient.persistRotation`, exactly as the client does).
///
/// A build that sells has two: the non-rotating `GET /entitlement` and the rotation, which also
/// delivers the APNs token. A build that sells nothing has the rotation alone, without a push token
/// (`SGEntitlementClient.rotateEntitlement(credential:)`): it never fetches an entitlement decision.
struct SGEntitlementRefreshTransport {
    #if SG_PAYMENTS
    let fetch: (SGEntitlementSessionCredential) async -> Result<String, SGEntitlementRequestError>
    let rotate: (SGEntitlementSessionCredential, String?) async -> SGEntitlementRotationOutcome
    #else
    let rotate: (SGEntitlementSessionCredential) async -> SGEntitlementRotationOutcome
    #endif

    static func live(_ client: SGEntitlementClient) -> SGEntitlementRefreshTransport {
        #if SG_PAYMENTS
        return SGEntitlementRefreshTransport(
            fetch: { credential in
                return await client.fetchEntitlement(credential: credential).map { $0.entitlement }
            },
            rotate: { credential, pushToken in
                return await client.rotateEntitlement(credential: credential, pushToken: pushToken)
            }
        )
        #else
        return SGEntitlementRefreshTransport(
            rotate: { credential in
                return await client.rotateEntitlement(credential: credential)
            }
        )
        #endif
    }
}

extension SGEntitlement {
    /// Accounts a refresh considers: the active one first, then every other account signed in on
    /// the install (each holds a session of its own).
    static func refreshTargets(active: Int64?, known: [Int64]) -> [Int64] {
        var targets: [Int64] = []
        if let active {
            targets.append(active)
        }
        for account in known where !targets.contains(account) {
            targets.append(account)
        }
        return targets
    }
}
