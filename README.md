<p align="center">
  <a href="https://github.com/brunonlinespace/beespector">
    <img
      src="beespector/assets/icons/beespector.png"
      alt="Beespector"
      width="256"
    >
  </a>
</p>

# Beespector

**Friendly. Fast. Focused.**

Beespector is a strictly read-only binary, hexadecimal, metadata, and file-comparison inspector built for direct examination of ordinary files. It combines a virtualized Hex/ASCII viewer, bounded analysis tools, file-signature knowledge, metadata inspection, and exact two-file comparison without exposing the inspected files through an editing or write-back path.

Current release: **1.0.0**

Repository: <https://github.com/brunonlinespace/beespector>

## What Beespector is

Beespector is designed for people who need to inspect what a file contains without turning the inspection tool into an editor. Regular files are opened through a read-only byte source, displayed as offsets, hexadecimal bytes, and optional ASCII, and can be searched, analysed, identified, compared, and exported from without modifying the original source.

Mainline Beespector also provides a deliberate two-file comparison workflow. Primary and Secondary files remain separate read-only sources with their own controls, searches, dialogs, selections, and navigation state. Comparison is exact-offset based and never becomes a merge or write-back operation.

## Highlights

- Strictly **read-only inspection** of regular files through an `O_RDONLY` byte source.
- Virtualized **Offset + Hex + ASCII** viewer designed to navigate large files without loading the whole source into an editor buffer.
- 8 / 16 / 32-byte row presets plus custom **1–64 bytes per row**.
- Hexadecimal, Decimal, and **Hex + Decimal** offset displays.
- LinSpectacles Dark/Light application appearances with optional Chicago95/Raleigh Retro styling, independent of the viewer canvas.
- Four analytical and ten monochrome colour schemes, with configurable fixed-width display font.
- Byte/Text **Find**, Find Next/Previous, Find All, and Go to Offset.
- **Selection Inspector** with endian-aware interpretations.
- Selected-range **SHA-256, MD5, and CRC32** checksums.
- **Strings Finder**, Shannon entropy inspection, and repeated-byte-run analysis.
- Privacy-preserving **Bookmarks** keyed by bounded content fingerprints rather than stored source paths.
- **Byte Library** with 259 file-signature records and 11 ASCII-control references and bounded source-aware identification.
- Read-only **File Information / Metadata** covering filesystem, embedded metadata, and integrity information.
- Exact two-file **Compare** workflow with different-byte counts, difference ranges, highlighting, navigation, and summary reporting.
- Side-by-side or stacked comparison layouts with independent physical position and semantic Primary/Secondary roles.
- Separate pane-owned File / Edit / Inspect controls and separate Search Bars for Primary and Secondary files.
- Configurable application-wide Global Toolbar, Shortcut Toolbar, Action Toolbars, and Search Bars.
- Configurable drag-and-drop behavior for the active window or a new Beespector window, with Ctrl+Drop reserved for comparison loading.
- Searchable **Keyboard Shortcuts** reference, bundled documentation, GitHub and issue links.

## Interface

### AppMenu

Beespector exposes a native application menu in this order:

**File · Edit · Inspect · Tools · View · Help**

File, Edit, and Inspect operate on Primary by default and provide explicit Secondary-file submenus while a second file is loaded, so the destination of a command remains visible and predictable.

### Application appearance

**View → App Theme** selects Dark or Light; the independent **Chicago95/Raleigh** toggle selects the corresponding Retro appearance. The default is LinSpectacles Dark. Theme selection is shared by windows in the same process and persists independently of canvas colours, display font and comparison settings. Existing Beespector artwork is retained; the bundled Retro resources comprise only referenced control decorations and attribution (see `beespector/assets/themes/`).

### Global Toolbar and Shortcut Toolbar

The application-wide **Global Toolbar** sits at the top of the file workspace and presents the genuinely global menus as left-aligned raised controls:

**Tools · View · Help**

The optional **Shortcut Toolbar** follows the global controls and can contain user-selected global Tools, View, and Help commands. **View → Toolbars → Add More Shortcuts…** controls that inventory; pane-specific File, Edit, Inspect, and Find commands remain with their file pane instead of being duplicated into the global strip.

**Reset Shortcut Toolbar** restores Open Secondary File, Compare Now, Differences, Comparison Summary, a separator and Byte Library. Existing custom choices, including an empty toolbar, are retained until reset. The Global Toolbar and Shortcut Toolbar can be shown or hidden independently. Hiding the Global Toolbar leaves Beespector fully usable through the native AppMenu.

### Action Toolbars and Search Bars

Each open file pane owns its own fixed command stack:

- a horizontally scrollable **Action Toolbar** with **File · Edit · Inspect** tabs;
- a compact path header;
- the Hex/ASCII viewer;
- an independent **Search Bar** below the viewer.

When comparison is active, both Primary and Secondary have their own Action Toolbar and Search Bar. Commands invoked from a pane target that pane, and pane-owned dialogs remain tied to the file that opened them.

