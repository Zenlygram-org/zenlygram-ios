import XCTest
import CryptoKit
import Security
import SGConfig
@testable import SGEntitlement

#if SG_PAYMENTS // whole file: this suite exercises purchase code (a build that sells only)

/// Zenlygram — the Apple hold at the entitlement decision (`SGEntitlement.isAppleBackendEnabled`).
///
/// Apple work — and the StoreKit FALLBACK grant — happens only when the build explicitly sets
/// `apple_backend_enabled` AND ships the authenticated configuration AND a non-empty product list AND
/// is not public-policy-only. An authenticated build whose `sg_config` already lists product ids, and
/// whose install still caches an ACTIVE StoreKit snapshot from an earlier build, grants nothing from
/// that snapshot while held. A verified server grant is unaffected.
final class SGEntitlementAppleHoldTests: XCTestCase {
    private let account: Int64 = 69_229_542_146
    private let kid = "k2026a"
    private let key = P256.Signing.PrivateKey()
    private let products = ["org.zenlygram.pro.month", "org.zenlygram.pro.year"]
    private var storeSuite = ""
    private var schedulerSuite = ""
    private var policySuite = ""
    private var store: SGEntitlementStore!
    private var created: [SGEntitlement] = []

    override func setUp() {
        super.setUp()
        SGEntitlementTokenVerifier.resetKeyCacheForTesting()
        let unique = UUID().uuidString
        self.storeSuite = "SGEntitlementAppleHoldTests.store.\(unique)"
        self.schedulerSuite = "SGEntitlementAppleHoldTests.scheduler.\(unique)"
        self.policySuite = "SGEntitlementAppleHoldTests.policy.\(unique)"
        self.store = SGEntitlementStore(
            defaults: UserDefaults(suiteName: self.storeSuite),
            // Every write takes the store's keychainless fallback: nothing reaches the real Keychain.
            keychain: SGEntitlementKeychainAccess(
                read: { _ in .unreadable(errSecMissingEntitlement) },
                write: { _, _ in errSecMissingEntitlement },
                delete: { _ in }
            )
        )
    }

    override func tearDown() {
        // The StoreKit snapshot lives in the app-group defaults every instance shares.
        self.created.first?.updateStoreKitFallback(nil)
        self.created = []
        self.store.clearSession(accountPeerId: self.account)
        for suite in [self.storeSuite, self.schedulerSuite, self.policySuite] {
            UserDefaults(suiteName: suite)?.removePersistentDomain(forName: suite)
        }
        self.store = nil
        super.tearDown()
    }

    private var ring: SGEntitlementPinnedKeys {
        return SGEntitlementTestToken.pinned(self.key, kid: self.kid)
    }

