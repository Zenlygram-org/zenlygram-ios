import Foundation
import XCTest
@testable import SGCustomerSyncCore

/// Zenlygram — the consent tree a build WITHOUT purchase code bundles (App Store Guideline 5.6):
/// `:SGConsentShippedTree` in the BUILD, written by `Tools/consent-shipped-tree.py` (`run-core-tests.sh`
/// runs the same tool). It holds the current text only — v3, byte for byte — under a manifest that lists
/// version 3 alone, with `current_version` and `min_valid_version` both 3 and the vendored schema,
/// placeholders and v3 entry. Versions 1 and 2 describe the purchase processing of a build that sells, so
/// in such a build a v1/v2 grant is below the bundled minimum: the wall asks for v3 in both modes (design 40
/// §4.6 rows 5 and 10), and until v3 is given the grant clears nothing (§6.4), is never linked with and is
/// never uploaded (§6.3). A v1/v2 record in any other state is decided as in every build. Both passes run
/// these tests: the tree is the same, which one the app bundles is the BUILD's select.
final class SGConsentShippedTreeTests: XCTestCase {
    private static let shippedVersion = 3
    private static let olderVersions = [1, 2]
    /// Clearance of a consented, linked, synced account.
    private static let cleared: SGCustomerDataGate.Clearance = [.recordEvents, .uploadProfile, .uploadEvents, .tasksSync]

    /// A user id whose packed peer id is the id itself (namespace 0).
    private let tg: Int64 = 555_000_111
    private let authority = "zenlygram.org"
    private let binding = "01JBBINDINGAAAAAAAAAAAAAAA"
    /// 2026-11-01T09:00:00Z.
    private let start = Date(timeIntervalSince1970: 1_793_523_600)

    private var removeDefaults: (() -> Void)?
    private var store: SGConsentStore!

    override func setUp() {
        super.setUp()
        let made = SGCustomerSyncTestFixtures.makeDefaults()
        self.removeDefaults = made.remove
        self.store = SGConsentStore(defaults: made.defaults, isReadable: { true }, now: { [unowned self] in self.start }, notify: { _ in })
    }

    override func tearDown() {
        self.removeDefaults?()
        self.removeDefaults = nil
        self.store = nil
        super.tearDown()
    }

    // MARK: - The tree

    func testTheShippedTreeBundlesTheCurrentTextOnly() throws {
        let shipped = try SGCustomerSyncTestFixtures.shippedRepository()
        let vendored = try SGCustomerSyncTestFixtures.repository()
        XCTAssertEqual(shipped.currentVersion, SGConsentShippedTreeTests.shippedVersion)
        XCTAssertEqual(shipped.currentVersion, vendored.currentVersion, "the vendored current text")
        XCTAssertEqual(shipped.minValidVersion, SGConsentShippedTreeTests.shippedVersion, "no older version stays valid")
        XCTAssertEqual(Set(shipped.manifest.versions.keys), [SGConsentShippedTreeTests.shippedVersion])
        for version in 0 ... SGConsentShippedTreeTests.shippedVersion + 1 {
            XCTAssertEqual(shipped.isBundled(version: version), version == SGConsentShippedTreeTests.shippedVersion, "v\(version)")
        }
        XCTAssertEqual(shipped.manifest.placeholders, vendored.manifest.placeholders)
        XCTAssertEqual(shipped.manifest.versions[SGConsentShippedTreeTests.shippedVersion], vendored.manifest.versions[SGConsentShippedTreeTests.shippedVersion], "the v3 entry, its template_sha256 values included")
        XCTAssertEqual(shipped.scopes(version: SGConsentShippedTreeTests.shippedVersion), ["link", "profile", "statistics", "tasks_sync"])

        let values = try SGCustomerSyncTestFixtures.uzVectorOperatorValues()
        for version in SGConsentShippedTreeTests.olderVersions {
            XCTAssertNil(shipped.scopes(version: version), "v\(version)")
            for locale in SGConsentLocale.allCases {
                XCTAssertNil(shipped.render(version: version, locale: locale, operatorValues: values), "v\(version) \(locale)")
                XCTAssertNil(shipped.renderedSha256(version: version, locale: locale, operatorValues: values), "v\(version) \(locale)")
            }
        }
    }

