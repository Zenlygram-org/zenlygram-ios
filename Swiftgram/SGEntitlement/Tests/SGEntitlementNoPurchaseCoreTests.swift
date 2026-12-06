import XCTest
import CryptoKit
@testable import SGEntitlement

#if !SG_PAYMENTS // whole file: the rules of a build that sells nothing (the purchase suites run only with payments)

/// Zenlygram — what the entitlement decides in a build that sells nothing (the purchase-code
/// boundary, App Store Guideline 5.6). Such a build has no paid mode, no purchase and no grace: it
/// compiles none of that code, so there is nothing for these tests to switch off — they pin what is
/// left. The shipped set is always granted, whatever the cached token says; a linked account's
/// genuine grant can only add to it; the purchase refusals, proofs and sources are not in the build.
///
/// Pure rules only: runs on the macOS host through `run-policy-core-tests.sh` (its second pass,
/// without `SG_PAYMENTS`) and in the Bazel suite of a configuration that sells nothing.
final class SGEntitlementNoPurchaseCoreTests: XCTestCase {
    private let key = P256.Signing.PrivateKey()
    private let kid = "k2026a"
    private let iat: Int64 = 1_790_000_000
    private let base: Set<String> = ["vault", "chatlock", "tasks", "edithistory"]

    private var pinned: SGEntitlementPinnedKeys {
        return SGEntitlementTestToken.pinned(self.key, kid: self.kid)
    }

    override func setUp() {
        super.setUp()
        SGEntitlementTokenVerifier.resetKeyCacheForTesting()
    }

    private func at(_ offset: TimeInterval) -> Date {
        return Date(timeIntervalSince1970: TimeInterval(self.iat) + offset)
    }

    private func token(key: P256.Signing.PrivateKey? = nil, account: SGEntitlementTestToken.AccountClaims, until: String? = "2030-01-01T00:00:00Z") -> SGEntitlementCachedToken {
        let jws = SGEntitlementTestToken.make(
            key: key ?? self.key,
            kid: self.kid,
            payload: SGEntitlementTestToken.claims(until: until, iat: self.iat, exp: self.iat + 72 * 3600, account: account)
        )
        return SGEntitlementCachedToken(jws: jws, boundDeviceId: "01JB8R")
    }

    private func decide(_ cached: SGEntitlementCachedToken?, at offset: TimeInterval = 60, enforcement: SGEntitlementEnforcement = .enforcing) -> SGEntitlementEvaluator.Decision {
        return SGEntitlementEvaluator.evaluate(cached: cached, pinnedKeys: self.pinned, now: self.at(offset), enforcement: enforcement)
    }

    // MARK: - The decision

    func test_withNoTokenTheShippedSetIsGranted_withNoHorizon() {
        let decision = self.decide(nil)
        XCTAssertEqual(decision.state, .unlocked(capabilities: self.base))
        XCTAssertEqual(decision.source, .freeAccess)
        XCTAssertEqual(decision.validUntil, Date.distantFuture, "nothing here ever ends")
        XCTAssertNil(decision.claims)
        XCTAssertNil(decision.tokenFailure)
    }

    func test_aTokenThatDoesNotVerifyTakesNothingAway_andItsFailureIsStillReported() {
        let forged = self.token(key: P256.Signing.PrivateKey(), account: .mirrorLegacy)
        let decision = self.decide(forged)
        XCTAssertEqual(decision.state, .unlocked(capabilities: self.base))
        XCTAssertEqual(decision.source, .freeAccess)
        XCTAssertEqual(decision.validUntil, Date.distantFuture)
        XCTAssertEqual(decision.tokenFailure, .badSignature, "the failure still reaches the caller (an unknown kid still asks for an update)")
        XCTAssertNil(decision.claims)
    }

    func test_aGenuineGrantOnlyAddsToTheShippedSet_untilItsOwnHorizon() {
        let grant = self.token(account: .explicit(ent: ["vault", "ai"], until: "2030-01-01T00:00:00Z"))
        let live = self.decide(grant)
        XCTAssertEqual(live.state, .unlocked(capabilities: self.base.union(["ai"])))
        XCTAssertFalse(live.state.has(.ai), "what the grant adds is still subject to what this build refuses")
        XCTAssertEqual(live.source, .freeAccess)
        XCTAssertNotNil(live.claims)
        XCTAssertLessThan(live.validUntil, Date.distantFuture, "re-decided at the genuine grant's own horizon")

        // Past the token's hard stop the grant adds nothing — and the shipped set is still there.
        let stale = self.decide(grant, at: 400 * 86400)
        XCTAssertEqual(stale.state, .unlocked(capabilities: self.base))
        XCTAssertEqual(stale.validUntil, Date.distantFuture)
        XCTAssertNotNil(stale.claims, "the claims of a token that verified are still reported")
    }

