# Official Beespector artwork

## Mainline application icon — exp11

The approved mainline Beespector icon is the **roundel bee inspector**: yellow/amber honeycomb background, a bee inspecting through a magnifying glass, and a dark outer ring. The area outside the roundel is transparent.

- Preserved generated master: `assets/icons/beespector-master.png` — 1254×1254 RGBA
- Master SHA-256: `0dea51122d069c3d97922d14657189bba859f4a4747ca92a776f54004e2b98ed`
- Canonical application icon: `assets/icons/beespector.png` — 1024×1024 RGBA derivative
- Canonical SHA-256: `d46af08849541e46d93bd6b4daf0c73359cc691416930f2fd29b0b185ac05616`
- Hicolor derivatives: 16, 24, 32, 48, 64, 128, 256 and 512 px

The master is retained unmodified so future derivatives can be regenerated from the exact approved artwork.

**Beespector Lite is explicitly excluded from this branding change and retains its existing icon.**

## Toolbar icon family

The separate approved classic desktop toolbar family remains under `assets/toolbar/` and is unchanged by exp11.

- Theme variants: `dark/` and `light/`
- Packaged action sizes: 24×24 and 32×32 PNG
- Visual direction: traditional desktop metaphors, strong outlines, subtle gradients and yellow/amber accents
- 32×32 is used by the Markopad-sized per-pane Action Toolbar buttons
- 24×24 artwork is used by Find controls; Global Toolbar shortcuts are rendered in the existing larger compact strip
- Toolbar theme selection follows the explicit shell appearance, independently from the Hex Canvas setting

The exp10-r1 redrawn `bpr_8`, `bpr_16`, and `bpr_32` artwork remains unchanged.

## Application theme resources

Qt adaptations from Lite 0.1.7, with original supplied Chicago95 and Gtk-Theme-Raleigh control decorations verified byte-for-byte against their upstream archives. Only QSS-referenced controls (checkboxes, radios, scrollbar and menu arrows) are included. No application or toolbar icons from the themes are bundled. See theme attribution and licence files.
