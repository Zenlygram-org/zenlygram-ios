import XCTest
import CryptoKit
@testable import SGEntitlement
import SGProtectedStore

#if !SG_PAYMENTS // whole file: the coordinator and the mirror of a build that sells nothing

/// Zenlygram — the live coordinator (`SGEntitlement`) and the extensions' mirror in a build that
/// sells nothing (the purchase-code boundary, App Store Guideline 5.6). Nothing is ever withheld:
/// with no account, with an account that has no token, and with one whose token grants nothing,
/// every gated action is allowed; the mirror says the same to the extensions, whatever another kind
/// of build left behind; and none of the purchase items — the monetization slot, the StoreKit
/// snapshot, the Apple ledger, the attach outbox, the two grace records — is ever written.
final class SGEntitlementNoPurchaseTests: XCTestCase {
    private let key = P256.Signing.PrivateKey()
    private let kid = "k2026a"
    private let account: Int64 = 777_000_111
    private let other: Int64 = 777_000_222
    private let base: Set<String> = ["vault", "chatlock", "tasks", "edithistory"]
    private var suite: String!
    private var store: SGEntitlementStore!

    private var pinned: SGEntitlementPinnedKeys {
        return SGEntitlementTestToken.pinned(self.key, kid: self.kid)
    }

    override func setUp() {
        super.setUp()
        SGEntitlementTokenVerifier.resetKeyCacheForTesting()
        self.suite = "SGEntitlementNoPurchaseTests.\(UUID().uuidString)"
        self.store = SGEntitlementOwnedStore.make(suiteName: self.suite)
    }

    override func tearDown() {
        for name in [self.suite!, self.suite + ".scheduler", self.suite + ".policy"] {
            UserDefaults(suiteName: name)?.removePersistentDomain(forName: name)
        }
        self.store = nil
        super.tearDown()
    }

    private func makeEntitlement() -> SGEntitlement {
        let entitlement = SGEntitlement(
            store: self.store,
            scheduler: SGEntitlementScheduler(defaults: UserDefaults(suiteName: self.suite + ".scheduler")),
            policyStore: SGEntitlementPolicyStore(defaults: UserDefaults(suiteName: self.suite + ".policy")),
            isAuthenticatedEntitlementConfigured: true
        )
        entitlement.overridePinnedKeys(self.pinned)
        entitlement.overrideEnforcement(.enforcing)
        return entitlement
    }

    /// A token as the server mints it for this account's binding, on the evaluation clock.
    private func token(account: SGEntitlementTestToken.AccountClaims, key: P256.Signing.PrivateKey? = nil) -> String {
        let iat = Int64(SGEntitlementClock.shared.effectiveNow().timeIntervalSince1970)
        return SGEntitlementTestToken.make(
            key: key ?? self.key,
            kid: self.kid,
            payload: SGEntitlementTestToken.claims(until: "2099-01-01T00:00:00Z", iat: iat, exp: iat + 72 * 3600, account: account)
        )
    }

    /// Stores the account's session through the store's own write-and-read-back path.
    private func link(_ accountPeerId: Int64, token: String, file: StaticString = #filePath, line: UInt = #line) {
        let stored = self.store.updateSession(accountPeerId: accountPeerId) { material in
            material.refreshToken = String(repeating: "r", count: 64)
            material.entitlement = token
            material.accountId = "01JB8Q"
            material.deviceId = "01JB8R"
        }
        if case .failure = stored {
            XCTFail("the owned store keeps the session", file: file, line: line)
        }
    }

    private func assertEverythingAllowed(_ entitlement: SGEntitlement, _ message: String, file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertTrue(entitlement.state.isUnlocked, message, file: file, line: line)
        for action in SGEntitlementGatedAction.allCases {
            XCTAssertTrue(entitlement.can(action), "\(message): \(action.rawValue)", file: file, line: line)
            XCTAssertEqual(entitlement.gate(action), .allowed, "\(message): \(action.rawValue)", file: file, line: line)
        }
        for action in SGEntitlementUnrestrictedAction.allCases {
            XCTAssertTrue(entitlement.can(action), "\(message): \(action.rawValue)", file: file, line: line)
        }
        for capability in SGEntitlementCapability.base {
            XCTAssertTrue(entitlement.has(capability), "\(message): \(capability.rawValue)", file: file, line: line)
        }
        XCTAssertEqual(entitlement.retainedHistoryCaptureBlockedFlag == true, false, "\(message): capture is never blocked", file: file, line: line)
    }

