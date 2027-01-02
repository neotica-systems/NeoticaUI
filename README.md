# NeoticaUI

Shared OS-level UI components, drawables, boot animation textures, icons, and wallpaper for **NeoticaOS** across Android versions (`donut-1.6`, `froyo-2.2`, `gingerbread-2.3`, and beyond).

Rather than duplicating Java views and visual assets in every target inside [`neotica-systems/NeoticaOS`](https://github.com/neotica-systems/NeoticaOS), `NeoticaOS` fetches a pinned tag of `NeoticaUI` at build time via `scripts/fetch-neotica-ui.sh` and installs it into the synced AOSP tree using `scripts/install-aosp.sh`.

---

## Components

| Directory | Contents | Compatibility |
| --- | --- | --- |
| `lockscreen/` | `NeoticaUnlockSlider.java` (touch slide-to-unlock pill with emblem thumb & snap-back), indigo scrim/pill/hairline drawables, wordmark & emblem, strings | Android 1.6 – 4.x (`android.policy_phone`, Java 1.5) |
| `quicktoggles/` | `NeoticaQuickToggles.java` (Wi-Fi, Sound, Brightness, Rotation + header Settings gear; uses `IPowerManager.setBacklightBrightness` on 2.2+ with `IHardwareService.setBacklights` fallback on 1.6), selectors, 7 monochrome icons, strings | Android 1.6 – 2.3 (`services.jar`, Java 1.5) |
| `emoji/` | `NeoticaEmojiStyleObserver.java` (live `Settings.System["neotica_emoji_style"]` → `persist.neotica.emoji_style` + `EMOJI_STYLE_CHANGED` broadcast) and Settings UI strings (`neotica_emoji_strings.xml`) | Android 1.6 – 2.3 (`services.jar` + `Settings`, Java 1.5) |
| `bootanimation/` | 8 power-of-two OpenGL ES 1.0 boot animation textures (emblem, orbiting shimmer ring, NeoticaOS wordmark, 5-pill wave loader, Neotica Systems footer) | Android 1.6 – 4.x |
| `icons/` | Custom NeoticaOS indigo launcher icons for **Browser** and **Settings** (`mdpi` 48×48 and `hdpi` 72×72) | Android 1.6 – 4.x |
| `wallpaper/` | Default NeoticaOS monochrome shark wallpaper (`default_wallpaper.jpg`) and Launcher gallery variants | Android 1.6 – 4.x |
| `fonts/` | Static, FreeType 2.3-compatible modern Unicode, monochrome Emoji 17.0, and **FH-LTR 2016** fallback TTFs (`NotoSansFallback-Regular.ttf`, `OpenMoji-Black.ttf`, `NotoSansSymbols-Regular.ttf`, `NotoSansSymbols2-Regular.ttf`, `FHLTR-Regular.ttf` — FH-LTR 2016 **v0.2.0**, 34 glyphs including full-size word-initial vowels — from [`neotica-systems/fh-ltr`](https://github.com/neotica-systems/fh-ltr)) + SIL OFL 1.1 & CC BY-SA 4.0 licenses | Android 1.6 – 4.x (`vendor/neotica/fonts/` → `/system/fonts/`) |
| `branding/` | Source NeoticaOS & Neotica Systems brand artwork used by asset generators | — |

---

## Usage (inside NeoticaOS)

```bash
./scripts/install-aosp.sh <target> <aosp_dir>
# Examples:
./scripts/install-aosp.sh donut-1.6 /path/to/aosp-donut
./scripts/install-aosp.sh froyo-2.2 /path/to/aosp-froyo
```

To regenerate binary assets after editing `branding/` or icon vector math (requires `Pillow`):

```bash
python3 scripts/generate-ui-assets.py
```

To regenerate the deduplicated static Unicode & Emoji fallback fonts (requires `fontTools`):

```bash
python3 scripts/prepare-unicode-fonts.py --aosp-donut-fonts /path/to/aosp-donut/frameworks/base/data/fonts
```

---

## Design Constraints

- **Java 1.5 source level:** All framework Java classes (`NeoticaUnlockSlider.java`, `NeoticaQuickToggles.java`) must compile under OpenJDK 6 with `-source 1.5 -target 1.5` (no `@Override` on interface implementations, no diamond `<>`, no lambdas).
- **Startup-order safety:** `NeoticaQuickToggles` never queries `WIFI_SERVICE` or `AUDIO_SERVICE` in its constructor; initialization is deferred to `systemReady()`.
- **Skia 16-bit glyph ID ceiling:** Android 1.6–2.3 Skia caps combined glyph counts across the base font and all fallback fonts at `65,535`. All fonts in `fonts/` are instantiated to static TrueType (`glyf`) outlines, decomposed to simple contours, and deduplicated against stock `DroidSans` + `DroidSansFallback` so total added glyphs stay well within Froyo's remaining headroom.

