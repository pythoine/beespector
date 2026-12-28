# Changelog

## 1.0.4 — 2026-12-25

- Align the canonical repository with Suite Pythoine 1.3.9 and declare the application-owned distribution metadata for Universal EXE Factory 8X-02 and Universal AppImage Factory 10X-05. Preserve existing desktop/AppStream identities, desktop categories, MIME association, window class, and the package-local GPL licence; explicitly include that licence in frozen resources. CC0-1.0 applies to AppStream metadata only. Preserve all existing inspection, comparison, appearance, configuration, and portable-launch behaviour. Publish AppImages using the conventional Beespector-version-architecture filename for Suite version recognition. Native build and launch acceptance remains required.

## 1.0.3 — 2026-12-14

- Verified byte acquisition checks the open descriptor and pathname(s) before and after non-empty reads, including nanosecond ctime where provided. A failed snapshot is sticky until reopen; ordinary EOF remains empty and short reads inside the declared file cannot be accepted as missing comparison bytes. The GUI revalidates cached visible data and comparison masks, routes acquisition failures through the source-bound reload workflow, rejects stale metadata/clipboard/worker results, and clears per-pane derived data. Whole-file and selection checksums verify operation boundaries and final cancellation. Existing ELF and ZIP interpretation, canvas colours, identity metadata and shell are preserved. This is detection, not a filesystem snapshot; Windows ctime semantics differ and filesystem timestamp guarantees vary. Live Qt and native Windows acceptance remain outstanding.

## 1.0.2 — 2026-12-09

- Adopt the bounded ELF32/ELF64 header parser from LinSpectacles Path Inspector 0.2.8, including extended numbering, reserved encoding checks and expanded architecture identifiers. Report invalid or truncated ELF headers explicitly; successful header and declared table bounds validation does not validate payloads. Report the actual absolute offset of the winning signature without rereading candidates; the Byte Library retains catalogue offsets. Preserve ZIP/ZIP64 validation, source acquisition, rendering and all other inspection behaviour.

## 1.0.1 — 2026-12-09

- Count fully visible rows for navigation and partial rows only for painting, so the final row can fit at EOF. Use nearest-rounded integer proportional scrollbar mapping and page steps. Classify Detected Strings with up to three real source bytes of context at each viewport edge; retain existing colour definitions, comparison grid, and cache lifecycle. No metadata or byte-source integrity changes.

## 1.0.0 — 2026-12-02

- Refresh host palette and font on each shell application and observe application-level palette/font changes through the existing lifecycle-owned observer. Reinforce Keyboard Shortcuts alternating-row colours using the existing QSS values and preserve disabled combo entry contrast. Explicitly define shell placeholder colours from the existing disabled text palette. Retain separate Chicago95 and Raleigh stylesheets, original artwork and licence provenance; document intentional shared Chicago95 indicator/menu artwork. Preserve canvas colours, geometry, native choosers and inspection behaviour.

## 0.2.3 — 2026-12-02

- Centre pinned Shortcut Toolbar separators without changing toolbar sizes; adapt the Portapad 1.1.6 styled/Retro popup delegate and explicit popup palettes to all application selectors, and draw a two-level Retro dropdown bevel using the existing artwork and colours. Apply only the four approved About text/link corrections. Preserve shutdown lifecycle and all other application functionality. Live Qt rendering and shutdown acceptance remain outstanding.

## 0.2.2 — 2026-12-02

- Retire the application-wide dialogue theme observer before final-window teardown, with an idempotent application-quit fallback. Delete accepted closed windows after existing job-completion gates and drain deferred deletions before QApplication destruction. Preserve 0.2.1 control geometry and appearance. The reported Fedora/PyQt shutdown fault requires live acceptance.

## 0.2.1 — 2026-12-02

- Standardise Global Toolbar controls, Search Bar controls and Byte Library filter/action controls at 32 px, across all four themes. Preserve 52×52 Action Toolbar buttons, icon sizes, field widths, label-width protection and unrelated geometry.

