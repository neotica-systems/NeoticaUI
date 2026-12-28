# NeoticaUI

Shared OS-level UI components, drawables, boot animation textures, icons, and wallpaper for **NeoticaOS** across Android versions (`donut-1.6`, `froyo-2.2`, `gingerbread-2.3`, and beyond).

Rather than duplicating Java views and visual assets in every target inside [`neotica-systems/NeoticaOS`](https://github.com/neotica-systems/NeoticaOS), `NeoticaOS` fetches a pinned tag of `NeoticaUI` at build time via `scripts/fetch-neotica-ui.sh` and installs it into the synced AOSP tree using `scripts/install-aosp.sh`.

---

## Components

| Directory | Contents | Compatibility |
| --- | --- | --- |
| `lockscreen/` | `NeoticaUnlockSlider.java` (touch slide-to-unlock pill with emblem thumb & snap-back), indigo scrim/pill/hairline drawables, wordmark & emblem, strings | Android 1.6 – 4.x (`android.policy_phone`, Java 1.5) |
| `quicktoggles/` | `NeoticaQuickToggles.java` (Wi-Fi, Sound, Brightness, Rotation + header Settings gear; uses `IPowerManager.setBacklightBrightness` on 2.2+ with `IHardwareService.setBacklights` fallback on 1.6), selectors, 7 monochrome icons, strings | Android 1.6 – 2.3 (`services.jar`, Java 1.5) |
| `bootanimation/` | 8 power-of-two OpenGL ES 1.0 boot animation textures (emblem, orbiting shimmer ring, NeoticaOS wordmark, 5-pill wave loader, Neotica Systems footer) | Android 1.6 – 4.x |
| `icons/` | Custom NeoticaOS indigo launcher icons for **Browser** and **Settings** (`mdpi` 48×48 and `hdpi` 72×72) | Android 1.6 – 4.x |
| `wallpaper/` | Default NeoticaOS monochrome shark wallpaper (`default_wallpaper.jpg`) and Launcher gallery variants | Android 1.6 – 4.x |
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

---

## Design Constraints

- **Java 1.5 source level:** All framework Java classes (`NeoticaUnlockSlider.java`, `NeoticaQuickToggles.java`) must compile under OpenJDK 6 with `-source 1.5 -target 1.5` (no `@Override` on interface implementations, no diamond `<>`, no lambdas).
- **Startup-order safety:** `NeoticaQuickToggles` never queries `WIFI_SERVICE` or `AUDIO_SERVICE` in its constructor; initialization is deferred to `systemReady()`.
