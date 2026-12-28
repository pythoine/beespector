# Beespector 1.0.4 scoped audit

Baseline: exact supplied Beespector 1.0.3 SHA-256 582c5240f68efba63211aab8be415bb3af533e406f3766acd50da56fd64eb17a. Suite Pythoine Package Acceptance Contract 1.3.0, Universal Technical Standards Chunks 1–3, Suite Pythoine 1.3.9 and Factory 8X-02 / 10X-05 define the scope. Only repository and release identity constants, source manifest metadata, authorised root README version and repository links, QA and release records change. The existing identity.json, application implementation, launcher, artwork, themes, licence, preferences and file associations are preserved. Native builds and platform acceptance remain required.

---

# Beespector 1.0.3 scoped audit

Baseline: exact 1.0.2 SHA-256 25890b58d3c64dcdd0bc438ab2ca0bbb9a4ced63fd7c08608eec6a0d56861f34. Algorithm reference: Path Inspector 0.2.8 SHA-256 dd6aa768817f32d4ddc9429c4d8246b54be55912a599449f51a5e9257f01cff4. Verified byte acquisition checks the open descriptor and pathname(s) before and after non-empty reads, including nanosecond ctime where provided. A failed snapshot is sticky until reopen; ordinary EOF remains empty and short reads inside the declared file cannot be accepted as missing comparison bytes. The GUI revalidates cached visible data and comparison masks, routes acquisition failures through the source-bound reload workflow, rejects stale metadata/clipboard/worker results, and clears per-pane derived data. Whole-file and selection checksums verify operation boundaries and final cancellation. Existing ELF and ZIP interpretation, canvas colours, identity metadata and shell are preserved. This is detection, not a filesystem snapshot; Windows ctime semantics differ and filesystem timestamp guarantees vary. Live Qt and native Windows acceptance remain outstanding.

---

# Beespector 1.0.2 scoped audit

Baseline: exact Beespector 1.0.1, SHA-256 a14f681e62846c29c7cf1afb6092960a2b748c0bdb5ae0d142de10f18f0d8951. Donor: LinSpectacles Path Inspector 0.2.8, archive SHA-256 dd6aa768817f32d4ddc9429c4d8246b54be55912a599449f51a5e9257f01cff4. `elf_core.py` is copied byte-for-byte from `path_inspector/elf_core.py`; the donor and recipient LICENSE files are identical GPL v3 texts, and both READMEs specify GPL v3 or later. Adopt the bounded ELF32/ELF64 header parser from LinSpectacles Path Inspector 0.2.8, including extended numbering, reserved encoding checks and expanded architecture identifiers. Report invalid or truncated ELF headers explicitly; successful header and declared table bounds validation does not validate payloads. Report the actual absolute offset of the winning signature without rereading candidates; the Byte Library retains catalogue offsets. Preserve ZIP/ZIP64 validation, source acquisition, rendering and all other inspection behaviour. Live Qt/platform acceptance remains required.

---

# Beespector 1.0.1 scoped audit

Baseline: exact repacked 1.0.0 (SHA-256 72ab13d418d7782159e119ddb882dbe607ce9065f743c9daf29df559cb1aa0f0). Algorithm reference: LinSpectacles Path Inspector 0.2.8, hex_view.py. Count fully visible rows for navigation and partial rows only for painting, so the final row can fit at EOF. Use nearest-rounded integer proportional scrollbar mapping and page steps. Classify Detected Strings with up to three real source bytes of context at each viewport edge; retain existing colour definitions, comparison grid, and cache lifecycle. No metadata or byte-source integrity changes. Proportional scrolling remains quantised beyond Qt scrollbar capacity. Existing pane synchronisation is retained; live visual validation remains required.

---

# Beespector 1.0.0 scoped audit

Baseline: exact supplied 0.2.3. Keyboard Shortcuts palette donor: Portapad 1.1.9, appearance.py (existing table colours). Refresh host palette and font on each shell application and observe application-level palette/font changes through the existing lifecycle-owned observer. Reinforce Keyboard Shortcuts alternating-row colours using the existing QSS values and preserve disabled combo entry contrast. Explicitly define shell placeholder colours from the existing disabled text palette. Retain separate Chicago95 and Raleigh stylesheets, original artwork and licence provenance; document intentional shared Chicago95 indicator/menu artwork. Preserve canvas colours, geometry, native choosers and inspection behaviour. Palette audit: placeholder foreground was host-derived on the shell; other unspecified palette roles are retained pending demonstrated rendering problems. No QSS or binary artwork changes. Live Qt/platform acceptance remains outstanding.