    // MARK: - The coordinator

    func test_nothingIsEverWithheld_withOrWithoutAnAccountOrAToken() {
        let entitlement = self.makeEntitlement()
        self.assertEverythingAllowed(entitlement, "no account known yet")
        XCTAssertEqual(entitlement.source, .freeAccess)

        entitlement.setAccounts(SGEntitlementAccounts(primary: self.account, all: [self.account]))
        self.assertEverythingAllowed(entitlement, "an account that never linked")
        XCTAssertEqual(entitlement.state, .unlocked(capabilities: self.base))

        self.link(self.account, token: self.token(account: .explicit(ent: [], until: nil)))
        entitlement.invalidate()
        self.assertEverythingAllowed(entitlement, "a linked account whose token grants nothing")
        XCTAssertEqual(entitlement.state, .unlocked(capabilities: self.base))

        self.link(self.account, token: self.token(account: .mirrorLegacy, key: P256.Signing.PrivateKey()))
        entitlement.invalidate()
        self.assertEverythingAllowed(entitlement, "a token that does not verify")
        XCTAssertEqual(entitlement.state, .unlocked(capabilities: self.base))
        XCTAssertEqual(entitlement.source, .freeAccess)
    }

    func test_aGenuineGrantAddsItsCapabilities_andAnotherAccountsGrantReachesTheDeviceWideOnes() {
        let entitlement = self.makeEntitlement()
        self.link(self.account, token: self.token(account: .explicit(ent: ["vault", "ai"], until: "2099-01-01T00:00:00Z")))
        entitlement.setAccounts(SGEntitlementAccounts(primary: self.account, all: [self.account, self.other]))
        XCTAssertEqual(entitlement.state, .unlocked(capabilities: self.base.union(["ai"])), "the genuine grant adds to the shipped set")
        XCTAssertEqual(entitlement.source, .freeAccess)
        self.assertEverythingAllowed(entitlement, "with a genuine grant")

        // The other account in front: its own decision is the shipped set, and nothing is lost.
        entitlement.setAccounts(SGEntitlementAccounts(primary: self.other, all: [self.account, self.other]))
        XCTAssertEqual(entitlement.state, .unlocked(capabilities: self.base))
        self.assertEverythingAllowed(entitlement, "an unlinked account in front of a linked one")
    }