## 0.2.0 — 2026-12-02

- Explicit Retro alternate-row backgrounds in tables and trees, using existing theme colours.
- Use 0.1.8 modern border colours for toolbar dividers and the Action Toolbar tab baseline. The old dividers were native-painted; exact platform pixel parity is not established.
- Match Byte Library action buttons to 34 px Search Bar control height, reserve label widths, and widen the sidebar minimum only as needed.
- Apply the owning window's appearance to retained and newly shown application dialogues; recolour Qt standard button icons at runtime, leaving native file/font choosers and existing artwork unchanged.

## 0.1.9 — 2026-12-02

- Restore both modern shell stylesheets and runtime palettes exactly to 0.1.7, consistent with Nuxpad 2.3.5.
- Restore 0.1.7 application and fixed-width report fonts; retain independent HexView typography and existing Keyboard Shortcuts styling.
- Use original unmodified Chicago95 and Raleigh-Dark close-button artwork in the Byte Library sidebar; modern themes retain the text close control.
- Preserve Raleigh separation, Retro dropdown correction, shared indicators and existing Library geometry.

## 0.1.8 — 2026-12-02

- Align LinSpectacles shell colours with Kernel Modules 1.0.5-exp1.
- Relocate Raleigh Dark QSS to its own theme directory, preserving the shared Retro geometry and indicator artwork.
- Standardise UI font size at 10 pt, independently of the configurable HexView font.
- Use list-style Retro combo popups with full-row selection and no native focus outline.

## 0.1.7 — 2026-11-30

- Explicitly style Byte Library surfaces and splitter handles using the existing application theme palettes.
- Cycle Library placement symmetrically with Shift+F9, retaining the last sidebar position.
- Remove bundled distribution packaging and packaging-only QA; retain source QA and Suite identity.

## 0.1.6 — 2026-11-28

- Replace the 328-line application-specific Fedora AppImage builder with a thin Suite-compatible adapter to Pythoine Universal AppImage Factory 0.1.1-canary.
- Target controlled x86_64 glibc 2.34 release builds instead of inheriting the Fedora host ABI.
- Preserve Beespector 0.1.5 application behavior and its own Qt/bundle contract while retaining verified-source staging, QA, explicit Type-2 runtime, completed-artifact extraction and provenance.

## 0.1.5 — 2026-11-28

- Restore the original Dark/Light icon associations for Beespector Mono Dark and Beespector Mono Light.
- Port MaqaronyPad 1.2.10 fuzzy keyboard-shortcut filtering without changing Text or Hex file search.

## 0.1.4 — 2026-11-28

- Unified 14-entry Text Colours menu: four analytical, two Beespector Mono and eight Nuxpad monochrome palettes.
- F8 / Shift+F8 cycle forward / backward; both panes share the selected scheme independently of the application theme.
- Legacy canvas/text settings and pinned colour shortcuts migrate without changing the original six appearances.
- New monochrome schemes retain the exact donor foreground/background values with distinct functional highlight backgrounds.

## 0.1.3 — 2026-11-28

- Separate Compare Panel visibility (F3) from Close File and End Comparison. Retain Secondary and valid comparison state when hidden; restore the workspace on reveal.
- Keep ordinary keyboard targeting on Primary while Secondary is hidden. Preserve explicit Secondary actions and source-change monitoring.
- Close Secondary without removing the panel; promote a loaded Secondary when Primary closes, even if hidden.

## 0.1.2 — 2026-11-28

- Match Byte Library search and category heights at 28 px.
- Replace comparison orientation radios with a destination-labelled switch (Ctrl+F3), preserving artwork and migrating pinned orientation IDs.
- Keep checkable menu indicators visible independently from toolbar icons.
- Ctrl+Shift+O opens Secondary; Ctrl+S opens Comparison Summary; Ctrl+D opens Differences; Ctrl+Shift+S opens Strings Finder. Remove Open Containing Folder shortcut.