    /// An authenticated build under a verified PAID policy, past its local grace, so only a genuine
    /// grant (a token or the StoreKit fallback) can unlock.
    private func makeEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration, publicOnly: Bool = false) async -> SGEntitlement {
        let now = Date()
        let entitlement = SGEntitlement(
            store: self.store,
            scheduler: SGEntitlementScheduler(defaults: UserDefaults(suiteName: self.schedulerSuite)),
            policyStore: SGEntitlementPolicyStore(defaults: UserDefaults(suiteName: self.policySuite)),
            policyClock: { now },
            isPublicPolicyRequested: publicOnly,
            isAuthenticatedEntitlementConfigured: !publicOnly,
            appleBackend: appleBackend
        )
        self.created.append(entitlement)
        entitlement.overridePinnedKeys(self.ring)
        entitlement.overrideEnforcement(.enforcing)
        entitlement.overrideLocalGrace(SGEntitlementLocalGrace(firstLaunchAt: now.addingTimeInterval(-60 * 86400)))
        if !publicOnly {
            // Instances in one test share the policy suite: the second launch already holds this
            // exact PAID (`.unchanged`, not `.adopted`). What matters is the verified PAID state.
            let paid = SGEntitlementTestPolicy.make(key: self.key, kid: self.kid, mode: "paid", revision: 1, iat: Int64(now.timeIntervalSince1970))
            _ = await entitlement.performPolicyRefresh(transport: SGEntitlementPolicyTransport(fetch: { .success(paid) }), uptime: 1_000)
            XCTAssertEqual(entitlement.monetizationMode, .paid, "premise: a verified PAID policy")
        }
        return entitlement
    }

    private var activeSnapshot: SGEntitlementStoreKitSnapshot {
        return SGEntitlementStoreKitSnapshot(hasActiveSubscription: true, expirationDate: Date().addingTimeInterval(30 * 86400))
    }

    // MARK: - The predicate on the live coordinator

    func test_aTestInstanceDefaultsToHeldEvenWhenAuthenticated() {
        let entitlement = SGEntitlement(store: self.store, scheduler: SGEntitlementScheduler(defaults: UserDefaults(suiteName: self.schedulerSuite)), isAuthenticatedEntitlementConfigured: true)
        self.created.append(entitlement)
        XCTAssertFalse(entitlement.isAppleBackendEnabled)
    }

    func test_theCoordinatorAppliesTheSinglePredicate() async {
        let enabled = SGEntitlementAppleBackendConfiguration(isFlagEnabled: true, productIds: self.products)
        let authenticated = await self.makeEntitlement(appleBackend: enabled)
        XCTAssertTrue(authenticated.isAppleBackendEnabled)
        let unflagged = await self.makeEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration(isFlagEnabled: false, productIds: self.products))
        XCTAssertFalse(unflagged.isAppleBackendEnabled, "auth + a pre-existing SKU list is not activation authority")
        let noProducts = await self.makeEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration(isFlagEnabled: true, productIds: []))
        XCTAssertFalse(noProducts.isAppleBackendEnabled)
        let publicOnly = await self.makeEntitlement(appleBackend: enabled, publicOnly: true)
        XCTAssertTrue(publicOnly.isPublicPolicyOnly, "premise")
        XCTAssertFalse(publicOnly.isAppleBackendEnabled)
    }

    func test_theSharedInstanceFollowsTheShippedBuildConstants() {
        XCTAssertEqual(SGEntitlementAppleBackendConfiguration.shipped.isFlagEnabled, SG_CONFIG.appleBackendEnabled)
        XCTAssertEqual(SGEntitlementAppleBackendConfiguration.shipped.productIds, SG_CONFIG.iaps)
        let expected = SGEntitlementAppleBackendConfiguration.shipped.isEnabled(
            isAuthenticatedEntitlementConfigured: SGEntitlementClient.Configuration.isShipped,
            isPublicPolicyOnly: SGEntitlement.shared.isPublicPolicyOnly
        )
        XCTAssertEqual(SGEntitlement.shared.isAppleBackendEnabled, expected)
    }

    // MARK: - The cached StoreKit grant

    func test_heldWithAuthAndACatalogWithholdsAnActiveCachedStoreKitGrant() async {
        let held = await self.makeEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration(isFlagEnabled: false, productIds: self.products))
        held.setActiveAccount(peerId: self.account)
        held.updateStoreKitFallback(self.activeSnapshot)
        XCTAssertNotEqual(held.source, .storeKit, "a held build granted from the cached StoreKit snapshot")
        XCTAssertFalse(held.state.isUnlocked, "nothing but the snapshot could unlock here")
        XCTAssertFalse(held.has(.vault))
    }

    func test_control_theSameSnapshotGrantsOnceAppleIsEnabled() async {
        let enabled = await self.makeEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration(isFlagEnabled: true, productIds: self.products))
        enabled.setActiveAccount(peerId: self.account)
        enabled.updateStoreKitFallback(self.activeSnapshot)
        XCTAssertEqual(enabled.source, .storeKit, "premise: the fixture's snapshot is a genuine grant")
        XCTAssertTrue(enabled.state.isUnlocked)
    }

    // MARK: - Server grants stay valid

    func test_heldKeepsAVerifiedServerAccountGrant() async {
        let held = await self.makeEntitlement(appleBackend: .held)
        let iat = Int64(Date().timeIntervalSince1970) - 60
        let jws = SGEntitlementTestToken.make(key: self.key, kid: self.kid, payload: SGEntitlementTestToken.claims(dev: "01JB8R", until: "2030-01-01T00:00:00Z", iat: iat, exp: iat + 72 * 3600))
        // Persisted through the store's real write path (its keychainless fallback), not the
        // in-memory seed: `invalidate()` drops the store's session cache and re-reads storage.
        let seeded = self.store.updateSession(accountPeerId: self.account) { material in
            material = SGEntitlementSessionMaterial(refreshToken: String(repeating: "a", count: 64), entitlement: jws, accountId: "01JB8Q", deviceId: "01JB8R")
        }
        guard case .success = seeded else {
            return XCTFail("premise: the owned store persists the session: \(seeded)")
        }
        held.setActiveAccount(peerId: self.account)
        held.updateStoreKitFallback(self.activeSnapshot)
        held.invalidate()
        XCTAssertEqual(held.source, .token, "the hold withdrew a verified server grant")
        XCTAssertTrue(held.has(.vault))
    }

    // MARK: - A build that cannot sell never enforces paid mode (`paidModeRequiresAppleBackend`)

    /// The app's own rule: an instance built as `shared` is, holding a verified PAID policy that also
    /// offers the server trial, on an install whose local grace ended long ago.
    private func makeShippedRuleEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration) async -> SGEntitlement {
        let now = Date()
        let entitlement = SGEntitlement(
            store: self.store,
            scheduler: SGEntitlementScheduler(defaults: UserDefaults(suiteName: self.schedulerSuite)),
            policyStore: SGEntitlementPolicyStore(defaults: UserDefaults(suiteName: self.policySuite)),
            policyClock: { now },
            isAuthenticatedEntitlementConfigured: true,
            appleBackend: appleBackend,
            paidModeRequiresAppleBackend: true
        )
        self.created.append(entitlement)
        entitlement.overridePinnedKeys(self.ring)
        entitlement.overrideEnforcement(.enforcing)
        entitlement.overrideLocalGrace(SGEntitlementLocalGrace(firstLaunchAt: now.addingTimeInterval(-60 * 86400)))
        let paid = SGEntitlementTestPolicy.make(key: self.key, kid: self.kid, mode: "paid", revision: 1, iat: Int64(now.timeIntervalSince1970), version: 2, trialDays: 7)
        _ = await entitlement.performPolicyRefresh(transport: SGEntitlementPolicyTransport(fetch: { .success(paid) }), uptime: 1_000)
        XCTAssertEqual(entitlement.signedMonetizationPolicy?.mode, .paid, "premise: the PAID policy verified and was adopted")
        return entitlement
    }

    func test_aBuildThatCannotSellIgnoresAVerifiedPaidPolicy() async {
        let held = await self.makeShippedRuleEntitlement(appleBackend: .held)
        held.setActiveAccount(peerId: self.account)
        XCTAssertFalse(held.isAppleBackendEnabled, "premise")
        XCTAssertEqual(held.monetizationMode, .free, "a build without the product pair followed a server PAID policy")
        XCTAssertFalse(held.offersNewSubscriptions)
        XCTAssertNil(held.serverTrialDays, "the server's trial was offered in a build that cannot sell")
        XCTAssertNil(held.localGraceEndsAt, "free access is not a countdown")
        XCTAssertEqual(held.source, .freeAccess)
        XCTAssertTrue(held.state.isUnlocked)
        XCTAssertTrue(held.has(.vault))
        XCTAssertTrue(held.can(.createTask), "a server response locked a feature in a build that cannot sell")
        XCTAssertTrue(held.can(.createRetainedHistoryRecord))
    }

    func test_aBuildWithAProductListButNoFlagIgnoresAVerifiedPaidPolicyToo() async {
        let unflagged = await self.makeShippedRuleEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration(isFlagEnabled: false, productIds: self.products))
        unflagged.setActiveAccount(peerId: self.account)
        XCTAssertEqual(unflagged.monetizationMode, .free)
        XCTAssertTrue(unflagged.can(.createTask))
    }

    func test_control_theSameRuleFollowsThePaidPolicyOnceAppleIsEnabled() async {
        let enabled = await self.makeShippedRuleEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration(isFlagEnabled: true, productIds: self.products))
        enabled.setActiveAccount(peerId: self.account)
        XCTAssertTrue(enabled.isAppleBackendEnabled, "premise")
        XCTAssertEqual(enabled.monetizationMode, .paid, "a build that sells through the App Store follows the signed mode")
        XCTAssertEqual(enabled.serverTrialDays, 7)
        XCTAssertFalse(enabled.can(.createTask), "premise: the grace ended and nothing grants")
    }

    func test_theSharedInstanceNeverEnforcesPaidModeWhileHeld() {
        XCTAssertTrue(SGEntitlement.shared.isAppleBackendEnabled || SGEntitlement.shared.monetizationMode == .free)
    }

    // MARK: - A build that cannot sell does not ask for the monetization policy

    private final class PolicyFetchCounter {
        private let lock = NSLock()
        private var count = 0

        func increment() {
            self.lock.lock()
            self.count += 1
            self.lock.unlock()
        }

        var value: Int {
            self.lock.lock()
            defer {
                self.lock.unlock()
            }
            return self.count
        }
    }

    /// An instance built as the app's own (`paidModeRequiresAppleBackend`) with a scripted, counted
    /// policy transport that would answer a verifiable PAID policy, past its first idle window so
    /// the lifecycle triggers may reach the (scripted) network.
    private func makeCountedEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration) -> (SGEntitlement, PolicyFetchCounter) {
        let now = Date()
        let entitlement = SGEntitlement(
            store: self.store,
            scheduler: SGEntitlementScheduler(defaults: UserDefaults(suiteName: self.schedulerSuite)),
            policyStore: SGEntitlementPolicyStore(defaults: UserDefaults(suiteName: self.policySuite)),
            policyClock: { now },
            isAuthenticatedEntitlementConfigured: true,
            appleBackend: appleBackend,
            paidModeRequiresAppleBackend: true
        )
        self.created.append(entitlement)
        entitlement.overridePinnedKeys(self.ring)
        let paid = SGEntitlementTestPolicy.make(key: self.key, kid: self.kid, mode: "paid", revision: 1, iat: Int64(now.timeIntervalSince1970), version: 2, trialDays: 7)
        let counter = PolicyFetchCounter()
        entitlement.installPolicyTransportForTesting(SGEntitlementPolicyTransport(fetch: {
            counter.increment()
            return .success(paid)
        }))
        entitlement.setAccounts(SGEntitlementAccounts(primary: nil, all: []))
        entitlement.markFirstIdlePassedForTesting()
        return (entitlement, counter)
    }

    func test_aBuildThatCannotSellNeverRequestsTheMonetizationPolicy() async {
        let (held, fetches) = self.makeCountedEntitlement(appleBackend: .held)
        XCTAssertFalse(held.isAppleBackendEnabled, "premise")
        // Every trigger of the policy refresh: the direct call (a Pro screen opening), foreground,
        // the periodic tick and the refresh push.
        held.refreshMonetizationPolicy()
        held.applicationDidBecomeActive()
        held.policyRefreshTimerDidFire()
        let answered = self.expectation(description: "the push was answered")
        held.handleSilentPush(completion: { _ in
            answered.fulfill()
        })
        await self.fulfillment(of: [answered], timeout: 5)
        try? await Task.sleep(nanoseconds: 500_000_000)
        held.applicationWillResignActive()
        XCTAssertEqual(fetches.value, 0, "a build that cannot sell asked for the monetization policy")
        XCTAssertNil(held.signedMonetizationPolicy, "nothing was requested, so nothing was adopted")
        XCTAssertEqual(held.monetizationMode, .free)
    }

    func test_control_aBuildThatSellsStillRequestsTheMonetizationPolicy() async {
        let (enabled, fetches) = self.makeCountedEntitlement(appleBackend: SGEntitlementAppleBackendConfiguration(isFlagEnabled: true, productIds: self.products))
        XCTAssertTrue(enabled.isAppleBackendEnabled, "premise")
        enabled.refreshMonetizationPolicy()
        for _ in 0..<50 where fetches.value == 0 {
            try? await Task.sleep(nanoseconds: 100_000_000)
        }
        XCTAssertEqual(fetches.value, 1, "a build that sells follows the signed policy and must ask for it")
    }
}

#endif
