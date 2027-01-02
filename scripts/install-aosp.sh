#!/usr/bin/env bash
set -euo pipefail

# Installs shared NeoticaUI components into a synced AOSP source tree.
#
# Usage:
#   ./scripts/install-aosp.sh <target> <aosp_dir>
#
# Supported target profiles:
#   donut-1.6      (Android 1.6 — unqualified drawable/, Launcher)
#   froyo-2.2      (Android 2.2 — drawable-{mdpi,hdpi}/, Launcher2)
#   gingerbread-2.3 (Android 2.3 — drawable-{mdpi,hdpi}/, Launcher2)

TARGET="${1:?Usage: install-aosp.sh <target> <aosp_dir>}"
AOSP_DIR="${2:?Usage: install-aosp.sh <target> <aosp_dir>}"

UI_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [ ! -d "$AOSP_DIR/frameworks/base" ]; then
    echo "ERROR: '$AOSP_DIR' does not look like an AOSP source tree" >&2
    exit 1
fi

echo "=== Installing NeoticaUI shared components for $TARGET into $AOSP_DIR ==="

# 1. OpenGL ES 1.0 Boot Animation textures
BOOT_DST="$AOSP_DIR/frameworks/base/core/res/assets/images"
mkdir -p "$BOOT_DST"
cp "$UI_ROOT"/bootanimation/*.png "$BOOT_DST/"

# 2. Shared Lockscreen View (NeoticaUnlockSlider) + drawables + strings
POLICY_DST="$AOSP_DIR/frameworks/policies/base/phone/com/android/internal/policy/impl"
if [ -d "$POLICY_DST" ]; then
    cp "$UI_ROOT/lockscreen/java/com/android/internal/policy/impl/NeoticaUnlockSlider.java" \
       "$POLICY_DST/NeoticaUnlockSlider.java"
fi

FW_RES="$AOSP_DIR/frameworks/base/core/res/res"
mkdir -p "$FW_RES/drawable" "$FW_RES/values"
cp "$UI_ROOT"/lockscreen/res/drawable/* "$FW_RES/drawable/"
cp "$UI_ROOT"/lockscreen/res/values/*.xml "$FW_RES/values/"

# 3. Shared Quick Toggles controller (NeoticaQuickToggles) + drawables + strings
STATUS_DST="$AOSP_DIR/frameworks/base/services/java/com/android/server/status"
if [ -d "$STATUS_DST" ]; then
    cp "$UI_ROOT/quicktoggles/java/com/android/server/status/NeoticaQuickToggles.java" \
       "$STATUS_DST/NeoticaQuickToggles.java"
fi
cp "$UI_ROOT"/quicktoggles/res/drawable/* "$FW_RES/drawable/"
cp "$UI_ROOT"/quicktoggles/res/values/*.xml "$FW_RES/values/"

# 4. Default framework wallpaper
cp "$UI_ROOT/wallpaper/default_wallpaper.jpg" "$FW_RES/drawable/default_wallpaper.jpg"

# 5. Modern Unicode & monochrome Emoji 17.0 fallback fonts
if [ -d "$UI_ROOT/fonts" ]; then
    FONT_DST="$AOSP_DIR/vendor/neotica/fonts"
    mkdir -p "$FONT_DST"
    cp "$UI_ROOT"/fonts/*.ttf "$FONT_DST/"
fi

# 5b. Shared Color/Monochrome Emoji live-switcher observer & Settings strings
if [ -d "$UI_ROOT/emoji" ]; then
    if [ -d "$STATUS_DST" ] && [ -f "$UI_ROOT/emoji/java/com/android/server/status/NeoticaEmojiStyleObserver.java" ]; then
        cp "$UI_ROOT/emoji/java/com/android/server/status/NeoticaEmojiStyleObserver.java" \
           "$STATUS_DST/NeoticaEmojiStyleObserver.java"
    fi
    if [ -d "$AOSP_DIR/packages/apps/Settings/res/values" ] && [ -f "$UI_ROOT/emoji/res/values/neotica_emoji_strings.xml" ]; then
        cp "$UI_ROOT/emoji/res/values/neotica_emoji_strings.xml" \
           "$AOSP_DIR/packages/apps/Settings/res/values/neotica_emoji_strings.xml"
    fi
fi

# 6. Density & Launcher-version-specific assets (icons + wallpaper gallery)
case "$TARGET" in
    donut-1.6)
        mkdir -p "$AOSP_DIR/packages/apps/Browser/res/drawable" \
                 "$AOSP_DIR/packages/apps/Settings/res/drawable" \
                 "$AOSP_DIR/packages/apps/Launcher/res/drawable"
        cp "$UI_ROOT/icons/mdpi/ic_launcher_browser.png" \
           "$AOSP_DIR/packages/apps/Browser/res/drawable/ic_launcher_browser.png"
        cp "$UI_ROOT/icons/mdpi/ic_launcher_settings.png" \
           "$AOSP_DIR/packages/apps/Settings/res/drawable/ic_launcher_settings.png"
        cp "$UI_ROOT/wallpaper/wallpaper_neotica.jpg" \
           "$AOSP_DIR/packages/apps/Launcher/res/drawable/wallpaper_neotica.jpg"
        cp "$UI_ROOT/wallpaper/wallpaper_neotica_small.jpg" \
           "$AOSP_DIR/packages/apps/Launcher/res/drawable/wallpaper_neotica_small.jpg"
        ;;
    froyo-2.2|gingerbread-2.3)
        for density in mdpi hdpi; do
            mkdir -p "$AOSP_DIR/packages/apps/Browser/res/drawable-${density}" \
                     "$AOSP_DIR/packages/apps/Settings/res/drawable-${density}" \
                     "$AOSP_DIR/packages/apps/Launcher2/res/drawable-${density}"
            cp "$UI_ROOT/icons/${density}/ic_launcher_browser.png" \
               "$AOSP_DIR/packages/apps/Browser/res/drawable-${density}/ic_launcher_browser.png"
            cp "$UI_ROOT/icons/${density}/ic_launcher_settings.png" \
               "$AOSP_DIR/packages/apps/Settings/res/drawable-${density}/ic_launcher_settings.png"
            cp "$UI_ROOT/wallpaper/wallpaper_neotica.jpg" \
               "$AOSP_DIR/packages/apps/Launcher2/res/drawable-${density}/wallpaper_neotica.jpg"
            cp "$UI_ROOT/wallpaper/wallpaper_neotica_small.jpg" \
               "$AOSP_DIR/packages/apps/Launcher2/res/drawable-${density}/wallpaper_neotica_small.jpg"
        done
        ;;
    *)
        echo "WARN: Unknown NeoticaUI target profile '$TARGET'; installed framework-common assets only" >&2
        ;;
esac

echo "=== NeoticaUI installed cleanly for $TARGET ==="
