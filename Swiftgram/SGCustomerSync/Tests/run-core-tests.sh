#!/bin/sh
# Zenlygram — runs the customer-data PURE core (design 40 §15.1: consent text + hash, the consent
# store, reconciliation, the wall policy, the gate, analytics, profile, planner, wire, policies and
# the coordinator reducer) and its XCTest cases on the macOS host, with no simulator, no Keychain,
# no App Group and no network. The Bazel `//Swiftgram/SGCustomerSync:SGCustomerSyncCoreTests`
# target runs the same files on the simulator.
#
# Every `Core/**/*.swift` is compiled as module `SGCustomerSyncCore` with testing enabled and
# warnings as errors (the BUILD target's copts), then every `Tests/**/*.swift` except `Tests/UI/**`
# is linked into an `.xctest` bundle run by `xcrun xctest`. The tests find their inputs through
# SG_CUSTOMER_FIXTURES (the vendored shared fixtures), SG_CUSTOMER_CONSENT_ROOT (the vendored
# consent tree), SG_CUSTOMER_SHIPPED_CONSENT_ROOT (the tree a build without purchase code bundles,
# generated here by Tools/consent-shipped-tree.py as the BUILD's `:SGConsentShippedTree` genrule does)
# and SG_CUSTOMER_STRINGS_ROOT (the app's SGLocalizable tables).
set -eu

test_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
module_root=$(CDPATH= cd -- "$test_root/.." && pwd)
work=$(mktemp -d "${TMPDIR:-/tmp}/zenlygram-customer-core-tests.XXXXXX")
trap 'rm -rf "$work"' EXIT HUP INT TERM

platform=$(xcrun --sdk macosx --show-sdk-platform-path)
developer_frameworks="$platform/Developer/Library/Frameworks"
developer_lib="$platform/Developer/usr/lib"
target="$(uname -m)-apple-macos13.0"

# The file lists, one path per line (no word splitting on spaces, no globbing).
find "$module_root/Core" -type f -name '*.swift' | LC_ALL=C sort > "$work/core-sources"
find "$test_root" -type f -name '*.swift' ! -path "$test_root/UI/*" | LC_ALL=C sort > "$work/test-sources"
[ -s "$work/core-sources" ] || { echo "run-core-tests.sh: no Core sources" >&2; exit 1; }
[ -s "$work/test-sources" ] || { echo "run-core-tests.sh: no test sources" >&2; exit 1; }

# The consent tree a build without purchase code bundles, from the same tool and the same version as the
# BUILD's genrule (App Store Guideline 5.6: the current text only). The tool refuses a vendored tree whose
# current_version is not that version, which fails this script too; its own tests check what else it refuses.
echo "== consent-shipped-tree.py"
python3 -I -B -m unittest discover -s "$test_root/Tools" -p 'test_*.py'
shipped_version=$(sed -n 's/^SG_CONSENT_SHIPPED_VERSION = "\([0-9][0-9]*\)"$/\1/p' "$module_root/BUILD")
[ -n "$shipped_version" ] || { echo "run-core-tests.sh: no SG_CONSENT_SHIPPED_VERSION in the BUILD" >&2; exit 1; }
mkdir -p "$work/shipped/consent"
python3 -I "$module_root/Tools/consent-shipped-tree.py" "$shipped_version" \
    "$module_root/Resources/consent/manifest.json" "$work/shipped/consent/manifest.json"

# The purchase part of the analytics taxonomy (`pro.*`, `zg.pro`, `zg.paywall`, `rail`, the paywall
# entry) exists only under `-D SG_PAYMENTS` (//Telegram:paymentsSetting, App Store Guideline 5.6): a
# build that sells nothing compiles none of it. So the core and its tests are compiled and run twice —
# with payments against the whole vendored registry, without against the registry minus its purchase
# part (`SGAnalyticsRegistry.withoutPurchases`).
run_pass() {
    name=$1
    pass_flags=$2
    pass="$work/$name"
    bundle="$pass/SGCustomerSyncCoreTests.xctest"
    mkdir -p "$pass"
    echo "== $name"
old_ifs=$IFS
IFS='
'
set -f
set -- $(cat "$work/core-sources")
IFS=$old_ifs
set +f
xcrun --sdk macosx swiftc -target "$target" -parse-as-library -enable-testing -warnings-as-errors $pass_flags \
    -module-name SGCustomerSyncCore \
    -module-cache-path "$work/module-cache" \
    -emit-module -emit-module-path "$pass/SGCustomerSyncCore.swiftmodule" \
    -emit-library -static -o "$pass/libSGCustomerSyncCore.a" \
    "$@"

mkdir -p "$bundle/Contents/MacOS"
cat > "$bundle/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>SGCustomerSyncCoreTests</string>
    <key>CFBundleIdentifier</key>
    <string>org.zenlygram.SGCustomerSyncCoreTests</string>
    <key>CFBundlePackageType</key>
    <string>BNDL</string>
</dict>
</plist>
PLIST

IFS='
'
set -f
set -- $(cat "$work/test-sources")
IFS=$old_ifs
set +f
xcrun --sdk macosx swiftc -target "$target" -parse-as-library $pass_flags \
    -module-name SGCustomerSyncCoreTests \
    -module-cache-path "$work/module-cache" \
    -I "$pass" -L "$pass" -lSGCustomerSyncCore \
    -F "$developer_frameworks" -I "$developer_lib" -L "$developer_lib" \
    -framework XCTest \
    -Xlinker -bundle \
    -Xlinker -rpath -Xlinker "$developer_frameworks" \
    -Xlinker -rpath -Xlinker "$developer_lib" \
    -o "$bundle/Contents/MacOS/SGCustomerSyncCoreTests" \
    "$@"

SG_CUSTOMER_FIXTURES="$test_root/Fixtures" \
SG_CUSTOMER_CONSENT_ROOT="$module_root/Resources/consent" \
SG_CUSTOMER_SHIPPED_CONSENT_ROOT="$work/shipped/consent" \
SG_CUSTOMER_STRINGS_ROOT="$module_root/../SGStrings/Strings" \
    xcrun xctest "$bundle"
}

run_pass with-payments "-D SG_PAYMENTS"
run_pass without-payments ""
