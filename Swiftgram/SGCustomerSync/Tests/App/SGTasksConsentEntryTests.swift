// App-side only (see SGCustomerSyncConfigTests.swift): compiles to nothing in `run-core-tests.sh`, and in a lite build,
// which has no Tasks (docs/lite.md).
#if canImport(SGCustomerSync) && !SG_LITE
import Foundation
import XCTest
import SGTasks
@testable import SGCustomerSync
@testable import SGCustomerSyncCore

/// Zenlygram — the Tasks consent hooks (wf15 §6, D1): `SGCustomerSync.start` installs
/// `SGTasksConsentEntry.installed` (Tasks never imports this module, F3); an inactive pipeline, which is
/// what this test process has, never prompts from Tasks; the account's first consent prompt (consent is
/// optional, the prompt is the only consent screen) waits for the first open of Vazifalar and goes up at
/// most once per attach (`SGConsentWallPresenter.optionalPromptTiming` over the pure `SGOptionalPromptTiming`).
final class SGTasksConsentEntryTests: XCTestCase {
    override func tearDown() {
        SGTasksConsentEntry.installed = nil
        super.tearDown()
    }

    // MARK: - The hooks

    func test_startInstallsTheThreeHooks() {
        SGTasksConsentEntry.installed = nil
        SGCustomerSync.shared.installTasksConsentEntry()
        XCTAssertNotNil(SGTasksConsentEntry.installed, "the `.active` branch of `start` installs the entry")
        XCTAssertEqual(SGTasksConsentEntry.dataConsentFallbackURL, "tg://sg/settings?row=dataConsent", "the route the line opens with no hook (§6.1)")
    }

    func test_anInactivePipelineNeverPromptsFromTasks() {
        // This process has no active pipeline (`consentMode` nil): false, and no entry is armed.
        XCTAssertNil(SGCustomerSync.shared.consentMode)
        XCTAssertFalse(SGCustomerSync.shared.tasksPromptIfUndecided(accountPeerId: 1))
        XCTAssertFalse(SGCustomerSync.shared.isWallPresented(accountPeerId: 1))
    }

    func test_anAccountWhoseRootIsNotAttachedHasNothingToArm() {
        let presenter = SGConsentWallPresenter()
        XCTAssertFalse(presenter.armFirstPrompt(accountPeerId: 42))
        XCTAssertFalse(presenter.isWallPresented(accountPeerId: 42))
    }

    // MARK: - The armed prompt

    func test_theFirstPromptWaitsForVazifalarAndIsShownOnce() {
        // Attach: the prompt with no notice for state `none`, not armed → nothing, still pending.
        let attach = SGConsentWallPresenter.optionalPromptTiming(notice: SGConsentWallNotice.none, isWallUp: false, armed: false, decided: false)
        XCTAssertNil(attach.notice)
        XCTAssertFalse(attach.decided)
        // Vazifalar opens → armed → the prompt, decided for this attach.
        let opened = SGConsentWallPresenter.optionalPromptTiming(notice: SGConsentWallNotice.none, isWallUp: false, armed: true, decided: attach.decided)
        XCTAssertEqual(opened.notice, SGConsentWallNotice.none)
        XCTAssertTrue(opened.decided)
        // While it is up the model is updated, never re-decided.
        let up = SGConsentWallPresenter.optionalPromptTiming(notice: SGConsentWallNotice.none, isWallUp: true, armed: true, decided: opened.decided)
        XCTAssertEqual(up.notice, SGConsentWallNotice.none)
        XCTAssertTrue(up.decided)
        // Gone undecided (taken down by something else), a second open: never two per attach.
        let again = SGConsentWallPresenter.optionalPromptTiming(notice: SGConsentWallNotice.none, isWallUp: false, armed: true, decided: opened.decided)
        XCTAssertNil(again.notice)
        XCTAssertTrue(again.decided)
    }

    func test_theOtherPromptsKeepTheAttachTiming() {
        for notice in [SGConsentWallNotice.reconsent, .operatorChanged, .linkEnded] {
            let attach = SGConsentWallPresenter.optionalPromptTiming(notice: notice, isWallUp: false, armed: false, decided: false)
            XCTAssertEqual(attach.notice, notice, "\(notice) at attach")
            XCTAssertTrue(attach.decided)
            let later = SGConsentWallPresenter.optionalPromptTiming(notice: notice, isWallUp: false, armed: true, decided: attach.decided)
            XCTAssertNil(later.notice, "\(notice): not twice per attach")
        }
    }

    func test_nothingToAskDecidesTheAttachAndADeclineShowsNothingOnTheNextOpen() {
        // Granted / declined / withdrawn: `.none` presentation → nothing, decided.
        let granted = SGConsentWallPresenter.optionalPromptTiming(notice: nil, isWallUp: false, armed: false, decided: false)
        XCTAssertNil(granted.notice)
        XCTAssertTrue(granted.decided)
        // A decline from the one prompt: the policy answers `.none` from then on — the device-only board
        // with its one footer line, no prompt at the next open (§6.2).
        let shown = SGConsentWallPresenter.optionalPromptTiming(notice: SGConsentWallNotice.none, isWallUp: false, armed: true, decided: false)
        XCTAssertEqual(shown.notice, SGConsentWallNotice.none)
        let declined = SGConsentWallPresenter.optionalPromptTiming(notice: nil, isWallUp: false, armed: true, decided: shown.decided)
        XCTAssertNil(declined.notice)
        XCTAssertTrue(declined.decided)
    }
}
#endif
