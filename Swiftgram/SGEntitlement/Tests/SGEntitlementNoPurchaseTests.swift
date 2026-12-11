import XCTest
import CryptoKit
@testable import SGEntitlement
import SGProtectedStore

#if !SG_PAYMENTS // whole file: the coordinator and the session refresh of a build that sells nothing

/// Zenlygram — the live coordinator (`SGEntitlement`) in a build that sells nothing (the
/// purchase-code boundary, App Store Guideline 5.6). It has no gate, no decision, no mirror for the
/// extensions and no push channel. What it does is keep a linked session alive: it rotates the
/// session (`POST /entitlement/refresh` with the app and OS version, never a push token) once the
/// session is a week old, and keeps the token the server signs only as the record of that session.
/// None of the purchase items — the monetization slot, the StoreKit snapshot, the Apple ledger, the
/// attach outbox, the two grace records — is ever written.
final class SGEntitlementNoPurchaseTests: XCTestCase {
    private let key = P256.Signing.PrivateKey()
    private let kid = "k2026a"
    private let account: Int64 = 777_000_111
    private let other: Int64 = 777_000_222
    private let origin = "api.nopurchase.zenlygram.invalid"
    private let refreshToken = String(repeating: "r", count: 64)
    private var suite: String!
    private var store: SGEntitlementStore!
    private var identity: SGEntitlementDeviceIdentity!

    private var pinned: SGEntitlementPinnedKeys {
        return SGEntitlementTestToken.pinned(self.key, kid: self.kid)
    }

    override func setUp() {
        super.setUp()
        SGEntitlementTokenVerifier.resetKeyCacheForTesting()
        SGEntitlementPathStubProtocol.reset()
        self.suite = "SGEntitlementNoPurchaseTests.\(UUID().uuidString)"
        self.store = SGEntitlementOwnedStore.make(suiteName: self.suite)
        self.identity = SGEntitlementDeviceIdentity(store: self.store)
    }

    override func tearDown() {
        SGEntitlementPathStubProtocol.reset()
        for name in [self.suite!, self.suite + ".scheduler", self.suite + ".policy"] {
            UserDefaults(suiteName: name)?.removePersistentDomain(forName: name)
        }
        self.identity = nil
        self.store = nil
        super.tearDown()
    }

    private func makeEntitlement(withClient: Bool = false) -> SGEntitlement {
        let entitlement = SGEntitlement(
            store: self.store,
            identity: self.identity,
            scheduler: SGEntitlementScheduler(defaults: UserDefaults(suiteName: self.suite + ".scheduler")),
            policyStore: SGEntitlementPolicyStore(defaults: UserDefaults(suiteName: self.suite + ".policy")),
            isAuthenticatedEntitlementConfigured: true
        )
        entitlement.overridePinnedKeys(self.pinned)
        if withClient {
            var configuration = SGEntitlementClient.Configuration(baseURL: URL(string: "https://\(self.origin)/v1")!, appVersion: "12.9.2", osVersion: "27.0")
            configuration.protocolClasses = [SGEntitlementPathStubProtocol.self]
            entitlement.installClientForTesting(SGEntitlementClient(configuration: configuration, store: self.store, identity: self.identity))
        }
        return entitlement
    }

    /// A token as the server mints it for this account's binding — with every claim a build that
    /// sells would read (`"*"`, an account grant, a horizon) — on the evaluation clock.
    private func token(key: P256.Signing.PrivateKey? = nil) -> String {
        let iat = Int64(SGEntitlementClock.shared.effectiveNow().timeIntervalSince1970)
        return SGEntitlementTestToken.make(
            key: key ?? self.key,
            kid: self.kid,
            payload: SGEntitlementTestToken.claims(ent: ["*"], until: "2099-01-01T00:00:00Z", iat: iat, exp: iat + 72 * 3600, account: .explicit(ent: ["vault", "ai"], until: "2099-01-01T00:00:00Z"))
        )
    }

    /// Stores the account's session through the store's own write-and-read-back path.
    private func link(_ accountPeerId: Int64, token: String? = nil, file: StaticString = #filePath, line: UInt = #line) {
        let refreshToken = self.refreshToken
        let stored = self.store.updateSession(accountPeerId: accountPeerId) { material in
            material.refreshToken = refreshToken
            material.entitlement = token
            material.accountId = "01JB8Q"
            material.deviceId = "01JB8R"
        }
        if case .failure = stored {
            XCTFail("the owned store keeps the session", file: file, line: line)
        }
    }

    private var credential: SGEntitlementSessionCredential {
        return SGEntitlementSessionCredential(accountPeerId: self.account, refreshToken: self.refreshToken)
    }