    func testTheShippedManifestIsTheVendoredOneWithVersion3Alone() throws {
        let vendored = try self.manifestObject(SGCustomerSyncTestFixtures.consentRoot)
        let shipped = try self.manifestObject(SGCustomerSyncTestFixtures.shippedConsentRoot)
        let versions = try XCTUnwrap(vendored["versions"] as? [String: Any])
        var expected = vendored
        expected["versions"] = ["3": try XCTUnwrap(versions["3"])]
        expected["min_valid_version"] = 3
        XCTAssertEqual(vendored["current_version"] as? Int, 3, "the vendored current text is the shipped one")
        XCTAssertTrue(SGCustomerSyncTestFixtures.jsonEqual(shipped, expected), "the shipped manifest differs from the vendored one beyond versions and min_valid_version")
    }

    func testTheShippedTemplatesAreTheVendoredBytesAndNothingElseShips() throws {
        let shippedRoot = SGCustomerSyncTestFixtures.shippedConsentRoot
        let vendoredRoot = SGCustomerSyncTestFixtures.consentRoot
        var files: [String] = []
        for path in try FileManager.default.subpathsOfDirectory(atPath: shippedRoot.path) {
            var isDirectory: ObjCBool = false
            XCTAssertTrue(FileManager.default.fileExists(atPath: shippedRoot.appendingPathComponent(path).path, isDirectory: &isDirectory), path)
            if !isDirectory.boolValue {
                files.append(path)
            }
        }
        XCTAssertEqual(files.sorted(), ["manifest.json", "v3/en.md", "v3/ru.md", "v3/uz.md"], "root \(shippedRoot.path)")
        for locale in SGConsentLocale.allCases {
            let relative = "v3/\(locale.rawValue).md"
            XCTAssertEqual(try Data(contentsOf: shippedRoot.appendingPathComponent(relative)), try Data(contentsOf: vendoredRoot.appendingPathComponent(relative)), relative)
        }
    }

    func testTheShippedTextRendersTheVendoredAndTheSharedHashes() throws {
        let shipped = try SGCustomerSyncTestFixtures.shippedRepository()
        let vendored = try SGCustomerSyncTestFixtures.repository()
        var locales: Set<SGConsentLocale> = []
        for vector in try SGCustomerSyncTestFixtures.consentVectors() where vector["kind"] as? String == "locale_text" && vector["text_version"] as? Int == SGConsentShippedTreeTests.shippedVersion {
            let id = try XCTUnwrap(vector["id"] as? String)
            let locale = try XCTUnwrap(SGConsentLocale(rawValue: try XCTUnwrap(vector["locale"] as? String)), id)
            let values = SGCustomerSyncTestFixtures.operatorValues(try XCTUnwrap(vector["values"] as? [String: String], id))
            let rendered = try XCTUnwrap(shipped.render(version: SGConsentShippedTreeTests.shippedVersion, locale: locale, operatorValues: values), id)
            XCTAssertEqual(rendered.sha256, vector["text_sha256"] as? String, id)
            XCTAssertEqual(rendered, vendored.render(version: SGConsentShippedTreeTests.shippedVersion, locale: locale, operatorValues: values), id)
            XCTAssertEqual(shipped.renderedSha256(version: SGConsentShippedTreeTests.shippedVersion, locale: locale, operatorValues: values), rendered.sha256, id)
            locales.insert(locale)
        }
        XCTAssertEqual(locales, Set(SGConsentLocale.allCases), "a v3 vector per locale")
    }

    // MARK: - A record of an older text

