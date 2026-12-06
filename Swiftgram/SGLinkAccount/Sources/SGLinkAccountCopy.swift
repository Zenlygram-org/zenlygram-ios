import Foundation

/// Whether the "Link Telegram Account" screen uses its subscription copy ("Linking proves which
/// Telegram account this subscription belongs to …") rather than the identity-only one. A caller
/// says whether a Pro surface is shown for the account (`sgProSurfacesVisible`); callers that are
/// not about Pro at all (Tasks) pass true by default. A build that cannot sell through the App
/// Store has no subscription to name, so it uses the identity-only copy whatever the caller says;
/// a build that sells follows the caller, as it always did.
/// Without SG_PAYMENTS (//Telegram:paymentsSetting off) the build holds no purchase code and no
/// subscription copy at all: the screen has the identity-only copy alone and this question is not
/// compiled in.
#if SG_PAYMENTS
func sgLinkAccountUsesProCopy(callerShowsProSurfaces: Bool, isAppleBackendEnabled: Bool) -> Bool {
    return callerShowsProSurfaces && isAppleBackendEnabled
}
#endif
