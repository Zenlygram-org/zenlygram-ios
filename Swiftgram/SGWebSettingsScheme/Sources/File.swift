import Foundation

// Zenlygram — upstream's remote "web settings" are never fetched here (SGAPIWebSettings applies these
// built-in defaults). Three fields nothing reads in any build were removed from the scheme:
// `paymentsEnabled`, `proSupportUrl` and `canBuyInBeta` — a build must not carry a payments switch it
// does not have (App Store Guideline 5.6). A value an older install stored under those keys is ignored.
public struct SGWebSettings: Codable, Equatable {
    public let global: SGGlobalSettings
    public let user: SGUserSettings
    
    public static var defaultValue: SGWebSettings {
        return SGWebSettings(global: SGGlobalSettings(ytPip: true, qrLogin: true, storiesAvailable: false, canShowTelescope: false, announcementsData: nil, regdateFormat: "month", duckyAppIconAvailable: true, canGrant: false, nyAvailable: false), user: SGUserSettings(canSendTelescope: false))
    }
}

public struct SGGlobalSettings: Codable, Equatable {
    public let ytPip: Bool
    public let qrLogin: Bool
    public let storiesAvailable: Bool
    public let canShowTelescope: Bool
    public let announcementsData: String?
    public let regdateFormat: String
    public let duckyAppIconAvailable: Bool
    public let canGrant: Bool
    public let nyAvailable: Bool
}

public struct SGUserSettings: Codable, Equatable {
    public let canSendTelescope: Bool
}