`Ctrl+Tab` and `Ctrl+Shift+Tab` move between File, Edit, and Inspect on the active pane. The Action rows use fixed-size controls and scroll horizontally instead of shrinking or wrapping.

## Inspection

Beespector's normal inspection workflow remains centred on the currently active file pane.

The viewer supports:

- Offset, hexadecimal bytes, and optional ASCII;
- optional hexadecimal column identifiers;
- 8 / 16 / 32-byte presets and custom 1–64-byte rows;
- Hexadecimal, Decimal, or Hex + Decimal offsets;
- selection and copy operations;
- configurable fixed-width font and font size;
- 14 complete text colour schemes: Character Classes and Detected Strings in Dark/Light, Beespector Mono Dark/Light, and eight Nuxpad monochrome palettes;
- Go to Offset and bookmark navigation.

Copy operations include normal Hex, Compact Hex, Escaped Bytes, ASCII, Offset, and Offset + Bytes. **Export Selection…** writes selected bytes to a separate user-selected destination and never writes back into the inspected source.

## Comparison

`F3` shows or hides the Compare pane without closing the Secondary file or discarding its selection, search state or valid comparison results. When hidden, ordinary file shortcuts target Primary. **Open Secondary File…** (`Ctrl+Shift+O`) loads a second file and reveals the pane without immediately scanning the whole file; **Compare Now** (`F5`) reveals the pane and starts the explicit comparison. **Close File** (`Ctrl+W`) closes the targeted file; closing Secondary leaves an empty pane if visible. Closing Primary promotes a loaded Secondary, even when hidden. **End Comparison** (`Ctrl+Shift+W`) closes Secondary, clears comparison results and hides the pane.

The comparison engine provides:

- bounded two-way exact-offset scanning;
- exact whole-file different-byte and range counts;
- exact visible-range highlighting;
- Previous / Next Difference navigation;
- Differences and Comparison Summary views;
- changed-on-disk checks before and after comparison;
- visible block and string-mask caching;
- a configurable Difference Index Limit for retained detailed ranges.

The Difference Index Limit controls only how many detailed ranges are retained in memory. It does not cap comparison truth: total counts, visible highlighting, first/last difference information, and exact navigation remain accurate beyond the retained pre-index.

**Tools → Compare Settings** provides a single layout-switch action (`Ctrl+F3`) for Side by Side or Stacked presentation and lets the physical pane positions be swapped (`Shift+F3`) independently from the semantic Primary/Secondary roles. **Make Primary** changes the semantic role of the Secondary file without moving its pane. **Detach File** can move either loaded file into its own normal Beespector window while leaving the remaining file as Primary.

## Find

Find is pane-local and never becomes a floating window.

Each file pane has its own Search Bar below the Hex/ASCII view with:

- Text / Hex search mode;
- query field;
- Previous;
- Next;
- Find All.

`Ctrl+F` focuses the appropriate pane’s Search Bar. With the Search Bar input focused, `Enter` performs Find Next and `Shift+Enter` performs Find Previous. In comparison mode, Primary and Secondary searches remain independent.

## Byte Library and file knowledge

**Tools → Byte Library** (`F9`) toggles Beespector's file-signature reference and identification facility. `Shift+F9` cycles Left Sidebar → Floating Only → Right Sidebar → Floating Only (then back to Left Sidebar) and reveals the Library if hidden. The last sidebar position is remembered across launches.

The current library contains **259 file-signature records and 11 ASCII-control references**. Recognition uses bounded reads at the actual known signature locations rather than assuming every marker begins at byte zero. Fixed non-zero offsets, selected alternate offsets, conservative guards, extension-aware refinement, and Library-only ambiguous signatures are supported so useful reference material does not automatically become unsafe file identification.

**Tools → Library Settings** provides exclusive placement choices for:

- **Left Sidebar**;
- **Right Sidebar**;
- **Floating Only**.

The selected placement is remembered independently from visibility. Docked Library width is constrained to a compact 240–420 px range and remains stable when the Compare pane is added or removed.

## File Information / Metadata

**File Information / Metadata…** (`F4`) is read-only and presents four main areas:

- **Summary**;
- **Filesystem**;
- **Embedded Metadata**;
- **Integrity**.

Universal filesystem and signature information remains available even for unknown file types. Bounded embedded readers cover formats including PNG, JPEG, GIF, ZIP-family containers, PDF, ELF, Windows PE, SQLite, and RIFF/WAVE without extracting or modifying the inspected file. ZIP/ZIP64 metadata is limited to 20,000 members and 8 MiB of central directory data; unsupported layouts are skipped. Container subtype labels are member-name hints, not format validation.

## Drag and drop

**View → App Drag-and-Drop** chooses the ordinary default:

- **Opens on Active Window**; or
- **Opens on New Window**.

Holding **Shift** uses the opposite ordinary Active/New behavior for that drop.

Comparison has a separate invariant gesture:

