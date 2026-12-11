import XCTest
import CryptoKit
@testable import SGEntitlement

#if !SG_PAYMENTS // whole file: the rules of a build that sells nothing (the purchase suites run only with payments)

/// Zenlygram — what is left of the entitlement in a build that sells nothing (the purchase-code
/// boundary, App Store Guideline 5.6). Such a build has no gate and makes no decision: it compiles
/// no capability, no evaluator, no mirror and no purchase code, so there is nothing for these tests
/// to switch off — they pin what is left. The token the server signs is read only as the record of
/// the linked session (who, which binding, when); whatever else it says, nothing here reads it.
///
/// Pure rules only: runs on the macOS host through `run-policy-core-tests.sh` (its second pass,
/// without `SG_PAYMENTS`) and in the Bazel suite of a configuration that sells nothing.
final class SGEntitlementNoPurchaseCoreTests: XCTestCase {
    private let key = P256.Signing.PrivateKey()
    private let kid = "k2026a"
    private let iat: Int64 = 1_790_000_000

    private var pinned: SGEntitlementPinnedKeys {
        return SGEntitlementTestToken.pinned(self.key, kid: self.kid)
    }

    override func setUp() {
        super.setUp()
        SGEntitlementTokenVerifier.resetKeyCacheForTesting()
    }

    /// A token as the server mints it, with every claim a build that sells would read: `"*"`, an
    /// account grant, a horizon, a grace, a tier and an Apple provenance.
    private func everythingToken(appleSource: Any) -> String {
        var payload = SGEntitlementTestToken.claims(ent: ["*"], until: "2099-01-01T00:00:00Z", graceDays: 30, iat: self.iat, exp: self.iat + 72 * 3600, account: .explicit(ent: ["vault", "ai"], until: "2099-01-01T00:00:00Z"))
        payload["tgid"] = 123_456_789
        payload["apple_source"] = appleSource
        return SGEntitlementTestToken.make(key: self.key, kid: self.kid, payload: payload)
    }

    // MARK: - The token is the record of the session, nothing more

    func test_theClaimsOfThisBuildAreTheSessionsIdentityAlone() throws {
        let jws = self.everythingToken(appleSource: NSNull())
        guard case let .success(claims) = SGEntitlementTokenVerifier.verify(jws, pinnedKeys: self.pinned, boundDeviceId: "01JB8R") else {
            return XCTFail("an authentic token of this binding verifies")
        }
        XCTAssertEqual(claims.iss, "zenlygram")
        XCTAssertEqual(claims.sub, "01JB8Q")
        XCTAssertEqual(claims.dev, "01JB8R")
        XCTAssertEqual(claims.tgid, 123_456_789)
        XCTAssertEqual(claims.issuedAtDate, Date(timeIntervalSince1970: TimeInterval(self.iat)))
        // What the type holds is all this build reads from a token: no capability, horizon, grace,
        // tier, account grant or Apple provenance — whatever the server put in it.
        let fields = Set(Mirror(reflecting: claims).children.compactMap { $0.label })
        XCTAssertEqual(fields, ["iss", "sub", "tgid", "dev", "iat", "exp", "jti", "ver"])
    }

    func test_aPurchaseClaimThisBuildDoesNotReadCannotMakeATokenMalformed() {
        // A build that sells parses `apple_source` strictly; this one does not parse it at all.
        let jws = self.everythingToken(appleSource: ["not": "a provenance"])
        guard case .success = SGEntitlementTokenVerifier.verify(jws, pinnedKeys: self.pinned, boundDeviceId: "01JB8R") else {
            return XCTFail("a claim this build never reads must not refuse the session's own token")
        }
    }

    func test_theSessionsIdentityChecksStillHold() {
        let jws = self.everythingToken(appleSource: NSNull())
        XCTAssertEqual(SGEntitlementTokenVerifier.verify(jws, pinnedKeys: self.pinned, boundDeviceId: "another-binding").failureValue, .foreignDevice)
        XCTAssertEqual(SGEntitlementTokenVerifier.verify(jws, pinnedKeys: self.pinned, boundDeviceId: "01JB8R", boundAccountId: "another-account").failureValue, .foreignAccount)
        let forged = SGEntitlementTestToken.make(key: P256.Signing.PrivateKey(), kid: self.kid, payload: SGEntitlementTestToken.claims(iat: self.iat))
        XCTAssertEqual(SGEntitlementTokenVerifier.verify(forged, pinnedKeys: self.pinned, boundDeviceId: nil).failureValue, .badSignature)
    }

    // MARK: - What is not in the build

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
