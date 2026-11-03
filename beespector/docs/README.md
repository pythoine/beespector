# Beespector 0.0.4

Beespector is a lightweight, strictly read-only binary/hex and file-metadata inspector. Source files are opened as bytes through the read-only `ByteSource` engine and are never exposed through an editing API.

## Mainline interface model

Mainline Beespector now separates **file-specific controls** from **application-wide controls**.

Each open file pane owns a fixed control stack:

- a one-row, horizontally scrollable **Action Toolbar** with **File | Edit | Inspect** tabs;
- a compact Primary/Compared path header;
- its Hex/ASCII view;
- its own fixed **Find bar below the screen**.

When comparison is active, both files have their own Action Toolbar and Find bar. Pressing a button in a pane targets that pane and its file, so File/Edit/Inspect operations no longer ambiguously act on the other file.

A real application **QMenuBar** is restored in exp14, using the aligned menu order **File | Edit | Inspect | Tools | View | Help**. File/Edit/Inspect operate on Primary by default and each ends with an explicit Compared-file submenu so menu targeting is never ambiguous.

The application-wide **Global Toolbar** remains at the top of the file workspace and mirrors the genuinely global menus with raised text buttons in this order:

- **Tools**
- **View**
- **Help**

After them, users may add compact icon-only shortcuts for **global** Tools/View/Help commands with **View → Toolbars → Add Shortcuts to Toolbar…**. Pane-specific File/Edit/Inspect and Find actions are intentionally excluded from this strip. Canvas presentation is offered there as one checkable **Light / Dark Canvas** shortcut rather than two competing Dark/Light buttons.

### Toolbar visibility

View → Toolbars and the toolbar right-click menu can independently show/hide:

- Global Toolbar — when off, the application remains fully usable in **Menu Only** mode;
- Shortcuts Bar;
- Action Toolbars;
- Find Bars.

The same menu provides **Add Shortcuts to Toolbar…** and **Reset Toolbar Shortcuts**. Toolbar positions themselves are fixed.

Per-pane Action buttons use the Markopad geometry: fixed 52×52 raised buttons with 32×32 classic icon artwork. The Action row scrolls horizontally instead of shrinking or wrapping. The Global Toolbar uses 38 px high permanent controls; user-added global shortcuts use 28×28 frameless icons so they remain lighter than the per-pane 52×52 Action buttons while matching the taller global row.

`Ctrl+Tab` / `Ctrl+Shift+Tab` move through File/Edit/Inspect on the currently active pane. Mouse-wheel/trackpad motion and horizontal touch swipes directly over the tab labels do the same, whether or not the labels visually overflow.


## Pane-owned dialogs and Detach File

File/Edit/Inspect tools are owned by the pane that invoked them. Primary and Compared can therefore keep separate File Information, Selection Inspector, Entropy, checksum, Strings, Repeated Runs, Find All, Go to Offset and Bookmark dialogs open at the same time without retargeting or overwriting each other. View, Compare and Help dialogs remain window-global.

Each pane's File controls also include **Detach File**. When two real files are loaded, Detach File moves the selected pane's file into a normal new Beespector window, preserves the current selection/search state where practical, ends the relationship in the original window, and leaves the remaining file as Primary.

## Find positioning and touch tabs

Find Next/Previous now centres the active match row vertically whenever the file boundaries allow it. Explicit result jumps also use centred navigation. HexView's top-row scrollbar mapping was corrected so large-offset navigation maps to the actual viewport rather than an approximate total-row position.

File/Edit/Inspect tab labels have larger touch hit targets. Touch handling explicitly distinguishes a short tap from a horizontal swipe; a tap selects the tab under the finger, while a deliberate swipe changes tabs.

## Comparison layout and roles

Comparison remains two-way and exact-offset based.

Tools → Compare Settings provides:

- **Side by Side — Left / Right**
- **Stacked — Top / Bottom**
- **Swap Left ↔ Right** or **Swap Top ↔ Bottom**, depending on the current orientation

The physical position of a pane is independent from its semantic role. A file can therefore be displayed on either side/top/bottom without ceasing to be Primary.

Each pane's File tab contains **Make Primary**. Choosing it on the Compared pane swaps the semantic Primary/Compared roles while leaving the physical pane in place. Any completed comparison result is cleared and must be recalculated because Primary/Compared-only difference semantics have changed.

Closing the current Primary while a real Compared file remains promotes the remaining file to Primary and returns to single-pane mode. Closing Compared simply returns to the existing Primary.

Pane headers deliberately show only `…/parent-folder/filename` to conserve comparison space. Hovering the path reveals the complete absolute path in a tooltip.