- **Ctrl+Drop** loads the file as Secondary in the receiving window;
- **Ctrl+Shift+Drop** is equivalent to Ctrl+Drop.

Ctrl+Drop loads only. **Compare Now** remains an explicit action.

## Privacy and read-only safety

Beespector is intentionally an inspector rather than a hex editor.

- Inspected and Secondary sources must be regular files. Non-regular paths are rejected before opening and the opened descriptor is checked again; non-blocking open is used where supported.
- Source files are opened through `ByteSource` with `O_RDONLY` and no source-write API.
- There is no Save, Save As, byte overwrite, insertion, deletion, truncation, raw-device editing, or process-memory editing path.
- Comparison never modifies or merges either source file.
- Metadata inspection is read-only.
- Export Selection and metadata exports target separate user-selected files; exports and configuration/bookmark writes refuse targets aliasing files inspected in this Beespector process.
- Open Recent is deliberately absent.
- Bookmark persistence stores offsets and a bounded SHA-256 fingerprint of file size and the first/last 64 KiB, not inspected source paths or a whole-file identity.
- External changes are checked periodically and before comparison-result commands; detected changes invalidate comparison results and require reload. Beespector cannot prevent another process changing an open file.

## Useful keyboard shortcuts

| Command | Shortcut |
| --- | --- |
| Open | `Ctrl+O` |
| Reload | `Shift+F5` |
| File Information / Metadata | `F4` |
| Detach File | `Ctrl+Shift+T` |
| Focus Search Bar (Find) | `Ctrl+F` |
| Strings Finder | `Ctrl+Shift+S` |
| Selection Inspector | `Ctrl+I` |
| Selected Range Checksums | `Ctrl+X` |
| Entropy | `Ctrl+E` |
| Repeated Byte Runs | `Ctrl+R` |
| Byte Library | `F9` |
| Cycle Library Location | `Shift+F9` |
| Next Colour Scheme | `F8` |
| Previous Colour Scheme | `Shift+F8` |
| Switch comparison layout | `Ctrl+F3` |
| Swap pane positions | `Shift+F3` |
| Compare Panel | `F3` |
| Open Secondary File | `Ctrl+Shift+O` |
| Compare Now | `F5` |
| Differences | `Ctrl+D` |
| Comparison Summary | `Ctrl+S` |
| End Comparison | `Ctrl+Shift+W` |
| Make Primary | `Ctrl+Shift+P` |
| Global Toolbar | `Ctrl+Alt+Shift+G` |
| Shortcut Toolbar | `Ctrl+Alt+Shift+S` |
| Action Toolbars | `Ctrl+Alt+Shift+T` |
| Search Bars | `Ctrl+Alt+Shift+F` |
| Keyboard Shortcuts | `Ctrl+Shift+/` |

The searchable **Help → Keyboard Shortcuts** dialog is the authoritative in-application reference for the complete current shortcut set.

## Running from source

Beespector uses the common source-portable layout:

```text
README.md
main.py
suite-pythoine-component.json
beespector/
```

The current runtime requirement is Python 3 with PyQt6 6.7 or later, below Qt/PyQt 7.

From the extracted source root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r beespector/requirements.txt
python3 main.py
```

`main.py` is the canonical source-portable entrypoint.

## Distribution builds

AppImage and Windows executable builds are handled by the centralised build infrastructure, separately from this source repository. No application-local packaging scripts are bundled.

## Validation

Run the source QA and release gate with:

```bash
bash beespector/qa/run-qa.sh
```

The retained QA covers application identity, read-only source contracts, viewer and analysis behavior, comparison accuracy and lifecycle, menu/toolbar/shortcut contracts, metadata and signatures, settings, bundled assets and source-manifest integrity.

## Configuration

Beespector stores per-user application configuration outside inspected files.

Linux:

```text
~/.config/brunonlinespace/beespector/beespector.json
```

Windows:

```text
%APPDATA%\brunonlinespace\beespector\beespector.json
```

Existing `find_bars_visible` and pinned `find_bars` shortcut IDs migrate to their Search Bar equivalents without changing the configuration location.

Bookmarks are stored separately beside the application configuration and use bounded content fingerprints (size plus first/last 64 KiB, SHA-256) rather than persisted source paths.

## Scope

Beespector is a **read-only file inspector and exact two-file comparison tool**. It deliberately does not become a hex editor, binary patcher, raw-device editor, process-memory editor, forensic disk imager, or file-merging application.

Its goal is to make bytes, structure, signatures, metadata, integrity information, and exact file differences easier to inspect while keeping the source-file boundary clear and conservative.

## License

Beespector is licensed under the **GNU General Public License v3.0 or later**.

See `beespector/LICENSE` for the complete license text.

## Links

- Beespector: <https://github.com/brunonlinespace/beespector>
- Issues: <https://github.com/brunonlinespace/beespector/issues>
- GitHub profile: <https://github.com/brunonlinespace/>

Copyright © 2026 Bruno Machado.
