import Foundation

/// Zenlygram — the notice line of the consent prompt (design 40 §5.3, U§1).
public enum SGConsentWallNotice: Equatable {
    /// First ask (state `none`), or Give consent with nothing to explain: no notice.
    case none
    /// The server ended this account's binding (`Consent.Wall.Notice.LinkEnded`).
    case linkEnded
    /// The granted version was retired (`Consent.Wall.Notice.Reconsent`).
    case reconsent
    /// This build renders the granted text with other operator values (`Consent.Wall.Notice.Reconsent`).
    case operatorChanged
    /// Withdrawn on this device (`Consent.Wall.Notice.Withdrawn`; Give consent after a withdrawal).
    case withdrawn
    /// Withdrawn on another device (`Consent.Wall.Notice.WithdrawnRemote`; Give consent after it).
    case withdrawnRemote

    init(_ stored: SGConsentStoredNotice?) {
        switch stored {
        case .operatorChanged:
            self = .operatorChanged
        case .linkEnded:
            self = .linkEnded
        case .reconsent, .none:
            self = .reconsent
        }
    }
}

/// Zenlygram — what the account's root shows (design 40 §4.6). The app has one consent mode: consent is optional, so
/// the only consent screen is the prompt, and closing it or "I don't agree" keeps the app working.
public enum SGConsentWallPresentation: Equatable {
    /// Unreadable store (a launch before the first unlock): decide again on
    /// `protectedDataDidBecomeAvailable` / foreground. Nothing is shown or written.
    case deferred
    /// Nothing.
    case none
    /// The consent prompt; closing it is a decline.
    case prompt(SGConsentWallNotice)
}

/// Zenlygram — the inputs of the prompt decision, all local (UserDefaults, the session item and the
/// bundled manifest; never the network).
public struct SGConsentWallInputs: Equatable {
    /// `UIApplication.isProtectedDataAvailable` and the store's canary read.
    public var readable: Bool
    /// nil = `none`.
    public var record: SGConsentRecord?
    /// `zg.cs.notice.v1.<tg>`: why the record is `needs_reconsent`.
    public var storedNotice: SGConsentStoredNotice?
    public var bundledCurrentVersion: Int
    public var bundledMinValidVersion: Int
    /// This build's `text_sha256` for (record `text_version`, record `locale`); nil when that version
    /// is not bundled (or there is no record).
    public var renderedSha256ForRecord: String?
    /// The code the server rejected the latest grant with (`SGConsentStore.latestGrantRejection`).
    public var latestGrantRejection: String?
    /// The server ended the binding this grant linked and it was not handled yet (design 40 §8.1).
    public var linkEnded: Bool

    public init(readable: Bool, record: SGConsentRecord?, storedNotice: SGConsentStoredNotice?, bundledCurrentVersion: Int, bundledMinValidVersion: Int, renderedSha256ForRecord: String?, latestGrantRejection: String?, linkEnded: Bool) {
        self.readable = readable
        self.record = record
        self.storedNotice = storedNotice
        self.bundledCurrentVersion = bundledCurrentVersion
        self.bundledMinValidVersion = bundledMinValidVersion
        self.renderedSha256ForRecord = renderedSha256ForRecord
        self.latestGrantRejection = latestGrantRejection
        self.linkEnded = linkEnded
    }
}

/// Zenlygram — the decision and, when a `granted` record must be asked again, the normalisation the
/// presenter persists (`SGConsentStore.markNeedsReconsent`, only while readable).
public struct SGConsentWallDecision: Equatable {
    public let presentation: SGConsentWallPresentation
    /// `granted → needs_reconsent` with this notice.
    public let normalise: SGConsentStoredNotice?

    public init(presentation: SGConsentWallPresentation, normalise: SGConsentStoredNotice? = nil) {
        self.presentation = presentation
        self.normalise = normalise
    }
}

/// Zenlygram — the prompt decision table (design 40 §4.6), evaluated top-down. When a prompt that was decided goes
/// up is the presenter's (`SGOptionalPromptTiming`). The rows keep design 40's numbers: row 2 (a pending "account
/// deleted" notice) went with the "consent required" wall, the only screen that showed it (2026-12-11), so an erased
/// account reads as `none` (row 8) at once.
///
/// | # | Condition | Presentation | Normalise |
/// |---|---|---|---|
/// | 1 | unreadable | deferred | — |
/// | 3 | granted, link ended | prompt(linkEnded) | link_ended |
/// | 4 | granted, rejected `consent_version_retired`, version ≥ bundled current | none | — |
/// | 5 | granted, version < bundled min, or rejected `consent_version_retired` | prompt(reconsent) | reconsent |
/// | 6 | granted, this build renders the record's text with another hash | prompt(operatorChanged) | operator_changed |
/// | 7 | granted (other rejections stay usable; Settings shows them) | none | — |
/// | 8 | none / declined | none → prompt(none), declined → none | — |
/// | 9 | withdrawn / withdrawn_remote | none | — |
/// | 10 | needs_reconsent | prompt(stored notice) | — |
public enum SGConsentWallPolicy {
    public static let versionRetiredCode = "consent_version_retired"

    public static func decide(_ inputs: SGConsentWallInputs) -> SGConsentWallDecision {
        func ask(_ notice: SGConsentWallNotice, normalise: SGConsentStoredNotice? = nil) -> SGConsentWallDecision {
            return SGConsentWallDecision(presentation: .prompt(notice), normalise: normalise)
        }
        guard inputs.readable else {
            return SGConsentWallDecision(presentation: .deferred)
        }
        let state = inputs.record?.state ?? SGConsentState.none
        switch state {
        case .granted:
            let version = inputs.record?.textVersion ?? 0
            let retired = inputs.latestGrantRejection == SGConsentWallPolicy.versionRetiredCode
            if inputs.linkEnded {
                return ask(.linkEnded, normalise: .linkEnded)
            }
            if retired && version >= inputs.bundledCurrentVersion {
                return SGConsentWallDecision(presentation: .none)
            }
            if version < inputs.bundledMinValidVersion || retired {
                return ask(.reconsent, normalise: .reconsent)
            }
            if let rendered = inputs.renderedSha256ForRecord, rendered != inputs.record?.textSha256 {
                return ask(.operatorChanged, normalise: .operatorChanged)
            }
            return SGConsentWallDecision(presentation: .none)
        case .none:
            return ask(.none)
        case .declined, .withdrawn, .withdrawnRemote:
            return SGConsentWallDecision(presentation: .none)
        case .needsReconsent:
            return ask(SGConsentWallNotice(inputs.storedNotice))
        }
    }
}