---

# Beespector 0.2.3 scoped audit

Baseline: exact 0.2.2. Centre pinned Shortcut Toolbar separators without changing toolbar sizes; adapt the Portapad 1.1.6 styled/Retro popup delegate and explicit popup palettes to all application selectors, and draw a two-level Retro dropdown bevel using the existing artwork and colours. Apply only the four approved About text/link corrections. Preserve shutdown lifecycle and all other application functionality. Live Qt rendering and shutdown acceptance remain outstanding. The separator uses a 24px centred paint area inside the 32px row and the native separator width; the Retro bevel uses existing palette values and the original stepper edge construction. Popup palette is recomputed on each opening. No asset changes.

---

# Beespector 0.2.2 scoped audit

Baseline: exact supplied 0.2.1. The reported native fault occurs during QApplication/SIP cleanup; the precise offending object is not established. Scope: explicit retirement of the application-owned dialogue Show observer before final-window teardown and on application quit, guard against theming closing windows, accepted-close deferred window disposal after existing completion gates, and launcher draining of deferred deletes before application destruction. No changes to theme palettes, artwork, geometry, settings, inspection or comparison engines, native chooser behaviour, or worker cancellation. Live Qt/Fedora shutdown acceptance remains outstanding.

---

# Beespector 0.2.1 scoped audit

Baseline: 0.2.0. Only specified Global Toolbar, Search Bar and Byte Library control sizes changed to 32 px. Scoped QSS content-box minima account for modern one-pixel and Retro two-pixel borders. Existing icon sizes, 52×52 Action buttons, field widths, spacing, label-width protection, palettes, typography and artwork retained. Live Qt acceptance remains outstanding.

---

# Beespector 0.2.0 scoped audit

Baseline: 0.1.9. 0.1.8 modern pane-border colours are used for explicit toolbar dividers and tab baseline because the previous native painting was not assigned separate fixed colours. Other modern palettes and all typography retained. Retro alternating rows use the existing AlternateBase colours. Library buttons use 34 px height and font-aware minimum width. Shared dialogue appearance refresh covers retained and transient app dialogues; native choosers excluded. Only generated Qt standard button icons are recoloured; all bundled artwork remains unmodified. Live Qt rendering acceptance outstanding.

---

# Beespector 0.1.9 scoped audit

Baseline: 0.1.8. Visual authority: exact 0.1.7 modern QSS, runtime palette and typography, consistent with supplied Nuxpad 2.3.5. Two upstream close-button assets copied byte-for-byte from supplied pythoine_themes.zip. Retain 0.1.8 Raleigh relocation and popup selection correction; no changes to original existing artwork, HexView, engines or packaging. Live Qt acceptance remains outstanding.

---

# Beespector 0.1.8 scoped audit

Baseline: 0.1.7. Authority: supplied LinSpectacles Kernel Modules 1.0.5-exp1. Retain the intentional Chicago95-based shared Retro control design and decoration assets; relocate Raleigh QSS only. Set application typography to 10 pt while leaving the HexView font configurable. Retro popup list selection is stylesheet-controlled; live rendering acceptance remains outstanding. No engine, artwork or packaging changes.

---

# Beespector 0.1.7 scoped audit

Baseline: supplied 0.1.6 universal factory canary. Scope: Byte Library shell surfaces, symmetrical placement cycling and source-only distribution. Existing theme colours, artwork, geometry, inspection, comparison and file safety remain unchanged. Packaging-only QA is retired; source QA remains. Windows visual acceptance and centralised distribution builds are outstanding.

---

# Beespector 0.1.6 universal AppImage factory canary audit

Baseline: Beespector 0.1.5. Scope is packaging architecture only. Preserve all 0.1.5 application behavior. Keep the canonical Suite Pythoine discovery path `beespector/packaging/fedora/build-appimage.sh`, but reduce it to a thin adapter. Bundle Pythoine Universal AppImage Factory 0.1.1-canary with application-specific JSON configuration. Release target is x86_64 with glibc 2.34 inside a controlled Podman/Docker environment. Preserve Beespector's minimal Qt contract and mature runtime/provenance protections. Remove the now-duplicated application-specific Type-2 runtime validator because equivalent structural validation lives in the shared core. Fedora and Linux Mint runtime acceptance remain outstanding.

---