    func testAnOlderGrantIsAskedAgainForTheCurrentTextInBothModes() throws {
        let shipped = try SGCustomerSyncTestFixtures.shippedRepository()
        let vendored = try SGCustomerSyncTestFixtures.repository()
        let values = try SGCustomerSyncTestFixtures.uzVectorOperatorValues()
        for version in SGConsentShippedTreeTests.olderVersions {
            let text = try XCTUnwrap(vendored.render(version: version, locale: .uz, operatorValues: values), "v\(version)")
            let record = self.record(.granted, version: version, sha256: text.sha256)
            XCTAssertNil(SGCustomerClearance.renderedSha256(record: record, texts: shipped, operatorValues: values), "v\(version) is not bundled: no hash to compare")
            XCTAssertEqual(self.decide(.required, record, texts: shipped, values: values), SGConsentWallDecision(presentation: .wall(.reconsent), normalise: .reconsent), "v\(version)")
            XCTAssertEqual(self.decide(.optional, record, texts: shipped, values: values), SGConsentWallDecision(presentation: .prompt(.reconsent), normalise: .reconsent), "v\(version)")
            XCTAssertEqual(self.decide(.optional, record, texts: vendored, values: values), SGConsentWallDecision(presentation: .none), "v\(version) stays usable where it is bundled")

            // Normalised (row 10), the record keeps asking with the same notice.
            var normalised = record
            normalised.state = .needsReconsent
            XCTAssertEqual(self.decide(.required, normalised, texts: shipped, values: values, storedNotice: .reconsent), SGConsentWallDecision(presentation: .wall(.reconsent)), "v\(version)")
            XCTAssertEqual(self.decide(.optional, normalised, texts: shipped, values: values, storedNotice: .reconsent), SGConsentWallDecision(presentation: .prompt(.reconsent)), "v\(version)")
        }

        let current = try XCTUnwrap(shipped.render(version: SGConsentShippedTreeTests.shippedVersion, locale: .uz, operatorValues: values))
        for mode in SGConsentMode.allCases {
            XCTAssertEqual(self.decide(mode, self.record(.granted, version: current.version, sha256: current.sha256), texts: shipped, values: values), SGConsentWallDecision(presentation: .none), "a v3 grant, \(mode)")
        }
    }

    func testAnOlderGrantClearsNothingAndIsNeverLinkedWithOrSent() throws {
        let shipped = try SGCustomerSyncTestFixtures.shippedRepository()
        let vendored = try SGCustomerSyncTestFixtures.repository()
        let values = try SGCustomerSyncTestFixtures.uzVectorOperatorValues()
        let older = try XCTUnwrap(vendored.render(version: 2, locale: .uz, operatorValues: values))
        let olderId = try self.store.grant(tg: self.tg, text: older, mode: .optional, appVersion: "12.9.1", now: self.start).get().consentId

        // Not linked: where v2 is bundled the account links with it; here it does not.
        XCTAssertEqual(self.plan(texts: vendored, values: values, binding: nil), .autoLink)
        XCTAssertEqual(self.plan(texts: shipped, values: values, binding: nil), .none)
        // Linked with the grant still pending: where v2 is bundled it is sent; here it never is.
        guard case .consents(_, .pending) = self.plan(texts: vendored, values: values, binding: self.binding) else {
            return XCTFail("where v2 is bundled the pending grant is sent")
        }
        XCTAssertEqual(self.plan(texts: shipped, values: values, binding: self.binding), .none, "no consents upload, no profile sync, no events")

        // Acked, linked and synced: where v2 is bundled everything is cleared; here nothing (Tasks reads [] as forbidden).
        try self.store.markAcked(tg: self.tg, authority: self.authority, ids: [olderId]).get()
        XCTAssertEqual(self.clearance(texts: vendored, values: values), SGConsentShippedTreeTests.cleared)
        let stale = self.inputs(texts: shipped, values: values, binding: self.binding)
        XCTAssertEqual(stale.staleGrantNotice, .reconsent)
        XCTAssertEqual(SGCustomerClearance.derive(stale), [])
        XCTAssertEqual(self.plan(texts: shipped, values: values, binding: self.binding), .none)

        // The wall normalises the record; agreeing to the current text clears the account again.
        try self.store.markNeedsReconsent(tg: self.tg, notice: .reconsent).get()
        XCTAssertEqual(self.clearance(texts: shipped, values: values), [])
        let current = try XCTUnwrap(shipped.render(version: SGConsentShippedTreeTests.shippedVersion, locale: .uz, operatorValues: values))
        let currentId = try self.store.grant(tg: self.tg, text: current, mode: .optional, appVersion: "12.9.2", now: self.start.addingTimeInterval(60)).get().consentId
        XCTAssertEqual(self.store.record(tg: self.tg)?.textVersion, SGConsentShippedTreeTests.shippedVersion)
        try self.store.markAcked(tg: self.tg, authority: self.authority, ids: [currentId]).get()
        XCTAssertEqual(self.clearance(texts: shipped, values: values), SGConsentShippedTreeTests.cleared)
    }

