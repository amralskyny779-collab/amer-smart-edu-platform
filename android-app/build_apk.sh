#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

SDK="/opt/android-sdk"
BT="$SDK/build-tools/35.0.0"
PLATFORM="$SDK/platforms/android-35/android.jar"
ROOT=".."
FRONTEND="$ROOT/frontend"
BUILD="./build"

rm -rf "$BUILD" ./assets/www ./res/mipmap-*
mkdir -p "$BUILD/compiled" "$BUILD/gen" "$BUILD/classes" "$BUILD/dex" ./assets/www

# 1. Generate launcher icons from light warm ivory/gold/emerald crest
python3 - <<'PY'
from pathlib import Path
from PIL import Image

src = Path("../frontend/assets/platform-crest.png")
im = Image.open(src).convert("RGB")
sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
for dpi, px in sizes.items():
    d = Path(f"res/mipmap-{dpi}")
    d.mkdir(parents=True, exist_ok=True)
    im.resize((px, px), Image.LANCZOS).save(d / "ic_launcher.png", "PNG")
print("Generated launcher icons across all densities.")
PY

# 2. Bundle lightweight offline PWA shell (excluding heavy mp4/pdf to keep APK ~2-4 MB!)
cp "$FRONTEND/index.html" "$FRONTEND/manifest.json" ./assets/www/
cp -r "$FRONTEND/css" "$FRONTEND/js" "$FRONTEND/vendor" "$FRONTEND/assets" "$FRONTEND/data" ./assets/www/

# 3. Compile & link resources
"$BT/aapt2" compile --dir ./res -o "$BUILD/compiled/res.zip"
"$BT/aapt2" link -I "$PLATFORM" \
  --manifest ./AndroidManifest.xml \
  -o "$BUILD/unsigned.apk" \
  -A ./assets \
  --java "$BUILD/gen" \
  --auto-add-overlay \
  "$BUILD/compiled/res.zip"

# 4. Compile Java sources -> DEX
find "$BUILD/gen" ./src -name '*.java' > "$BUILD/sources.txt"
javac -source 11 -target 11 -encoding UTF-8 -cp "$PLATFORM" -d "$BUILD/classes" @"$BUILD/sources.txt"
CLASS_FILES=$(find "$BUILD/classes" -name '*.class')
"$BT/d8" --lib "$PLATFORM" --output "$BUILD/dex" $CLASS_FILES

# 5. Add classes.dex to APK & zipalign
(cd "$BUILD/dex" && zip -q "$PWD/../unsigned.apk" classes.dex)
"$BT/zipalign" -f -p 4 "$BUILD/unsigned.apk" "$BUILD/aligned.apk"

# 6. Generate release keystore (if absent) & sign APK (v1 + v2)
KS="./release.keystore"
if [ ! -f "$KS" ]; then
  keytool -genkeypair -v -keystore "$KS" -storepass "AmerEdu2027" -keypass "AmerEdu2027" \
    -alias "amerkey" -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=Amer Al-Sukaini Smart Edu, O=Amer Smart Edu, C=IQ" >/dev/null 2>&1
fi

OUT_APK="$BUILD/amer-smart-edu-platform.apk"
"$BT/apksigner" sign --ks "$KS" --ks-pass "pass:AmerEdu2027" --key-pass "pass:AmerEdu2027" \
  --ks-key-alias "amerkey" --v1-signing-enabled true --v2-signing-enabled true \
  --out "$OUT_APK" "$BUILD/aligned.apk"

"$BT/apksigner" verify --verbose "$OUT_APK"

mkdir -p "$FRONTEND/downloads"
cp "$OUT_APK" "$FRONTEND/downloads/amer-smart-edu-platform.apk"
cp "$OUT_APK" "$ROOT/منصة_الأستاذ_عامر_السكيني.apk"
ls -lh "$FRONTEND/downloads/amer-smart-edu-platform.apk" "$ROOT/منصة_الأستاذ_عامر_السكيني.apk"