    func test_theMirrorTellsTheExtensionsTheSame_withNoHorizonAndNoPurchaseField() throws {
        let entitlement = self.makeEntitlement()
        XCTAssertNil(entitlement.lastWrittenMirrorForTesting, "nothing is mirrored before an account is known")
        entitlement.setAccounts(SGEntitlementAccounts(primary: self.account, all: [self.account]))
        _ = entitlement.state
        let mirror = try XCTUnwrap(entitlement.lastWrittenMirrorForTesting)
        XCTAssertEqual(Set(mirror.capabilities), self.base)
        XCTAssertEqual(mirror.source, SGEntitlementSource.freeAccess.rawValue)
        XCTAssertNil(mirror.until, "free access has no horizon")
        XCTAssertNil(mirror.exp)
        XCTAssertNil(mirror.degradedReason)
        XCTAssertEqual(mirror.state(now: Date.distantFuture), .unlocked(capabilities: self.base), "…so an extension never ends it on its own")

        let encoded = try JSONEncoder().encode(mirror)
        let fields = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? [String: Any])
        XCTAssertEqual(Set(fields.keys), ["v", "capabilities", "graceDays", "source", "updatedAt"], "the mirror carries no purchase field")
    }

    func test_aMirrorAnotherKindOfBuildLeftBehindNeverLocksAnExtension() throws {
        // What a selling build may have written: a lapsed token decision, a closed local grace, a
        // degraded one, a StoreKit one with its withheld variant. This build reads each as its
        // capabilities and the shipped set at least — never as a refusal.
        let left: [String] = [
            "{\"v\":1,\"capabilities\":[\"vault\",\"tasks\"],\"until\":1000,\"exp\":1000,\"graceDays\":14,\"source\":\"token\",\"updatedAt\":1}",
            "{\"v\":1,\"capabilities\":[\"vault\",\"chatlock\",\"tasks\",\"edithistory\"],\"until\":1000,\"graceDays\":14,\"source\":\"localGrace\",\"updatedAt\":1}",
            "{\"v\":1,\"capabilities\":[],\"graceDays\":14,\"source\":\"none\",\"degradedReason\":\"lapsed\",\"updatedAt\":1}",
            "{\"v\":1,\"capabilities\":[\"vault\"],\"graceDays\":14,\"source\":\"storeKit\",\"updatedAt\":1,\"storeKitWithheld\":{\"capabilities\":[],\"graceDays\":14,\"source\":\"none\",\"degradedReason\":\"noToken\"}}"
        ]
        for json in left {
            let mirror = try JSONDecoder().decode(SGEntitlementMirror.self, from: Data(json.utf8))
            let state = mirror.state(now: Date())
            XCTAssertTrue(state.isUnlocked, json)
            XCTAssertTrue(self.base.isSubset(of: state.capabilities), json)
            XCTAssertEqual(SGEntitlementMirrorStore.evaluate(mirror: mirror, now: Date()), state)
            XCTAssertEqual(SGEntitlementMirrorStore.retainedHistoryCaptureBlockedFlag(mirror: mirror, now: Date(), enforcement: .enforcing), false, json)
        }
        // No mirror yet is "unknown": the stored capture flag is left alone, exactly as before.
        XCTAssertEqual(SGEntitlementMirrorStore.evaluate(mirror: nil, now: Date()), .degraded(reason: .noToken))
        XCTAssertNil(SGEntitlementMirrorStore.retainedHistoryCaptureBlockedFlag(mirror: nil, now: Date(), enforcement: .enforcing))
        XCTAssertEqual(SGEntitlementMirrorStore.retainedHistoryCaptureBlockedFlag(mirror: nil, now: Date(), enforcement: SGEntitlementEnforcement(canVerifyTokens: false)), false)
    }

    // MARK: - The lifecycle both builds share

    func test_theRefreshTimerRunsWhileTheAppIsActiveAndStopsWithTheForeground() {
        let entitlement = self.makeEntitlement()
        XCTAssertFalse(entitlement.isPolicyRefreshTimerScheduled)
        entitlement.applicationDidBecomeActive()
        XCTAssertTrue(entitlement.isPolicyRefreshTimerScheduled, "the app-update policy is still refreshed on a timer")
        entitlement.applicationDidBecomeActive()
        XCTAssertTrue(entitlement.isPolicyRefreshTimerScheduled, "a second become-active keeps the running timer")
        entitlement.applicationWillResignActive()
        XCTAssertFalse(entitlement.isPolicyRefreshTimerScheduled, "the timer stops with the foreground")
    }

    func test_aChangedDecisionPostsDidChange() {
        let entitlement = self.makeEntitlement()
        entitlement.setAccounts(SGEntitlementAccounts(primary: self.account, all: [self.account]))
        XCTAssertEqual(entitlement.state, .unlocked(capabilities: self.base), "premise")

        let changed = XCTNSNotificationExpectation(name: SGEntitlement.didChangeNotification)
        changed.assertForOverFulfill = false
        changed.handler = { _ in
            return entitlement.state.capabilities.contains("ai")
        }
        self.link(self.account, token: self.token(account: .explicit(ent: ["vault", "ai"], until: "2099-01-01T00:00:00Z")))
        entitlement.invalidate()
        self.wait(for: [changed], timeout: 5)
        XCTAssertEqual(entitlement.state, .unlocked(capabilities: self.base.union(["ai"])))
        XCTAssertFalse(entitlement.has(.ai), "a capability this build refuses stays refused, whatever the token grants")
    }

    /// A recompute caught between its evaluation and its commit while an input changes must never
    /// leave its stale decision in the cache (`recomputeOnce`'s generation guard).
    func test_aDecisionComputedBeforeTheAccountChangedNeverSticks() {
        let entitlement = self.makeEntitlement()
        self.link(self.account, token: self.token(account: .explicit(ent: ["vault", "ai"], until: "2099-01-01T00:00:00Z")))
        entitlement.setAccounts(SGEntitlementAccounts(primary: self.account, all: [self.account, self.other]))
        XCTAssertEqual(entitlement.state, .unlocked(capabilities: self.base.union(["ai"])), "premise: the linked account in front")

        let entered = DispatchSemaphore(value: 0)
        let release = DispatchSemaphore(value: 0)
        let hookLock = NSLock()
        var isFirst = true
        entitlement.recomputeWillCommitForTesting = {
            hookLock.lock()
            let first = isFirst
            isFirst = false
            hookLock.unlock()
            if first {
                entered.signal()
                release.wait()
            }
        }
        let staleFinished = self.expectation(description: "the stale recompute returned")
        DispatchQueue.global().async {
            entitlement.invalidate()
            staleFinished.fulfill()
        }
        XCTAssertEqual(entered.wait(timeout: .now() + 5), .success, "premise: a recompute is between evaluation and commit")

        // While it waits, the unlinked account comes to the front.
        entitlement.setAccounts(SGEntitlementAccounts(primary: self.other, all: [self.account, self.other]))
        release.signal()
        self.wait(for: [staleFinished], timeout: 5)
        entitlement.recomputeWillCommitForTesting = nil

        XCTAssertEqual(entitlement.activeAccountPeerId, self.other)
        XCTAssertEqual(entitlement.state, .unlocked(capabilities: self.base), "the decision made for the account that was in front must not be the cached one")
        XCTAssertEqual(entitlement.lastWrittenMirrorForTesting.map { Set($0.capabilities) }, self.base, "and the extensions are told the same")
    }

    // MARK: - What is never stored

    func test_noPurchaseItemIsEverWritten() {
        let entitlement = self.makeEntitlement()
        entitlement.setAccounts(SGEntitlementAccounts(primary: self.account, all: [self.account, self.other]))
        self.link(self.account, token: self.token(account: .explicit(ent: ["vault"], until: "2099-01-01T00:00:00Z")))
        entitlement.invalidate()
        for _ in 0 ..< 3 {
            _ = entitlement.state
            _ = entitlement.gate(.createTask)
            entitlement.invalidate()
        }
        entitlement.markFirstIdlePassedForTesting()
        entitlement.policyRefreshTimerDidFire()

        // The store's keychainless fallback keeps every item it writes in the owned suite: only the
        // session is there — no attach outbox and neither grace record.
        let stored = Set((UserDefaults(suiteName: self.suite)?.dictionaryRepresentation() ?? [:]).keys.filter { $0.hasPrefix(SGEntitlementStore.fallbackKeyPrefix) })
        for key in stored {
            XCTAssertFalse(key.contains("grace."), key)
            XCTAssertFalse(key.contains("apple.outbox"), key)
        }
        XCTAssertTrue(stored.contains { $0.contains("session.v1.") }, "premise: the session is stored through the same path")

        // The policy defaults: no monetization slot and no paid-mode notice marker, under any name.
        let policyKeys = (UserDefaults(suiteName: self.suite + ".policy")?.dictionaryRepresentation() ?? [:]).keys.filter { $0.hasPrefix("zg.") }
        for key in policyKeys {
            XCTAssertTrue(key.hasPrefix("zg.app.policy."), "only the app-update policy may be stored: \(key)")
        }
    }

    // MARK: - What is not in the build (the pure half is `SGEntitlementNoPurchaseCoreTests`)

    func test_theOnlyDeviceProofsAreTheTwoBindProofs() {
        XCTAssertEqual(Set(SGEntitlementDeviceProofMode.allCases.map { $0.rawValue }), ["bind-merge", "bind-attest"])
        XCTAssertEqual(Set(SGEntitlementDeviceProofMode.allCases.map { $0.canonicalPath }), ["/v1/bind/poll", "/v1/bind/attest"])
    }

    func test_theOnlyRefreshTriggersNeedNoPurchase() {
        // Compiles only while the trigger list has no App Store transaction trigger.
        let triggers: [SGEntitlementRefreshTrigger] = [.firstIdleAfterLaunch, .foreground, .silentPush, .unauthorized(.unauthenticated), .userInitiated, .accountClaimsMissing]
        for trigger in triggers {
            switch trigger {
            case .firstIdleAfterLaunch, .foreground, .silentPush, .unauthorized, .userInitiated, .accountClaimsMissing:
                break
            }
        }
    }

    func test_thePolicyStoreOfThisBuildIsTheAppUpdateSlot() {
        XCTAssertEqual(SGEntitlementPolicyStore.defaultBaseKey, SGEntitlementPolicyStore.appUpdateDefaultsKey)
        XCTAssertEqual(SGEntitlementPolicyStore(defaults: nil).key, "zg.app.policy.v1")
        XCTAssertEqual(SGEntitlementPolicyStore(defaults: nil).scoped(toOrigin: "https://zenlygram.org").key, "zg.app.policy.v1@https://zenlygram.org")
    }
}

#endif
