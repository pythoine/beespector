# Beespector 1.0.4

## 1.0.4 universal technical and Suite compliance

Align the canonical repository with Suite Pythoine 1.3.9 and declare the application-owned distribution metadata for Universal EXE Factory 8X-02 and Universal AppImage Factory 10X-05. Preserve existing desktop/AppStream identities, desktop categories, MIME association, window class, and the package-local GPL licence; explicitly include that licence in frozen resources. CC0-1.0 applies to AppStream metadata only. Preserve all existing inspection, comparison, appearance, configuration, and portable-launch behaviour. Publish AppImages using the conventional Beespector-version-architecture filename for Suite version recognition. Native build and launch acceptance remains required.

## 1.0.3 source integrity

Verified byte acquisition checks the open descriptor and pathname(s) before and after non-empty reads, including nanosecond ctime where provided. A failed snapshot is sticky until reopen; ordinary EOF remains empty and short reads inside the declared file cannot be accepted as missing comparison bytes. The GUI revalidates cached visible data and comparison masks, routes acquisition failures through the source-bound reload workflow, rejects stale metadata/clipboard/worker results, and clears per-pane derived data. Whole-file and selection checksums verify operation boundaries and final cancellation. Existing ELF and ZIP interpretation, canvas colours, identity metadata and shell are preserved. This is detection, not a filesystem snapshot; Windows ctime semantics differ and filesystem timestamp guarantees vary. Live Qt and native Windows acceptance remain outstanding.

## Application appearance

View → App Theme offers Dark/Light and an independent Chicago95/Raleigh toggle. All existing command surfaces and Library placement modes are retained; theme changes do not change canvas or display font. The default is modern Dark. Modern UI typography follows the host; Retro uses MS Sans Serif at 11 pt. The Keyboard Shortcuts dialog retains its existing 10 pt styling, and the HexView display font remains independently configurable. The modern shell palettes match 0.1.7. The Retro Byte Library sidebar uses original upstream close-button artwork. The two Retro themes intentionally share their Chicago95-derived control geometry and indicator artwork, with Raleigh Dark using its own stylesheet. See the theme attribution files for original control decorations. Retro tables and trees specify their alternating-row backgrounds. Library action buttons match the Search Bar control height. Application dialogues follow their owning shell theme, while native file and font choosers retain the host appearance.

Beespector is a lightweight, strictly read-only binary/hex and file-metadata inspector. Source files are opened as bytes through the read-only `ByteSource` engine and are never exposed through an editing API.

## 0.0.8 interface refinement

Each pane keeps its own Search Bar beneath the viewer. Previous, Next and Find All use the existing artwork and native control sizing; the duplicate Find button is removed. Existing visibility and pinned shortcut settings migrate to `search_bars_visible` and `search_bars`. The old Library placement mechanism and all other command surfaces are retained.

## 0.0.7 technical closure

Non-regular files are rejected before open, using non-blocking flags where supported and descriptor validation afterwards. Original opening-path identity (including symlinks) is verified. Atomic writes protect all inspected files within the process. Configuration saves merge changed keys; bookmarks use locked transactions against the latest database. Comparison results and dialogs are invalidated when a loaded source changes, is reloaded or is removed. Difference commands recheck both sources. Cancelled jobs cannot deliver stale results and remain owned until their threads finish; closing waits without blocking the GUI event loop. Large byte offsets and progress travel as Python integers. HexView retains its own Copy context menu. Full’s menus, toolbar structure and Library placement are retained.

## 0.0.6 inspection and packaging convergence

File Information uses the open descriptor for filesystem metadata and verifies the source before and after inspection. ZIP/ZIP64 metadata inspection checks the central directory before parsing: up to 20,000 members and 8 MiB of central-directory data; unsupported or excessive archives retain raw inspection with an explanatory status. JSON export uses schema 1 with ordered sections and property/value rows, preserving repeated properties. No archive members are extracted.

Both export paths now refuse targets aliasing any file open in either pane or another Beespector window. The target is rechecked immediately before atomic replacement.

The corrected signature catalogue contains 259 file-signature records and 11 ASCII-control references. VMDK, EWF, VHD and QCOW recognition now uses the corrected signatures/offsets; these are likely-type hints, not full format validation.