# Beespector 0.1.5 scoped port audit

Baseline: Full 0.1.4. Donor: MaqaronyPad 1.2.10 `maqarony_pad/widgets/keyboard_shortcuts.py`. Restore only the two native monochrome icon associations; reuse existing artwork and preserve menu radio indicators. Port the donor shortcut-token helpers and wire them into the existing Keyboard Shortcuts dialog, retaining command-name and category filtering. No byte-search engine changes, palette changes, shell changes or new artwork. Live Qt and Fedora AppImage acceptance remain outstanding.

---

# Beespector 0.1.4 colour scheme audit

Baseline: Full 0.1.3. Palette reference: Nuxpad 2.3.4 `nuxpad2/source/nuxpad.py`. The six legacy combinations retain the original Beespector palettes; eight Nuxpad monochrome foreground/background pairs are copied exactly. New functional highlight backgrounds are Beespector-specific. One persisted colour scheme, 14 mutually exclusive actions, F8 and Shift+F8, migration of the old canvas/mode settings and pinned colour commands. Application theme, artwork, inspection/analysis and comparison engine, workspace lifecycle and Library remain protected. Live Qt/Fedora acceptance outstanding.

---

# Beespector 0.1.3 comparison workspace lifecycle audit

Baseline: Full 0.1.2. Approved scope: separate F3 visibility from file lifetime and comparison validity; preserve hidden Secondary state and worker ownership, route ordinary shortcuts to Primary, reveal for explicit Secondary commands or a new comparison, keep an empty panel on Secondary close, promote hidden Secondary on Primary close, and retain explicit End Comparison teardown. No engine, artwork, theme, menu organisation, Library, or settings changes. Scroll synchronisation resumes on reveal, subject to viewport ranges. Live Qt and Fedora AppImage acceptance remain outstanding.

---

# Beespector 0.1.2 interface correction audit

Baseline: Full 0.1.1. Scope: 28 px Byte Library filter controls, one non-checkable destination-labelled and destination-icon comparison layout action (Ctrl+F3), checkable menu indicator visibility without removing toolbar artwork, shortcut reassignment (Ctrl+Shift+O Secondary, Ctrl+S Summary, Ctrl+D Differences, Ctrl+Shift+S Strings Finder; no Open Containing Folder shortcut). Pinned old orientation IDs migrate to a single switch-layout action. Existing settings, comparison results, original artwork, Help, palettes and Library placement mechanism remain protected. Live Qt rendering and Fedora AppImage acceptance remain required.

---

# Beespector 0.1.1 interface refinement audit

Baseline: Full 0.1.0. Approved scope: fixed Search Bar and square Action/Shortcut Toolbar geometry; scoped geometry rules across the four existing themes; bold Primary/Secondary role labels; reorganised File/Edit/Inspect/Tools/View menus; F4 metadata, Shift+F3 swap, Ctrl+Shift+T detach, F8 canvas, F9 Library and Shift+F9 placement; default shortcut inventory and reset. Help menu, original artwork, theme palettes, comparison/inspection engines, Library placement mechanism and worker architecture are retained. Live Qt and Fedora AppImage acceptance remain required.

---

# Beespector 0.1.0 theme port audit

Baseline: Full 0.0.8. Reference: Lite 0.1.7 Qt adaptations and original supplied Chicago95/Raleigh control artwork. No theme icon packs imported. Live Qt/Fedora acceptance outstanding.

---

# Beespector 0.0.8 interface refinement audit

Baseline: Beespector 0.0.7. Reference: Beespector Lite 0.1.7. The previous technical closure audit is retained in `RELEASE_AUDIT-0.0.7.md`.

Scope: per-pane Search Bar refinement and terminology, configuration migration, and release documentation. Previous/Next/Find All retain their existing artwork; the duplicate Find button is removed. Find actions, pane targeting, local keys and centred navigation remain. Focusing either search input activates its owning pane before Ctrl+F is used again. Visibility and global pinned shortcut IDs migrate under the existing locked settings transaction; the configuration location is unchanged. Native appearance, command architecture, comparison engine and Library floating/left/right mechanism remain the Full implementation. No docking, new signature data or application themes.

The source gate discovers 108 tests: 103 passed and five live Qt tests were skipped (PyQt6 unavailable). New tests cover legacy visibility and shortcut migration, concurrent configuration merges, Search Bar source contracts and headless two-pane search/Library interactions. The headless cases and actual Fedora AppImage acceptance remain outstanding.