    func testAnOlderRecordInAnyOtherStateIsDecidedAsInEveryBuild() throws {
        let shipped = try SGCustomerSyncTestFixtures.shippedRepository()
        let values = try SGCustomerSyncTestFixtures.uzVectorOperatorValues()
        let required: [SGConsentState: SGConsentWallPresentation] = [
            .declined: .wall(.none),
            .withdrawn: .wall(.withdrawn),
            .withdrawnRemote: .wall(.withdrawnRemote),
        ]
        for version in SGConsentShippedTreeTests.olderVersions {
            for (state, presentation) in required {
                let record = self.record(state, version: version, sha256: nil)
                XCTAssertEqual(self.decide(.required, record, texts: shipped, values: values), SGConsentWallDecision(presentation: presentation), "v\(version) \(state)")
                XCTAssertEqual(self.decide(.optional, record, texts: shipped, values: values), SGConsentWallDecision(presentation: .none), "v\(version) \(state): optional never asks again by itself")
                let inputs = SGCustomerClearance.Inputs(readable: true, state: state, latestGrantRejected: false, erasing: false, linkEnded: false, bindingDeviceId: self.binding, latestGrantAcked: true, notLinkedDeviceId: nil, hasProfileReceipt: true, textVersion: version, bundledMinValidVersion: shipped.minValidVersion)
                XCTAssertEqual(SGCustomerClearance.derive(inputs), [], "v\(version) \(state)")
            }
        }
        // No record: optional mode offers the prompt, required mode the wall — both with the current text.
        XCTAssertEqual(self.decide(.optional, nil, texts: shipped, values: values), SGConsentWallDecision(presentation: .prompt(.none)))
        XCTAssertEqual(self.decide(.required, nil, texts: shipped, values: values), SGConsentWallDecision(presentation: .wall(.none)))
    }

    // MARK: - Helpers

    private func manifestObject(_ root: URL) throws -> [String: Any] {
        let object = try JSONSerialization.jsonObject(with: try Data(contentsOf: root.appendingPathComponent("manifest.json")), options: [])
        return try XCTUnwrap(object as? [String: Any], "manifest at \(root.path)")
    }

    private func record(_ state: SGConsentState, version: Int, sha256: String?) -> SGConsentRecord {
        return SGConsentRecord(tgUserId: self.tg, state: state, consentId: "9b0c0000-0000-4000-8000-00000000000\(version)", textVersion: version, textSha256: sha256, locale: .uz, consentMode: .optional, decidedAt: "2026-11-01T09:00:00Z")
    }

    /// The wall's inputs as the presenter builds them from the bundled tree.
    private func decide(_ mode: SGConsentMode, _ record: SGConsentRecord?, texts: SGConsentTextRepository, values: SGConsentOperatorValues, storedNotice: SGConsentStoredNotice? = nil) -> SGConsentWallDecision {
        return SGConsentWallPolicy.decide(SGConsentWallInputs(mode: mode, readable: true, record: record, storedNotice: storedNotice, bundledCurrentVersion: texts.currentVersion, bundledMinValidVersion: texts.minValidVersion, renderedSha256ForRecord: SGCustomerClearance.renderedSha256(record: record, texts: texts, operatorValues: values), latestGrantRejection: nil, linkEnded: false, deletedNotice: false))
    }

    private func inputs(texts: SGConsentTextRepository, values: SGConsentOperatorValues, binding: String?) -> SGCustomerClearance.Inputs {
        return SGCustomerClearance.inputs(store: self.store, tg: self.tg, authority: self.authority, bindingDeviceId: binding, linkEnded: false, hasProfileReceipt: true, texts: texts, operatorValues: values)
    }

    private func clearance(texts: SGConsentTextRepository, values: SGConsentOperatorValues) -> SGCustomerDataGate.Clearance {
        return SGCustomerClearance.derive(self.inputs(texts: texts, values: values, binding: self.binding))
    }

    /// The next automatic step for the account, everything due and nothing held — the binding's post-link
    /// re-send of the latest decision included.
    private func plan(texts: SGConsentTextRepository, values: SGConsentOperatorValues, binding: String?) -> SGCustomerUploadPlanner.Step {
        let account = SGCustomerUploadPlanner.Account(
            clearance: self.inputs(texts: texts, values: values, binding: binding),
            recordConsentId: self.store.record(tg: self.tg)?.consentId,
            firstIdlePassed: true,
            pendingUploads: self.store.pendingUploads(tg: self.tg, authority: self.authority),
            latestDecision: self.store.latestDecision(tg: self.tg),
            consentsSentDeviceId: nil,
            syncDueAt: self.start,
            eventsDueAt: self.start
        )
        return SGCustomerUploadPlanner.next(account, now: self.start)
    }
}