Multiple positional file arguments open independent Beespector windows. Comparison remains an explicit user action. Distribution builds are handled centrally (see BUILDING.md).

## 0.0.5 source-integrity model

Beespector now treats the already-open `ByteSource` as the authority for file identity. Background Search, analysis, SHA-256 and two-file comparison work use verified read-only clones of those loaded sources rather than independently trusting their pathnames. A source that is modified in place or replaced at its pathname is rejected before a worker result is accepted.

Derived Selection and metadata JSON exports use unique temporary files and atomic replacement. Direct source paths plus symlink and hard-link aliases are refused, so an export cannot be used to overwrite either loaded source indirectly. These changes do not alter the Full shell or comparison interaction model.

## Mainline interface model

Mainline Beespector now separates **file-specific controls** from **application-wide controls**.

Each open file pane owns a fixed control stack:

- a one-row, horizontally scrollable **Action Toolbar** with **File | Edit | Inspect** tabs;
- a compact Primary/Secondary path header;
- its Hex/ASCII view;
- its own fixed **Search Bar below the screen**.

When comparison is active, both files have their own Action Toolbar and Search Bar. Pressing a button in a pane targets that pane and its file, so File/Edit/Inspect operations no longer ambiguously act on the other file.

A real application **QMenuBar** is restored in exp14, using the aligned menu order **File | Edit | Inspect | Tools | View | Help**. File/Edit/Inspect operate on Primary by default and each provides an explicit Secondary-file submenu so menu targeting is never ambiguous.

The application-wide **Global Toolbar** remains at the top of the file workspace and mirrors the genuinely global menus with raised text buttons in this order:

- **Tools**
- **View**
- **Help**

After them, users may add compact icon-only shortcuts for **global** Tools/View/Help commands with **View → Toolbars → Add More Shortcuts…**. Pane-specific File/Edit/Inspect and Find actions are intentionally excluded from this strip. The 14 **Text Colours** schemes and the forward/reverse cycle actions are available as global shortcuts (`F8` / `Shift+F8`). Reset Shortcut Toolbar restores Open Secondary File, Compare Now, Differences, Comparison Summary, a separator and Byte Library. Existing custom choices, including an empty toolbar, are retained until reset.

### Toolbar visibility

View → Toolbars and the toolbar right-click menu can independently show/hide:

- Global Toolbar — when off, the application remains fully usable in **Menu Only** mode;
- Shortcut Toolbar;
- Action Toolbars;
- Search Bars.

The same menu provides **Add More Shortcuts…** and **Reset Shortcut Toolbar**. Toolbar positions themselves are fixed.

Per-pane Action buttons use the Markopad geometry: fixed 52×52 raised buttons with 32×32 classic icon artwork. The Action row scrolls horizontally instead of shrinking or wrapping. The Global Toolbar uses 32 px high permanent controls and 32×32 shortcut buttons with unchanged 28×28 frameless icons. Search Bar controls and Byte Library filters and action buttons are also 32 px high; Search Bar buttons remain square with 24×24 icons.

`Ctrl+Tab` / `Ctrl+Shift+Tab` move through File/Edit/Inspect on the currently active pane. Mouse-wheel/trackpad motion and horizontal touch swipes directly over the tab labels do the same, whether or not the labels visually overflow.


## Pane-owned dialogs and Detach File

File/Edit/Inspect tools are owned by the pane that invoked them. Primary and Secondary can therefore keep separate File Information, Selection Inspector, Entropy, checksum, Strings, Repeated Runs, Find All, Go to Offset and Bookmark dialogs open at the same time without retargeting or overwriting each other. View, Compare and Help dialogs remain window-global.

Each pane's File controls also include **Detach File**. When two real files are loaded, Detach File moves the selected pane's file into a normal new Beespector window, preserves the current selection/search state where practical, ends the relationship in the original window, and leaves the remaining file as Primary.

## Find positioning and touch tabs

Find Next/Previous now centres the active match row vertically whenever the file boundaries allow it. Explicit result jumps also use centred navigation. HexView's top-row scrollbar mapping was corrected so large-offset navigation maps to the actual viewport rather than an approximate total-row position.

