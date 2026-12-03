#!/bin/sh
# Builds the demo app the iOS example card runs against, for the simulator,
# with the compiler alone: the app is one file.
#
#   sh demo_app/ios/build.sh
#
# The result is written to src/sentinel/demo_app/record-shop-ios.zip. It holds
# RecordShop.app, for simulators on Apple and on Intel computers.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
out="$here/../../src/sentinel/demo_app"
work=$(mktemp -d)
app="$work/RecordShop.app"
mkdir -p "$app" "$out"

for arch in arm64 x86_64; do
    xcrun -sdk iphonesimulator clang -fobjc-arc -fmodules -Os \
        -target "$arch-apple-ios15.0-simulator" \
        "$here/main.m" -lsqlite3 -o "$work/RecordShop-$arch"
done
lipo -create "$work/RecordShop-arm64" "$work/RecordShop-x86_64" -output "$app/RecordShop"
cp "$here/Info.plist" "$app/Info.plist"
# Signed with no identity: all a simulator asks for.
codesign --force --sign - "$app" >/dev/null 2>&1

rm -f "$out/record-shop-ios.zip"
(cd "$work" && zip -q -r -X "$out/record-shop-ios.zip" RecordShop.app)
rm -rf "$work"
ls -l "$out/record-shop-ios.zip"