## 0.1.1 — 2026-11-28

- Restore fixed Search Bar dimensions and square toolbar geometry; improve spacing and conditional overflow allowance across all themes.
- Rename file roles Primary/Secondary and restore bold role labels. Reorganise File/Edit/Inspect/Tools/View without changing Help.
- F4 metadata, Shift+F3 swap, Ctrl+Shift+T detach, F8 canvas, F9 Library, Shift+F9 Library placement.
- Restore five-command default Shortcut Toolbar on reset; preserve existing custom configurations.

## 0.1.0 — 2026-11-28

- Port LinSpectacles Dark/Light and Chicago95/Raleigh application appearances without replacing Full’s shell or icon artwork.
- Persist and synchronise theme settings; isolate native choosers and defer menu-safe theme changes.

## 0.0.8 — 2026-11-28

- Rename per-pane Find Bars to Search Bars, remove the duplicate Find button, and use native control sizing.
- Preserve pane targeting, local search keys, centred navigation, existing toolbar artwork and Find All.
- Migrate visibility and pinned shortcut IDs; align Configuration and App Drag-and-Drop wording.
- Retain Full’s existing Library placement, command architecture, comparison workflow and native appearance.

## 0.0.7 — 2026-11-28

- Reject non-regular sources without blocking FIFO open; verify original symlink identity.
- Shared atomic persistence, locked bookmark transactions and changed-key configuration saves; final export cancellation check.
- Completion-owned cancellable jobs, stale comparison invalidation and verified detach.
- Python-integer offset/progress signals; restore viewer context menu and local Find keys.
- Truthful ZIP subtype hints, stronger Type-2 ELF runtime validation, updated documentation and regression tests.
- Preserve native appearance and existing Full shell, including Library placement.

## 0.0.6 — 2026-11-27

- Bound metadata to the open source descriptor and verify identity before and after inspection.
- Bound ZIP/ZIP64 central-directory inspection to 20,000 members and 8 MiB; preserve ordered duplicate metadata properties in JSON schema 1.
- Both export paths now refuse targets aliasing any file open in either pane or another Beespector window. The target is rechecked immediately before atomic replacement.
- Correct VMDK, EWF v1/v2, VHD and QCOW version signatures without adding new format families.
- Open each positional launch pathname in an independent window; centralise repository and issues URLs.
- Explicitly resolve, validate and supply the AppImage Type-2 runtime and record its provenance.
- Preserve the Full shell, comparison engine, HexView and source-integrity protections.

## 0.0.5 — 2026-11-27

- Made `ByteSource` the source-identity authority using device, inode, size and modification-time snapshots.
- Added `verify_unchanged()`, `verified_clone()`, same-file alias detection and stable changed-source reporting.
- Hardened Selection and metadata JSON exports against direct-path, symlink and hard-link source aliases and moved derived output to unique temporary files plus atomic replacement.
- Changed Search, analysis and SHA-256 background work to verified read-only source clones instead of independent pathname reopens.
- Changed the comparison worker to verified clones of both Primary and Compared sources and re-verification before result acceptance.
- Made comparison-pane duplicate-file checks hard-link aware and made Detach File refuse a pathname that no longer matches the loaded source.
- Added real-filesystem regression coverage for alias refusal, atomic export, pathname replacement and in-place source modification, plus worker/source contract QA.
- Preserved the 0.0.4 shell, menu, toolbar, Byte Library, comparison-layout and HexView presentation architecture unchanged.

## 0.0.4 — 2026-11-02

- Removed Beespector-owned Qt stylesheet overrides so tabs, labels, status text, and the shortcut toolbar use the active native Qt/desktop style.
- Removed the forced command-tab minimum height; tab geometry is now style-driven.
- Preserved all functional layout, inspection, comparison, search, shortcut, and file-workflow behavior.
- Advanced release identity and packaging metadata to 0.0.4.
- Kept the locked repository-root README unchanged except for version references.

## 0.0.3 — 2026-11-02

