import Foundation
import SGCustomerSyncCore
import SGEntitlement

// MARK: Zenlygram — the Link screen's analytics, decided purely (design 40 §10.2). Moved out of
// SGPayWall's funnel so the Link screen builds without the purchase code (Guideline 5.6 boundary,
// //Telegram:paymentsSetting). Host-tested by SGPayWall/Tests/run-funnel-tests.sh.

/// The manual Link screen's rules (design 40 §8.2, §10.2): when it may attest, and its
/// `link.attempt{trigger: manual}`.
enum SGLinkAccountFunnel {
    /// Why a manual attempt failed without a server error to name it.
    enum FailureReason: Equatable {
        case declined
        case codeExpired
        case didNotGoThrough
        case temporarilyUnavailable
        case request(SGEntitlementRequestError)
    }

    /// The automatic Telegram attestation runs only for an account that may link with it: a
    /// usable grant (`.allowed`). `.codeOnly` and `.refused` never call `requestMainWebView`; the
    /// code flow is all the screen offers then.
    static func mayAttest(permission: SGEntitlementBindPermission) -> Bool {
        return permission == .allowed
    }

    /// `link.attempt{trigger: manual}`. `attested` = the server confirmed this attempt's start from
    /// Telegram's `initData` (`attest`), else the code (`code`); `duration` from `begin()`.
    static func attemptEvent(attested: Bool, failure: FailureReason?, duration: TimeInterval?) -> SGAnalyticsEvent {
        let durationS = duration.map { max(0, Int($0.rounded())) }
        return .linkAttempt(
            trigger: .manual,
            method: attested ? .attest : .code,
            outcome: failure == nil ? .success : .failed,
            errorCode: failure.map(SGLinkAccountFunnel.errorCode),
            durationS: durationS
        )
    }

    /// The attempt's `error_code`: the server's stable code when it sent one, `offline` for a
    /// transport failure, a poll's own answer, else `unknown`.
    static func errorCode(_ failure: FailureReason) -> SGAnalyticsErrorCode {
        switch failure {
        case .declined:
            return SGAnalyticsErrorCode.backend("bind_denied")
        case .codeExpired:
            return SGAnalyticsErrorCode.backend("bind_expired")
        case .didNotGoThrough, .temporarilyUnavailable:
            return .unknown
        case let .request(error):
            if let code = error.code {
                return SGAnalyticsErrorCode.backend(code)
            }
            if case .offline = error.failure, error.status == nil {
                return .offline
            }
            if case let .unknownRefusal(code, _) = error.failure {
                return SGAnalyticsErrorCode.backend(code)
            }
            if let status = error.status {
                return SGAnalyticsErrorCode.http(status)
            }
            return .unknown
        }
    }
}