File/Edit/Inspect tab labels have larger touch hit targets. Touch handling explicitly distinguishes a short tap from a horizontal swipe; a tap selects the tab under the finger, while a deliberate swipe changes tabs.

## Comparison layout and roles

Comparison remains two-way and exact-offset based.

Tools → Compare Settings provides:

- **Switch to Stacked** or **Switch to Side by Side** (`Ctrl+F3`), depending on the current orientation
- **Swap Left ↔ Right** or **Swap Top ↔ Bottom** (`Shift+F3`), depending on the current orientation

The physical position of a pane is independent from its semantic role. A file can therefore be displayed on either side/top/bottom without ceasing to be Primary.

Each pane's File tab contains **Make Primary**. Choosing it on the Secondary pane swaps the semantic Primary/Secondary roles while leaving the physical pane in place. Any completed comparison result is cleared and must be recalculated because Primary/Secondary-only difference semantics have changed.

Closing the current Primary while a real Secondary file remains promotes the remaining file to Primary and returns to single-pane mode. Closing Secondary releases its source and clears comparison results, leaving the empty Secondary pane at its current visibility. Detaching Secondary returns the existing window to single-pane mode.

Pane headers deliberately show only `…/parent-folder/filename` to conserve comparison space. Hovering the path reveals the complete absolute path in a tooltip.


### Primary pane movement shortcuts

The semantic Primary pane retains direct movement commands in **Tools → Compare Settings**. Existing `Ctrl+H`, `Ctrl+J`, and `Ctrl+K` shortcuts still move Primary left, down/bottom, and up/top respectively. **Move Primary Right** uses `Ctrl+L`.

## Compare workflow and accuracy

`F3` shows/hides the Compare pane without releasing Secondary or invalidating a valid comparison. Its source, selection, search state and dialog data remain loaded, and external-change monitoring continues. Hidden Secondary cannot receive ordinary pane shortcuts; explicit Secondary menu commands and dialog jumps reveal it. Scrolling is independent while hidden and synchronised again on reveal, subject to viewport range limits. **Open Secondary File…** (`Ctrl+Shift+O`) or Ctrl+Drop loads a second file and reveals its pane without starting a whole-file scan. `F5` reveals the pane and runs **Compare Now**; `Ctrl+Shift+W` ends comparison and closes the semantic Secondary file. **Reload** is `Shift+F5`.

**Comparison Summary…** uses `Ctrl+S`, **Differences…** uses `Ctrl+D`, and **Strings Finder…** uses `Ctrl+Shift+S`. Open Containing Folder has no keyboard shortcut.

Choose **Compare Now** when ready. While scanning it becomes **Cancel** and reports progress.

The exp7 high-performance comparison engine remains intact:

- bounded two-way exact-offset scanning;
- exact whole-file counts;
- exact visible-range highlighting;
- exact Previous/Next Difference navigation beyond the retained pre-index;
- fixed 50:50 comparison geometry with a non-draggable divider;
- visible block/string-mask caching;
- changed-on-disk rejection before/after comparison.

### Difference Index Limit

The configurable Difference Index Limit controls only how many detailed difference ranges are retained/pre-indexed in memory:

- default: 10,000;
- `0` = Unlimited, at the user's memory/performance risk.

It does **not** cap comparison truth. Different-byte counts, total difference-range counts, first/last difference, visible highlighting and exact Next/Previous navigation remain accurate beyond the retained index.

## Find

Find is never floating in the current mainline UI.

Every file pane has an independent Search Bar **below its Hex/ASCII view** with:

- Text / Hex mode;
- query field;
- Previous;
- Next;
- Find All.

`Ctrl+F` focuses the appropriate pane’s Search Bar. With the Search Bar input focused, `Enter` performs Find Next and `Shift+Enter` performs Find Previous. In comparison mode the Primary and Secondary queries are independent and searches apply only to the pane whose Search Bar is used.

## Byte Library

Byte Library is a global **Tools** facility rather than an Inspect command.

**Tools → Byte Library** (`F9`) is the checkable visibility command. **Tools → Library Settings** provides exclusive radio choices for **Left Sidebar**, **Right Sidebar**, and **Floating Only**. The selected placement remains indicated even when the Library is hidden. Choosing a placement shows the Library there; the Byte Library action or sidebar × controls visibility. `Shift+F9` cycles Left Sidebar → Floating Only → Right Sidebar → Floating Only (then back to Left Sidebar) and reveals the Library if hidden. The last sidebar position is remembered across launches.