- Added the approved public GitHub `README.md` at repository root.
- Advanced release identity and packaging metadata to 0.0.3.
- No application UI, inspection, search, comparison, shortcut, toolbar/tab, or workflow behavior changes.


## 0.0.2-r1

- Packaging-only hotfix; application inspection/UI/workflow behavior is unchanged from 0.0.2.
- Corrected build-info Python/PyInstaller version probes so the isolated venv executable remains quoted when the Portable path contains spaces.
- Added release-gate regression checks for the quoted build-info probes.

## 0.0.2

- Promoted the 0.0.1-exp14-r2 behavioral baseline to application version **0.0.2**.
- Corrected the Pad-family slogan to **“Friendly. Fast. Focused.”**.
- Adopted the current Suite Pythoine portable/AppImage packaging contract without changing inspection behavior.

## 0.0.1-exp14-r2 source revision

- Kept application version **0.0.1-exp14** and superseded exp14-r1 as the focused mainline source revision.
- Forced the raised **Global Toolbar** to pack from the left edge: Tools | View | Help, followed by any Shortcut Toolbar icons, with all spare width left to the right.
- Restored **Show ASCII = Ctrl+Alt+Shift+A**.
- Moved **Action Toolbars = Ctrl+Alt+Shift+T**, avoiding the shortcut collision while leaving Global Toolbar / Shortcuts Bar / Find Bars on Ctrl+Alt+Shift+G/S/F.

## 0.0.1-exp14-r1 source revision

- Kept application version **0.0.1-exp14** and revised the command surface only.
- Applied the requested shortcut map: Strings Finder Ctrl+S; Byte Library Ctrl+Shift+L; Move Primary Right Ctrl+L; Open Containing Folder Ctrl+Shift+O; Open File to Compare Ctrl+N; Detach File Shift+F3; Reload Shift+F5; Make Primary Ctrl+Shift+P; Repeated Byte Runs Ctrl+R; Selected Range Checksums Ctrl+X; Comparison Summary Ctrl+Shift+S; Differences Ctrl+Shift+D.
- Assigned Global Toolbar Ctrl+Alt+Shift+G, Action Toolbars Ctrl+Alt+Shift+A, Shortcuts Bar Ctrl+Alt+Shift+S, and Find Bars Ctrl+Alt+Shift+F. Status Bar and Show ASCII relinquish their former conflicting toolbar combinations.
- Assigned offset-display shortcuts Ctrl+Alt+Shift+1/2/3 and copy-family shortcuts Ctrl+Shift+1/2/3/4/5.
- Added **Open Containing Folder** as a pane-targeted File command.
- **Make Primary** is now disabled for the semantic Primary pane and enabled for the loaded Compared pane, including independent pane-toolbar button state.
- Library Settings now uses one exclusive radio group and keeps the chosen placement selected even while Byte Library is hidden.
- **Reset Font Size** is now the first item in Font Size, followed by a separator.

## 0.0.1-exp14

- Restored the real application QMenuBar with **File | Edit | Inspect | Tools | View | Help**.
- File/Edit/Inspect menus target Primary and now end with explicit **Compared File**, **Edit Compared**, and **Inspect Compared** submenus for the second pane.
- Realigned the raised Global Toolbar to **Tools | View | Help** and made the Global Toolbar and Shortcuts Bar independently hideable; Menu Only remains fully usable.
- Rebuilt Tools according to the revised menu specification: Compare Panel, Open File to Compare, Compare Now, Comparison submenu, Compare Settings, Byte Library, and Library Settings.
- Rebuilt View ordering/submenus and revised shortcuts, including Ctrl+Alt+Shift view toggles, Ctrl+Shift+1/2/3 offset modes, Ctrl+1/2/3 row widths, and Ctrl+Alt+Shift+D/L canvas modes.
- Moved **Compare Now** to F5; Reload remains available without F5.
- Assigned **Ctrl+L** to the checkable Byte Library visibility action; Move Primary Right remains in Compare Settings without a shortcut.
- Renamed View → File Drag and Drop to **App Drag and Drop**.
- Ported Markopad 0.0.2-r8.2's Keyboard Shortcuts presentation: retained modeless 700×560 two-column Command/Shortcut table, live search, category dropdown, native shortcut text, whole-row selection and no-results state.
- Retained exp13's 257-entry file-signature knowledge, exp12 pane-owned dialogs, fast exact Compare engine, fixed 50:50 layout, classic toolbar icon family and strict O_RDONLY source contract.