    /// The keys of the session item as the store writes it. In this build the material has no
    /// `until` and no `pushTokenDigest` field at all.
    private func storedKeys(_ material: SGEntitlementSessionMaterial) throws -> Set<String> {
        let object = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(material)) as? [String: Any])
        return Set(object.keys)
    }

    // MARK: - The token is the record of the session

    func test_adoptingTheServersTokenStoresTheSessionRecordAndReadsNothingElse() {
        let entitlement = self.makeEntitlement()
        self.link(self.account)
        let changed = XCTNSNotificationExpectation(name: SGEntitlement.didChangeNotification)
        changed.assertForOverFulfill = false

        let jws = self.token()
        XCTAssertTrue(entitlement.adopt(entitlement: jws, credential: self.credential))
        self.wait(for: [changed], timeout: 5)
        let stored = self.store.session(accountPeerId: self.account)
        XCTAssertEqual(stored.entitlement, jws, "the verified token is the session's record")
        XCTAssertEqual(try self.storedKeys(stored), ["accountId", "deviceId", "entitlement", "refreshToken", "updatedAt"], "the session's record alone: the subscription horizon a token carries is not read or stored in this build")
        XCTAssertTrue(entitlement.isLinked(accountPeerId: self.account))

        // A token that does not verify is never stored.
        XCTAssertFalse(entitlement.adopt(entitlement: self.token(key: P256.Signing.PrivateKey()), credential: self.credential))
        XCTAssertEqual(self.store.session(accountPeerId: self.account).entitlement, jws)
    }

    // MARK: - The refresh is a session rotation, without a push token

    func test_theRefreshIsASessionRotationThatCarriesNoPushToken() async throws {
        let entitlement = self.makeEntitlement(withClient: true)
        self.link(self.account)
        let successor = self.token()
        SGEntitlementPathStubProtocol.reset(["/v1/entitlement/refresh": [
            .json(200, ["entitlement": successor, "refresh_token": "rotated-session", "expires_at": "2030-01-01T00:00:00Z", "until": "2099-01-01T00:00:00Z"])
        ]])
        let client = try XCTUnwrap(entitlement.client)

        guard case let .success(answer) = await client.refreshEntitlement(credential: self.credential) else {
            return XCTFail("the rotation is answered and persisted")
        }
        XCTAssertEqual(answer.refreshToken, "rotated-session")
        XCTAssertEqual(answer.entitlement, successor)
        let stored = self.store.session(accountPeerId: self.account)
        XCTAssertEqual(stored.refreshToken, "rotated-session", "the successor is stored before it is handed back")
        XCTAssertEqual(try self.storedKeys(stored), ["accountId", "deviceId", "refreshToken", "updatedAt"], "no push token was delivered, so no receipt exists, and no horizon is stored")

        let sent = SGEntitlementPathStubProtocol.recorded
        XCTAssertEqual(sent.map { $0.path }, ["/v1/entitlement/refresh"], "one rotation, and never a GET of the entitlement")
        XCTAssertEqual(sent.first?.request.httpMethod, "POST")
        let body = try XCTUnwrap(sent.first?.body.flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] })
        XCTAssertEqual(Set(body.keys), ["app_version", "os_version"], "the body carries the app and OS version and no push token")
    }

    func test_aRotationIsAdoptedUnderTheSuccessor() async {
        let entitlement = self.makeEntitlement()
        self.link(self.account)
        let token = self.token()
        let store = self.store!
        let transport = SGEntitlementRefreshTransport(rotate: { credential in
            let answer = SGEntitlementRefreshResult(entitlement: token, refreshToken: "rotated-session", expiresAt: nil)
            return SGEntitlementClient.persistRotation(answer, presented: credential, store: store)
        })
        let attempt = await entitlement.performRefresh(credential: self.credential, transport: transport)
        XCTAssertEqual(attempt, .adopted)
        let stored = self.store.session(accountPeerId: self.account)
        XCTAssertEqual(stored.refreshToken, "rotated-session")
        XCTAssertEqual(stored.entitlement, token)
    }

    func test_aLogoutDuringTheRotationResurrectsNothing() async {
        let entitlement = self.makeEntitlement()
        self.link(self.account)
        let token = self.token()
        let store = self.store!
        let account = self.account
        let transport = SGEntitlementRefreshTransport(rotate: { credential in
            store.clearSession(accountPeerId: account)
            let answer = SGEntitlementRefreshResult(entitlement: token, refreshToken: "rotated-session", expiresAt: nil)
            return SGEntitlementClient.persistRotation(answer, presented: credential, store: store)
        })
        let attempt = await entitlement.performRefresh(credential: self.credential, transport: transport)
        XCTAssertEqual(attempt, .notAdopted)
        XCTAssertTrue(self.store.session(accountPeerId: self.account).isEmpty, "a logged-out account must not be resurrected")
    }

    func test_aFailedRotationKeepsTheSession() async {
        let entitlement = self.makeEntitlement()
        let token = self.token()
        self.link(self.account, token: token)
        let before = self.store.session(accountPeerId: self.account)
        let transport = SGEntitlementRefreshTransport(rotate: { _ in
            return .failed(SGEntitlementRequestError(failure: .offline(.timeout)))
        })
        let attempt = await entitlement.performRefresh(credential: self.credential, transport: transport)
        XCTAssertEqual(attempt, .failed)
        XCTAssertEqual(self.store.session(accountPeerId: self.account).refreshToken, before.refreshToken)
        XCTAssertEqual(self.store.session(accountPeerId: self.account).entitlement, token)
    }

    // MARK: - The lifecycle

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

    func test_aChangedAccountSetOrSessionPostsDidChange() {
        let entitlement = self.makeEntitlement()
        let accounts = XCTNSNotificationExpectation(name: SGEntitlement.didChangeNotification)
        accounts.assertForOverFulfill = false
        entitlement.setAccounts(SGEntitlementAccounts(primary: self.account, all: [self.account, self.other]))
        self.wait(for: [accounts], timeout: 5)
        XCTAssertEqual(entitlement.activeAccountPeerId, self.account)

        let session = XCTNSNotificationExpectation(name: SGEntitlement.didChangeNotification)
        session.assertForOverFulfill = false
        self.link(self.account)
        entitlement.invalidate()
        self.wait(for: [session], timeout: 5)
        XCTAssertTrue(entitlement.isLinked(accountPeerId: self.account))
    }

    // MARK: - What is never stored

    func test_noPurchaseItemIsEverWritten() {
        let entitlement = self.makeEntitlement()
        entitlement.setAccounts(SGEntitlementAccounts(primary: self.account, all: [self.account, self.other]))
        self.link(self.account, token: self.token())
        for _ in 0 ..< 3 {
            entitlement.invalidate()
        }
        entitlement.markFirstIdlePassedForTesting()
        entitlement.policyRefreshTimerDidFire()

        // The store's keychainless fallback keeps every item it writes in the owned suite: only the
        // session (and the device key) is there — no attach outbox and neither grace record.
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

    func test_theOnlyRefreshTriggersAreTheSessionsOwn() {
        // Compiles only while the trigger list has no push, purchase or server-hint trigger.
        let triggers: [SGEntitlementRefreshTrigger] = [.firstIdleAfterLaunch, .foreground, .unauthorized(.unauthenticated)]
        for trigger in triggers {
            switch trigger {
            case .firstIdleAfterLaunch, .foreground, .unauthorized:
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

/// Zenlygram — when a build that sells nothing rotates a linked session: on first idle or foreground
/// once the session is `sessionRotationAfter` old (its newest token's `iat`, or its last rotation in
/// this process), once per 401 cause, and never past the in-flight check, the 60 s collapse, the
/// device-wide POST budget or a backoff. There is nothing else to decide: no fetch, no hint.
final class SGEntitlementSessionRotationSchedulerTests: XCTestCase {
    private let a: Int64 = 1001
    private let b: Int64 = 1002
    private let now = Date(timeIntervalSince1970: 1_790_100_000)
    private var suiteName = ""
    private var scheduler: SGEntitlementScheduler!

    override func setUp() {
        super.setUp()
        self.suiteName = "SGEntitlementSessionRotationSchedulerTests.\(UUID().uuidString)"
        self.scheduler = SGEntitlementScheduler(defaults: UserDefaults(suiteName: self.suiteName))
    }

    override func tearDown() {
        UserDefaults(suiteName: self.suiteName)?.removePersistentDomain(forName: self.suiteName)
        self.scheduler = nil
        super.tearDown()
    }

    private var due: Date {
        return self.now.addingTimeInterval(-SGEntitlementScheduler.sessionRotationAfter - 3600)
    }

    private func decide(_ trigger: SGEntitlementRefreshTrigger, _ account: Int64, issuedAt: Date?, isLinked: Bool = true, at time: Date? = nil) -> SGEntitlementScheduler.Decision {
        return self.scheduler.decide(trigger: trigger, accountPeerId: account, tokenIssuedAt: issuedAt, isLinked: isLinked, now: time ?? self.now)
    }

    func test_aSessionIsRotatedOnlyOnceItIsAWeekOld() {
        XCTAssertEqual(SGEntitlementScheduler.sessionRotationAfter, 7 * 86400)
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: self.now.addingTimeInterval(-86400)), .skip, "a day-old session is not rotated")
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: self.now.addingTimeInterval(-6 * 86400)), .skip)
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: self.due), .rotate)
    }

    func test_aTokenThatDoesNotVerifyIsRotatedOnceAndThenWaitsForItsOwnRotation() {
        // No verifiable `iat` (an unknown key, say): one rotation, then the rotation itself counts.
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: nil), .rotate)
        self.scheduler.willPerform(.rotate, accountPeerId: self.a, now: self.now)
        self.scheduler.didSucceed(accountPeerId: self.a, now: self.now)
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: nil, at: self.now.addingTimeInterval(120)), .skip)
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: nil, at: self.now.addingTimeInterval(SGEntitlementScheduler.sessionRotationAfter + 120)), .rotate)
    }

    func test_aFailedRotationIsTriedAgainAtTheNextForeground() {
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: self.due), .rotate)
        self.scheduler.willPerform(.rotate, accountPeerId: self.a, now: self.now)
        self.scheduler.didFail(accountPeerId: self.a, retryAfter: 1, now: self.now)
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: self.due, at: self.now.addingTimeInterval(120)), .rotate, "a failure is not a rotation")
    }

    func test_theLaunchPassIsOnceAndSkipsAFreshSession() {
        XCTAssertEqual(self.decide(.firstIdleAfterLaunch, self.a, issuedAt: self.now.addingTimeInterval(-3600)), .skip)
        XCTAssertEqual(self.decide(.firstIdleAfterLaunch, self.b, issuedAt: self.due), .rotate)
        self.scheduler.willPerform(.rotate, accountPeerId: self.b, now: self.now)
        self.scheduler.didSucceed(accountPeerId: self.b, now: self.now)
        XCTAssertEqual(self.decide(.firstIdleAfterLaunch, self.b, issuedAt: self.due, at: self.now.addingTimeInterval(120)), .skip, "the launch pass is once")
    }

    func test_aFourOhOneRotatesOncePerCause_andTheLatchIsPerAccount() {
        let fresh = self.now.addingTimeInterval(-60)
        XCTAssertEqual(self.decide(.unauthorized(.nonceReplayed), self.a, issuedAt: fresh), .rotate, "a 401 does not wait for the session's age")
        XCTAssertEqual(self.decide(.unauthorized(.nonceReplayed), self.a, issuedAt: fresh, at: self.now.addingTimeInterval(120)), .skip, "once per cause")
        XCTAssertEqual(self.decide(.unauthorized(.nonceReplayed), self.b, issuedAt: fresh), .rotate, "A's latch is not B's")
        self.scheduler.resetCauses(accountPeerId: self.a)
        XCTAssertEqual(self.decide(.unauthorized(.nonceReplayed), self.a, issuedAt: fresh, at: self.now.addingTimeInterval(120)), .rotate)
    }

    func test_inFlightAndTheSixtySecondCollapseArePerAccount() {
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: self.due), .rotate)
        self.scheduler.willPerform(.rotate, accountPeerId: self.a, now: self.now)
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: self.due, at: self.now.addingTimeInterval(10)), .skip, "A itself is in flight")
        XCTAssertEqual(self.decide(.foreground, self.b, issuedAt: self.due, at: self.now.addingTimeInterval(10)), .rotate, "B is not")
        self.scheduler.didFail(accountPeerId: self.a, retryAfter: nil, now: self.now)
        self.scheduler.didSucceed(accountPeerId: self.b, now: self.now)
        XCTAssertEqual(self.decide(.unauthorized(.clockSkew), self.a, issuedAt: self.due, at: self.now.addingTimeInterval(30)), .skip, "inside A's 60 s collapse")
    }

    func test_theBackoffAndThePostBudgetAreDeviceWide() {
        self.scheduler.willPerform(.rotate, accountPeerId: self.a, now: self.now)
        self.scheduler.didFail(accountPeerId: self.a, retryAfter: 600, now: self.now)
        guard case let .wait(delay) = self.decide(.foreground, self.b, issuedAt: self.due, at: self.now.addingTimeInterval(1)) else {
            return XCTFail("a 429 for one account holds every account on this device")
        }
        XCTAssertGreaterThan(delay, 590)

        let spent = SGEntitlementScheduler(defaults: UserDefaults(suiteName: self.suiteName + ".budget"))
        defer {
            UserDefaults(suiteName: self.suiteName + ".budget")?.removePersistentDomain(forName: self.suiteName + ".budget")
        }
        for index in 0 ..< SGEntitlementScheduler.postBudgetPerHour {
            spent.willPerform(.rotate, accountPeerId: Int64(index), now: self.now.addingTimeInterval(TimeInterval(index)))
        }
        XCTAssertEqual(spent.decide(trigger: .foreground, accountPeerId: self.b, tokenIssuedAt: self.due, isLinked: true, now: self.now.addingTimeInterval(120)), .skip, "no POST budget left this hour")
    }

    func test_anUnlinkedAccountIsNeverRefreshed() {
        XCTAssertEqual(self.decide(.foreground, self.a, issuedAt: self.due, isLinked: false), .skip)
        XCTAssertEqual(self.decide(.unauthorized(.invalidToken), self.a, issuedAt: nil, isLinked: false), .skip)
    }
}

#endif
