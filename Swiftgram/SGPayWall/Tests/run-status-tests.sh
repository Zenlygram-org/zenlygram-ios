#!/bin/sh
set -eu

test_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
test_temp=$(mktemp -d "${TMPDIR:-/tmp}/zenlygram-status-tests.XXXXXX")
trap 'rm -rf "$test_temp"' EXIT HUP INT TERM

xcrun swiftc -parse-as-library -warnings-as-errors \
    -module-cache-path "$test_temp/module-cache" \
    -D SG_PAYMENTS \
    "$test_root/../Sources/SGPayWallStatusRules.swift" \
    "$test_root/../../SGLinkAccount/Sources/SGLinkAccountCopy.swift" \
    "$test_root/StatusRulesTests.swift" \
    -o "$test_temp/status-tests"
"$test_temp/status-tests"