## 0.0.1-exp13

- Expanded Byte Library/file-signature knowledge to 257 curated signatures using the Wikipedia List of file signatures reference reviewed 2026-08-23.
- Added bounded multi-offset and EOF-relative signature detection for formats whose magic bytes are not at byte zero.
- Added signature offsets, known extensions and automatic/reference-only status to Byte Library details and search.
- Added richer File Information identification rows for matched signature offset, bytes, extensions and signature knowledge.
- Added conservative extension-aware tie-breaking for shared container signatures and guarded subtype detection for RIFF/IFF and ftyp-family formats.
- Weak or ambiguous signatures remain available as reference knowledge without becoming automatic file-identification false positives.
- Retained exp12 dual-pane UI, fast Compare engine and strict read-only source contract unchanged.

## 0.0.1-exp12

- Made File/Edit/Inspect retained dialogs pane-owned so Primary and Compared can keep independent metadata, inspector, entropy, checksum, result, bookmark and Go-to dialogs open simultaneously.
- Added `Ctrl+E` for Entropy.
- Added **Detach File** to move either loaded comparison file into a normal new Beespector window while leaving the remaining file as Primary.
- Moved the permanent Compare/View/Help Global Toolbar to the top of the file workspace.
- Centred Find results in the viewport and corrected HexView top-row scrollbar mapping for accurate large-offset navigation.
- Increased File/Edit/Inspect touch hit areas and separated touch-tap selection from horizontal swipe navigation.
- Relabelled View → Behaviour to **File Drag and Drop** with **Opens on Active Window** / **Opens on New Window** options.
- Retained the exp11 roundel icon, classic toolbar icon family, fast exact Compare engine, fixed 50:50 comparison split, Library model, and strict read-only source contract.

## 0.0.1-exp11

- Replaced the mainline application artwork with the approved roundel bee-inspector icon; Beespector Lite remains unchanged.
- Moved each pane's Find bar below its Hex/ASCII view.
- Changed Find Next/Previous to Enter / Shift+Enter; F3 now toggles Compare Panel.
- Added Shift+F5 Compare Now and Ctrl+Shift+W End Comparison.
- Simplified 8/16/32 bytes-per-row shortcuts to Ctrl+1 / Ctrl+2 / Ctrl+3.
- Compact pane paths now show only …/parent/filename with the full path on hover.
- Reworked Byte Library into a coherent checkable visibility state with placement toggles and a docked × close button.
- Fixed Add Shortcuts to Toolbar… filtering so repeated multi-character search operates on a stable in-place tree instead of persistent parent/item wrapper sets.

## 0.0.1-exp11-r2 source revision

- Application version remains 0.0.1-exp11.
- Constrained the docked Byte Library sidebar to a compact 240–420 px width range (320 px default), preventing it from consuming most of the workspace.
- Rebuilt Byte Library internals vertically: signature list on top, details/exhibition panel below, with a user-adjustable vertical splitter.
- Added Vim-style Primary placement shortcuts: Ctrl+H left, Ctrl+J down, Ctrl+K up, Ctrl+L right. Ctrl+L is therefore no longer assigned to Byte Library.
- Added Ctrl+Shift+1 / 2 / 3 for 8 / 16 / 32 bytes per row.
- Changed File Information / Metadata from F2 to Alt+Return.
- Assigned Ctrl+Shift+O to Open File to Compare…; Copy Offset remains available without that shortcut.
- Renamed Compared Panel to Compare Panel and Open Compared… to Open File to Compare….
- Added Ctrl+Alt+I to Show Column Identifiers and inserted a View-menu separator immediately after that action.
- Added a separator after Text Colours Off in the Text Colours submenu.
- Enlarged the permanent Global Toolbar to 38 px controls with 28 px custom shortcut icons while retaining the frameless custom-icon treatment.

