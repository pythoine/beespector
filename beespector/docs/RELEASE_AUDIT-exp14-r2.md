# Beespector 0.0.1-exp14-r2 source revision audit

Date: 2026-08-24

## Baseline and requested references

- Source baseline: Beespector 0.0.1-exp13.
- Menu specification: user-supplied `bee.md`.
- Keyboard Shortcuts UI donor/reference: user-supplied `Markopad-0.0.2-r8.2-canonical-source-tree.zip`, specifically Markopad's retained modeless searchable/filterable two-column Keyboard Shortcuts dialog.

## exp14 UI/menu work

- Restored the real Qt application QMenuBar.
- Top-level menu order: File | Edit | Inspect | Tools | View | Help.
- File/Edit/Inspect are Primary-first and end with Compared File / Edit Compared / Inspect Compared submenus.
- Compared submenu operations use pane-targeted proxy QActions so choosing a Compared command cannot accidentally act on Primary.
- Raised Global Toolbar realigned to Tools | View | Help and explicitly packed against the left edge; unused width remains to the right.
- Global Toolbar buttons and custom Shortcuts Bar are independently visible; Menu Only remains available through the restored QMenuBar.
- Tools menu rebuilt around Compare Panel, Open File to Compare, Compare Now, Comparison, Compare Settings, Byte Library and Library Settings.
- View menu reordered around Status Bar, Offset, Offset Display, Show Column ID, Bytes Per Row, ASCII, Font Size, Text Colours, Canvas Mode, Toolbars and App Drag and Drop.

## Keybinding changes

- Ctrl+S — Strings Finder.
- Ctrl+Shift+L — Byte Library.
- Ctrl+L — Move Primary Right.
- Ctrl+Shift+O — Open Containing Folder.
- Ctrl+N — Open File to Compare.
- Shift+F3 — Detach File.
- Shift+F5 — Reload.
- Ctrl+Shift+P — Make Primary.
- Ctrl+R — Repeated Byte Runs.
- Ctrl+X — Selected Range Checksums.
- Ctrl+Shift+S — Comparison Summary.
- Ctrl+Shift+D — Differences.
- Ctrl+Alt+Shift+G / T / S / F — Global Toolbar / Action Toolbars / Shortcuts Bar / Find Bars.
- Ctrl+Alt+Shift+1 / 2 / 3 — Hexadecimal / Decimal / Hex + Decimal Offset Display.
- Ctrl+Shift+1 / 2 / 3 / 4 / 5 — Copy Compact Hex / Escaped Bytes / ASCII / Offset / Offset + Bytes.
- F3 remains Compare Panel; F5 remains Compare Now.
- Show ASCII — Ctrl+Alt+Shift+A.
- Status Bar remains unbound; Action Toolbars moves to Ctrl+Alt+Shift+T so there is no collision.

## UI behavior corrections

- Make Primary is disabled on Primary and independently enabled on the loaded Compared pane.
- Library Settings uses an exclusive radio-action group.
- Reset Font Size is the first Font Size submenu entry followed by a separator.
- Open Containing Folder opens the active pane file's parent directory through the desktop shell.

## Keyboard Shortcuts dialog

Ported the Markopad 0.0.2-r8.2 presentation model:

- retained modeless 700×560 dialog;
- live search with clear button;
- category dropdown;
- two-column Command | Shortcut QTableWidget;
- native Qt shortcut rendering;
- hidden vertical row numbers;
- read-only cells and whole-row selection;
- no-matches state;
- OK dismissal.

Beespector categories are File, Edit, Inspect, Tools, View and Help.

## Retained functionality

- exp13's 257-entry curated file-signature knowledge and bounded multi-offset recognition;
- pane-owned File/Edit/Inspect dialogs;
- per-pane Action Toolbars and Find bars;
- centred Find navigation;
- Detach File;
- fast exact-offset comparison engine and exact difference accounting;
- fixed 50:50 comparison split;
- configurable difference index;
- Byte Library compact sidebar/vertical internal split;
- approved toolbar icon family and roundel application icon;
- strict O_RDONLY source contract.

## QA requirements

The final source ZIP is to be re-extracted and checked with:

- complete unittest suite;
- release checker;
- Python AST/compile checks;
- Bash syntax checks;
- AppStream XML parse;
- source manifest verification;
- two-item outer source-root verification;
- no packaged bytecode;
- randomized exact comparison validation.

PyQt6 is not installed in the construction container, so live Qt/KDE menu export, toolbar geometry and dialog appearance require final Fedora/KDE runtime validation.