### Primary pane movement shortcuts

The semantic Primary pane retains direct movement commands in **Tools → Compare Settings**. Existing `Ctrl+H`, `Ctrl+J`, and `Ctrl+K` shortcuts still move Primary left, down/bottom, and up/top respectively. **Move Primary Right** uses `Ctrl+L`.

## Compare workflow and accuracy

`F3` shows/hides the Compare pane. **Open File to Compare…** (`Ctrl+N`) or Ctrl+Drop loads a second file immediately without starting a whole-file scan. `F5` runs **Compare Now**; `Ctrl+Shift+W` ends comparison and closes the semantic Compared file. **Reload** is `Shift+F5`.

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

Every file pane has an independent Find bar **below its Hex/ASCII view** with:

- Text / Hex mode;
- query field;
- Find;
- Previous;
- Next;
- Find All.

`Enter` performs Find Next and `Shift+Enter` performs Find Previous. In comparison mode the Primary and Compared queries are independent and searches apply only to the pane whose Find bar is used.

## Byte Library

Byte Library is a global **Tools** facility rather than an Inspect command.

**Tools → Byte Library** (`Ctrl+Shift+L`) is the checkable visibility command. **Tools → Library Settings** provides exclusive radio choices for **Left Sidebar**, **Right Sidebar**, and **Floating Only**. The selected placement remains indicated even when the Library is hidden. Choosing a placement shows the Library there; the Byte Library action or docked × controls visibility.

The docked Library is implemented as a stable outer workspace pane rather than being rebuilt with the comparison view. It therefore occupies the complete left or right side of the workspace and preserves its user width when a Compared file is added or removed. Its docked width is constrained to a compact 240–420 px range. Inside the Library, the signature/result list is above the details/exhibition panel; a vertical splitter between them is user-adjustable.

## Viewer and inspection

Retained functionality includes:

- virtualized Offset + Hex + optional ASCII;
- toggleable hexadecimal column identifiers;
- 8 / 16 / 32 presets (`Ctrl+1`, `Ctrl+2`, `Ctrl+3`) and custom 1–64 bytes per row;
- Hexadecimal, Decimal or Hex + Decimal offsets;
- Dark/Light Canvas;
- configurable fixed-width display font;
- text-colour modes;
- Selection Inspector (`Ctrl+I`) with endian-aware interpretations;
- Strings Finder;
- Selected Range SHA-256 / MD5 / CRC32;
- entropy (`Ctrl+E`);
- repeated-byte runs;
- pathless content-fingerprinted bookmarks;
- Copy Hex / Compact Hex / Escaped Bytes / ASCII / Offset / Offset + Bytes;
- Export Selection to a separate destination;
- File Information / Metadata (`Alt+Return`).

## File Information / Metadata

The read-only metadata inspector retains:

- Summary;
- Filesystem;
- Embedded Metadata;
- Integrity.

Bounded embedded metadata readers cover PNG, JPEG, GIF, ZIP-family containers, PDF, ELF, Windows PE, SQLite and RIFF/WAVE. Unknown files remain valid and still receive universal filesystem/signature information.

## Drag and drop

View → **App Drag and Drop** chooses the ordinary default:

- **Opens on Active Window**; or
- **Opens on New Window**.

Modifiers remain invariant:

- Shift+Drop uses the opposite ordinary Active/New behaviour;
- Ctrl+Drop loads the file into the Compared relationship in the receiving window;
- Ctrl+Shift+Drop is equivalent to Ctrl+Drop.

Ctrl+Drop loads only; **Compare Now** remains explicit.

## Keyboard Shortcuts

Help → **Keyboard Shortcuts** now uses the Markopad/Ricopad reference-dialog presentation: a retained modeless 700×560 two-column **Command | Shortcut** table, live search field, category dropdown, native Qt shortcut rendering, whole-row selection, hidden row numbers, and a no-results state. Categories follow Beespector's restored File/Edit/Inspect/Tools/View/Help structure.

## Privacy and safety

- No Open Recent menu and no recent source-path persistence.
- Inspected and Compared files are regular files opened `O_RDONLY`.
- No Save/Save As, byte overwrite, insertion, deletion, truncation, device editing or process-memory editing.
- Metadata is read-only.
- Comparison never modifies either file.
- Export Selection and metadata exports target separate user-selected files.
- Bookmark persistence stores content fingerprints and offsets, not inspected source paths.

## Identity

Canonical identity remains:

- component/package/executable: `beespector`
- AppStream: `io.github.brunonlinespace.beespector`
- desktop file: `io.github.brunonlinespace.beespector.desktop`
- developer: `brunonlinespace`