## 0.0.1-exp11-r1 source revision

- Application version remains 0.0.1-exp11.
- Locked the comparison pane divisor to an exact 50:50 split and disabled user dragging of the comparison handle.
- Moved Compare Layout… from View to the end of Compare behind a separator.
- Fixed wheel/trackpad and touch-swipe switching on File/Edit/Inspect tab labels even when the tab strip has no visual overflow.
- Re-drew only the 8 / 16 / 32 bytes-per-row dark/light toolbar icons for clearer byte-width meaning.
- Added one checkable Light / Dark Canvas Global Toolbar shortcut; old separate pinned dark/light IDs migrate to it.

## 0.0.1-exp11

- Added the approved classic Beespector toolbar icon family in coordinated dark/light variants with yellow/amber accents.
- Per-pane File/Edit/Inspect Action Toolbar buttons now use the Markopad geometry: fixed 52×52 raised buttons with 32×32 icon-only artwork, one horizontally scrollable row.
- Per-pane Find controls now use compact classic 24×24 icon buttons while preserving each pane's independent query state.
- Global Toolbar order is now **Compare / View / Help** and the Global Toolbar is permanent; its old show/hide toggle and preference are removed.
- Added **Add Shortcuts to Toolbar…** for pinning application-wide View/Compare/Help actions to the Global Toolbar. Pane-scoped File/Edit/Inspect/Find actions are deliberately excluded.
- User-added Global Toolbar shortcuts are compact 24×24 icon-only controls in a frameless strip matching the height of the permanent raised menu buttons.
- Added **Reset Toolbar Shortcuts** and persisted selected global action IDs.
- Toolbar artwork follows the application palette (dark/light) rather than the independent hex-canvas colour scheme and refreshes on palette/style changes.

## 0.0.1-exp9
- Replaced the shared File/Edit/Inspect command surface with one fixed, horizontally scrollable one-row File/Edit/Inspect Action Toolbar per file pane.
- Added one fixed, independent Find bar per pane; Find is no longer floating and now includes Find All.
- Added a fixed bottom Global Toolbar spanning the pane workspace with raised View / Compare / Help menu buttons.
- Temporarily removed the application QMenuBar/KDE Plasma global-menu export; all user options remain on toolbar surfaces/Find bars.
- Added persistent Global Toolbar / Action Toolbars / Find Bars visibility toggles and right-click recovery menus.
- Added Side by Side (Left/Right) and Stacked (Top/Bottom) comparison layouts plus physical Primary/Compared pane swapping.
- Added per-pane File → Make Primary; changing semantic roles invalidates the current comparison result without forcing a physical pane move.
- Closing Primary promotes a remaining Compared file to Primary; closing Compared returns to the existing Primary.
- Moved Byte Library from Inspect to View and rebuilt the docked Library as a stable full-height outer workspace side pane with persisted width.
- Preserved the exp7/exp8 high-performance exact-offset comparison engine, Difference Index accuracy model, Ctrl-drop behaviour, metadata, inspection tools and strict O_RDONLY source safety.

## 0.0.1-exp8-r2 source revision
- Application version remains 0.0.1-exp8.
- Corrected the exp8-r1 regression that could leave the tabbed command-bar/Ribbon hidden after toolbar layout restoration on KDE.
- Toolbar placement now moves a bar only when its actual QMainWindow toolbar area differs from the requested area.
- Explicitly restores both the Ribbon QToolBar and CommandBar child visible after layout application.
- Retains Ribbon Top / Find Bottom as default and Find Top / Ribbon Bottom as the persistent swap option.
- Retains the exp8-r1 Status Bar synchronisation fix and all exp8/exp7 functionality unchanged.

