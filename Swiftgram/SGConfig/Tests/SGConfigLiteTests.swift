// Zenlygram — the lite build's SGConfig (docs/lite.md): a lite build talks to no Zenlygram server, so of `sg_config` it
// declares and decodes the privacy policy's address alone. Make.py embeds that key alone into a lite build
// (BuildConfiguration.LITE_SG_CONFIG_KEYS); a whole server-backed sg_config still decodes here, and none of its keys is a
// field, so no code of a lite build can read `api_url`. A full build runs the other suites instead.
#if SG_LITE
import XCTest
import SGConfig

final class SGConfigLiteTests: XCTestCase {
    /// The same decoder `parseSGConfig` uses.
    private func decode(_ json: String) -> SGConfig? {
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try? decoder.decode(SGConfig.self, from: Data(json.utf8))
    }

    /// A whole sg_config of a server-backed configuration, with fake values.
    private let fullConfig = """
    {"api_url":"https://fixture.example.invalid","bot_username":"FixtureBot","public_key":"fixture",\
    "entitlement_keys":{"k1":"fixture"},"privacy_policy_url":"https://fixture.example.invalid/privacy",\
    "public_policy_url":"https://fixture.example.invalid/v1/monetization","public_policy_keys":{"p1":"fixture"},\
    "consent_mode":"optional","consent_operator":{"name":"Fixture"},"tasks_wire":4}
    """

    func test_thePrivacyPolicyAddressIsTheOnlyField() {
        let config = self.decode(self.fullConfig)
        XCTAssertEqual(config?.privacyPolicyUrl, "https://fixture.example.invalid/privacy")
        let fields = config.map { Mirror(reflecting: $0).children.compactMap { $0.label } }
        XCTAssertEqual(fields, ["privacyPolicyUrl"], "a lite SGConfig declares no server field")
    }

    func test_aMissingOrMistypedAddressIsAbsentAndNeverDropsTheConfig() {
        XCTAssertNotNil(self.decode("{}"))
        XCTAssertNil(self.decode("{}")?.privacyPolicyUrl)
        XCTAssertNil(self.decode("{\"privacy_policy_url\":7,\"api_url\":\"https://fixture.example.invalid\"}")?.privacyPolicyUrl)
        XCTAssertNotNil(self.decode("{\"privacy_policy_url\":null}"))
    }

    func test_theEncodedConfigNamesNoServerKey() throws {
        let config = try XCTUnwrap(self.decode(self.fullConfig))
        let encoded = String(decoding: try JSONEncoder().encode(config), as: UTF8.self)
        for key in ["apiUrl", "entitlementKeys", "publicKey", "publicPolicyUrl", "consentMode", "tasksWire", "botUsername"] {
            XCTAssertFalse(encoded.contains(key), key)
        }
        XCTAssertTrue(encoded.contains("privacyPolicyUrl"))
    }
}
#endif