    func test_aLockedLapsedOrLegacyTokenNeverTakesAnythingAway() {
        let cases: [(String, SGEntitlementCachedToken)] = [
            ("a locked grant", self.token(account: .explicit(ent: [], until: nil))),
            ("a grant that ended", self.token(account: .explicit(ent: ["vault"], until: "2020-01-01T00:00:00Z"))),
            ("a grant of something else", self.token(account: .explicit(ent: ["ai"], until: nil))),
            ("a legacy token without account claims", self.token(account: .omitted)),
            ("a legacy token that says locked", self.token(account: .omitted, until: nil))
        ]
        for (name, cached) in cases {
            let decision = self.decide(cached)
            XCTAssertEqual(decision.state, .unlocked(capabilities: self.base), name)
            XCTAssertEqual(decision.source, .freeAccess, name)
            XCTAssertEqual(decision.validUntil, Date.distantFuture, name)
            XCTAssertNotNil(decision.claims, name)
        }
    }

    func test_everyGatedActionIsAllowedByEveryDecision() {
        let tokens: [SGEntitlementCachedToken?] = [
            nil,
            self.token(key: P256.Signing.PrivateKey(), account: .mirrorLegacy),
            self.token(account: .explicit(ent: [], until: nil)),
            self.token(account: .explicit(ent: ["vault"], until: "2020-01-01T00:00:00Z")),
            self.token(account: .omitted)
        ]
        let unconfigured = SGEntitlementEnforcement(canVerifyTokens: false)
        let offsets: [TimeInterval] = [60, 30 * 86400, 400 * 86400]
        let enforcements: [SGEntitlementEnforcement] = [.enforcing, unconfigured]
        for cached in tokens {
            for offset in offsets {
                for enforcement in enforcements {
                    let decision = self.decide(cached, at: offset, enforcement: enforcement)
                    XCTAssertTrue(decision.state.isUnlocked)
                    XCTAssertNil(decision.state.degradedReason, "nothing degrades in a build that sells nothing")
                    for action in SGEntitlementGatedAction.allCases {
                        XCTAssertTrue(decision.state.allows(action), action.rawValue)
                    }
                }
            }
        }
    }

    func test_aBuildWithoutKeysIsUnconfigured() {
        let decision = self.decide(self.token(account: .mirrorLegacy), enforcement: SGEntitlementEnforcement(canVerifyTokens: false))
        XCTAssertEqual(decision.state, .unlocked(capabilities: self.base))
        XCTAssertEqual(decision.source, .unconfigured)
        XCTAssertNil(decision.claims, "a build that cannot verify a token decides nothing from one")
    }

    // MARK: - What is not in the build

    func test_theOnlySourcesAreTheTokenFreeAccessAndUnconfigured() {
        XCTAssertEqual(Set(SGEntitlementSource.allCases.map { $0.rawValue }), ["none", "token", "unconfigured", "freeAccess"])
    }

    func test_aPurchaseRefusalIsAnUnknownCodeHere_andNeverCostsTheSession() {
        let codes = [
            "trial_already_used", "trial_device_cap", "trial_device_blocked", "trial_paused", "trial_disabled",
            "invalid_product", "unknown_product", "invalid_transaction",
            "apple_transaction_invalid", "apple_jws_invalid", "apple_environment_mismatch", "apple_subscription_conflict", "apple_family_shared", "apple_temporarily_unavailable"
        ]
        for code in codes {
            XCTAssertNil(SGEntitlementRefusalCode(rawValue: code), "\(code) is not a code this build knows")
            for status in [400, 401, 403, 409, 422] {
                let failure = SGEntitlementFailureMapping.classify(status: status, code: code, retryAfter: nil)
                XCTAssertEqual(failure, .unknownRefusal(code: code, status: status), "\(code) / \(status): never a session failure by status")
                let recovery = SGEntitlementFailureMapping.recovery(for: failure)
                XCTAssertEqual(recovery.consequence, .keepEverything, "\(code) / \(status)")
                XCTAssertEqual(recovery.retry, .stop, "\(code) / \(status)")
            }
            XCTAssertEqual(SGEntitlementFailureMapping.classify(status: 503, code: code, retryAfter: nil), .offline(.serverError), "\(code) / 503")
        }
    }

    func test_theRefusalsThisBuildKnowsAreAboutLinkingAndTheRequestOnly() {
        XCTAssertEqual(
            Set(SGEntitlementRefusalCode.allCases.map { $0.rawValue }),
            ["invalid_request", "invalid_pubkey", "bind_paused", "bind_not_found", "idempotency_in_flight", "not_found", "method_not_allowed", "request_failed"]
        )
    }
}

#endif