## 0.0.1-exp8-r1 source revision
- Application version remains 0.0.1-exp8.
- Moved the horizontal Find toolbar to the bottom of the window by default.
- Added persistent View → Layout choices: Ribbon Top / Find Bottom (default) and Find Top / Ribbon Bottom.
- The layout choice remains in force when Find is Floating and is restored when Find returns to Toolbar presentation.
- Corrected Status Bar QAction synchronisation by restoring/checking from the persisted requested state rather than pre-show `isVisible()`.
- Persist Status Bar visibility using local `isHidden()` state so top-level window visibility cannot corrupt the preference.
- Retained exp8 menu ↔ command-bar parity and all exp7 comparison-performance/read-only behaviour.

## 0.0.1-exp8
- Corrected and hardened Beespector application identity across Qt runtime metadata, package/component constants, AppStream/desktop identity, source marker and identity manifest.
- Renamed the desktop entry to `io.github.brunonlinespace.beespector.desktop`, added `StartupWMClass=beespector`, and explicitly set Qt display/organisation/desktop-file identity.
- Removed the old Main Toolbar and introduced a text-only File/Edit/View/Inspect/Compare/Help command bar with exactly two fixed rows.
- Added non-overlay horizontal command overflow, content-sensitive tab-strip wheel/touch navigation, persistent double-click collapse, and single-click restore.
- Reassigned Ctrl+Tab / Ctrl+Shift+Tab to next/previous command tabs; removed bytes-per-row cycling from Ctrl+Tab.
- Added strict menu ↔ command-bar leaf-action parity validation.
- Added persistent View → Status Bar.
- Replaced Find-toolbar visibility/layout handling with View → Find → Toolbar / Floating and retained synchronized live query state in one modeless floating Find window.
- Retained Byte Library Floating / Sidebar Left / Sidebar Right placement and mirrored all View choices in the command bar.
- Moved Export Selection exclusively to Edit and consolidated inspection commands under Tools/Inspect.
- Removed the stray unused File Information `Not calculated` overlay label while keeping Integrity/SHA-256 state intact.
- Retained all exp7 comparison performance, accuracy, Difference Index, drag/drop and read-only behaviour.

## 0.0.1-exp7
- Split Compared-file loading from whole-file analysis: Open Compared/Ctrl+Drop now loads immediately, while Compare Now explicitly starts the scan.
- Added a dedicated fast two-way exact-offset scanner using bounded chunks and C-backed block/mask operations instead of Python work for every byte.
- Added progress reporting and Cancel for whole-file Compare Now runs.
- Added before/after changed-on-disk guards so an accepted comparison cannot silently describe a different file state from the loaded panes.
- Kept exact whole-file identical/different byte counts, exact range count, and exact first/last differences independently of the retained range index.
- Added exact visible-range difference masks so highlighting remains correct beyond the pre-index limit.
- Added exact on-demand Previous/Next Difference scanning beyond the retained index.
- Added configurable Tools → Difference Index Limit… (10,000 default; 0 = Unlimited with warning).
- Made Differences-list population lazy and explicitly labels pre-indexed versus exact total ranges.
- Added visible-block/string-mask caching and horizontal paint clipping to HexView.
- Switched the comparison splitter to non-opaque resize to eliminate continuous dual-pane repaint lag while dragging.
- Removed the Compared-header Open button; Primary and Compared headers now have identical geometry.
- Aligned both compare panes to the shared logical comparison span for offset-column width.
- Reworked drag/drop: only Active/New remain persistent defaults; Shift inverts them; Ctrl (and Ctrl+Shift) loads Compared in the receiving window.
- Migrates the old exp6 Compare drop default to Active.
- Swapped the agreed F-key assignments: F2 File Information / Metadata, F4 Compared Panel; Ctrl+I remains Selection Inspector.
- Preserved strict O_RDONLY source handling, bounded memory, no recent-path persistence, and two-way exact-offset semantics.