The docked Library is implemented as a stable outer workspace pane rather than being rebuilt with the comparison view. It therefore occupies the complete left or right side of the workspace and preserves its user width when a Secondary file is added or removed. Its docked width is constrained to a compact 240–420 px range. Inside the Library, the signature/result list is above the details/exhibition panel; a vertical splitter between them is user-adjustable.

## Viewer and inspection

Retained functionality includes:

- virtualized Offset + Hex + optional ASCII;
- toggleable hexadecimal column identifiers;
- 8 / 16 / 32 presets (`Ctrl+1`, `Ctrl+2`, `Ctrl+3`) and custom 1–64 bytes per row;
- Hexadecimal, Decimal or Hex + Decimal offsets;
- 14 exclusive Text Colours schemes, cycled forward with F8 and backward with Shift+F8;
- configurable fixed-width display font;
- Character Classes — Dark/Light and Detected Strings — Dark/Light; Beespector Mono Dark/Light; White on Black, Black on White, Green on Black, Amber on Black, White on Blue, Blue on Cyan, Green on Dark Green and Salmon on Red Brown (the last eight use Nuxpad 2.3.4 foreground/background values);
- Selection Inspector (`Ctrl+I`) with endian-aware interpretations;
- Strings Finder;
- Selected Range SHA-256 / MD5 / CRC32;
- entropy (`Ctrl+E`);
- repeated-byte runs;
- pathless content-fingerprinted bookmarks;
- Copy Hex / Compact Hex / Escaped Bytes / ASCII / Offset / Offset + Bytes;
- Export Selection to a separate destination;
- File Information / Metadata (`F4`).

## File Information / Metadata

The read-only metadata inspector retains:

- Summary;
- Filesystem;
- Embedded Metadata;
- Integrity.

Bounded embedded metadata readers cover PNG, JPEG, GIF, ZIP-family containers, PDF, ELF, Windows PE, SQLite and RIFF/WAVE. Unknown files remain valid and still receive universal filesystem/signature information. ELF inspection validates the header and declared table bounds, not section/segment payloads. Invalid or truncated headers receive an explicit status. Identification reports the actual winning signature offset; the Byte Library lists catalogue offsets.

## Drag and drop

View → **App Drag-and-Drop** chooses the ordinary default:

- **Opens on Active Window**; or
- **Opens on New Window**.

Modifiers remain invariant:

- Shift+Drop uses the opposite ordinary Active/New behaviour;
- Ctrl+Drop loads the file into the Secondary relationship in the receiving window;
- Ctrl+Shift+Drop is equivalent to Ctrl+Drop.

Ctrl+Drop loads only; **Compare Now** remains explicit.

## Keyboard Shortcuts

Help → **Keyboard Shortcuts** now uses the Markopad/Ricopad reference-dialog presentation: a retained modeless 700×560 two-column **Command | Shortcut** table, live search field, category dropdown, native Qt shortcut rendering, whole-row selection, hidden row numbers, and a no-results state. Categories follow Beespector's restored File/Edit/Inspect/Tools/View/Help structure. Shortcut filtering uses MaqaronyPad-style token matching: Ctrl/Control/Ctl aliases, optional plus signs and reordered modifiers. Command names retain case-insensitive substring filtering. This does not change Text or Hex file searches.

## Privacy and safety

- No Open Recent menu and no recent source-path persistence.
- Inspected and Secondary files are regular files opened `O_RDONLY`.
- No Save/Save As, byte overwrite, insertion, deletion, truncation, device editing or process-memory editing.
- Metadata is read-only.
- Comparison never modifies either file.
- Export Selection and metadata exports target separate user-selected files; internal persistence and exports refuse targets aliasing files inspected in this process.
- Bookmark persistence stores offsets and bounded SHA-256 fingerprints of size and first/last 64 KiB, not inspected source paths or whole-file identities.

## Identity

Canonical identity remains:

- component/package/executable: `beespector`
- AppStream: `io.github.brunonlinespace.beespector`
- desktop file: `io.github.brunonlinespace.beespector.desktop`
- developer: `brunonlinespace`
