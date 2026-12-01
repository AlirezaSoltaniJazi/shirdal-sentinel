#!/bin/sh
# Builds the demo app the Android example card runs against, with the Android
# SDK's own tools and no build system: the app is two small screens.
#
#   ANDROID_HOME=~/Library/Android/sdk sh demo_app/android/build.sh
#
# The result is written to src/sentinel/demo_app/record-shop.apk.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
sdk=${ANDROID_HOME:?Set ANDROID_HOME to the folder of the Android SDK}
tools=$(ls -d "$sdk"/build-tools/* | grep -v rc | sort -V | tail -1)
platform=$(ls -d "$sdk"/platforms/android-* | sort -V | tail -1)/android.jar
work=$(mktemp -d)
out="$here/../../src/sentinel/demo_app"
mkdir -p "$work/gen" "$work/classes" "$work/dex" "$out"

"$tools/aapt2" compile --dir "$here/res" -o "$work/res.zip"
"$tools/aapt2" link -o "$work/base.apk" -I "$platform" \
    --manifest "$here/AndroidManifest.xml" --java "$work/gen" "$work/res.zip"
javac -source 8 -target 8 -nowarn -Xlint:-options -cp "$platform" -d "$work/classes" \
    $(find "$here/src" "$work/gen" -name '*.java')
"$tools/d8" --lib "$platform" --min-api 24 --output "$work/dex" \
    $(find "$work/classes" -name '*.class')
(cd "$work/dex" && zip -q -j "$work/base.apk" classes.dex)
"$tools/zipalign" -f 4 "$work/base.apk" "$work/aligned.apk"

# The key next to this script signs every build, so a newer build installs
# over an older one. It protects nothing: the app is a demo, and its key and
# password are public on purpose.
"$tools/apksigner" sign --ks "$here/demo.keystore" --ks-pass pass:android \
    --key-pass pass:android --out "$out/record-shop.apk" "$work/aligned.apk"
rm -f "$out/record-shop.apk.idsig"
rm -rf "$work"
ls -l "$out/record-shop.apk"