## 0.0.1-exp6
- Rebuilt File Information as a read-only Summary / Filesystem / Embedded Metadata / Integrity inspector.
- Added bounded metadata readers for PNG, JPEG, GIF, ZIP-family containers, PDF, ELF/PE, SQLite and RIFF/WAVE plus filesystem/xattr inspection.
- Added Copy All and Export JSON for metadata without modifying the source.
- Added F2 Compared-panel toggle with explicit Primary/Compared path headers and an Open control in the compared side.
- Added persistent View → Behaviour drag/drop choices: active window, new window, or compare.
- Moved File Information / Metadata to F4 and Selection Inspector to Ctrl+I.
- Unified the former Search and Compare top-level menus into Tools.
- Rebuilt Keyboard Shortcuts as a compact grouped Pad-family dialog with native shortcut rendering.
- Retained exact-offset two-way read-only comparison and no recent-path persistence.

## 0.0.1-exp5
- Added toggleable hexadecimal column identifiers, enabled by default.
- Added Custom… bytes-per-row widths from 1 through 64 while retaining 8/16/32 quick presets and Ctrl+Tab cycling.
- Added first read-only two-way Compare With workflow using exact-offset comparison.
- Added synchronized side-by-side compare views with changed/missing-byte highlighting.
- Added Previous/Next Difference, Differences list, unequal-length handling, and Comparison Summary.
- Compare engine is chunked/bounded-memory and sequence-oriented internally for possible later three-way work; exp5 exposes two-way only.
- Compared paths are not persisted and both source descriptors remain O_RDONLY.

## 0.0.1-exp4-r1 source hotfix
- Application version remains 0.0.1-exp4.
- Added Edit → Select All (Ctrl+A) at the top of Edit, followed by a separator.
- Added a raised Inspector… Main Toolbar button wired to Selection Inspector, between File Information and the 8/16/32 controls with separators on both sides.
- Read-only engine and exp4 inspection features are otherwise unchanged.

## 0.0.1-exp4
- Added Selection Inspector with endian-aware integer interpretations.
- Added pathless persistent bookmarks in a separate hashed database.
- Added printable ASCII Strings Finder and repeated-byte-run finder.
- Added selected-range SHA-256 / MD5 / CRC32 checksums and lightweight entropy reporting.
- Added Hexadecimal / Decimal / Hex + Decimal offset modes.
- Added Copy Offset, Copy Offset + Bytes, and Export Selection.
- Added Find All to current search and Byte Library entries.
- Preserved the O_RDONLY source engine and no-edit/no-save safety boundary.

## 0.0.1-exp3-r1 source revision
- Removed the canvas toggle from Main Toolbar and applied the reviewed toolbar order.
- Added Ctrl+Alt+O / Ctrl+Alt+A for Offset / ASCII visibility.
- Added the View separator before Display Font....
- Updated About slogan to “Simple. Fast. Focused”.
- Application version remains 0.0.1-exp3.

## 0.0.1-exp3
- Reworked Main/Find toolbar layout into non-draggable program-controlled bars.
- Added Ctrl+Tab bytes-per-row cycling and raised 8/16/32 toolbar controls.
- Added Floating/Left/Right Byte Library layouts and expanded signatures.
- Removed split Find layouts and native toolbar-state persistence.

## 0.0.1-exp2
- Added explicit Light/Dark Canvas schemes and byte/text colour modes.
- Added independently toggleable Offset and ASCII columns.
- Added Display Font... and persistent display-font settings.
- Added Inline/Split Find layouts.
- Added persistent native toolbar visibility/docking and Lock Toolbar.
- Removed Open Recent and recent-path persistence for privacy.
- Moved Byte Library into Search and removed the top-level Library menu.
- Rebuilt About in the Pad-family style with the official Beespector repository link.

## 0.0.1-exp1
- Initial read-only Beespector source.
